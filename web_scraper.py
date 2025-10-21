"""
Scraper web unificado que integra crawl4ai con extractores de contenido y metadatos
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
import random
from typing import Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
from content_extractor_simple import extract_all_content
from seo_metadata_extractor import extract_all_metadata, validate_seo_metadata
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
    RetryError
)
import logging
import time
import hashlib
from logger_config import get_logger, log_scraping_event

# Configurar logger estructurado con loguru
# En producción usar environment="production", en desarrollo usar "development"
logger = get_logger(environment="development", enable_console=True)

# Logger básico de Python para tenacity (backwards compatibility)
basic_logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

@dataclass
class ScrapedPage:
    """Estructura de datos para una página scrapeada"""
    url: str
    success: bool
    status_code: Optional[int] = None
    error: Optional[str] = None

    # Metadatos SEO
    title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    h1: Optional[str] = None
    canonical_url: Optional[str] = None
    og_title: Optional[str] = None
    og_description: Optional[str] = None
    og_image: Optional[str] = None
    og_url: Optional[str] = None
    lang: Optional[str] = None
    meta_robots: Optional[str] = None

    # Twitter Card
    twitter_card: Optional[str] = None
    twitter_title: Optional[str] = None
    twitter_description: Optional[str] = None
    twitter_image: Optional[str] = None

    # Contenido extraído
    content: Optional[str] = None
    content_length: Optional[int] = None
    word_count: Optional[int] = None
    content_hash: Optional[str] = None  # SHA-256 hash del contenido

    # Metadata de extracción (extract_all)
    extraction_method: Optional[str] = None

    # Validación SEO
    seo_score: Optional[float] = None
    seo_recommendations: Optional[list] = None

    def to_dict(self) -> Dict:
        """Convierte a diccionario"""
        return asdict(self)

class WebScraper:
    """
    Scraper web unificado con crawl4ai
    Extrae contenido, metadatos SEO y valida
    """

    def __init__(self, verbose: bool = False, stealth: bool = False):
        """
        Inicializa el scraper

        Args:
            verbose: Modo verbose para debugging
            stealth: Activar modo stealth (anti-detección, user-agent rotation)
        """
        self.verbose = verbose
        self.stealth = stealth

        # Configuración de stealth mode
        if self.stealth:
            self.browser_config = BrowserConfig(
                headless=True,
                verbose=False
            )
            self.crawler_config = CrawlerRunConfig(
                user_agent_mode="random",  # User agent aleatorio
                simulate_user=True,        # Simular comportamiento humano
                override_navigator=True,   # Ocultar propiedades de navegador automatizado
                mean_delay=2.0,            # Delay promedio entre acciones (segundos)
                max_range=3.0              # Rango máximo de variación en delays
            )
        else:
            self.browser_config = BrowserConfig(headless=True, verbose=False)
            self.crawler_config = CrawlerRunConfig()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError, Exception)),
        before_sleep=before_sleep_log(basic_logger, logging.WARNING),
        reraise=True
    )
    async def _scrape_with_retry(self, url: str) -> Tuple[str, int, bool, Optional[str]]:
        """
        Método interno que realiza el scraping con retry automático

        Args:
            url: URL a scrapear

        Returns:
            Tuple de (html, status_code, success, error_message)

        Raises:
            Exception: Si el scraping falla después de todos los reintentos
        """
        # Aplicar configuraciones de stealth si están habilitadas
        async with AsyncWebCrawler(config=self.browser_config, verbose=False) as crawler:
            if self.verbose:
                stealth_status = "CON stealth mode" if self.stealth else "modo normal"
                print(f"  🔄 Intento de scraping ({stealth_status})...")

            result = await crawler.arun(url, config=self.crawler_config)

            if not result.success:
                error_msg = f"Crawling failed: {result.error_message}"
                if self.verbose:
                    print(f"  ⚠️  {error_msg}")
                # Lanzar excepción para activar retry
                raise ConnectionError(error_msg)

            return result.html, result.status_code, True, None

    async def scrape_url(self, url: str) -> ScrapedPage:
        """
        Scrape una URL y extrae todo el contenido relevante
        Con retry automático (máx 3 intentos) usando backoff exponencial

        Args:
            url: URL a scrapear

        Returns:
            ScrapedPage con toda la información extraída
        """
        start_time = time.time()

        if self.verbose:
            print(f"🔍 Scrapeando: {url}")

        # Log inicio de scraping
        log_scraping_event(logger, "scrape_start", url, level="INFO")

        try:
            # Fase 1: Scraping con retry automático
            html, status_code, success, error_msg = await self._scrape_with_retry(url)
            fetch_duration = time.time() - start_time

            if self.verbose:
                print(f"  ✅ HTML obtenido ({len(html)} caracteres)")

            # Fase 2: Extracción de datos (sin retry, suele ser determinista)
            metadata = extract_all_metadata(html, base_url=url)

            if self.verbose:
                print(f"  ✅ Metadatos extraídos")

            # Extraer TODO el contenido (el chunking semántico separará ruido de señal)
            content, content_metadata = extract_all_content(html)

            if self.verbose:
                print(f"  ✅ Contenido extraído ({len(content)} caracteres)")

            # Validar SEO
            validation = validate_seo_metadata(metadata)

            if self.verbose:
                print(f"  ✅ Score SEO: {validation['seo_score']:.1f}/100")

            # Calcular hash del contenido para detección de cambios
            content_hash = hashlib.sha256(content.encode('utf-8')).hexdigest()

            if self.verbose:
                print(f"  🔐 Content hash: {content_hash[:16]}...")

            # Crear objeto ScrapedPage
            scraped_page = ScrapedPage(
                url=url,
                success=True,
                status_code=status_code,

                # Metadatos SEO
                title=metadata.get('title'),
                meta_description=metadata.get('meta_description'),
                meta_keywords=metadata.get('meta_keywords'),
                h1=metadata.get('h1'),
                canonical_url=metadata.get('canonical_url'),
                og_title=metadata.get('og_title'),
                og_description=metadata.get('og_description'),
                og_image=metadata.get('og_image'),
                og_url=metadata.get('og_url'),
                lang=metadata.get('lang'),
                meta_robots=metadata.get('meta_robots'),

                # Twitter Card
                twitter_card=metadata.get('twitter_card'),
                twitter_title=metadata.get('twitter_title'),
                twitter_description=metadata.get('twitter_description'),
                twitter_image=metadata.get('twitter_image'),

                # Contenido
                content=content,
                content_length=content_metadata.get('content_length'),
                word_count=content_metadata.get('word_count'),
                content_hash=content_hash,

                # Metadata de extracción
                extraction_method=content_metadata.get('extraction_method'),

                # Validación SEO
                seo_score=validation.get('seo_score'),
                seo_recommendations=validation.get('recommendations')
            )

            # Log éxito con métricas completas
            total_duration = time.time() - start_time
            log_scraping_event(
                logger,
                "scrape_success",
                url,
                level="INFO",
                duration=total_duration,
                fetch_duration=fetch_duration,
                status_code=status_code,
                content_length=content_metadata.get('content_length'),
                word_count=content_metadata.get('word_count'),
                seo_score=validation.get('seo_score'),
                extraction_method=content_metadata.get('extraction_method')
            )

            return scraped_page

        except RetryError as e:
            # Se agotaron todos los reintentos
            total_duration = time.time() - start_time
            error_msg = f"Failed after 3 retry attempts: {e.last_attempt.exception()}"

            if self.verbose:
                print(f"  ❌ {error_msg}")

            # Log error de retry agotado
            log_scraping_event(
                logger,
                "scrape_retry_exhausted",
                url,
                level="ERROR",
                duration=total_duration,
                error=str(e.last_attempt.exception()),
                attempts=3
            )

            return ScrapedPage(
                url=url,
                success=False,
                error=error_msg
            )

        except Exception as e:
            # Error en fase de extracción o procesamiento (no reintentar)
            total_duration = time.time() - start_time

            if self.verbose:
                print(f"  ❌ Error de procesamiento: {e}")

            # Log error de procesamiento
            log_scraping_event(
                logger,
                "scrape_processing_error",
                url,
                level="ERROR",
                duration=total_duration,
                error=str(e),
                error_type=type(e).__name__
            )

            return ScrapedPage(
                url=url,
                success=False,
                error=f"Processing error: {str(e)}"
            )

    async def scrape_urls(self, urls: list[str]) -> list[ScrapedPage]:
        """
        Scrape múltiples URLs

        Args:
            urls: Lista de URLs a scrapear

        Returns:
            Lista de ScrapedPage
        """
        batch_start = time.time()

        if self.verbose:
            print(f"\n{'='*60}")
            print(f"Scrapeando {len(urls)} URLs")
            if self.stealth:
                print(f"Modo stealth ACTIVADO (delays aleatorios)")
            print(f"{'='*60}\n")

        # Log inicio de batch
        logger.info(f"Batch scraping started: {len(urls)} URLs (stealth={self.stealth})")

        results = []
        for i, url in enumerate(urls, 1):
            result = await self.scrape_url(url)
            results.append(result)

            # Delay aleatorio entre requests si stealth mode está activado
            if self.stealth and i < len(urls):  # No delay después del último
                delay = random.uniform(1.0, 4.0)  # 1-4 segundos aleatorios
                if self.verbose:
                    print(f"  ⏱️  Esperando {delay:.1f}s antes del siguiente request...")
                await asyncio.sleep(delay)

            if self.verbose:
                print()  # Línea en blanco entre URLs

        # Resumen
        successful = sum(1 for r in results if r.success)
        failed = len(results) - successful
        batch_duration = time.time() - batch_start

        if self.verbose:
            print(f"{'='*60}")
            print(f"Resumen: {successful} exitosas, {failed} fallidas")
            print(f"{'='*60}\n")

        # Log resumen de batch
        logger.bind(
            total_urls=len(urls),
            successful=successful,
            failed=failed,
            duration=batch_duration,
            avg_time_per_url=batch_duration / len(urls) if urls else 0
        ).info(f"Batch scraping completed: {successful}/{len(urls)} successful")

        return results

async def main():
    """Función de ejemplo/prueba"""
    # URLs de prueba
    test_urls = [
        "https://example.com",
        "https://python.org",
    ]

    print("=" * 60)
    print("Prueba del Web Scraper Unificado")
    print("=" * 60)

    scraper = WebScraper(verbose=True)
    results = await scraper.scrape_urls(test_urls)

    # Mostrar resultados detallados
    print("\n" + "=" * 60)
    print("Resultados Detallados")
    print("=" * 60)

    for result in results:
        print(f"\n📄 URL: {result.url}")
        print(f"   Estado: {'✅ Exitoso' if result.success else '❌ Fallido'}")

        if result.success:
            print(f"   Title: {result.title}")
            print(f"   H1: {result.h1}")
            print(f"   Meta Description: {result.meta_description[:80] if result.meta_description else 'N/A'}...")
            print(f"   Contenido: {result.content_length} caracteres, {result.word_count} palabras")
            print(f"   Método extracción: {result.extraction_method}")
            print(f"   Score SEO: {result.seo_score:.1f}/100")

            if result.seo_recommendations:
                print(f"   Recomendaciones SEO:")
                for rec in result.seo_recommendations[:3]:
                    print(f"     • {rec}")
        else:
            print(f"   Error: {result.error}")

    print("\n" + "=" * 60)
    print("✅ Prueba completada")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
