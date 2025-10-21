"""
API REST para búsqueda semántica y crawling
FastAPI application con endpoints para búsqueda vectorial, crawling y estadísticas
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
import time
from datetime import datetime, UTC
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Path, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from api_models import (
    CrawlRequest, CrawlResponse, CrawlStats, CrawlStatus,
    SearchPagesRequest, SearchPagesResponse, PageResult,
    SearchChunksRequest, SearchChunksResponse, ChunkResult,
    PageDetail, SystemStats, HealthResponse, ErrorResponse
)
from database_storage import DatabaseStorage
from crawling_pipeline import CrawlingPipeline


# ============================================================================
# Global State
# ============================================================================

# Tiempo de inicio del servidor
SERVER_START_TIME = time.time()

# Storage con reranking habilitado
db_storage: Optional[DatabaseStorage] = None

# Storage sin reranking para comparación
db_storage_baseline: Optional[DatabaseStorage] = None


# ============================================================================
# Lifecycle Management
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager para inicializar y limpiar recursos
    """
    global db_storage, db_storage_baseline

    print("🚀 Iniciando API Server...")

    # Inicializar storage con reranking
    print("📦 Inicializando DatabaseStorage con reranking...")
    db_storage = DatabaseStorage(verbose=False, enable_reranking=True)

    # Inicializar storage sin reranking para endpoints que no lo necesiten
    db_storage_baseline = DatabaseStorage(verbose=False, enable_reranking=False)

    # Verificar conexión
    if db_storage.test_connection():
        print("✅ Conexión a base de datos establecida")
    else:
        print("⚠️  No se pudo conectar a la base de datos")

    print(f"✅ API Server iniciado en puerto 8080")
    print(f"📚 Documentación disponible en http://localhost:8080/docs")

    yield

    # Cleanup
    print("\n🛑 Cerrando API Server...")


# ============================================================================
# FastAPI App
# ============================================================================

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Semantic SEO Crawler API",
    description="""
    API REST para crawling web y búsqueda semántica con vectorización.

    ## Funcionalidades

    * 🔍 **Búsqueda Semántica**: Búsqueda vectorial con reranking opcional
    * 🕷️ **Crawling**: Crawl de dominios y sitemaps con rate limiting
    * 📊 **Estadísticas**: Métricas del sistema y base de datos
    * 🎯 **Reranking**: Cross-encoder para máxima precisión

    ## Rate Limiting

    * Endpoints de búsqueda: 30 requests/minuto
    * Endpoints de crawling: 5 requests/minuto
    * Health check: 60 requests/minuto
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Registrar rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar orígenes permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handler para HTTPException"""
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.__class__.__name__,
            message=exc.detail,
            timestamp=datetime.now(UTC)
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handler para excepciones generales"""
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error=exc.__class__.__name__,
            message=str(exc),
            detail={"path": str(request.url)},
            timestamp=datetime.now(UTC)
        ).model_dump()
    )


# ============================================================================
# Endpoints
# ============================================================================

@app.get("/", tags=["General"])
@limiter.limit("60/minute")
async def root(request: Request):
    """Root endpoint con información de la API"""
    return {
        "name": "Semantic SEO Crawler API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "search_pages": "/search/pages",
            "search_chunks": "/search/chunks",
            "crawl": "/crawl",
            "health": "/health",
            "stats": "/stats"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["General"])
@limiter.limit("60/minute")
async def health_check(request: Request):
    """
    Health check del servidor

    Verifica:
    - Estado del servidor
    - Conexión a base de datos
    - Disponibilidad del reranker
    """
    db_connected = False
    reranker_enabled = False

    if db_storage:
        db_connected = db_storage.test_connection()
        reranker_enabled = db_storage.enable_reranking

    return HealthResponse(
        status="healthy" if db_connected else "degraded",
        database_connected=db_connected,
        reranker_enabled=reranker_enabled,
        timestamp=datetime.now(UTC)
    )


@app.get("/stats", response_model=SystemStats, tags=["General"])
@limiter.limit("30/minute")
async def get_stats(request: Request):
    """
    Estadísticas del sistema

    Retorna métricas sobre:
    - Total de páginas y embeddings
    - Tamaño de base de datos
    - Uptime del servidor
    """
    if not db_storage_baseline:
        raise HTTPException(status_code=503, detail="Database not available")

    # Obtener estadísticas de la base de datos
    try:
        conn = db_storage_baseline._get_connection()
        cursor = conn.cursor()

        # Total de páginas
        cursor.execute("SELECT COUNT(*) FROM pages")
        total_pages = cursor.fetchone()[0]

        # Total de embeddings
        cursor.execute("SELECT COUNT(*) FROM embeddings")
        total_embeddings = cursor.fetchone()[0]

        # Total de centroids
        cursor.execute("SELECT COUNT(*) FROM page_centroids")
        total_centroids = cursor.fetchone()[0]

        # Última página crawleada
        cursor.execute("SELECT MAX(scraped_at) FROM pages")
        last_crawl = cursor.fetchone()[0]

        cursor.close()
        conn.close()

        uptime = time.time() - SERVER_START_TIME

        return SystemStats(
            total_pages=total_pages,
            total_embeddings=total_embeddings,
            total_centroids=total_centroids,
            last_crawl=last_crawl,
            uptime_seconds=uptime
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching stats: {str(e)}")


@app.post("/search/pages", response_model=SearchPagesResponse, tags=["Search"])
@limiter.limit("30/minute")
async def search_pages(request: Request, search_request: SearchPagesRequest):
    """
    Búsqueda semántica de páginas

    Busca páginas similares usando:
    1. Búsqueda vectorial por centroids (rápida)
    2. Reranking con cross-encoder (opcional, más preciso)

    ## Parámetros

    - **query**: Texto de búsqueda (1-1000 caracteres)
    - **limit**: Número de resultados (1-100)
    - **similarity_threshold**: Umbral de similitud (0.0-1.0)
    - **use_reranking**: Activar reranking para mayor precisión
    - **rerank_candidates**: Número de candidatos para reranking (10-200)

    ## Response

    - Lista de páginas ordenadas por relevancia
    - Tiempo de ejecución en millisegundos
    - Indica si se usó reranking
    """
    if not db_storage:
        raise HTTPException(status_code=503, detail="Database not available")

    start_time = time.time()

    try:
        results = db_storage.search_similar_pages(
            query_text=search_request.query,
            similarity_threshold=search_request.similarity_threshold,
            limit=search_request.limit,
            use_reranking=search_request.use_reranking,
            rerank_candidates=search_request.rerank_candidates
        )

        elapsed_ms = (time.time() - start_time) * 1000

        # Convertir resultados a modelos Pydantic
        page_results = []
        for result in results:
            # Helper para convertir NaN a None
            def safe_float(value):
                if value is None:
                    return None
                try:
                    import math
                    if math.isnan(value):
                        return None
                    return float(value)
                except (TypeError, ValueError):
                    return None

            page_results.append(PageResult(
                page_id=str(result.get('page_id', result.get('id', ''))),
                url=result.get('url', ''),
                title=result.get('title'),
                meta_description=result.get('meta_description'),
                h1=result.get('h1'),
                similarity=safe_float(result.get('similarity')),
                rerank_score=safe_float(result.get('rerank_score')),
                cross_encoder_score=safe_float(result.get('cross_encoder_score')),
                seo_score=safe_float(result.get('seo_score')),
                created_at=result.get('created_at')
            ))

        return SearchPagesResponse(
            query=search_request.query,
            results=page_results,
            total_results=len(page_results),
            used_reranking=search_request.use_reranking,
            execution_time_ms=round(elapsed_ms, 2)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@app.post("/search/chunks", response_model=SearchChunksResponse, tags=["Search"])
@limiter.limit("30/minute")
async def search_chunks(request: Request, search_request: SearchChunksRequest):
    """
    Búsqueda semántica de chunks de texto

    Busca chunks similares a nivel granular:
    1. Búsqueda vectorial por embeddings individuales
    2. Reranking con cross-encoder (opcional)

    Útil para:
    - Encontrar pasajes específicos de texto
    - RAG (Retrieval-Augmented Generation)
    - Análisis detallado de contenido
    """
    if not db_storage:
        raise HTTPException(status_code=503, detail="Database not available")

    start_time = time.time()

    try:
        results = db_storage.search_similar_chunks(
            query_text=search_request.query,
            similarity_threshold=search_request.similarity_threshold,
            limit=search_request.limit,
            use_reranking=search_request.use_reranking,
            rerank_candidates=search_request.rerank_candidates
        )

        elapsed_ms = (time.time() - start_time) * 1000

        # Convertir resultados a modelos Pydantic
        chunk_results = []
        for result in results:
            # Helper para convertir NaN a None
            def safe_float(value):
                if value is None:
                    return None
                try:
                    import math
                    if math.isnan(value):
                        return None
                    return float(value)
                except (TypeError, ValueError):
                    return None

            chunk_results.append(ChunkResult(
                chunk_id=str(result.get('id', '')),
                page_id=str(result.get('page_id', '')),
                page_url=result.get('page_url'),
                chunk_index=result.get('chunk_index', 0),
                chunk_text=result.get('chunk_text', ''),
                similarity=safe_float(result.get('similarity')),
                rerank_score=safe_float(result.get('rerank_score')),
                cross_encoder_score=safe_float(result.get('cross_encoder_score'))
            ))

        return SearchChunksResponse(
            query=search_request.query,
            results=chunk_results,
            total_results=len(chunk_results),
            used_reranking=search_request.use_reranking,
            execution_time_ms=round(elapsed_ms, 2)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@app.get("/pages/{url:path}", response_model=PageDetail, tags=["Pages"])
@limiter.limit("30/minute")
async def get_page(request: Request, url: str = Path(..., description="URL de la página")):
    """
    Obtener detalles de una página por URL

    Retorna información completa de la página incluyendo:
    - Metadatos SEO
    - Contenido extraído
    - Número de embeddings
    - Timestamps de creación/actualización
    """
    if not db_storage_baseline:
        raise HTTPException(status_code=503, detail="Database not available")

    try:
        page_data = db_storage_baseline.get_page_by_url(url)

        if not page_data:
            raise HTTPException(status_code=404, detail=f"Page not found: {url}")

        return PageDetail(**page_data)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching page: {str(e)}")


async def run_crawl_task(crawl_request: CrawlRequest) -> CrawlStats:
    """
    Tarea de crawling en background
    """
    pipeline = CrawlingPipeline(
        verbose=False,
        max_concurrent_requests=crawl_request.max_concurrent,
        requests_per_second=crawl_request.requests_per_second
    )

    # Función de filtro si se especifica
    url_filter = None
    if crawl_request.url_filter:
        url_filter = lambda url: crawl_request.url_filter in url

    # Ejecutar crawl
    if crawl_request.sitemap:
        stats = await pipeline.crawl_from_sitemap(
            str(crawl_request.sitemap),
            max_urls=crawl_request.max_urls,
            url_filter=url_filter
        )
    elif crawl_request.domain:
        stats = await pipeline.crawl_from_domain(
            crawl_request.domain,
            max_urls=crawl_request.max_urls,
            url_filter=url_filter,
            auto_discover_sitemap=crawl_request.auto_discover_sitemap
        )
    else:
        raise ValueError("Domain or sitemap required")

    return CrawlStats(
        total_urls=stats.total_urls,
        scraped=stats.scraped,
        failed=stats.failed,
        embeddings_generated=stats.embeddings_stored,
        duration_seconds=stats.duration(),
        success_rate=(stats.scraped / stats.total_urls * 100) if stats.total_urls > 0 else 0
    )


@app.post("/crawl", response_model=CrawlResponse, tags=["Crawling"])
@limiter.limit("5/minute")
async def start_crawl(request: Request, crawl_request: CrawlRequest, background_tasks: BackgroundTasks):
    """
    Iniciar crawling de dominio o sitemap

    **Nota**: Este endpoint ejecuta el crawl de forma síncrona.
    Para grandes volúmenes, considere usar un sistema de colas.

    ## Parámetros

    - **domain**: Dominio a crawlear (ej: example.com)
    - **sitemap**: URL del sitemap XML (alternativa a domain)
    - **max_urls**: Límite de URLs a procesar
    - **max_concurrent**: Requests concurrentes (1-20)
    - **requests_per_second**: Rate limit (0.1-50.0)

    ## Rate Limiting

    - Máximo 5 crawls por minuto
    - Configurable per-request con requests_per_second
    """
    # Validar que al menos domain o sitemap esté presente
    if not crawl_request.domain and not crawl_request.sitemap:
        raise HTTPException(
            status_code=400,
            detail="Either 'domain' or 'sitemap' must be provided"
        )

    start_time = datetime.now(UTC)

    try:
        # Ejecutar crawl (síncrono por ahora)
        stats = await run_crawl_task(crawl_request)

        return CrawlResponse(
            status=CrawlStatus.completed,
            message=f"Crawl completed: {stats.scraped}/{stats.total_urls} pages processed",
            stats=stats,
            started_at=start_time,
            completed_at=datetime.now(UTC)
        )

    except Exception as e:
        return CrawlResponse(
            status=CrawlStatus.failed,
            message=f"Crawl failed: {str(e)}",
            started_at=start_time,
            completed_at=datetime.now(UTC)
        )


# ============================================================================
# Main
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    print("=" * 80)
    print("Semantic SEO Crawler API")
    print("=" * 80)
    print()

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,
        log_level="info",
        access_log=True
    )
