# Interlinking Agent - Documentación

## Descripción

El **InterlinkingAgent** es un agente de Pydantic AI que analiza oportunidades de enlaces internos (interlinking) usando similitud semántica y métricas de PageRank interno.

## Características

### ✨ Análisis Completo de Interlinking

1. **Páginas Relacionadas**
   - Encuentra contenido semánticamente similar usando embeddings vectoriales
   - Similarity threshold configurable (default: 0.7)
   - Sugerencias de anchor text natural y contextual

2. **Detección de Orphan Pages**
   - Identifica páginas sin enlaces entrantes
   - Prioriza por relevancia y calidad de contenido
   - Sugiere URLs que deberían enlazarlas

3. **Oportunidades Perdidas**
   - Detecta pares de páginas con alta similitud sin enlaces
   - Calcula opportunity score (0-100)
   - Sugiere placement y anchor text

4. **PageRank Interno**
   - Calcula PageRank estimado de cada página
   - Identifica hubs (muchos enlaces salientes)
   - Identifica authorities (muchos enlaces entrantes)

5. **Estrategia de Interlinking**
   - Recomendaciones estratégicas personalizadas
   - Quick wins de alto impacto
   - Acciones prioritarias ordenadas

## Requisitos

### Dependencias

```bash
# Activar entorno virtual
crawl4ai_env\Scripts\activate

# Ya instaladas en el proyecto:
# - pydantic-ai
# - sentence-transformers
# - psycopg2-binary
# - numpy
# - rich
```

### Variables de Entorno

```bash
# Requerido para usar el agente
OPENAI_API_KEY=tu_api_key_de_openai

# Opcional: usar otro modelo
# Default: openai:gpt-4o-mini
```

### Base de Datos

Asegúrate de que PostgreSQL con pgvector esté corriendo:

```bash
cd "D:\Base de datos\supabase-project"
docker compose up -d
```

## Uso

### Análisis de URL Individual

```python
import asyncio
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator
from interlinking_agent import InterlinkingAgent

async def analyze_url():
    # Inicializar componentes
    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()
    agent = InterlinkingAgent(verbose=True)

    # Analizar URL
    analysis = await agent.analyze(
        url="https://example.com/page",
        storage=storage,
        embedder=embedder,
        similarity_threshold=0.7,  # Threshold de similitud
        max_recommendations=10      # Máximo de recomendaciones
    )

    # Resultados
    print(f"Health Score: {analysis.interlinking_health_score}/100")
    print(f"Enlaces recomendados: {len(analysis.recommended_links)}")
    print(f"Páginas huérfanas: {len(analysis.orphan_pages)}")
    print(f"Oportunidades perdidas: {len(analysis.missed_opportunities)}")

    # PageRank
    pr = analysis.pagerank_metrics
    print(f"PageRank interno: {pr.internal_pagerank}/100")
    print(f"Enlaces entrantes: {pr.incoming_links}")
    print(f"Enlaces salientes: {pr.outgoing_links}")

# Ejecutar
asyncio.run(analyze_url())
```

### Análisis de Dominio Completo

```python
async def analyze_domain():
    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()
    agent = InterlinkingAgent()

    result = await agent.analyze_domain(
        domain="example.com",
        storage=storage,
        embedder=embedder,
        similarity_threshold=0.7
    )

    print(f"Páginas analizadas: {result['total_pages_analyzed']}")

    # Acceder a análisis individual
    for analysis_dict in result['analyses']:
        print(f"URL: {analysis_dict['url']}")
        print(f"Health: {analysis_dict['interlinking_health_score']}")

asyncio.run(analyze_domain())
```

### Ejecutar Tests

```bash
# Asegúrate de tener la API key configurada
set OPENAI_API_KEY=tu_api_key

# Ejecutar tests
crawl4ai_env\Scripts\python test_interlinking.py
```

## Estructura de Resultados

### InterlinkingAnalysis

```python
{
    "url": str,
    "domain": str,

    # Enlaces recomendados
    "recommended_links": [
        {
            "target_url": str,
            "target_title": str,
            "similarity_score": float,      # 0-1
            "relevance_score": float,       # 0-100
            "anchor_text_suggestions": [str],
            "context_snippet": str,
            "reason": str
        }
    ],

    # Páginas huérfanas
    "orphan_pages": [
        {
            "url": str,
            "title": str,
            "word_count": int,
            "potential_sources": [str],
            "priority": "high|medium|low"
        }
    ],

    # Oportunidades perdidas
    "missed_opportunities": [
        {
            "from_url": str,
            "to_url": str,
            "opportunity_score": float,     # 0-100
            "semantic_similarity": float,   # 0-1
            "suggested_placement": str,
            "anchor_text": str,
            "impact": "high|medium|low"
        }
    ],

    # PageRank
    "pagerank_metrics": {
        "url": str,
        "internal_pagerank": float,         # 0-100
        "incoming_links": int,
        "outgoing_links": int,
        "hub_score": float,                 # 0-100
        "authority_score": float            # 0-100
    },

    # Métricas generales
    "total_internal_links": int,
    "avg_links_per_page": float,
    "interlinking_health_score": float,     # 0-100

    # Estrategia
    "strategy_recommendations": [str],
    "quick_wins": [str],
    "priority_actions": [str]
}
```

## Configuración Avanzada

### Ajustar Similarity Threshold

```python
# Más estricto (solo páginas muy similares)
analysis = await agent.analyze(
    url=url,
    storage=storage,
    embedder=embedder,
    similarity_threshold=0.85  # Solo páginas muy relacionadas
)

# Más permisivo (más recomendaciones)
analysis = await agent.analyze(
    url=url,
    storage=storage,
    embedder=embedder,
    similarity_threshold=0.6   # Incluye páginas parcialmente relacionadas
)
```

### Usar Modelo Diferente

```python
# Usar GPT-4 para mejor calidad
agent = InterlinkingAgent(
    model="openai:gpt-4",
    verbose=True
)

# Usar Claude
agent = InterlinkingAgent(
    model="anthropic:claude-3-5-sonnet-latest",
    verbose=True
)
```

## Interpretación de Resultados

### Similarity Score
- **> 0.9**: Páginas casi idénticas, considerar merge o canonical
- **0.7 - 0.9**: Muy relacionadas, excelente para interlinking
- **0.5 - 0.7**: Relacionadas moderadamente, enlace opcional
- **< 0.5**: Poco relacionadas, evitar enlace

### Interlinking Health Score
- **90-100**: Excelente - Sistema de enlaces muy sólido
- **70-89**: Bueno - Pocas mejoras necesarias
- **50-69**: Regular - Varias oportunidades de mejora
- **< 50**: Pobre - Requiere trabajo significativo

### Priority Levels
- **High**: Acción inmediata, alto impacto en SEO
- **Medium**: Importante pero no urgente
- **Low**: Mejora incremental, baja prioridad

## Casos de Uso

### 1. Auditoría SEO de Sitio

```python
# Analizar todas las páginas principales
for url in main_urls:
    analysis = await agent.analyze(url, storage, embedder)
    if analysis.interlinking_health_score < 70:
        print(f"⚠️  {url} necesita atención")
        print(f"Quick wins: {analysis.quick_wins}")
```

### 2. Detección de Contenido Huérfano

```python
analysis = await agent.analyze(url, storage, embedder)
if analysis.orphan_pages:
    print(f"📍 {len(analysis.orphan_pages)} páginas huérfanas encontradas")
    for orphan in analysis.orphan_pages:
        if orphan.priority == "high":
            print(f"🔴 {orphan.url} - {orphan.title}")
```

### 3. Optimización de PageRank Interno

```python
analysis = await agent.analyze(url, storage, embedder)
pr = analysis.pagerank_metrics

if pr.incoming_links < 3:
    print(f"⚠️  Página con bajo PageRank: {url}")
    print(f"Recomendaciones:")
    for link in analysis.recommended_links[:5]:
        print(f"  • {link.target_url}")
        print(f"    Anchor: {link.anchor_text_suggestions[0]}")
```

## Troubleshooting

### Error: "api_key must be set"

```bash
# Configura la API key de OpenAI
set OPENAI_API_KEY=sk-...

# O en tu código:
import os
os.environ["OPENAI_API_KEY"] = "sk-..."
```

### Error: "Página no encontrada"

La URL debe estar previamente scrapeada en la BD:

```bash
# Primero scrapea la página
crawl4ai_env\Scripts\python run_crawler.py crawl --url https://example.com
```

### Error: "No se encontró centroid"

La página debe tener embeddings generados:

```bash
# Scrapea con generación de embeddings
crawl4ai_env\Scripts\python run_crawler.py crawl --url https://example.com
```

### Similarity muy baja

- Verifica que las páginas sean del mismo dominio
- Ajusta `similarity_threshold` a un valor menor (ej: 0.6)
- Asegúrate de que haya suficiente contenido en común

## Mejoras Futuras

- [ ] Tracking real de enlaces en HTML (análisis de <a> tags)
- [ ] Cálculo de PageRank con algoritmo iterativo real
- [ ] Detección de anchor text optimization excesiva
- [ ] Análisis de link depth (profundidad de clics)
- [ ] Integración con sitemaps para detectar estructura
- [ ] Sugerencias de silo structure
- [ ] Detección de enlaces rotos
- [ ] Análisis de distribución de anchor text

## Referencias

- [Pydantic AI Documentation](https://ai.pydantic.dev/)
- [PageRank Algorithm](https://en.wikipedia.org/wiki/PageRank)
- [Internal Linking Best Practices](https://moz.com/learn/seo/internal-link)
- [Semantic Search with Embeddings](https://www.sbert.net/)

## Autor

Implementado como parte del proyecto **Semantic SEO Web Scraper con Vector Database**

## Licencia

Uso interno del proyecto
