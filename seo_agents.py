"""
Sistema de Agentes SEO con Pydantic AI
Análisis automatizado de contenido, SEO técnico, keywords, competidores y gaps
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext
from database_storage import DatabaseStorage
import numpy as np
from embedding_generator import EmbeddingGenerator


# ============================================================================
# MODELOS PYDANTIC PARA OUTPUTS ESTRUCTURADOS
# ============================================================================

class ContentQualityScore(BaseModel):
    """Score de calidad de contenido"""
    overall_score: float = Field(..., ge=0, le=100, description="Score general de calidad (0-100)")
    readability_score: float = Field(..., ge=0, le=100, description="Score de legibilidad")
    structure_score: float = Field(..., ge=0, le=100, description="Score de estructura (headings, párrafos)")
    depth_score: float = Field(..., ge=0, le=100, description="Score de profundidad del contenido")
    engagement_score: float = Field(..., ge=0, le=100, description="Score de engagement potencial")


class ContentAnalysis(BaseModel):
    """Resultado del análisis de contenido"""
    url: str = Field(..., description="URL analizada")
    quality_scores: ContentQualityScore
    word_count: int = Field(..., description="Número de palabras")
    sentence_count: int = Field(..., description="Número de oraciones")
    avg_sentence_length: float = Field(..., description="Longitud promedio de oración")
    heading_count: int = Field(..., description="Número de headings")
    paragraph_count: int = Field(..., description="Número de párrafos")
    strengths: List[str] = Field(..., description="Fortalezas del contenido")
    weaknesses: List[str] = Field(..., description="Debilidades del contenido")
    recommendations: List[str] = Field(..., description="Recomendaciones de mejora")


class SEOIssue(BaseModel):
    """Issue de SEO detectado"""
    severity: str = Field(..., description="Severidad: critical, warning, info")
    category: str = Field(..., description="Categoría: metadata, structure, technical")
    issue: str = Field(..., description="Descripción del issue")
    recommendation: str = Field(..., description="Recomendación de solución")


class SEOAudit(BaseModel):
    """Resultado de auditoría SEO"""
    url: str = Field(..., description="URL auditada")
    overall_score: float = Field(..., ge=0, le=100, description="Score SEO general (0-100)")

    # Scores por categoría
    metadata_score: float = Field(..., ge=0, le=100)
    structure_score: float = Field(..., ge=0, le=100)
    technical_score: float = Field(..., ge=0, le=100)

    # Issues detectados
    critical_issues: List[SEOIssue] = Field(default_factory=list)
    warnings: List[SEOIssue] = Field(default_factory=list)
    info_items: List[SEOIssue] = Field(default_factory=list)

    # Métricas específicas
    has_title: bool
    has_meta_description: bool
    has_h1: bool
    has_canonical: bool
    has_og_tags: bool

    recommendations: List[str] = Field(..., description="Recomendaciones prioritarias")


class Keyword(BaseModel):
    """Keyword extraída con score de relevancia"""
    keyword: str = Field(..., description="Keyword o frase clave")
    relevance_score: float = Field(..., ge=0, le=1, description="Score de relevancia (0-1)")
    frequency: int = Field(..., description="Frecuencia en el contenido")
    semantic_cluster: Optional[str] = Field(None, description="Cluster semántico")


class KeywordExtraction(BaseModel):
    """Resultado de extracción de keywords"""
    url: str = Field(..., description="URL analizada")
    primary_keywords: List[Keyword] = Field(..., description="Keywords principales (top 5)")
    secondary_keywords: List[Keyword] = Field(..., description="Keywords secundarias (top 10)")
    long_tail_keywords: List[Keyword] = Field(..., description="Long-tail keywords (top 10)")
    semantic_clusters: Dict[str, List[str]] = Field(..., description="Clusters semánticos de keywords")
    keyword_density: Dict[str, float] = Field(..., description="Densidad de keywords principales")


class CompetitorComparison(BaseModel):
    """Comparación con un competidor"""
    competitor_url: str
    similarity_score: float = Field(..., ge=0, le=1, description="Similitud semántica (0-1)")
    content_overlap: float = Field(..., ge=0, le=100, description="% de overlap de contenido")

    # Comparación de métricas
    word_count_diff: int = Field(..., description="Diferencia en word count (positivo = tenemos más)")
    keyword_coverage: float = Field(..., ge=0, le=100, description="% de keywords del competidor que cubrimos")

    advantages: List[str] = Field(..., description="Ventajas sobre competidor")
    disadvantages: List[str] = Field(..., description="Desventajas vs competidor")


class CompetitorAnalysis(BaseModel):
    """Análisis comparativo con competidores"""
    url: str = Field(..., description="URL analizada")
    competitors: List[CompetitorComparison] = Field(..., description="Comparaciones con competidores")
    market_position: str = Field(..., description="Posición en el mercado: leader, challenger, follower")
    differentiation_opportunities: List[str] = Field(..., description="Oportunidades de diferenciación")
    recommendations: List[str] = Field(..., description="Recomendaciones estratégicas")


class ContentGap(BaseModel):
    """Gap de contenido identificado"""
    topic: str = Field(..., description="Tema/tópico del gap")
    priority: str = Field(..., description="Prioridad: high, medium, low")
    opportunity_score: float = Field(..., ge=0, le=100, description="Score de oportunidad (0-100)")
    search_volume_estimate: Optional[str] = Field(None, description="Estimación de volumen de búsqueda")
    competitor_coverage: List[str] = Field(..., description="URLs de competidores que cubren este topic")
    suggested_keywords: List[str] = Field(..., description="Keywords sugeridas para el topic")
    content_type: str = Field(..., description="Tipo de contenido sugerido: guide, tutorial, comparison, etc.")


class ContentGapAnalysis(BaseModel):
    """Análisis de gaps de contenido"""
    url: str = Field(..., description="URL base analizada")
    domain: str = Field(..., description="Dominio analizado")
    total_gaps_found: int = Field(..., description="Total de gaps identificados")

    high_priority_gaps: List[ContentGap] = Field(..., description="Gaps de alta prioridad")
    medium_priority_gaps: List[ContentGap] = Field(..., description="Gaps de prioridad media")
    low_priority_gaps: List[ContentGap] = Field(..., description="Gaps de baja prioridad")

    content_strategy: List[str] = Field(..., description="Estrategia de contenido recomendada")
    quick_wins: List[str] = Field(..., description="Quick wins - oportunidades inmediatas")


# ============================================================================
# CLASE BASE PARA CONTEXTO DE AGENTES
# ============================================================================

class SEOAgentContext(BaseModel):
    """Contexto compartido entre agentes SEO"""
    storage: Any = Field(..., description="Database storage instance")
    embedder: Any = Field(..., description="Embedding generator instance")
    verbose: bool = Field(default=False, description="Modo verbose")

    class Config:
        arbitrary_types_allowed = True


# ============================================================================
# AGENTE 1: CONTENT ANALYZER
# ============================================================================

class ContentAnalyzerAgent:
    """
    Agente que analiza la calidad del contenido web
    - Readability
    - Estructura
    - Profundidad
    - Engagement potential
    """

    def __init__(self, model: str = "openai:gpt-4o-mini", verbose: bool = False):
        self.verbose = verbose
        self.agent = Agent(
            model,
            output_type=ContentAnalysis,
            system_prompt="""Eres un experto en análisis de contenido web y SEO.

Analiza el contenido proporcionado y evalúa:
1. Calidad general (0-100)
2. Readability (legibilidad para humanos)
3. Estructura (uso de headings, párrafos, listas)
4. Profundidad (qué tan comprehensivo es el contenido)
5. Engagement (qué tan atractivo es para el lector)

Identifica fortalezas, debilidades y da recomendaciones específicas y accionables.
Sé objetivo y usa métricas cuantitativas cuando sea posible."""
        )

        @self.agent.tool
        async def get_page_content(ctx: RunContext[SEOAgentContext], url: str) -> Dict[str, Any]:
            """Obtiene el contenido de una página desde la base de datos"""
            storage = ctx.deps.storage

            # Buscar página en BD
            page = storage.get_page_by_url(url)
            if not page:
                return {"error": f"Página no encontrada: {url}"}

            # Calcular métricas básicas
            content = page.get('content', '')
            words = content.split()
            sentences = content.split('.')

            return {
                "url": url,
                "title": page.get('title', ''),
                "content": content[:2000],  # Primeros 2000 chars
                "word_count": len(words),
                "sentence_count": len([s for s in sentences if s.strip()]),
                "has_meta_description": bool(page.get('meta_description')),
                "has_h1": bool(page.get('h1'))
            }

    async def analyze(self, url: str, storage: DatabaseStorage, embedder: EmbeddingGenerator) -> ContentAnalysis:
        """Analiza el contenido de una URL"""
        context = SEOAgentContext(storage=storage, embedder=embedder, verbose=self.verbose)

        prompt = f"""Analiza el contenido de la URL: {url}

Usa la herramienta get_page_content para obtener el contenido y luego evalúa:
- Calidad general del contenido
- Readability (claridad, simplicidad del lenguaje)
- Estructura (organización, uso de headings)
- Profundidad del contenido (qué tan completo es)
- Engagement potential (qué tan atractivo es)

Proporciona scores numéricos (0-100) y recomendaciones específicas."""

        result = await self.agent.run(prompt, deps=context)
        return result.output


# ============================================================================
# AGENTE 2: SEO AUDITOR
# ============================================================================

class SEOAuditorAgent:
    """
    Agente que realiza auditorías SEO técnicas
    - Metadatos (title, description, keywords)
    - Estructura (headings, canonical)
    - Technical SEO (og tags, robots, etc.)
    """

    def __init__(self, model: str = "openai:gpt-4o-mini", verbose: bool = False):
        self.verbose = verbose
        self.agent = Agent(
            model,
            output_type=SEOAudit,
            system_prompt="""Eres un experto en SEO técnico y auditorías web.

Analiza los metadatos y estructura SEO de una página web y evalúa:
1. Metadatos (title, meta description, keywords)
2. Estructura (H1, headings hierarchy, canonical)
3. Technical SEO (Open Graph, Twitter Cards, robots meta)

Clasifica issues por severidad:
- CRITICAL: Problemas graves que impactan rankings
- WARNING: Problemas moderados que deberían resolverse
- INFO: Oportunidades de mejora

Da recomendaciones específicas y priorizadas."""
        )

        @self.agent.tool
        async def get_page_seo_data(ctx: RunContext[SEOAgentContext], url: str) -> Dict[str, Any]:
            """Obtiene datos SEO de una página desde la base de datos"""
            storage = ctx.deps.storage
            page = storage.get_page_by_url(url)

            if not page:
                return {"error": f"Página no encontrada: {url}"}

            return {
                "url": url,
                "title": page.get('title'),
                "title_length": len(page.get('title', '')),
                "meta_description": page.get('meta_description'),
                "meta_description_length": len(page.get('meta_description', '')),
                "meta_keywords": page.get('meta_keywords'),
                "h1": page.get('h1'),
                "canonical_url": page.get('canonical_url'),
                "og_title": page.get('og_title'),
                "og_description": page.get('og_description'),
                "og_image": page.get('og_image'),
                "twitter_card": page.get('twitter_card'),
                "meta_robots": page.get('meta_robots'),
                "lang": page.get('lang')
            }

    async def audit(self, url: str, storage: DatabaseStorage, embedder: EmbeddingGenerator) -> SEOAudit:
        """Realiza auditoría SEO de una URL"""
        context = SEOAgentContext(storage=storage, embedder=embedder, verbose=self.verbose)

        prompt = f"""Realiza una auditoría SEO completa de la URL: {url}

Usa la herramienta get_page_seo_data para obtener los metadatos y evalúa:

1. METADATOS:
   - Title tag (presencia, longitud 50-60 chars óptimo, keywords)
   - Meta description (presencia, longitud 150-160 chars óptimo, call-to-action)
   - Meta keywords (opcional en SEO moderno)

2. ESTRUCTURA:
   - H1 tag (presencia, único, descriptivo)
   - Canonical URL (evitar contenido duplicado)

3. TECHNICAL SEO:
   - Open Graph tags (social sharing)
   - Twitter Cards (Twitter sharing)
   - Meta robots (indexación)
   - Lang attribute (idioma)

Proporciona un score general (0-100) y scores por categoría.
Identifica issues críticos, warnings e info items con recomendaciones específicas."""

        result = await self.agent.run(prompt, deps=context)
        return result.output


# ============================================================================
# AGENTE 3: KEYWORD EXTRACTOR
# ============================================================================

class KeywordExtractorAgent:
    """
    Agente que extrae keywords relevantes usando similitud semántica
    - Keywords principales
    - Keywords secundarias
    - Long-tail keywords
    - Clustering semántico
    """

    def __init__(self, model: str = "openai:gpt-4o-mini", verbose: bool = False):
        self.verbose = verbose
        self.agent = Agent(
            model,
            output_type=KeywordExtraction,
            system_prompt="""Eres un experto en keyword research y SEO semántico.

Analiza el contenido de una página y extrae keywords relevantes:
1. Primary keywords (5 más importantes, alta relevancia)
2. Secondary keywords (10 keywords de soporte)
3. Long-tail keywords (10 frases más específicas)

Agrupa keywords en clusters semánticos y calcula keyword density.
Usa similitud semántica para determinar relevancia, no solo frecuencia."""
        )

        @self.agent.tool
        async def get_page_with_embeddings(ctx: RunContext[SEOAgentContext], url: str) -> Dict[str, Any]:
            """Obtiene página y sus embeddings para análisis semántico"""
            storage = ctx.deps.storage
            page = storage.get_page_by_url(url)

            if not page:
                return {"error": f"Página no encontrada: {url}"}

            # Obtener embeddings de la página
            page_id = page['id']
            embeddings = storage.get_embeddings_by_page_id(page_id, limit=100)

            # Extraer textos de chunks para análisis
            chunks = [emb.get('chunk_text', '') for emb in embeddings if emb.get('chunk_text')]

            return {
                "url": url,
                "content": page.get('content', '')[:3000],
                "word_count": page.get('word_count', 0),
                "chunks": chunks[:20],  # Top 20 chunks
                "total_chunks": len(chunks)
            }

    async def extract_keywords(self, url: str, storage: DatabaseStorage, embedder: EmbeddingGenerator) -> KeywordExtraction:
        """Extrae keywords de una URL"""
        context = SEOAgentContext(storage=storage, embedder=embedder, verbose=self.verbose)

        prompt = f"""Extrae y analiza keywords de la URL: {url}

Usa la herramienta get_page_with_embeddings para obtener el contenido.

Identifica:
1. PRIMARY KEYWORDS (top 5):
   - Keywords más importantes y relevantes
   - Score de relevancia basado en frecuencia + posición + importancia semántica

2. SECONDARY KEYWORDS (top 10):
   - Keywords de soporte que complementan las primarias

3. LONG-TAIL KEYWORDS (top 10):
   - Frases más específicas y largas (3+ palabras)
   - Menor volumen pero mayor intención

4. SEMANTIC CLUSTERS:
   - Agrupa keywords relacionadas semánticamente
   - Ejemplo: cluster "marketing digital" = ["seo", "sem", "content marketing"]

5. KEYWORD DENSITY:
   - Calcula densidad para primary keywords (% del contenido)

Usa análisis semántico, no solo conteo de palabras."""

        result = await self.agent.run(prompt, deps=context)
        return result.output


# Continuará en la siguiente parte del archivo...
