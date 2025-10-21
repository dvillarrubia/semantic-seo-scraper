"""
Modelos Pydantic para API REST
Define request y response schemas para todos los endpoints
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl, field_validator
from datetime import datetime
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class CrawlStatus(str, Enum):
    """Estados posibles de un crawl"""
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


# ============================================================================
# Request Models
# ============================================================================

class CrawlRequest(BaseModel):
    """Request para iniciar un crawl"""
    domain: Optional[str] = Field(None, description="Dominio a crawlear (ej: example.com)")
    sitemap: Optional[HttpUrl] = Field(None, description="URL del sitemap XML")
    max_urls: Optional[int] = Field(None, ge=1, le=10000, description="Máximo de URLs a procesar")
    url_filter: Optional[str] = Field(None, description="Filtro de URL (substring)")
    max_concurrent: int = Field(5, ge=1, le=20, description="Requests concurrentes")
    requests_per_second: float = Field(2.0, ge=0.1, le=50.0, description="Rate limit (req/s)")
    auto_discover_sitemap: bool = Field(True, description="Descubrir sitemap automáticamente")

    @field_validator('domain', 'sitemap')
    @classmethod
    def at_least_one_required(cls, v, info):
        """Validar que al menos domain o sitemap esté presente"""
        # Esta validación se hará en el endpoint
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "domain": "example.com",
                "max_urls": 10,
                "max_concurrent": 5,
                "requests_per_second": 2.0
            }
        }


class SearchPagesRequest(BaseModel):
    """Request para búsqueda de páginas similares"""
    query: str = Field(..., min_length=1, max_length=1000, description="Texto de búsqueda")
    limit: int = Field(10, ge=1, le=100, description="Número de resultados")
    similarity_threshold: float = Field(0.5, ge=0.0, le=1.0, description="Umbral de similitud")
    use_reranking: bool = Field(False, description="Usar reranking con cross-encoder")
    rerank_candidates: int = Field(50, ge=10, le=200, description="Candidatos para reranking")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "mejores prácticas de SEO técnico",
                "limit": 10,
                "use_reranking": True,
                "rerank_candidates": 50
            }
        }


class SearchChunksRequest(BaseModel):
    """Request para búsqueda de chunks similares"""
    query: str = Field(..., min_length=1, max_length=1000, description="Texto de búsqueda")
    limit: int = Field(20, ge=1, le=100, description="Número de resultados")
    similarity_threshold: float = Field(0.5, ge=0.0, le=1.0, description="Umbral de similitud")
    use_reranking: bool = Field(False, description="Usar reranking con cross-encoder")
    rerank_candidates: int = Field(100, ge=10, le=200, description="Candidatos para reranking")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "optimización de velocidad y Core Web Vitals",
                "limit": 20,
                "use_reranking": True
            }
        }


# ============================================================================
# Response Models
# ============================================================================

class PageResult(BaseModel):
    """Resultado de búsqueda de página"""
    page_id: str = Field(..., description="ID de la página")
    url: str = Field(..., description="URL de la página")
    title: Optional[str] = Field(None, description="Título de la página")
    meta_description: Optional[str] = Field(None, description="Meta descripción")
    h1: Optional[str] = Field(None, description="H1 principal")
    similarity: Optional[float] = Field(None, description="Similitud vectorial (0-1)")
    rerank_score: Optional[float] = Field(None, description="Score de reranking (0-1)")
    cross_encoder_score: Optional[float] = Field(None, description="Score del cross-encoder")
    seo_score: Optional[float] = Field(None, description="Score SEO (0-100)")
    created_at: Optional[datetime] = Field(None, description="Fecha de creación")

    class Config:
        json_schema_extra = {
            "example": {
                "page_id": "550e8400-e29b-41d4-a716-446655440000",
                "url": "https://example.com/seo-guide",
                "title": "Guía de SEO Técnico 2025",
                "similarity": 0.85,
                "rerank_score": 0.92,
                "seo_score": 88.5
            }
        }


class ChunkResult(BaseModel):
    """Resultado de búsqueda de chunk"""
    chunk_id: str = Field(..., description="ID del chunk")
    page_id: str = Field(..., description="ID de la página")
    page_url: Optional[str] = Field(None, description="URL de la página")
    chunk_index: int = Field(..., description="Índice del chunk")
    chunk_text: str = Field(..., description="Texto del chunk")
    similarity: Optional[float] = Field(None, description="Similitud vectorial (0-1)")
    rerank_score: Optional[float] = Field(None, description="Score de reranking (0-1)")
    cross_encoder_score: Optional[float] = Field(None, description="Score del cross-encoder")

    class Config:
        json_schema_extra = {
            "example": {
                "chunk_id": "123",
                "page_id": "550e8400-e29b-41d4-a716-446655440000",
                "page_url": "https://example.com/seo-guide",
                "chunk_index": 3,
                "chunk_text": "La optimización técnica SEO incluye...",
                "similarity": 0.88,
                "rerank_score": 0.93
            }
        }


class SearchPagesResponse(BaseModel):
    """Response de búsqueda de páginas"""
    query: str = Field(..., description="Query original")
    results: List[PageResult] = Field(..., description="Resultados encontrados")
    total_results: int = Field(..., description="Total de resultados")
    used_reranking: bool = Field(..., description="Si se usó reranking")
    execution_time_ms: float = Field(..., description="Tiempo de ejecución (ms)")

    class Config:
        json_schema_extra = {
            "example": {
                "query": "SEO técnico",
                "results": [],
                "total_results": 5,
                "used_reranking": True,
                "execution_time_ms": 245.3
            }
        }


class SearchChunksResponse(BaseModel):
    """Response de búsqueda de chunks"""
    query: str = Field(..., description="Query original")
    results: List[ChunkResult] = Field(..., description="Chunks encontrados")
    total_results: int = Field(..., description="Total de resultados")
    used_reranking: bool = Field(..., description="Si se usó reranking")
    execution_time_ms: float = Field(..., description="Tiempo de ejecución (ms)")


class PageDetail(BaseModel):
    """Detalle completo de una página"""
    id: str
    url: str
    title: Optional[str] = None
    meta_description: Optional[str] = None
    meta_keywords: Optional[str] = None
    h1: Optional[str] = None
    canonical_url: Optional[str] = None
    og_title: Optional[str] = None
    og_description: Optional[str] = None
    content: Optional[str] = None
    status: str
    embeddings_count: int = 0
    has_centroid: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CrawlStats(BaseModel):
    """Estadísticas del crawling"""
    total_urls: int = Field(..., description="Total de URLs procesadas")
    scraped: int = Field(..., description="URLs scrapeadas exitosamente")
    failed: int = Field(..., description="URLs fallidas")
    embeddings_generated: int = Field(..., description="Embeddings generados")
    duration_seconds: float = Field(..., description="Duración en segundos")
    success_rate: float = Field(..., description="Tasa de éxito (%)")


class CrawlResponse(BaseModel):
    """Response de crawling iniciado"""
    status: CrawlStatus = Field(..., description="Estado del crawl")
    message: str = Field(..., description="Mensaje descriptivo")
    stats: Optional[CrawlStats] = Field(None, description="Estadísticas finales")
    started_at: datetime = Field(..., description="Timestamp de inicio")
    completed_at: Optional[datetime] = Field(None, description="Timestamp de finalización")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "completed",
                "message": "Crawling completado exitosamente",
                "stats": {
                    "total_urls": 25,
                    "scraped": 23,
                    "failed": 2,
                    "embeddings_generated": 456,
                    "duration_seconds": 125.3,
                    "success_rate": 92.0
                },
                "started_at": "2025-10-13T14:00:00Z"
            }
        }


class SystemStats(BaseModel):
    """Estadísticas del sistema"""
    total_pages: int = Field(..., description="Total de páginas en DB")
    total_embeddings: int = Field(..., description="Total de embeddings")
    total_centroids: int = Field(..., description="Total de centroids")
    database_size_mb: Optional[float] = Field(None, description="Tamaño de BD (MB)")
    last_crawl: Optional[datetime] = Field(None, description="Último crawl")
    uptime_seconds: float = Field(..., description="Tiempo activo del servidor")


class HealthResponse(BaseModel):
    """Response de health check"""
    status: str = Field(..., description="Estado del servidor")
    database_connected: bool = Field(..., description="Conexión a base de datos")
    reranker_enabled: bool = Field(..., description="Reranker disponible")
    timestamp: datetime = Field(..., description="Timestamp actual")


class ErrorResponse(BaseModel):
    """Response de error estándar"""
    error: str = Field(..., description="Tipo de error")
    message: str = Field(..., description="Mensaje de error")
    detail: Optional[Dict[str, Any]] = Field(None, description="Detalles adicionales")
    timestamp: datetime = Field(..., description="Timestamp del error")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Query text is required",
                "detail": {"field": "query"},
                "timestamp": "2025-10-13T14:00:00Z"
            }
        }
