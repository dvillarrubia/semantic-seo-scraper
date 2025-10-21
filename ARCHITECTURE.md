# Arquitectura del Sistema de SEO Semántico

## 📋 Índice
- [Visión General](#visión-general)
- [Arquitectura de Capas](#arquitectura-de-capas)
- [Componentes Principales](#componentes-principales)
  - [Retrieval & Reranking Layer](#25-retrieval--reranking-layer-) 🆕
- [Sistema de Agentes Pydantic AI](#sistema-de-agentes-pydantic-ai)
- [API REST](#api-rest)
- [Flujos de Datos](#flujos-de-datos)
- [Casos de Uso](#casos-de-uso)
- [Deployment](#deployment)

---

## 🎯 Visión General

Sistema completo de **análisis SEO semántico** que combina web scraping, vectorización de contenido y análisis automatizado mediante agentes de IA para proporcionar insights accionables sobre optimización SEO.

### Tecnologías Core
- **Backend**: Python 3.11+
- **API**: FastAPI
- **Agentes IA**: Pydantic AI
- **Web Scraping**: crawl4ai
- **Vectorización**: sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2)
- **Base de Datos**: PostgreSQL + pgvector (Supabase)
- **Semantic Chunking**: Similitud de coseno entre embeddings

---

## 🏗️ Arquitectura de Capas

```
┌─────────────────────────────────────────────────────────────┐
│                     CAPA DE PRESENTACIÓN                     │
│                                                               │
│  ┌────────────┐  ┌────────────┐  ┌─────────────────────┐   │
│  │   CLI      │  │  REST API  │  │  Web Dashboard      │   │
│  │ run_crawl  │  │  (FastAPI) │  │  (Futuro: React)    │   │
│  └────────────┘  └────────────┘  └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    CAPA DE APLICACIÓN                        │
│                                                               │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              Sistema de Agentes Pydantic AI           │  │
│  │                                                         │  │
│  │  • ContentAnalyzerAgent                                │  │
│  │  • SEOAuditorAgent                                     │  │
│  │  • KeywordExtractorAgent                               │  │
│  │  • CompetitorAnalysisAgent                             │  │
│  │  • ContentGapAgent                                     │  │
│  └───────────────────────────────────────────────────────┘  │
│                              │                                │
│  ┌───────────────────────────────────────────────────────┐  │
│  │           Pipeline de Crawling y Vectorización        │  │
│  │                                                         │  │
│  │  CrawlingPipeline → WebScraper → EmbeddingGenerator   │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│                    CAPA DE PERSISTENCIA                      │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │       DatabaseStorage (PostgreSQL + pgvector)          │ │
│  │                                                          │ │
│  │  Tables:                                                 │ │
│  │  • pages (URL, metadata SEO, contenido)                │ │
│  │  • embeddings (chunks vectorizados)                    │ │
│  │  • page_centroids (embedding promedio por página)     │ │
│  │  • seo_analyses (resultados de agentes)               │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔧 Componentes Principales

### 1. **Web Scraping Layer**

#### `web_scraper.py`
- **Responsabilidad**: Extracción de contenido y metadatos
- **Tecnología**: crawl4ai (AsyncWebCrawler)
- **Output**: `ScrapedPage` con contenido + metadatos SEO

```python
@dataclass
class ScrapedPage:
    url: str
    success: bool

    # SEO Metadata
    title: Optional[str]
    meta_description: Optional[str]
    h1: Optional[str]
    canonical_url: Optional[str]

    # Content
    content: str  # Texto completo sin filtrado
    word_count: int

    # Validation
    seo_score: float
    seo_recommendations: list[str]
```

#### `content_extractor_simple.py`
- **Estrategia**: Extraer TODO el contenido visible
- **Filosofía**: Dejar al semantic chunking separar señal de ruido
- **Limpieza**: Solo scripts, styles, elementos ocultos

#### `semantic_chunker.py`
- **Algoritmo**: Chunking por similitud de embeddings entre oraciones
- **Proceso**:
  1. Dividir texto en oraciones
  2. Generar embedding por oración
  3. Calcular similitud coseno entre oraciones consecutivas
  4. Crear nuevo chunk cuando similitud < threshold (0.5)
- **Output**: Chunks semánticamente coherentes (3-8 oraciones)

---

### 2. **Vectorization Layer**

#### `embedding_generator.py`
- **Modelo**: `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensiones)
- **Estrategia**: Semantic chunking + centroid
- **Process**:
  ```
  Texto completo
    → SemanticChunker
    → Chunks coherentes
    → Embeddings individuales
    → Centroid (promedio de embeddings)
  ```

---

### 2.5. **Retrieval & Reranking Layer** 🆕

#### Estrategia de Búsqueda en Dos Fases

Para mejorar la precisión de la recuperación de información, implementamos un sistema de **reranking** después de la búsqueda vectorial inicial:

```
Query
  ↓
Phase 1: RETRIEVAL (Rápido, amplio)
  • Búsqueda vectorial con HNSW
  • Cosine similarity con embeddings
  • Top 100 candidatos
  ↓
Phase 2: RERANKING (Preciso, selectivo)
  • Cross-encoder model
  • Análisis contextual profundo
  • Top 10-20 resultados finales
```

#### `reranker.py` (Nuevo módulo)

**Propósito**: Reordenar resultados de búsqueda para maximizar relevancia

**Estrategias de Reranking**:

1. **Cross-Encoder Reranking** (Recomendado)
   - **Modelo**: `cross-encoder/ms-marco-MiniLM-L-12-v2`
   - **Ventaja**: Considera query + document juntos (no por separado)
   - **Uso**: Mejor precisión que bi-encoders
   - **Trade-off**: Más lento (solo para top-k candidatos)

2. **LLM-based Reranking** (Opcional, costoso)
   - **Modelo**: GPT-4, Claude, etc.
   - **Ventaja**: Comprensión contextual superior
   - **Uso**: Para queries complejas o ambiguas
   - **Trade-off**: Lento y costoso

3. **Hybrid Reranking** (Producción)
   - Combina scores de múltiples fuentes:
     - Vector similarity (embedding)
     - Cross-encoder score
     - BM25 text similarity (keyword-based)
     - Metadatos (SEO score, freshness, domain authority)

**Implementación**:

```python
from sentence_transformers import CrossEncoder
from typing import List, Tuple

class SemanticReranker:
    """
    Reordena resultados de búsqueda vectorial usando cross-encoder
    """

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-12-v2"):
        """
        Inicializa reranker con cross-encoder

        Args:
            model_name: Modelo de cross-encoder para reranking
        """
        self.cross_encoder = CrossEncoder(model_name)

    def rerank(
        self,
        query: str,
        candidates: List[dict],
        top_k: int = 10,
        hybrid_weights: dict = None
    ) -> List[dict]:
        """
        Reordena candidatos por relevancia

        Args:
            query: Query del usuario
            candidates: Lista de candidatos con 'text' y 'similarity'
            top_k: Número de resultados finales
            hybrid_weights: Pesos para scoring híbrido
                {
                    'vector_similarity': 0.4,
                    'cross_encoder': 0.5,
                    'seo_score': 0.1
                }

        Returns:
            Lista reordenada de candidatos con 'rerank_score'
        """
        # Preparar pares query-document para cross-encoder
        pairs = [[query, candidate['text']] for candidate in candidates]

        # Obtener scores del cross-encoder
        ce_scores = self.cross_encoder.predict(pairs)

        # Calcular score híbrido
        if hybrid_weights is None:
            hybrid_weights = {
                'vector_similarity': 0.4,
                'cross_encoder': 0.5,
                'seo_score': 0.1
            }

        for i, candidate in enumerate(candidates):
            # Normalizar scores a 0-1
            vector_sim = candidate.get('similarity', 0)
            ce_score = float(ce_scores[i])
            seo_score = candidate.get('seo_score', 70) / 100

            # Score híbrido ponderado
            hybrid_score = (
                vector_sim * hybrid_weights['vector_similarity'] +
                ce_score * hybrid_weights['cross_encoder'] +
                seo_score * hybrid_weights['seo_score']
            )

            candidate['rerank_score'] = hybrid_score
            candidate['cross_encoder_score'] = ce_score

        # Ordenar por rerank_score descendente
        reranked = sorted(candidates, key=lambda x: x['rerank_score'], reverse=True)

        return reranked[:top_k]
```

#### Dónde se Integra el Reranking

**1. En `database_storage.py`**:

```python
def search_similar_pages(
    self,
    query_embedding: np.ndarray,
    query_text: str,  # NUEVO: necesario para reranking
    similarity_threshold: float = 0.5,
    limit: int = 10,
    use_reranking: bool = True,  # NUEVO
    rerank_top_k: int = 100  # Candidatos pre-reranking
) -> List[dict]:
    """
    Busca páginas similares con reranking opcional
    """
    # Fase 1: Búsqueda vectorial (top 100)
    initial_results = self._vector_search(
        query_embedding,
        threshold=similarity_threshold,
        limit=rerank_top_k if use_reranking else limit
    )

    # Fase 2: Reranking (top 10)
    if use_reranking and query_text:
        from reranker import SemanticReranker
        reranker = SemanticReranker()
        final_results = reranker.rerank(
            query=query_text,
            candidates=initial_results,
            top_k=limit
        )
        return final_results

    return initial_results[:limit]
```

**2. En API REST (`api/routers/search.py`)**:

```python
@router.post("/search/pages", response_model=SearchResponse)
async def search_pages(request: SearchRequest):
    """
    Búsqueda semántica con reranking
    """
    # Generar embedding de query
    query_embedding = embedder.generate_single_embedding(request.query)

    # Búsqueda con reranking automático
    results = storage.search_similar_pages(
        query_embedding=query_embedding,
        query_text=request.query,  # Para reranking
        similarity_threshold=request.similarity_threshold,
        limit=request.limit,
        use_reranking=request.use_reranking  # Default: True
    )

    return SearchResponse(results=results)
```

**3. En Agentes Pydantic AI**:

Cuando los agentes necesiten buscar contenido relevante:

```python
class ContentAnalyzerAgent:
    async def find_similar_content(self, topic: str) -> List[dict]:
        """
        Busca contenido similar para análisis comparativo
        """
        # Usa reranking para mayor precisión
        results = await self.search_service.search_pages(
            query=topic,
            limit=5,
            use_reranking=True  # Siempre rerank para agentes
        )
        return results
```

#### Configuración y Performance

**Modelos Recomendados**:

| Modelo | Dimensiones | Velocidad | Precisión | Uso Recomendado |
|--------|-------------|-----------|-----------|-----------------|
| `cross-encoder/ms-marco-MiniLM-L-6-v2` | - | Rápido | Bueno | Producción, alta carga |
| `cross-encoder/ms-marco-MiniLM-L-12-v2` | - | Medio | Muy bueno | Producción, balanceado |
| `cross-encoder/ms-marco-TinyBERT-L-6` | - | Muy rápido | Aceptable | Alta escala |

**Estrategia de Caching**:

```python
# Cache de reranking para queries frecuentes
@lru_cache(maxsize=1000)
def cached_rerank(query: str, candidate_ids: tuple) -> List[float]:
    """
    Cachea scores de reranking para evitar recálculos
    """
    # ...
```

**Benchmarks Esperados**:

- Búsqueda vectorial (100 candidatos): ~10-20ms
- Reranking con cross-encoder (100→10): ~50-100ms
- **Total**: ~60-120ms por query

#### Cuándo NO Usar Reranking

- **Búsquedas de alta frecuencia**: Si latencia > 100ms es inaceptable
- **Queries simples**: Búsquedas exactas por URL o ID
- **Datasets pequeños**: < 1000 documentos (vector search suficiente)

En estos casos, configurar `use_reranking=False` en el request.

---

### 3. **Storage Layer**

#### `database_storage.py`
- **Base de datos**: PostgreSQL con extensión pgvector
- **Conexión**: psycopg2 (directa, sin ORM)
- **Comportamiento en duplicados**: UPSERT - actualiza contenido existente

**Tablas principales**:

```sql
-- Páginas crawleadas
pages (
  id UUID PRIMARY KEY,
  url TEXT UNIQUE,
  title TEXT,
  meta_description TEXT,
  h1 TEXT,
  content TEXT,
  seo_score FLOAT,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
)

-- Embeddings de chunks
embeddings (
  id UUID PRIMARY KEY,
  page_id UUID REFERENCES pages(id),
  chunk_index INT,
  chunk_text TEXT,
  embedding VECTOR(384)  -- pgvector
)

-- Centroids de páginas
page_centroids (
  id UUID PRIMARY KEY,
  page_id UUID REFERENCES pages(id),
  centroid_embedding VECTOR(384),
  num_chunks INT
)

-- Análisis SEO de agentes (nueva)
seo_analyses (
  id UUID PRIMARY KEY,
  page_id UUID REFERENCES pages(id),
  agent_type TEXT,  -- 'content_analyzer', 'seo_auditor', etc.
  analysis_result JSONB,  -- Output estructurado del agente
  score FLOAT,
  recommendations JSONB,
  created_at TIMESTAMP
)
```

**Índices HNSW para búsqueda vectorial**:
```sql
CREATE INDEX ON embeddings USING hnsw (embedding vector_cosine_ops);
CREATE INDEX ON page_centroids USING hnsw (centroid_embedding vector_cosine_ops);
```

---

### 4. **Crawling Pipeline**

#### `crawling_pipeline.py`
- **Rate Limiting**: asyncio.Semaphore + delays configurables
- **Concurrencia**: Procesamiento paralelo con límites
- **Sitemap Support**: Auto-discovery + parsing recursivo
- **Configuración**:
  - `max_concurrent_requests`: 5 (default)
  - `requests_per_second`: 2.0 (default)

**Flujo**:
```
Sitemap/Dominio
  → Extraer URLs
  → Procesar concurrentemente (respetando rate limits)
  → Scrapear + Vectorizar + Almacenar
  → Estadísticas
```

---

## 🤖 Sistema de Agentes Pydantic AI

### Filosofía de Diseño

Los agentes utilizan **Pydantic AI** para:
1. **Structured Output**: Respuestas tipadas con Pydantic models
2. **Semantic Analysis**: Integración con embeddings para análisis contextual
3. **Actionable Insights**: Recomendaciones concretas con scoring
4. **Composability**: Agentes pueden llamarse entre sí

### Agentes Implementados

#### 1. **ContentAnalyzerAgent**

**Propósito**: Analizar calidad, estructura y readability del contenido

**Input**:
```python
class ContentAnalysisInput(BaseModel):
    url: str
    content: str
    chunks: List[str]  # Semantic chunks
```

**Output**:
```python
class ContentAnalysisResult(BaseModel):
    overall_score: float  # 0-100
    readability_score: float
    structure_score: float
    depth_score: float

    word_count: int
    avg_sentence_length: float
    keyword_density: Dict[str, float]

    # Análisis semántico
    topic_coherence: float  # Basado en similitud entre chunks
    content_depth: str  # 'shallow', 'moderate', 'deep'

    strengths: List[str]
    weaknesses: List[str]
    recommendations: List[str]
```

**Uso de embeddings**:
- Calcula similitud entre chunks para medir coherencia temática
- Identifica chunks con baja similitud (posible contenido off-topic)

---

#### 2. **SEOAuditorAgent**

**Propósito**: Auditoría técnica SEO completa

**Output**:
```python
class SEOAuditResult(BaseModel):
    overall_seo_score: float  # 0-100

    # Technical SEO
    title_analysis: TitleAnalysis  # Longitud, keywords, singularidad
    meta_description_analysis: MetaDescAnalysis
    heading_structure: HeadingStructureAnalysis  # H1-H6 jerarquía

    # On-page SEO
    keyword_optimization: float
    content_quality_score: float
    internal_linking_score: float

    # Issues
    critical_issues: List[str]
    warnings: List[str]
    opportunities: List[str]

    # Actionable tasks
    priority_tasks: List[SEOTask]  # Ordenadas por impacto
```

---

#### 3. **KeywordExtractorAgent**

**Propósito**: Extracción inteligente de keywords con análisis semántico

**Output**:
```python
class KeywordExtractionResult(BaseModel):
    primary_keywords: List[KeywordMatch]  # Top 5
    secondary_keywords: List[KeywordMatch]  # Top 15
    long_tail_keywords: List[str]

    # Semantic analysis
    topic_clusters: List[TopicCluster]  # Agrupación semántica
    semantic_variations: Dict[str, List[str]]  # Variaciones del tema

    # Opportunities
    missing_keywords: List[str]  # Keywords relevantes no mencionadas
    keyword_gaps: List[str]  # Áreas temáticas no cubiertas

class KeywordMatch(BaseModel):
    keyword: str
    frequency: int
    density: float
    relevance_score: float  # Basado en similitud semántica
    positions: List[int]  # Posiciones en el texto
```

**Uso de embeddings**:
- Genera embedding de cada keyword candidata
- Compara con embedding del contenido completo (centroid)
- Agrupa keywords semánticamente similares en clusters

---

#### 4. **CompetitorAnalysisAgent**

**Propósito**: Análisis comparativo con competidores

**Input**:
```python
class CompetitorAnalysisInput(BaseModel):
    your_url: str
    competitor_urls: List[str]
    analysis_focus: str = "content"  # 'content', 'seo', 'keywords'
```

**Output**:
```python
class CompetitorAnalysisResult(BaseModel):
    competitive_position: str  # 'leader', 'average', 'behind'
    overall_comparison_score: float

    # Content comparison
    content_depth_comparison: Dict[str, float]  # URL → score
    topic_coverage_comparison: Dict[str, List[str]]

    # SEO comparison
    seo_score_comparison: Dict[str, float]

    # Semantic similarity
    content_similarity_matrix: Dict[str, Dict[str, float]]
    unique_topics_you: List[str]  # Topics solo en tu contenido
    unique_topics_competitors: List[str]  # Topics que te faltan

    # Actionable insights
    what_competitors_do_better: List[str]
    your_competitive_advantages: List[str]
    recommendations: List[str]
```

**Uso de embeddings**:
- Compara centroids de todas las páginas
- Identifica chunks únicos (baja similitud con competidores)
- Encuentra gaps temáticos mediante análisis de clusters

---

#### 5. **ContentGapAgent**

**Propósito**: Identificar oportunidades de contenido

**Input**:
```python
class ContentGapInput(BaseModel):
    your_urls: List[str]  # Tu contenido existente
    competitor_urls: List[str]
    target_keywords: Optional[List[str]] = None
```

**Output**:
```python
class ContentGapResult(BaseModel):
    content_gaps: List[ContentGap]
    priority_score: float  # Impacto estimado

    # Gap details
    missing_topics: List[TopicGap]
    underdeveloped_topics: List[TopicGap]

    # Opportunities
    content_opportunities: List[ContentOpportunity]
    keyword_opportunities: List[str]

    # Action plan
    recommended_content_pieces: List[ContentRecommendation]

class ContentGap(BaseModel):
    topic: str
    gap_type: str  # 'missing', 'underdeveloped', 'outdated'
    coverage_score: float  # Tu cobertura vs competencia
    competitor_coverage: Dict[str, float]
    priority: str  # 'high', 'medium', 'low'

class ContentRecommendation(BaseModel):
    suggested_title: str
    target_keywords: List[str]
    estimated_word_count: int
    content_outline: List[str]
    related_existing_content: List[str]  # URLs para ampliar
```

**Uso de embeddings**:
- Crea mapa semántico de contenido existente
- Identifica clusters en competidores ausentes en tu sitio
- Calcula distancia semántica para priorizar gaps

---

## 🌐 API REST (FastAPI)

### Estructura de Directorios

```
api/
├── __init__.py
├── main.py              # FastAPI app, startup/shutdown
├── dependencies.py      # Dependency injection
├── config.py            # Settings con pydantic-settings
├── models/              # Pydantic models
│   ├── __init__.py
│   ├── requests.py      # Request models
│   ├── responses.py     # Response models
│   └── agents.py        # Agent output models
├── routers/             # API endpoints
│   ├── __init__.py
│   ├── crawl.py         # Crawling endpoints
│   ├── search.py        # Búsqueda semántica
│   ├── pages.py         # CRUD páginas
│   ├── analyze.py       # Agentes SEO
│   └── stats.py         # Estadísticas
└── services/            # Business logic
    ├── __init__.py
    ├── crawler_service.py
    ├── search_service.py
    └── agent_service.py
```

### Endpoints Principales

#### **Crawling**

```python
POST /api/v1/crawl
Content-Type: application/json

{
  "target": "https://example.com",
  "mode": "domain",  # 'domain', 'sitemap', 'single'
  "options": {
    "max_urls": 100,
    "max_concurrent": 5,
    "requests_per_second": 2.0,
    "url_filter": "/blog/"
  }
}

Response 202 Accepted:
{
  "job_id": "uuid",
  "status": "queued",
  "created_at": "2025-01-13T12:00:00Z"
}

GET /api/v1/crawl/{job_id}
Response:
{
  "job_id": "uuid",
  "status": "running",  # 'queued', 'running', 'completed', 'failed'
  "progress": {
    "total_urls": 100,
    "scraped": 45,
    "failed": 2,
    "remaining": 53
  },
  "stats": {...}
}
```

#### **Búsqueda Semántica**

```python
POST /api/v1/search/pages
Content-Type: application/json

{
  "query": "cómo optimizar SEO técnico",
  "similarity_threshold": 0.7,
  "limit": 10,
  "filters": {
    "domain": "example.com",
    "min_seo_score": 70
  }
}

Response:
{
  "results": [
    {
      "url": "https://example.com/seo-guide",
      "title": "Guía de SEO Técnico",
      "similarity": 0.89,
      "seo_score": 85.5,
      "excerpt": "..."
    }
  ],
  "total": 10,
  "query_embedding_id": "uuid"
}

POST /api/v1/search/chunks
# Similar pero busca en chunks individuales
```

#### **Análisis con Agentes**

```python
POST /api/v1/analyze/content
{
  "url": "https://example.com/page"
}

Response:
{
  "analysis_id": "uuid",
  "url": "https://example.com/page",
  "agent": "ContentAnalyzerAgent",
  "result": {
    "overall_score": 82.5,
    "readability_score": 75.0,
    "structure_score": 90.0,
    "topic_coherence": 0.87,
    "strengths": [...],
    "weaknesses": [...],
    "recommendations": [...]
  },
  "analyzed_at": "2025-01-13T12:00:00Z"
}

POST /api/v1/analyze/seo
POST /api/v1/analyze/keywords
POST /api/v1/analyze/competitor
{
  "your_url": "...",
  "competitor_urls": [...]
}
POST /api/v1/analyze/gaps
POST /api/v1/analyze/batch
{
  "urls": [...],
  "agents": ["content", "seo", "keywords"]
}
```

#### **CRUD Páginas**

```python
GET /api/v1/pages
Query params: ?domain=example.com&limit=50&offset=0

GET /api/v1/pages/{url_encoded}

DELETE /api/v1/pages/{url_encoded}
```

#### **Estadísticas**

```python
GET /api/v1/stats
Response:
{
  "total_pages": 1523,
  "total_embeddings": 45678,
  "domains": 15,
  "avg_seo_score": 72.3,
  "storage_size_mb": 1250,
  "last_crawl": "2025-01-13T10:00:00Z"
}

GET /api/v1/stats/domain/{domain}
```

---

## 🔄 Flujos de Datos

### Flujo 1: Crawling Completo

```
Usuario → POST /api/v1/crawl
  ↓
FastAPI → CrawlerService.start_crawl_job()
  ↓
Background Task → CrawlingPipeline
  ↓
Para cada URL:
  WebScraper.scrape_url() → ScrapedPage
    ↓
  EmbeddingGenerator.generate_embeddings() → (chunks, centroid)
    ↓
  DatabaseStorage.store_page()
  ↓
Job completo → Actualizar status en BD
```

### Flujo 2: Análisis SEO con Agente

```
Usuario → POST /api/v1/analyze/content {"url": "..."}
  ↓
FastAPI → AgentService.analyze_content()
  ↓
1. DatabaseStorage.get_page_by_url() → Obtener página y chunks
  ↓
2. ContentAnalyzerAgent.run(page_data)
   - Usar embeddings para análisis semántico
   - Calcular scores
   - Generar recommendations
  ↓
3. DatabaseStorage.store_seo_analysis()
  ↓
Response → ContentAnalysisResult
```

### Flujo 3: Búsqueda Semántica con Reranking

```
Usuario → POST /api/v1/search/pages {"query": "...", "use_reranking": true}
  ↓
FastAPI → SearchService.search_pages()
  ↓
1. EmbeddingGenerator.generate_single_embedding(query) → query_embedding
  ↓
2. DatabaseStorage.search_similar_pages(query_embedding, query_text, threshold, limit)
   ↓
   Phase 1: RETRIEVAL
   - Usa índice HNSW en page_centroids
   - Cosine similarity
   - Top 100 candidatos
   ↓
   Phase 2: RERANKING (si use_reranking=true)
   - SemanticReranker.rerank(query, candidates)
   - Cross-encoder scoring
   - Hybrid score (vector + cross-encoder + seo_score)
   - Top 10 resultados finales
  ↓
Response → Páginas ordenadas por rerank_score (o similarity si no rerank)
```

---

## 📊 Casos de Uso

### Caso de Uso 1: Auditoría SEO de Competidor

**Actor**: Especialista SEO

**Flujo**:
1. Crawlear sitio del competidor: `POST /api/v1/crawl`
2. Analizar contenido: `POST /api/v1/analyze/batch`
3. Comparar con tu sitio: `POST /api/v1/analyze/competitor`
4. Identificar gaps: `POST /api/v1/analyze/gaps`

**Output**:
- Reporte completo de SEO del competidor
- Comparativa lado a lado
- Lista priorizada de oportunidades de contenido
- Keywords que están usando y tú no

---

### Caso de Uso 2: Optimización de Contenido Existente

**Actor**: Content Manager

**Flujo**:
1. Analizar página existente: `POST /api/v1/analyze/content`
2. Revisar recomendaciones del agente
3. Extraer keywords objetivo: `POST /api/v1/analyze/keywords`
4. Buscar contenido similar para referencias: `POST /api/v1/search/pages`

**Output**:
- Score de calidad de contenido actual
- Lista de mejoras específicas
- Keywords a incorporar
- Ejemplos de contenido relacionado bien optimizado

---

### Caso de Uso 3: Estrategia de Contenido Basada en Gaps

**Actor**: Content Strategist

**Flujo**:
1. Crawlear tu sitio y competidores: `POST /api/v1/crawl` (múltiples)
2. Ejecutar análisis de gaps: `POST /api/v1/analyze/gaps`
3. Para cada gap identificado:
   - Buscar ejemplos de competencia: `POST /api/v1/search/chunks`
   - Analizar keywords objetivo: `POST /api/v1/analyze/keywords`

**Output**:
- Mapa de gaps de contenido priorizado
- Sugerencias de títulos y outlines
- Keywords objetivo por pieza de contenido
- Estimación de impacto SEO

---

### Caso de Uso 4: Monitoreo Continuo

**Actor**: Sistema Automatizado (Cron/Scheduler)

**Flujo**:
1. Weekly: Re-crawl sitio propio con `--incremental`
2. Monthly: Re-crawl competidores
3. Ejecutar análisis de todos los agentes
4. Comparar scores con histórico
5. Alertar si hay caídas significativas

**Output**:
- Dashboard de evolución de scores
- Alertas de regresión SEO
- Recomendaciones proactivas

---

## 🚀 Deployment

### Configuración con Docker Compose

```yaml
version: '3.8'

services:
  # Base de datos con pgvector
  postgres:
    image: ankane/pgvector:latest
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    ports:
      - "5432:5432"

  # API FastAPI
  api:
    build: .
    command: uvicorn api.main:app --host 0.0.0.0 --port 8080
    volumes:
      - .:/app
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@postgres:5432/seo_db
      OPENAI_API_KEY: ${OPENAI_API_KEY}  # Para Pydantic AI agents
    ports:
      - "8080:8080"
    depends_on:
      - postgres

  # Worker para crawling background
  worker:
    build: .
    command: python -m celery -A api.celery_app worker --loglevel=info
    volumes:
      - .:/app
    environment:
      DATABASE_URL: postgresql://postgres:${DB_PASSWORD}@postgres:5432/seo_db
    depends_on:
      - postgres
      - redis

  # Redis para job queue
  redis:
    image: redis:alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

### Variables de Entorno

```bash
# Database
DATABASE_URL=postgresql://postgres:password@localhost:5432/seo_db

# API
API_HOST=0.0.0.0
API_PORT=8080
API_WORKERS=4

# Crawling
DEFAULT_MAX_CONCURRENT=5
DEFAULT_REQUESTS_PER_SECOND=2.0

# Pydantic AI (para agentes)
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...  # Opcional

# Rate Limiting
API_RATE_LIMIT=100/minute

# CORS
CORS_ORIGINS=["http://localhost:3000", "https://yourdomain.com"]
```

---

## 🔐 Seguridad

### API Authentication

```python
# JWT-based authentication
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    # Verificar JWT
    if not is_valid_token(token):
        raise HTTPException(status_code=401, detail="Invalid token")
    return get_user_from_token(token)
```

### Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/crawl")
@limiter.limit("10/hour")
async def start_crawl(...):
    ...
```

---

## 📈 Escalabilidad

### Estrategias de Escalado

1. **Horizontal Scaling**
   - Múltiples instancias de API detrás de load balancer
   - Worker pool de Celery con autoscaling

2. **Database Optimization**
   - Connection pooling
   - Read replicas para búsquedas
   - Particionamiento de tabla `embeddings` por dominio

3. **Caching**
   - Redis para resultados de búsqueda frecuentes
   - Cache de análisis de agentes (TTL: 24h)

4. **Background Processing**
   - Queue-based crawling con Celery
   - Priority queues para crawls urgentes

---

## 📝 Próximos Pasos

1. ✅ **Diseño de arquitectura** (este documento)
2. 🔲 Implementar módulo de reranking (`reranker.py`)
3. 🔲 Implementar API REST básica
4. 🔲 Desarrollar sistema de agentes Pydantic AI
5. 🔲 Integrar agentes en API
6. 🔲 Dashboard web (React + Tailwind)
7. 🔲 Sistema de alertas y monitoreo
8. 🔲 Exportación de reportes (PDF, Excel)

---

**Versión**: 1.0
**Última actualización**: 2025-01-13
**Autor**: Sistema de SEO Semántico
