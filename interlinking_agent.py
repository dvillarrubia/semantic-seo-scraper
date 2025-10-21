"""
Interlinking Agent con Pydantic AI
Analiza oportunidades de enlaces internos usando similitud semántica
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator
import numpy as np


# ============================================================================
# MODELOS PYDANTIC PARA OUTPUTS ESTRUCTURADOS
# ============================================================================

class InternalLink(BaseModel):
    """Recomendación de enlace interno"""
    target_url: str = Field(..., description="URL de destino para el enlace")
    target_title: str = Field(..., description="Título de la página de destino")
    similarity_score: float = Field(..., ge=0, le=1, description="Score de similitud semántica (0-1)")
    relevance_score: float = Field(..., ge=0, le=100, description="Score de relevancia contextual (0-100)")
    anchor_text_suggestions: List[str] = Field(..., description="Sugerencias de anchor text natural (3-5)")
    context_snippet: str = Field(..., description="Snippet del contenido relacionado")
    reason: str = Field(..., description="Razón por la que se recomienda este enlace")


class OrphanPage(BaseModel):
    """Página huérfana sin enlaces entrantes"""
    url: str = Field(..., description="URL de la página huérfana")
    title: str = Field(..., description="Título de la página")
    word_count: int = Field(..., description="Número de palabras")
    potential_sources: List[str] = Field(..., description="URLs que podrían enlazar a esta página")
    priority: str = Field(..., description="Prioridad de resolver: high, medium, low")


class InterlinkingOpportunity(BaseModel):
    """Oportunidad de interlinking perdida"""
    from_url: str = Field(..., description="URL origen que debería tener el enlace")
    to_url: str = Field(..., description="URL destino relevante")
    opportunity_score: float = Field(..., ge=0, le=100, description="Score de oportunidad (0-100)")
    semantic_similarity: float = Field(..., ge=0, le=1, description="Similitud semántica")
    suggested_placement: str = Field(..., description="Dónde colocar el enlace (introducción, medio, conclusión)")
    anchor_text: str = Field(..., description="Anchor text sugerido")
    impact: str = Field(..., description="Impacto esperado: high, medium, low")


class PageRankMetrics(BaseModel):
    """Métricas de PageRank interno"""
    url: str = Field(..., description="URL de la página")
    internal_pagerank: float = Field(..., ge=0, le=100, description="PageRank interno estimado (0-100)")
    incoming_links: int = Field(..., description="Número de enlaces entrantes internos")
    outgoing_links: int = Field(..., description="Número de enlaces salientes internos")
    hub_score: float = Field(..., ge=0, le=100, description="Score como hub (muchos enlaces salientes de calidad)")
    authority_score: float = Field(..., ge=0, le=100, description="Score como autoridad (muchos enlaces entrantes)")


class InterlinkingAnalysis(BaseModel):
    """Resultado completo del análisis de interlinking"""
    url: str = Field(..., description="URL analizada")
    domain: str = Field(..., description="Dominio analizado")

    # Recomendaciones de enlaces
    recommended_links: List[InternalLink] = Field(..., description="Enlaces internos recomendados (top 10)")

    # Páginas huérfanas
    orphan_pages: List[OrphanPage] = Field(..., description="Páginas huérfanas detectadas")

    # Oportunidades perdidas
    missed_opportunities: List[InterlinkingOpportunity] = Field(..., description="Oportunidades de interlinking perdidas")

    # Métricas de PageRank
    pagerank_metrics: PageRankMetrics = Field(..., description="Métricas de PageRank interno")

    # Análisis general
    total_internal_links: int = Field(..., description="Total de enlaces internos en el dominio")
    avg_links_per_page: float = Field(..., description="Promedio de enlaces por página")
    interlinking_health_score: float = Field(..., ge=0, le=100, description="Score de salud del interlinking (0-100)")

    # Estrategia
    strategy_recommendations: List[str] = Field(..., description="Recomendaciones estratégicas de interlinking")
    quick_wins: List[str] = Field(..., description="Quick wins - acciones de alto impacto rápido")
    priority_actions: List[str] = Field(..., description="Acciones prioritarias ordenadas por impacto")


# ============================================================================
# CLASE BASE PARA CONTEXTO
# ============================================================================

class InterlinkingAgentContext(BaseModel):
    """Contexto para el agente de interlinking"""
    storage: Any = Field(..., description="Database storage instance")
    embedder: Any = Field(..., description="Embedding generator instance")
    similarity_threshold: float = Field(default=0.7, description="Threshold de similitud para recomendar enlaces")
    max_recommendations: int = Field(default=10, description="Máximo de recomendaciones a generar")
    verbose: bool = Field(default=False, description="Modo verbose")

    class Config:
        arbitrary_types_allowed = True


# ============================================================================
# INTERLINKING AGENT
# ============================================================================

class InterlinkingAgent:
    """
    Agente que analiza oportunidades de enlaces internos
    - Encuentra páginas relacionadas semánticamente
    - Detecta orphan pages
    - Sugiere anchor texts contextuales
    - Calcula PageRank interno
    - Identifica oportunidades perdidas
    """

    def __init__(self, model: str = "openai:gpt-4o-mini", verbose: bool = False):
        self.verbose = verbose
        self.agent = Agent(
            model,
            output_type=InterlinkingAnalysis,
            system_prompt="""Eres un experto en SEO técnico y estrategia de interlinking (enlaces internos).

El interlinking efectivo:
1. Mejora la navegación del usuario
2. Distribuye autoridad (PageRank) entre páginas
3. Ayuda a los motores de búsqueda a descubrir y entender relaciones de contenido
4. Mejora el ranking de páginas importantes

Analiza las oportunidades de interlinking usando:
- Similitud semántica (páginas con contenido relacionado deben enlazarse)
- PageRank interno (distribuir autoridad estratégicamente)
- Anchor text natural (relevante y contextual, no sobre-optimizado)
- Balance de enlaces (evitar páginas huérfanas y hubs excesivos)

Prioriza recomendaciones que tengan:
- Alta similitud semántica (>0.7)
- Alto impacto en PageRank
- Anchor text natural y contextual
- Relevancia para el usuario

Sé específico y accionable en tus recomendaciones."""
        )

        @self.agent.tool
        async def find_related_pages(
            ctx: RunContext[InterlinkingAgentContext],
            url: str,
            limit: int = 20
        ) -> Dict[str, Any]:
            """Encuentra páginas semánticamente relacionadas a una URL"""
            storage = ctx.deps.storage
            similarity_threshold = ctx.deps.similarity_threshold

            # Obtener página
            page = storage.get_page_by_url(url)
            if not page:
                return {"error": f"Página no encontrada: {url}"}

            page_id = page['id']

            # Obtener centroid de la página
            centroid = storage.get_page_centroid(page_id)
            if not centroid:
                return {"error": "No se encontró centroid para la página"}

            # Buscar páginas similares del mismo dominio
            from urllib.parse import urlparse
            domain = urlparse(url).netloc

            similar_pages = storage.search_similar_pages(
                centroid['centroid_embedding'],
                limit=limit,
                use_reranking=False
            )

            # Filtrar solo páginas del mismo dominio y por encima del threshold
            related = []
            for similar_page in similar_pages:
                similar_url = similar_page.get('url', '')
                similar_domain = urlparse(similar_url).netloc
                similarity = similar_page.get('similarity', 0)

                if (similar_domain == domain and
                    similar_url != url and
                    similarity >= similarity_threshold):
                    related.append({
                        "url": similar_url,
                        "title": similar_page.get('title', ''),
                        "similarity": float(similarity),
                        "word_count": similar_page.get('word_count', 0),
                        "content_snippet": similar_page.get('content', '')[:200]
                    })

            return {
                "url": url,
                "title": page.get('title', ''),
                "domain": domain,
                "related_pages": related[:limit]
            }

        @self.agent.tool
        async def detect_orphan_pages(
            ctx: RunContext[InterlinkingAgentContext],
            domain: str,
            limit: int = 50
        ) -> Dict[str, Any]:
            """Detecta páginas huérfanas (sin enlaces entrantes) en un dominio"""
            storage = ctx.deps.storage

            # Obtener todas las páginas del dominio
            pages = storage.get_pages_by_domain(domain, limit=limit)

            # Por ahora, simulamos detección de huérfanas
            # En producción, necesitarías una tabla de enlaces o analizar el contenido
            orphans = []
            for page in pages:
                # Criterio simplificado: páginas con poco contenido pueden ser huérfanas
                word_count = page.get('word_count', 0)
                if word_count > 0:  # Solo páginas con contenido
                    orphans.append({
                        "url": page['url'],
                        "title": page.get('title', ''),
                        "word_count": word_count,
                        "has_meta_description": bool(page.get('meta_description'))
                    })

            return {
                "domain": domain,
                "total_pages": len(pages),
                "potential_orphans": orphans[:10]  # Top 10
            }

        @self.agent.tool
        async def calculate_pagerank_metrics(
            ctx: RunContext[InterlinkingAgentContext],
            url: str
        ) -> Dict[str, Any]:
            """Calcula métricas de PageRank interno estimadas"""
            storage = ctx.deps.storage

            page = storage.get_page_by_url(url)
            if not page:
                return {"error": f"Página no encontrada: {url}"}

            # Obtener páginas relacionadas para estimar enlaces
            page_id = page['id']
            centroid = storage.get_page_centroid(page_id)

            if not centroid:
                return {
                    "url": url,
                    "incoming_links": 0,
                    "outgoing_links": 0,
                    "note": "No hay centroid disponible para cálculo preciso"
                }

            # Buscar páginas similares (potenciales enlaces)
            similar_pages = storage.search_similar_pages(
                centroid['centroid_embedding'],
                limit=50,
                use_reranking=False
            )

            from urllib.parse import urlparse
            domain = urlparse(url).netloc

            # Contar enlaces estimados basados en similitud
            incoming_links = 0
            outgoing_links = 0

            for similar_page in similar_pages:
                similar_url = similar_page.get('url', '')
                similar_domain = urlparse(similar_url).netloc
                similarity = similar_page.get('similarity', 0)

                # Solo del mismo dominio y con alta similitud
                if similar_domain == domain and similarity > 0.7:
                    if similar_url != url:
                        incoming_links += 1
                        outgoing_links += 1

            # Calcular scores
            total_pages_domain = len(storage.get_pages_by_domain(domain, limit=100))

            # PageRank estimado basado en ratio de enlaces
            pagerank = min(100, (incoming_links / max(1, total_pages_domain)) * 100)
            hub_score = min(100, (outgoing_links / 10) * 100)  # Normalizado a 10 enlaces salientes
            authority_score = min(100, (incoming_links / 10) * 100)  # Normalizado a 10 entrantes

            return {
                "url": url,
                "incoming_links": incoming_links,
                "outgoing_links": outgoing_links,
                "internal_pagerank": float(pagerank),
                "hub_score": float(hub_score),
                "authority_score": float(authority_score),
                "total_pages_in_domain": total_pages_domain
            }

        @self.agent.tool
        async def get_domain_interlinking_stats(
            ctx: RunContext[InterlinkingAgentContext],
            domain: str
        ) -> Dict[str, Any]:
            """Obtiene estadísticas generales de interlinking del dominio"""
            storage = ctx.deps.storage

            pages = storage.get_pages_by_domain(domain, limit=100)

            if not pages:
                return {"error": f"No se encontraron páginas para el dominio: {domain}"}

            total_pages = len(pages)

            # Calcular estadísticas básicas
            total_words = sum(p.get('word_count', 0) for p in pages)
            avg_word_count = total_words / total_pages if total_pages > 0 else 0

            return {
                "domain": domain,
                "total_pages": total_pages,
                "avg_word_count": float(avg_word_count),
                "pages_with_meta_desc": sum(1 for p in pages if p.get('meta_description')),
                "pages_with_h1": sum(1 for p in pages if p.get('h1'))
            }

    async def analyze(
        self,
        url: str,
        storage: DatabaseStorage,
        embedder: EmbeddingGenerator,
        similarity_threshold: float = 0.7,
        max_recommendations: int = 10
    ) -> InterlinkingAnalysis:
        """Analiza oportunidades de interlinking para una URL"""
        context = InterlinkingAgentContext(
            storage=storage,
            embedder=embedder,
            similarity_threshold=similarity_threshold,
            max_recommendations=max_recommendations,
            verbose=self.verbose
        )

        # Extraer dominio de la URL
        from urllib.parse import urlparse
        domain = urlparse(url).netloc

        prompt = f"""Analiza las oportunidades de interlinking (enlaces internos) para:
URL: {url}
Dominio: {domain}
Similarity Threshold: {similarity_threshold}

Usa las herramientas disponibles para:

1. PÁGINAS RELACIONADAS:
   - Usa find_related_pages() para encontrar contenido semánticamente similar
   - Para cada página relacionada con similitud > {similarity_threshold}:
     * Recomienda como enlace interno
     * Sugiere 3-5 anchor texts naturales y contextuales
     * Explica por qué es relevante enlazar
     * Da un relevance_score (0-100) basado en similitud + contexto

2. ORPHAN PAGES:
   - Usa detect_orphan_pages() para encontrar páginas sin enlaces entrantes
   - Prioriza por: word_count alto, contenido de calidad, relevancia estratégica
   - Sugiere URLs que deberían enlazar a cada huérfana

3. OPORTUNIDADES PERDIDAS:
   - Identifica pares de páginas con alta similitud que NO se enlazan
   - Para cada oportunidad:
     * opportunity_score (0-100): similitud * relevancia estratégica
     * suggested_placement: dónde colocar el enlace
     * anchor_text: texto natural y contextual
     * impact: high/medium/low

4. PAGERANK METRICS:
   - Usa calculate_pagerank_metrics() para la URL principal
   - Evalúa distribución de autoridad interna
   - Identifica si es hub (muchos salientes) o authority (muchos entrantes)

5. ESTADÍSTICAS DEL DOMINIO:
   - Usa get_domain_interlinking_stats() para métricas generales
   - Calcula avg_links_per_page (estimado)
   - Calcula interlinking_health_score (0-100):
     * Basado en: % páginas bien enlazadas, balance de enlaces, ausencia de huérfanas

6. ESTRATEGIA Y RECOMENDACIONES:
   - strategy_recommendations: Estrategia general de interlinking
   - quick_wins: Acciones de alto impacto que se pueden hacer YA
   - priority_actions: Top 5-7 acciones ordenadas por impacto

CRITERIOS DE CALIDAD:
- Anchor text natural, no sobre-optimizado (evitar "haz click aquí")
- Relevancia semántica alta (similitud > {similarity_threshold})
- Balance: evitar concentrar todos los enlaces en pocas páginas
- Contexto: enlaces útiles para el usuario, no solo para SEO
- Diversidad: no enlazar siempre a las mismas páginas

PRIORIZACIÓN:
- High impact: enlaces entre páginas muy similares sin conexión actual
- Medium impact: fortalecer conexiones existentes débiles
- Low impact: enlaces opcionales de baja similitud

Sé específico, accionable y enfocado en generar valor real para el usuario y SEO."""

        result = await self.agent.run(prompt, deps=context)
        return result.output

    async def analyze_domain(
        self,
        domain: str,
        storage: DatabaseStorage,
        embedder: EmbeddingGenerator,
        similarity_threshold: float = 0.7
    ) -> Dict[str, Any]:
        """Analiza el interlinking completo de un dominio (multiple URLs)"""

        # Obtener todas las páginas del dominio
        pages = storage.get_pages_by_domain(domain, limit=50)

        if not pages:
            return {"error": f"No se encontraron páginas para el dominio: {domain}"}

        # Analizar cada página
        analyses = []
        for page in pages[:10]:  # Limitar a 10 páginas para no exceder límites
            try:
                analysis = await self.analyze(
                    page['url'],
                    storage,
                    embedder,
                    similarity_threshold
                )
                analyses.append(analysis)
            except Exception as e:
                if self.verbose:
                    print(f"Error analizando {page['url']}: {e}")
                continue

        return {
            "domain": domain,
            "total_pages_analyzed": len(analyses),
            "analyses": [a.model_dump() for a in analyses]
        }
