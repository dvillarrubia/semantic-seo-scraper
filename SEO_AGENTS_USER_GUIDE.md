# Guía de Usuario - Sistema de Agentes SEO

## 📋 Índice

1. [Introducción](#introducción)
2. [Instalación y Configuración](#instalación-y-configuración)
3. [Guía de Inicio Rápido](#guía-de-inicio-rápido)
4. [Agentes Disponibles](#agentes-disponibles)
5. [Ejemplos de Uso](#ejemplos-de-uso)
6. [Casos de Uso Avanzados](#casos-de-uso-avanzados)
7. [Interpretación de Resultados](#interpretación-de-resultados)
8. [Best Practices](#best-practices)
9. [Troubleshooting](#troubleshooting)
10. [FAQ](#faq)

---

## Introducción

### ¿Qué es el Sistema de Agentes SEO?

El **Sistema de Agentes SEO** es una suite de 5 agentes de IA especializados que automatizan el análisis SEO utilizando:

- **Pydantic AI**: Framework moderno para agentes con outputs estructurados
- **OpenAI GPT-4o-mini**: Modelo de lenguaje económico y potente
- **PostgreSQL + pgvector**: Base de datos vectorial para análisis semántico
- **Sentence Transformers**: Embeddings en español para similitud semántica

### ¿Para Qué Sirve?

Automatiza tareas complejas de SEO que normalmente requieren:
- ✅ Horas de análisis manual
- ✅ Experiencia en SEO técnico
- ✅ Herramientas costosas de terceros
- ✅ Análisis de competencia profundo

### Los 5 Agentes

| Agente | Función | Output |
|--------|---------|--------|
| **ContentAnalyzerAgent** | Analiza calidad de contenido | Scores de calidad, recomendaciones |
| **SEOAuditorAgent** | Auditoría SEO técnica | Issues críticos, warnings, fixes |
| **KeywordExtractorAgent** | Extracción de keywords | Keywords principales, clusters semánticos |
| **CompetitorAnalysisAgent** | Análisis de competencia | Similitud, ventajas/desventajas |
| **ContentGapAgent** | Identificación de gaps | Oportunidades de contenido, quick wins |

---

## Instalación y Configuración

### Prerequisitos

- Python 3.10+
- PostgreSQL con pgvector
- Cuenta de OpenAI (API key)
- Base de datos con contenido scrapeado

### Paso 1: Activar Virtualenv

```bash
# Windows
crawl4ai_env\Scripts\activate

# Linux/Mac
source crawl4ai_env/bin/activate
```

### Paso 2: Verificar Instalación

```bash
python verify_seo_agents.py
```

**Output esperado**:
```
======================================================================
VERIFICACIÓN DEL SISTEMA DE AGENTES SEO
======================================================================

1. Verificando imports básicos...
   ✅ Pydantic importado correctamente
   ✅ Pydantic AI importado correctamente

2. Verificando módulos de agentes...
   ✅ seo_agents.py importado correctamente
   ✅ seo_agents_part2.py importado correctamente

...

✅ TODAS LAS VERIFICACIONES PASARON
```

### Paso 3: Configurar API Key

```bash
# Windows
set OPENAI_API_KEY=sk-proj-...

# Linux/Mac
export OPENAI_API_KEY=sk-proj-...

# O crear archivo .env
echo "OPENAI_API_KEY=sk-proj-..." > .env
```

**⚠️ IMPORTANTE**: Nunca compartas tu API key ni la subas a Git.

### Paso 4: Verificar Base de Datos

```python
from database_storage import DatabaseStorage

storage = DatabaseStorage(verbose=True)

# Verificar que hay páginas
pages = storage.get_pages_by_domain('tu-dominio.com', limit=5)
print(f"Páginas encontradas: {len(pages)}")
```

---

## Guía de Inicio Rápido

### Ejemplo Mínimo: Analizar Contenido

```python
import asyncio
from seo_agents import ContentAnalyzerAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def quick_start():
    # 1. Inicializar componentes
    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    # 2. Crear agente
    agent = ContentAnalyzerAgent(verbose=True)

    # 3. Analizar una URL
    result = await agent.analyze(
        url='https://tu-sitio.com/articulo',
        storage=storage,
        embedder=embedder
    )

    # 4. Ver resultados
    print(f"Quality Score: {result.quality_scores.overall_score}/100")
    print(f"Readability: {result.quality_scores.readability_score}/100")
    print(f"Strengths: {', '.join(result.strengths)}")
    print(f"Recommendations: {', '.join(result.recommendations)}")

# Ejecutar
asyncio.run(quick_start())
```

**Output esperado**:
```
Quality Score: 85.5/100
Readability: 78.2/100
Strengths: Clear structure, Good use of headings, Comprehensive coverage
Recommendations: Add more examples, Include visual content, Simplify complex paragraphs
```

---

## Agentes Disponibles

### 1. ContentAnalyzerAgent

**Propósito**: Evalúa la calidad del contenido web

**Parámetros**:
```python
ContentAnalyzerAgent(
    model="openai:gpt-4o-mini",  # Modelo a usar
    verbose=False                 # Mostrar logs
)
```

**Método Principal**:
```python
await agent.analyze(
    url: str,                    # URL a analizar
    storage: DatabaseStorage,    # Instancia de storage
    embedder: EmbeddingGenerator # Instancia de embedder
) -> ContentAnalysis
```

**Output**: `ContentAnalysis`
- `quality_scores`: Scores de calidad (overall, readability, structure, depth, engagement)
- `word_count`: Número de palabras
- `strengths`: Lista de fortalezas
- `weaknesses`: Lista de debilidades
- `recommendations`: Lista de recomendaciones

**Cuándo Usarlo**:
- ✅ Evaluar calidad de artículos existentes
- ✅ Comparar calidad antes/después de ediciones
- ✅ Identificar contenido de baja calidad
- ✅ Priorizar contenido para optimización

---

### 2. SEOAuditorAgent

**Propósito**: Realiza auditorías SEO técnicas

**Parámetros**:
```python
SEOAuditorAgent(
    model="openai:gpt-4o-mini",
    verbose=False
)
```

**Método Principal**:
```python
await agent.audit(
    url: str,
    storage: DatabaseStorage,
    embedder: EmbeddingGenerator
) -> SEOAudit
```

**Output**: `SEOAudit`
- `overall_score`: Score SEO general (0-100)
- `metadata_score`, `structure_score`, `technical_score`: Scores por categoría
- `critical_issues`: Problemas graves
- `warnings`: Problemas moderados
- `info_items`: Oportunidades de mejora
- `has_title`, `has_meta_description`, etc.: Checks booleanos

**Cuándo Usarlo**:
- ✅ Auditorías técnicas de páginas
- ✅ Identificar problemas SEO críticos
- ✅ Verificar metadatos y Open Graph
- ✅ Priorizar fixes técnicos

---

### 3. KeywordExtractorAgent

**Propósito**: Extrae keywords relevantes usando análisis semántico

**Parámetros**:
```python
KeywordExtractorAgent(
    model="openai:gpt-4o-mini",
    verbose=False
)
```

**Método Principal**:
```python
await agent.extract_keywords(
    url: str,
    storage: DatabaseStorage,
    embedder: EmbeddingGenerator
) -> KeywordExtraction
```

**Output**: `KeywordExtraction`
- `primary_keywords`: Top 5 keywords principales
- `secondary_keywords`: Top 10 keywords de soporte
- `long_tail_keywords`: Top 10 frases long-tail
- `semantic_clusters`: Keywords agrupadas por tema
- `keyword_density`: Densidad de keywords principales

**Cuándo Usarlo**:
- ✅ Keyword research para contenido existente
- ✅ Identificar oportunidades de optimización
- ✅ Clustering de contenido por tema
- ✅ Planificación de internal linking

---

### 4. CompetitorAnalysisAgent

**Propósito**: Compara contenido con competidores usando similitud semántica

**Parámetros**:
```python
CompetitorAnalysisAgent(
    model="openai:gpt-4o-mini",
    verbose=False
)
```

**Método Principal**:
```python
await agent.analyze_competitors(
    url: str,                      # Tu URL
    competitor_urls: List[str],    # URLs de competidores (max 5)
    storage: DatabaseStorage,
    embedder: EmbeddingGenerator
) -> CompetitorAnalysis
```

**Output**: `CompetitorAnalysis`
- `competitors`: Lista de comparaciones con cada competidor
  - `similarity_score`: Similitud semántica (0-1)
  - `content_overlap`: % de overlap de contenido
  - `advantages`: Qué haces mejor
  - `disadvantages`: Qué hacen mejor ellos
- `market_position`: 'leader', 'challenger', o 'follower'
- `differentiation_opportunities`: Oportunidades de diferenciación

**Cuándo Usarlo**:
- ✅ Análisis de competencia para nuevos artículos
- ✅ Identificar ventajas competitivas
- ✅ Descubrir gaps vs competidores
- ✅ Estrategia de contenido data-driven

---

### 5. ContentGapAgent

**Propósito**: Identifica oportunidades de contenido que competidores cubren y tú no

**Parámetros**:
```python
ContentGapAgent(
    model="openai:gpt-4o-mini",
    verbose=False
)
```

**Método Principal**:
```python
await agent.analyze_gaps(
    domain: str,                   # Tu dominio
    competitor_domains: List[str], # Dominios competidores (max 3)
    storage: DatabaseStorage,
    embedder: EmbeddingGenerator
) -> ContentGapAnalysis
```

**Output**: `ContentGapAnalysis`
- `total_gaps_found`: Total de gaps identificados
- `high_priority_gaps`: Gaps de alta prioridad
  - `topic`: Tema del gap
  - `opportunity_score`: Score de oportunidad (0-100)
  - `suggested_keywords`: Keywords sugeridas
  - `content_type`: Tipo de contenido (guide, tutorial, comparison)
- `content_strategy`: Estrategia de contenido recomendada
- `quick_wins`: Oportunidades inmediatas

**Cuándo Usarlo**:
- ✅ Planificación de content calendar
- ✅ Identificar temas no cubiertos
- ✅ Priorizar nuevo contenido
- ✅ Content strategy basada en datos

---

## Ejemplos de Uso

### Ejemplo 1: Auditoría Completa de Una Página

```python
import asyncio
from seo_agents import ContentAnalyzerAgent, SEOAuditorAgent, KeywordExtractorAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def full_audit(url: str):
    """Auditoría completa de una página"""

    # Inicializar
    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    print(f"🔍 Analizando: {url}\n")

    # 1. Análisis de Contenido
    print("📝 Analizando calidad de contenido...")
    content_agent = ContentAnalyzerAgent()
    content_result = await content_agent.analyze(url, storage, embedder)

    print(f"   Overall Quality: {content_result.quality_scores.overall_score:.1f}/100")
    print(f"   Readability: {content_result.quality_scores.readability_score:.1f}/100")
    print(f"   Structure: {content_result.quality_scores.structure_score:.1f}/100\n")

    # 2. Auditoría SEO Técnica
    print("🔧 Realizando auditoría SEO técnica...")
    seo_agent = SEOAuditorAgent()
    seo_result = await seo_agent.audit(url, storage, embedder)

    print(f"   SEO Score: {seo_result.overall_score:.1f}/100")
    print(f"   Critical Issues: {len(seo_result.critical_issues)}")
    print(f"   Warnings: {len(seo_result.warnings)}\n")

    if seo_result.critical_issues:
        print("   ⚠️  Issues Críticos:")
        for issue in seo_result.critical_issues[:3]:
            print(f"      - {issue.issue}")

    # 3. Extracción de Keywords
    print("\n🔑 Extrayendo keywords...")
    keyword_agent = KeywordExtractorAgent()
    keyword_result = await keyword_agent.extract_keywords(url, storage, embedder)

    print(f"   Primary Keywords: {len(keyword_result.primary_keywords)}")
    print(f"   Top Keywords:")
    for kw in keyword_result.primary_keywords[:5]:
        print(f"      - {kw.keyword} (relevance: {kw.relevance_score:.2f})")

    # Resumen final
    print("\n" + "="*70)
    print("📊 RESUMEN")
    print("="*70)
    print(f"Content Quality: {content_result.quality_scores.overall_score:.1f}/100")
    print(f"SEO Score: {seo_result.overall_score:.1f}/100")
    print(f"Primary Keywords: {', '.join([k.keyword for k in keyword_result.primary_keywords[:3]])}")

    print("\n✅ Top 3 Recomendaciones:")
    for i, rec in enumerate(content_result.recommendations[:3], 1):
        print(f"   {i}. {rec}")

# Ejecutar
asyncio.run(full_audit('https://tu-sitio.com/articulo'))
```

---

### Ejemplo 2: Análisis de Competencia

```python
import asyncio
from seo_agents_part2 import CompetitorAnalysisAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def competitor_analysis():
    """Compara tu contenido con competidores"""

    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    # Tu URL
    my_url = 'https://mi-sitio.com/guia-seo'

    # URLs de competidores
    competitors = [
        'https://competidor1.com/seo-guide',
        'https://competidor2.com/ultimate-seo',
        'https://competidor3.com/seo-tutorial'
    ]

    # Analizar
    agent = CompetitorAnalysisAgent(verbose=True)
    result = await agent.analyze_competitors(
        url=my_url,
        competitor_urls=competitors,
        storage=storage,
        embedder=embedder
    )

    # Mostrar resultados
    print(f"🎯 Posición en el mercado: {result.market_position.upper()}\n")

    print("📊 Comparación con competidores:\n")
    for comp in result.competitors:
        print(f"   🔗 {comp.competitor_url}")
        print(f"      Similitud: {comp.similarity_score:.2%}")
        print(f"      Content Overlap: {comp.content_overlap:.1f}%")
        print(f"      Word Count Diff: {comp.word_count_diff:+d} palabras")

        print(f"\n      ✅ Ventajas:")
        for adv in comp.advantages[:2]:
            print(f"         - {adv}")

        print(f"\n      ⚠️  Desventajas:")
        for dis in comp.disadvantages[:2]:
            print(f"         - {dis}")
        print()

    print("💡 Oportunidades de diferenciación:")
    for opp in result.differentiation_opportunities:
        print(f"   - {opp}")

asyncio.run(competitor_analysis())
```

---

### Ejemplo 3: Identificar Content Gaps

```python
import asyncio
from seo_agents_part2 import ContentGapAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def find_content_gaps():
    """Encuentra oportunidades de contenido"""

    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    # Analizar gaps
    agent = ContentGapAgent(verbose=True)
    result = await agent.analyze_gaps(
        domain='mi-sitio.com',
        competitor_domains=[
            'competidor1.com',
            'competidor2.com',
            'competidor3.com'
        ],
        storage=storage,
        embedder=embedder
    )

    print(f"🔍 Gaps encontrados: {result.total_gaps_found}\n")

    # High Priority Gaps
    print("🔥 GAPS DE ALTA PRIORIDAD:\n")
    for gap in result.high_priority_gaps:
        print(f"   📌 {gap.topic}")
        print(f"      Opportunity Score: {gap.opportunity_score:.1f}/100")
        print(f"      Priority: {gap.priority.upper()}")
        print(f"      Content Type: {gap.content_type}")
        print(f"      Suggested Keywords: {', '.join(gap.suggested_keywords[:5])}")
        print(f"      Competidores que lo cubren: {len(gap.competitor_coverage)}")
        print()

    # Content Strategy
    print("\n📋 ESTRATEGIA DE CONTENIDO:\n")
    for i, strategy in enumerate(result.content_strategy, 1):
        print(f"   {i}. {strategy}")

    # Quick Wins
    print("\n⚡ QUICK WINS:\n")
    for i, win in enumerate(result.quick_wins, 1):
        print(f"   {i}. {win}")

asyncio.run(find_content_gaps())
```

---

### Ejemplo 4: Análisis Batch de Múltiples URLs

```python
import asyncio
from seo_agents import ContentAnalyzerAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def batch_analysis(urls: list):
    """Analiza múltiples URLs y genera reporte"""

    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()
    agent = ContentAnalyzerAgent()

    results = []

    for url in urls:
        print(f"Analizando: {url}")
        result = await agent.analyze(url, storage, embedder)
        results.append({
            'url': url,
            'score': result.quality_scores.overall_score,
            'word_count': result.word_count,
            'readability': result.quality_scores.readability_score
        })

    # Ordenar por score
    results.sort(key=lambda x: x['score'], reverse=True)

    # Reporte
    print("\n" + "="*70)
    print("📊 REPORTE DE ANÁLISIS BATCH")
    print("="*70)

    for i, r in enumerate(results, 1):
        print(f"\n{i}. {r['url']}")
        print(f"   Score: {r['score']:.1f}/100 | Words: {r['word_count']} | Readability: {r['readability']:.1f}/100")

    # Estadísticas
    avg_score = sum(r['score'] for r in results) / len(results)
    print(f"\n📈 Score Promedio: {avg_score:.1f}/100")

# URLs a analizar
urls = [
    'https://mi-sitio.com/articulo-1',
    'https://mi-sitio.com/articulo-2',
    'https://mi-sitio.com/articulo-3',
]

asyncio.run(batch_analysis(urls))
```

---

## Casos de Uso Avanzados

### Caso 1: Auditoría Automática Semanal

```python
import asyncio
from datetime import datetime
from seo_agents import SEOAuditorAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def weekly_audit():
    """Auditoría semanal automática de todas las páginas"""

    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()
    agent = SEOAuditorAgent()

    # Obtener todas las páginas del sitio
    pages = storage.get_pages_by_domain('mi-sitio.com', limit=100)

    critical_pages = []

    for page in pages:
        url = page['url']
        result = await agent.audit(url, storage, embedder)

        # Identificar páginas con issues críticos
        if len(result.critical_issues) > 0:
            critical_pages.append({
                'url': url,
                'score': result.overall_score,
                'issues': result.critical_issues
            })

    # Generar reporte
    if critical_pages:
        print(f"⚠️  {len(critical_pages)} páginas con issues críticos\n")

        for page in critical_pages:
            print(f"🔴 {page['url']} (Score: {page['score']:.1f}/100)")
            for issue in page['issues']:
                print(f"   - {issue.issue}")
                print(f"     Fix: {issue.recommendation}")
            print()
    else:
        print("✅ No se encontraron issues críticos")

# Ejecutar semanalmente (usar cron/task scheduler)
asyncio.run(weekly_audit())
```

---

### Caso 2: Optimización Basada en Competencia

```python
import asyncio
from seo_agents_part2 import CompetitorAnalysisAgent
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

async def optimize_against_competition(url: str, competitors: list):
    """Genera plan de optimización basado en análisis competitivo"""

    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()
    agent = CompetitorAnalysisAgent()

    result = await agent.analyze_competitors(
        url=url,
        competitor_urls=competitors,
        storage=storage,
        embedder=embedder
    )

    print(f"📊 Plan de Optimización para: {url}\n")
    print(f"Posición actual: {result.market_position.upper()}\n")

    # Análisis de gaps
    all_disadvantages = []
    for comp in result.competitors:
        all_disadvantages.extend(comp.disadvantages)

    # Priorizar mejoras
    print("🎯 Prioridades de Optimización:\n")

    if result.market_position == 'follower':
        print("   OBJETIVO: Alcanzar a los challengers")
        print("   ENFOQUE: Mejoras fundamentales de contenido\n")
    elif result.market_position == 'challenger':
        print("   OBJETIVO: Convertirse en leader")
        print("   ENFOQUE: Diferenciación y profundidad\n")
    else:
        print("   OBJETIVO: Mantener liderazgo")
        print("   ENFOQUE: Innovación y actualización\n")

    print("📋 Acciones Recomendadas:\n")
    for i, rec in enumerate(result.recommendations, 1):
        print(f"   {i}. {rec}")

    print("\n💡 Oportunidades de Diferenciación:\n")
    for opp in result.differentiation_opportunities:
        print(f"   - {opp}")

# Ejecutar
asyncio.run(optimize_against_competition(
    url='https://mi-sitio.com/guia-seo',
    competitors=[
        'https://moz.com/seo-guide',
        'https://ahrefs.com/seo-guide',
        'https://backlinko.com/seo-guide'
    ]
))
```

---

## Interpretación de Resultados

### Content Quality Scores

| Score | Interpretación | Acción |
|-------|----------------|--------|
| 90-100 | Excelente | Mantener y actualizar |
| 75-89 | Bueno | Optimización menor |
| 60-74 | Aceptable | Mejoras recomendadas |
| 40-59 | Bajo | Reescritura parcial |
| 0-39 | Muy bajo | Reescritura completa |

### SEO Audit Scores

| Score | Estado | Prioridad |
|-------|--------|-----------|
| 90-100 | Óptimo | Monitoreo |
| 75-89 | Bueno | Mejora continua |
| 60-74 | Mejorable | Alta |
| 40-59 | Problemático | Urgente |
| 0-39 | Crítico | Inmediata |

### Competitor Similarity

| Similarity | Interpretación |
|------------|----------------|
| 0.9-1.0 | Contenido casi idéntico (posible duplicación) |
| 0.7-0.89 | Alta similitud (competencia directa) |
| 0.5-0.69 | Similitud moderada (mismo nicho) |
| 0.3-0.49 | Baja similitud (competencia indirecta) |
| 0-0.29 | Contenido muy diferente |

### Opportunity Score (Content Gaps)

| Score | Prioridad | Acción |
|-------|-----------|--------|
| 90-100 | Crítica | Crear inmediatamente |
| 75-89 | Alta | Planificar para este mes |
| 60-74 | Media | Incluir en roadmap |
| 40-59 | Baja | Considerar a futuro |
| 0-39 | Muy baja | Opcional |

---

## Best Practices

### 1. Gestión de Costos de API

```python
# ✅ BUENO: Analizar en batch
urls = get_urls_to_analyze()
for url in urls:
    await agent.analyze(url, storage, embedder)
    await asyncio.sleep(1)  # Rate limiting

# ❌ MALO: Analizar todo el sitio sin control
for url in all_urls:  # Miles de URLs
    await agent.analyze(url, storage, embedder)  # $$$$
```

**Recomendaciones**:
- Limita análisis a páginas estratégicas
- Usa batch processing con delays
- Cachea resultados para no re-analizar
- Monitorea costos en OpenAI dashboard

### 2. Manejo de Errores

```python
async def safe_analysis(url: str):
    try:
        result = await agent.analyze(url, storage, embedder)
        return result
    except Exception as e:
        print(f"Error analizando {url}: {e}")
        return None

# Analizar múltiples URLs con error handling
results = []
for url in urls:
    result = await safe_analysis(url)
    if result:
        results.append(result)
```

### 3. Logging y Debugging

```python
# Activar verbose para debugging
agent = ContentAnalyzerAgent(verbose=True)

# Logs mostrarán:
# - Llamadas al LLM
# - Tokens usados
# - Tiempo de ejecución
# - Errores detallados
```

### 4. Caching de Resultados

```python
import json
from datetime import datetime

async def analyze_with_cache(url: str):
    cache_file = f"cache/{url.replace('/', '_')}.json"

    # Verificar cache
    if os.path.exists(cache_file):
        with open(cache_file) as f:
            cached = json.load(f)
            # Si cache es reciente (< 7 días), usar
            if (datetime.now() - datetime.fromisoformat(cached['timestamp'])).days < 7:
                return cached['result']

    # No hay cache, analizar
    result = await agent.analyze(url, storage, embedder)

    # Guardar en cache
    with open(cache_file, 'w') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'result': result.model_dump()
        }, f)

    return result
```

---

## Troubleshooting

### Error: "OPENAI_API_KEY not found"

**Problema**: No está configurada la API key

**Solución**:
```bash
# Windows
set OPENAI_API_KEY=sk-proj-...

# Linux/Mac
export OPENAI_API_KEY=sk-proj-...

# Verificar
echo %OPENAI_API_KEY%  # Windows
echo $OPENAI_API_KEY   # Linux/Mac
```

---

### Error: "Page not found in database"

**Problema**: La URL no existe en la base de datos

**Solución**:
```python
# Verificar que la página está scrapeada
page = storage.get_page_by_url(url)
if not page:
    print(f"URL no encontrada: {url}")
    print("Ejecuta el scraper primero para obtener el contenido")
```

---

### Error: "Rate limit exceeded"

**Problema**: Demasiadas llamadas a la API de OpenAI

**Solución**:
```python
import asyncio

# Agregar delays entre llamadas
for url in urls:
    result = await agent.analyze(url, storage, embedder)
    await asyncio.sleep(2)  # Esperar 2 segundos entre llamadas
```

---

### Warning: "No embeddings found for page"

**Problema**: La página no tiene embeddings generados

**Solución**:
```python
# Regenerar embeddings
from embedding_generator import EmbeddingGenerator

embedder = EmbeddingGenerator()
# Ejecutar el proceso de embedding para esa página
```

---

### Performance: Análisis Lento

**Problema**: Los análisis tardan mucho

**Solución**:
1. Usar modelo más rápido: `gpt-4o-mini` en lugar de `gpt-4`
2. Reducir contexto enviado al LLM
3. Analizar en paralelo (con cuidado de rate limits):

```python
import asyncio

async def parallel_analysis(urls: list):
    tasks = []
    for url in urls[:5]:  # Max 5 en paralelo
        task = agent.analyze(url, storage, embedder)
        tasks.append(task)

    results = await asyncio.gather(*tasks)
    return results
```

---

## FAQ

### ¿Cuánto cuesta usar el sistema?

**Costo por análisis** (usando gpt-4o-mini):
- ContentAnalyzerAgent: ~$0.002-0.005
- SEOAuditorAgent: ~$0.001-0.003
- KeywordExtractorAgent: ~$0.003-0.006
- CompetitorAnalysisAgent: ~$0.004-0.008
- ContentGapAgent: ~$0.005-0.010

**Estimación**: ~$0.02-0.04 por auditoría completa de una página

### ¿Puedo usar otros modelos LLM?

Sí, Pydantic AI soporta múltiples proveedores:

```python
# OpenAI
agent = ContentAnalyzerAgent(model="openai:gpt-4o-mini")

# Anthropic Claude
agent = ContentAnalyzerAgent(model="anthropic:claude-3-5-sonnet-20241022")

# Google Gemini
agent = ContentAnalyzerAgent(model="google:gemini-1.5-flash")

# Groq (rápido y gratuito)
agent = ContentAnalyzerAgent(model="groq:llama-3.3-70b-versatile")
```

### ¿Los resultados son determinísticos?

No completamente. Los LLMs tienen cierta variabilidad en sus respuestas, pero:
- Los scores tienden a ser consistentes (±5 puntos)
- Las recomendaciones pueden variar en redacción pero no en contenido
- Para análisis críticos, ejecuta 2-3 veces y promedia

### ¿Puedo analizar sitios que no he scrapeado?

No directamente. El sistema requiere que:
1. Las páginas estén en la base de datos (tabla `pages`)
2. Tengan embeddings generados (tabla `embeddings`)

Primero ejecuta el scraper y genera embeddings.

### ¿Cómo escalo a miles de páginas?

**Estrategia recomendada**:

1. **Priorizar**: Analiza primero páginas importantes (tráfico alto, conversión)
2. **Batch processing**: Procesa en lotes de 50-100 páginas
3. **Queue system**: Implementa cola de tareas (Celery, RQ)
4. **Caching**: Guarda resultados y re-analiza solo si hay cambios
5. **Incremental**: Analiza nuevas páginas y re-analiza antiguas cada X días

### ¿Los agentes funcionan en español?

Sí, perfectamente. Los embeddings usan modelos en español y los LLMs (GPT-4, Claude) son multilingües. Los prompts ya están en español.

---

## Recursos Adicionales

### Documentación Técnica
- `SEO_AGENTS_REVIEW.md` - Review técnico completo
- `SEO_AGENTS_TESTING.md` - Guía de testing
- `CLAUDE.md` - Documentación del proyecto

### Archivos de Código
- `seo_agents.py` - Agentes 1-3
- `seo_agents_part2.py` - Agentes 4-5
- `database_storage.py` - Métodos helper
- `test_seo_agents.py` - Suite de tests

### Scripts Útiles
- `verify_seo_agents.py` - Verificación del sistema
- `test_seo_agents.py` - Tests unitarios

---

## Conclusión

El **Sistema de Agentes SEO** automatiza análisis complejos que normalmente requerirían:
- ✅ Horas de trabajo manual
- ✅ Múltiples herramientas costosas
- ✅ Experiencia técnica en SEO

Con esta guía, puedes:
- ✅ Realizar auditorías completas en minutos
- ✅ Analizar competencia con datos semánticos
- ✅ Identificar oportunidades de contenido
- ✅ Tomar decisiones basadas en datos

**¡Empieza a optimizar tu SEO con IA!**

---

**Última actualización**: 2025-01-19
**Versión**: 1.0
**Autor**: Sistema de Agentes SEO con Pydantic AI
