"""
Pipeline completo de scraping y vectorización
Permite rastrear un sitio web completo desde dominio o sitemap
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
import logging
from typing import List, Optional, Set, Dict
from dataclasses import dataclass, field
from urllib.parse import urlparse, urljoin
import xml.etree.ElementTree as ET
import aiohttp
from datetime import datetime

from web_scraper import WebScraper, ScrapedPage
from embedding_generator import EmbeddingGenerator
from database_storage import DatabaseStorage

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class CrawlingStats:
    """Estadísticas del crawling"""
    total_urls: int = 0
    scraped: int = 0
    failed: int = 0
    skipped: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    def duration(self) -> float:
        """Duración del crawling en segundos"""
        if self.start_time and self.end_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


class SitemapParser:
    """Parser para extraer URLs de sitemaps XML"""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose

    async def fetch_sitemap(self, url: str) -> Optional[str]:
        """
        Descarga el contenido del sitemap

        Args:
            url: URL del sitemap

        Returns:
            Contenido XML del sitemap o None si falla
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=30) as response:
                    if response.status == 200:
                        content = await response.text()
                        if self.verbose:
                            logger.info(f"✅ Sitemap descargado: {url}")
                        return content
                    else:
                        logger.error(f"❌ Error {response.status} al descargar sitemap: {url}")
                        return None
        except Exception as e:
            logger.error(f"❌ Error al descargar sitemap {url}: {e}")
            return None

    def parse_sitemap_xml(self, xml_content: str) -> List[str]:
        """
        Parsea el XML del sitemap y extrae las URLs

        Args:
            xml_content: Contenido XML del sitemap

        Returns:
            Lista de URLs encontradas
        """
        urls = []

        try:
            root = ET.fromstring(xml_content)

            # Namespaces comunes en sitemaps
            namespaces = {
                'sitemap': 'http://www.sitemaps.org/schemas/sitemap/0.9',
                'xhtml': 'http://www.w3.org/1999/xhtml'
            }

            # Extraer URLs de <url><loc>
            for url_elem in root.findall('.//sitemap:url/sitemap:loc', namespaces):
                if url_elem.text:
                    urls.append(url_elem.text.strip())

            # También buscar sin namespace (algunos sitemaps no lo usan)
            if not urls:
                for url_elem in root.findall('.//url/loc'):
                    if url_elem.text:
                        urls.append(url_elem.text.strip())

            # Buscar sitemap index (sitemaps de sitemaps)
            sitemap_urls = []
            for sitemap_elem in root.findall('.//sitemap:sitemap/sitemap:loc', namespaces):
                if sitemap_elem.text:
                    sitemap_urls.append(sitemap_elem.text.strip())

            if not sitemap_urls:
                for sitemap_elem in root.findall('.//sitemap/loc'):
                    if sitemap_elem.text:
                        sitemap_urls.append(sitemap_elem.text.strip())

            if self.verbose and sitemap_urls:
                logger.info(f"📑 Encontrados {len(sitemap_urls)} sitemaps anidados")

            return urls, sitemap_urls

        except ET.ParseError as e:
            logger.error(f"❌ Error parseando XML: {e}")
            return [], []

    async def get_urls_from_sitemap(self, sitemap_url: str,
                                    recursive: bool = True,
                                    max_depth: int = 3,
                                    _depth: int = 0) -> List[str]:
        """
        Obtiene todas las URLs de un sitemap (recursivamente si es un sitemap index)

        Args:
            sitemap_url: URL del sitemap
            recursive: Si se deben procesar sitemaps anidados
            max_depth: Profundidad máxima para sitemaps anidados
            _depth: Profundidad actual (uso interno)

        Returns:
            Lista de URLs únicas encontradas
        """
        all_urls = set()

        if _depth >= max_depth:
            logger.warning(f"⚠️  Profundidad máxima alcanzada en {sitemap_url}")
            return list(all_urls)

        # Descargar sitemap
        xml_content = await self.fetch_sitemap(sitemap_url)
        if not xml_content:
            return list(all_urls)

        # Parsear XML
        urls, nested_sitemaps = self.parse_sitemap_xml(xml_content)

        # Agregar URLs encontradas
        all_urls.update(urls)

        if self.verbose:
            logger.info(f"📄 Encontradas {len(urls)} URLs en {sitemap_url}")

        # Procesar sitemaps anidados recursivamente
        if recursive and nested_sitemaps:
            for nested_sitemap in nested_sitemaps:
                nested_urls = await self.get_urls_from_sitemap(
                    nested_sitemap,
                    recursive=True,
                    max_depth=max_depth,
                    _depth=_depth + 1
                )
                all_urls.update(nested_urls)

        return list(all_urls)

    async def discover_sitemap(self, domain: str) -> Optional[str]:
        """
        Intenta descubrir automáticamente la URL del sitemap de un dominio

        Args:
            domain: Dominio (ej: "example.com" o "https://example.com")

        Returns:
            URL del sitemap si se encuentra
        """
        # Normalizar dominio
        if not domain.startswith(('http://', 'https://')):
            domain = 'https://' + domain

        parsed = urlparse(domain)
        base_url = f"{parsed.scheme}://{parsed.netloc}"

        # Ubicaciones comunes de sitemaps
        common_paths = [
            '/sitemap.xml',
            '/sitemap_index.xml',
            '/sitemap-index.xml',
            '/sitemaps/sitemap.xml',
            '/sitemap/sitemap.xml'
        ]

        for path in common_paths:
            sitemap_url = urljoin(base_url, path)

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.head(sitemap_url, timeout=10) as response:
                        if response.status == 200:
                            if self.verbose:
                                logger.info(f"✅ Sitemap descubierto: {sitemap_url}")
                            return sitemap_url
            except:
                continue

        # Intentar leer robots.txt
        robots_url = urljoin(base_url, '/robots.txt')
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(robots_url, timeout=10) as response:
                    if response.status == 200:
                        robots_content = await response.text()
                        for line in robots_content.split('\n'):
                            if line.lower().startswith('sitemap:'):
                                sitemap_url = line.split(':', 1)[1].strip()
                                if self.verbose:
                                    logger.info(f"✅ Sitemap encontrado en robots.txt: {sitemap_url}")
                                return sitemap_url
        except:
            pass

        logger.warning(f"⚠️  No se pudo descubrir sitemap automáticamente para {domain}")
        return None


class CrawlingPipeline:
    """
    Pipeline completo de scraping, vectorización y almacenamiento
    Con rate limiting y control de concurrencia
    """

    def __init__(self,
                 verbose: bool = True,
                 max_concurrent_requests: int = 5,
                 requests_per_second: float = 2.0,
                 incremental: bool = False,
                 check_duplicates: bool = False,
                 duplicate_threshold: float = 0.95,
                 stealth: bool = False,
                 project_id: Optional[str] = None,
                 source_id: Optional[str] = None):
        """
        Inicializa el pipeline

        Args:
            verbose: Modo verbose para logging detallado
            max_concurrent_requests: Máximo de requests concurrentes
            requests_per_second: Tasa máxima de requests por segundo
            incremental: Si True, solo crawlea páginas nuevas o modificadas
            check_duplicates: Si True, detecta y evita almacenar duplicados
            duplicate_threshold: Umbral de similitud para considerar duplicado
            stealth: Si True, activa modo stealth (anti-detección, user-agent rotation)
            project_id: ID del proyecto (para multi-proyecto)
            source_id: ID del source (para multi-proyecto)
        """
        self.verbose = verbose
        self.incremental = incremental
        self.check_duplicates = check_duplicates
        self.stealth = stealth
        self.project_id = project_id
        self.source_id = source_id
        self.scraper = WebScraper(verbose=False, stealth=stealth)
        self.embedder = EmbeddingGenerator()
        self.storage = DatabaseStorage(
            verbose=verbose,
            check_duplicates=check_duplicates,
            duplicate_threshold=duplicate_threshold,
            project_id=project_id,
            source_id=source_id
        )
        self.sitemap_parser = SitemapParser(verbose=verbose)

        self.stats = CrawlingStats()
        self.processed_urls: Set[str] = set()

        # Rate limiting y concurrencia
        self.max_concurrent_requests = max_concurrent_requests
        self.requests_per_second = requests_per_second
        self.semaphore = asyncio.Semaphore(max_concurrent_requests)
        self.min_delay_between_requests = 1.0 / requests_per_second if requests_per_second > 0 else 0
        self.last_request_time: Optional[float] = None
        self._request_lock = asyncio.Lock()

    async def _apply_rate_limit(self):
        """
        Aplica rate limiting basado en requests_per_second
        Asegura que no se supere la tasa máxima de requests
        """
        async with self._request_lock:
            if self.last_request_time is not None:
                elapsed = asyncio.get_event_loop().time() - self.last_request_time
                if elapsed < self.min_delay_between_requests:
                    delay = self.min_delay_between_requests - elapsed
                    if self.verbose:
                        logger.debug(f"⏱️  Rate limit: esperando {delay:.2f}s")
                    await asyncio.sleep(delay)

            self.last_request_time = asyncio.get_event_loop().time()

    async def process_url(self, url: str) -> bool:
        """
        Procesa una URL individual: scrape, vectoriza y almacena
        Con control de concurrencia y rate limiting

        Args:
            url: URL a procesar

        Returns:
            True si se procesó exitosamente
        """
        if url in self.processed_urls:
            self.stats.skipped += 1
            if self.verbose:
                logger.info(f"⏭️  URL ya procesada: {url}")
            return False

        # Control de concurrencia con semaphore
        async with self.semaphore:
            # Aplicar rate limiting
            await self._apply_rate_limit()

            try:
                # 1. Scraping
                if self.verbose:
                    logger.info(f"🔍 Scrapeando: {url}")

                scraped_page = await self.scraper.scrape_url(url)

                if not scraped_page.success:
                    logger.error(f"❌ Error scrapeando {url}: {scraped_page.error}")
                    self.stats.failed += 1
                    return False

                # 1.5. Verificar si debe recrawlearse (modo incremental)
                if self.incremental and scraped_page.content_hash:
                    should_recrawl, reason = self.storage.should_recrawl(url, scraped_page.content_hash)

                    if not should_recrawl:
                        if self.verbose:
                            logger.info(f"⏭️  Saltando URL sin cambios: {url} (razón: {reason})")
                        self.stats.skipped += 1
                        self.processed_urls.add(url)
                        return False

                    if self.verbose and reason == "content_modified":
                        logger.info(f"🔄 Contenido modificado detectado: {url}")

                # 2. Generar embeddings
                if not scraped_page.content:
                    logger.warning(f"⚠️  No hay contenido para {url}")
                    self.stats.skipped += 1
                    return False

                if self.verbose:
                    logger.info(f"🔢 Generando embeddings para: {url}")

                text_chunks, centroid = self.embedder.generate_embeddings(scraped_page.content)

                # 3. Almacenar en base de datos
                if self.verbose:
                    logger.info(f"💾 Almacenando en BD: {url}")

                result = self.storage.store_page(scraped_page, text_chunks, centroid)

                if result.success:
                    self.processed_urls.add(url)
                    self.stats.scraped += 1
                    if self.verbose:
                        logger.info(f"✅ Procesado exitosamente: {url}")
                        logger.info(f"   📊 {len(text_chunks)} chunks, {result.embeddings_count} embeddings")
                    return True
                else:
                    logger.error(f"❌ Error almacenando {url}: {result.error}")
                    self.stats.failed += 1
                    return False

            except Exception as e:
                logger.error(f"❌ Error procesando {url}: {e}")
                self.stats.failed += 1
                return False

    async def crawl_from_sitemap(self, sitemap_url: str,
                                 max_urls: Optional[int] = None,
                                 url_filter: Optional[callable] = None) -> CrawlingStats:
        """
        Crawl desde un sitemap

        Args:
            sitemap_url: URL del sitemap
            max_urls: Límite de URLs a procesar (None = sin límite)
            url_filter: Función para filtrar URLs (debe retornar True para incluir)

        Returns:
            Estadísticas del crawling
        """
        logger.info(f"🚀 Iniciando crawling desde sitemap: {sitemap_url}")
        self.stats = CrawlingStats(start_time=datetime.now())

        # Obtener URLs del sitemap
        urls = await self.sitemap_parser.get_urls_from_sitemap(sitemap_url)

        # Filtrar URLs si se proporciona filtro
        if url_filter:
            urls = [url for url in urls if url_filter(url)]
            logger.info(f"📋 URLs después de filtrar: {len(urls)}")

        # Limitar URLs si se especifica
        if max_urls:
            urls = urls[:max_urls]

        self.stats.total_urls = len(urls)
        logger.info(f"📋 Total de URLs a procesar: {self.stats.total_urls}")
        logger.info(f"⚙️  Configuración: max_concurrent={self.max_concurrent_requests}, "
                   f"requests_per_second={self.requests_per_second:.1f}")

        # Procesar URLs concurrentemente con rate limiting
        # asyncio.gather procesa todas las URLs respetando el semaphore y rate limit
        tasks = [self.process_url(url) for url in urls]
        await asyncio.gather(*tasks)

        self.stats.end_time = datetime.now()
        self._print_summary()

        return self.stats

    async def crawl_from_domain(self, domain: str,
                                max_urls: Optional[int] = None,
                                url_filter: Optional[callable] = None,
                                auto_discover_sitemap: bool = True) -> CrawlingStats:
        """
        Crawl desde un dominio (intenta encontrar sitemap automáticamente)

        Args:
            domain: Dominio a crawlear
            max_urls: Límite de URLs a procesar
            url_filter: Función para filtrar URLs
            auto_discover_sitemap: Si debe intentar descubrir sitemap automáticamente

        Returns:
            Estadísticas del crawling
        """
        logger.info(f"🚀 Iniciando crawling de dominio: {domain}")

        # Intentar descubrir sitemap
        sitemap_url = None
        if auto_discover_sitemap:
            sitemap_url = await self.sitemap_parser.discover_sitemap(domain)

        if sitemap_url:
            logger.info(f"📑 Usando sitemap: {sitemap_url}")
            return await self.crawl_from_sitemap(sitemap_url, max_urls, url_filter)
        else:
            logger.warning(f"⚠️  No se encontró sitemap para {domain}")
            logger.info(f"💡 Sugerencia: Proporciona la URL del sitemap directamente")

            # Fallback: solo procesar la página principal
            self.stats = CrawlingStats(start_time=datetime.now())

            if not domain.startswith(('http://', 'https://')):
                domain = 'https://' + domain

            self.stats.total_urls = 1
            await self.process_url(domain)

            self.stats.end_time = datetime.now()
            self._print_summary()

            return self.stats

    def _print_summary(self):
        """Imprime resumen de estadísticas"""
        logger.info(f"\n{'='*60}")
        logger.info("📊 RESUMEN DEL CRAWLING")
        logger.info(f"{'='*60}")
        logger.info(f"  Total URLs: {self.stats.total_urls}")
        logger.info(f"  ✅ Exitosas: {self.stats.scraped}")
        logger.info(f"  ❌ Fallidas: {self.stats.failed}")
        logger.info(f"  ⏭️  Omitidas: {self.stats.skipped}")
        logger.info(f"  ⏱️  Duración: {self.stats.duration():.2f}s")

        if self.stats.total_urls > 0:
            success_rate = (self.stats.scraped / self.stats.total_urls) * 100
            logger.info(f"  📈 Tasa de éxito: {success_rate:.1f}%")

        logger.info(f"{'='*60}\n")


async def main():
    """Función de ejemplo"""
    print("=" * 60)
    print("Pipeline de Scraping y Vectorización")
    print("=" * 60)

    # Inicializar pipeline
    pipeline = CrawlingPipeline(verbose=True)

    # Ejemplo 1: Crawl desde sitemap
    print("\n📑 Ejemplo 1: Crawling desde sitemap")
    print("-" * 60)

    # Sitemap de ejemplo (usa uno real para probar)
    sitemap_url = "https://www.python.org/sitemap.xml"

    stats = await pipeline.crawl_from_sitemap(
        sitemap_url,
        max_urls=5,  # Limitar a 5 URLs para prueba
        url_filter=lambda url: '/3/' in url  # Solo URLs de Python 3
    )

    # Ejemplo 2: Crawl desde dominio
    print("\n🌐 Ejemplo 2: Crawling desde dominio")
    print("-" * 60)

    stats = await pipeline.crawl_from_domain(
        "example.com",
        max_urls=3
    )

    print("\n✅ Ejemplos completados!")


if __name__ == "__main__":
    asyncio.run(main())
