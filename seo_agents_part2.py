"""
Sistema de Agentes SEO - Parte 2
CompetitorAnalysisAgent y ContentGapAgent
"""
import sys
import os

if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import List, Dict, Any
from pydantic_ai import Agent, RunContext
from seo_agents import (
    SEOAgentContext, CompetitorAnalysis, CompetitorComparison,
    ContentGapAnalysis, ContentGap
)
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator
import numpy as np


# ============================================================================
# AGENTE 4: COMPETITOR ANALYSIS
# ============================================================================

class CompetitorAnalysisAgent:
    """
    Agente que compara contenido con competidores usando embeddings
    - Similitud semántica
    - Content overlap
    - Diferencias en métricas
    - Ventajas/desventajas
    """

    def __init__(self, model: str = "openai:gpt-4o-mini", verbose: bool = False):
        self.verbose = verbose
        self.agent = Agent(
            model,
            output_type=CompetitorAnalysis,
            system_prompt="""Eres un experto en análisis competitivo y estrategia de contenido SEO.

Compara el contenido de una página con sus competidores y analiza:
1. Similitud semántica (qué tan similar es el contenido)
2. Content overlap (qué porcentaje de topics están cubiertos)
3. Diferencias en métricas (word count, keywords, estructura)
4. Ventajas competitivas (qué hacemos mejor)
5. Desventajas (qué hacen mejor los competidores)

Determina la posición en el mercado (leader, challenger, follower) y da recomendaciones estratégicas."""
        )

        @self.agent.tool
        async def compare_pages_semantically(
            ctx: RunContext[SEOAgentContext],
            url: str,
            competitor_urls: List[str]
        ) -> Dict[str, Any]:
            """Compara página con competidores usando similitud semántica"""
            storage = ctx.deps.storage
            embedder = ctx.deps.embedder

            # Obtener página principal
            main_page = storage.get_page_by_url(url)
            if not main_page:
                return {"error": f"Página principal no encontrada: {url}"}

            # Obtener centroid de la página principal
            main_centroid = storage.get_page_centroid(main_page['id'])
            if not main_centroid:
                return {"error": "No se encontró centroid para la página principal"}

            main_centroid_vector = np.array(main_centroid['centroid_embedding'])

            comparisons = []
            for comp_url in competitor_urls[:5]:  # Max 5 competidores
                comp_page = storage.get_page_by_url(comp_url)
                if not comp_page:
                    continue

                comp_centroid = storage.get_page_centroid(comp_page['id'])
                if not comp_centroid:
                    continue

                comp_centroid_vector = np.array(comp_centroid['centroid_embedding'])

                # Calcular similitud coseno
                similarity = np.dot(main_centroid_vector, comp_centroid_vector) / (
                    np.linalg.norm(main_centroid_vector) * np.linalg.norm(comp_centroid_vector)
                )

                comparisons.append({
                    "competitor_url": comp_url,
                    "similarity_score": float(similarity),
                    "main_word_count": main_page.get('word_count', 0),
                    "competitor_word_count": comp_page.get('word_count', 0),
                    "word_count_diff": main_page.get('word_count', 0) - comp_page.get('word_count', 0),
                    "main_title": main_page.get('title', ''),
                    "competitor_title": comp_page.get('title', ''),
                    "main_has_meta_desc": bool(main_page.get('meta_description')),
                    "competitor_has_meta_desc": bool(comp_page.get('meta_description'))
                })

            return {
                "url": url,
                "main_page_word_count": main_page.get('word_count', 0),
                "comparisons": comparisons
            }

    async def analyze_competitors(
        self,
        url: str,
        competitor_urls: List[str],
        storage: DatabaseStorage,
        embedder: EmbeddingGenerator
    ) -> CompetitorAnalysis:
        """Analiza competidores de una URL"""
        context = SEOAgentContext(storage=storage, embedder=embedder, verbose=self.verbose)

        prompt = f"""Analiza la competencia de la URL: {url}

Competidores a analizar: {', '.join(competitor_urls)}

Usa la herramienta compare_pages_semantically para obtener datos de comparación.

Para cada competidor, evalúa:
1. SIMILITUD SEMÁNTICA (0-1):
   - Alta (>0.8): Contenido muy similar, directa competencia
   - Media (0.5-0.8): Overlap parcial de topics
   - Baja (<0.5): Contenido diferente, competencia indirecta

2. CONTENT OVERLAP (%):
   - Estima qué % de topics del competidor cubrimos

3. DIFERENCIAS EN MÉTRICAS:
   - Word count (más largo = más comprehensivo)
   - Calidad de metadatos (title, description)

4. VENTAJAS SOBRE COMPETIDOR:
   - Qué hacemos mejor (más completo, mejor estructura, etc.)

5. DESVENTAJAS:
   - Qué hace mejor el competidor

MARKET POSITION:
- Leader: Mejor contenido que la mayoría, referencia en el topic
- Challenger: Contenido competitivo, algunas ventajas
- Follower: Contenido por debajo del promedio, necesita mejoras

Da recomendaciones estratégicas para mejorar posición competitiva."""

        result = await self.agent.run(prompt, deps=context)
        return result.output


# ============================================================================
# AGENTE 5: CONTENT GAP ANALYSIS
# ============================================================================

class ContentGapAgent:
    """
    Agente que identifica gaps de contenido vs competencia
    - Topics no cubiertos
    - Keywords de competidores que no tenemos
    - Oportunidades de nuevo contenido
    """

    def __init__(self, model: str = "openai:gpt-4o-mini", verbose: bool = False):
        self.verbose = verbose
        self.agent = Agent(
            model,
            output_type=ContentGapAnalysis,
            system_prompt="""Eres un experto en content strategy y gap analysis para SEO.

Identifica oportunidades de contenido que no están siendo cubiertas:
1. Topics que competidores cubren y nosotros no
2. Keywords con potencial que no estamos usando
3. Tipos de contenido (guides, tutorials, comparisons) que faltan
4. Content depth gaps (topics superficiales que necesitan más detalle)

Prioriza gaps por:
- Opportunity score (potencial de tráfico/conversión)
- Dificultad de implementación
- Relevancia estratégica

Da recomendaciones accionables para content strategy."""
        )

        @self.agent.tool
        async def find_content_gaps(
            ctx: RunContext[SEOAgentContext],
            domain: str,
            competitor_domains: List[str]
        ) -> Dict[str, Any]:
            """Busca gaps de contenido comparando con competidores"""
            storage = ctx.deps.storage

            # Obtener URLs de nuestro dominio
            our_pages = storage.get_pages_by_domain(domain, limit=100)
            our_urls = [p['url'] for p in our_pages]
            our_topics = set()

            # Extraer topics de nuestro contenido (basado en titles y H1s)
            for page in our_pages:
                title = page.get('title', '').lower()
                h1 = page.get('h1', '').lower()
                if title:
                    our_topics.update(title.split())
                if h1:
                    our_topics.update(h1.split())

            # Buscar páginas de competidores
            competitor_pages = []
            competitor_topics = set()

            for comp_domain in competitor_domains[:3]:  # Max 3 dominios
                comp_pages = storage.get_pages_by_domain(comp_domain, limit=50)
                competitor_pages.extend(comp_pages)

                for page in comp_pages:
                    title = page.get('title', '').lower()
                    h1 = page.get('h1', '').lower()
                    if title:
                        competitor_topics.update(title.split())
                    if h1:
                        competitor_topics.update(h1.split())

            # Identificar topics que competidores tienen y nosotros no
            gap_topics = competitor_topics - our_topics

            # Agrupar páginas de competidores por topic similarity
            gaps_by_topic = {}
            for page in competitor_pages:
                title = page.get('title', '')
                for gap_topic in list(gap_topics)[:20]:  # Top 20 gaps
                    if gap_topic in title.lower():
                        if gap_topic not in gaps_by_topic:
                            gaps_by_topic[gap_topic] = []
                        gaps_by_topic[gap_topic].append(page['url'])

            return {
                "domain": domain,
                "our_page_count": len(our_pages),
                "competitor_page_count": len(competitor_pages),
                "our_topics_count": len(our_topics),
                "competitor_topics_count": len(competitor_topics),
                "gap_topics": list(gap_topics)[:30],  # Top 30
                "gaps_by_topic": gaps_by_topic
            }

    async def analyze_gaps(
        self,
        domain: str,
        competitor_domains: List[str],
        storage: DatabaseStorage,
        embedder: EmbeddingGenerator
    ) -> ContentGapAnalysis:
        """Analiza gaps de contenido de un dominio"""
        context = SEOAgentContext(storage=storage, embedder=embedder, verbose=self.verbose)

        prompt = f"""Identifica content gaps para el dominio: {domain}

Competidores: {', '.join(competitor_domains)}

Usa la herramienta find_content_gaps para comparar nuestro contenido con competidores.

Analiza:
1. TOPIC GAPS:
   - Topics que competidores cubren y nosotros no
   - Agrupa por temas relacionados

2. PRIORITY:
   - HIGH: Topics con múltiples competidores cubriéndolos (alta demanda)
   - MEDIUM: Topics cubiertos por algunos competidores
   - LOW: Topics únicos de un solo competidor

3. OPPORTUNITY SCORE (0-100):
   - Basado en: # competidores que lo cubren, relevancia al dominio, potencial de tráfico

4. CONTENT TYPE:
   - ¿Qué tipo de contenido falta?
   - guide: Guías completas
   - tutorial: Tutoriales paso a paso
   - comparison: Comparaciones de productos/servicios
   - review: Reviews y evaluaciones
   - listicle: Listas (top 10, etc.)

5. SUGGESTED KEYWORDS:
   - Keywords relacionadas al gap topic

CONTENT STRATEGY:
- Estrategia general para llenar gaps
- Priorización de topics
- Tipo de contenido por crear

QUICK WINS:
- Oportunidades que se pueden capitalizar rápido
- Contenido existente que se puede expandir
- Topics de baja competencia pero alto potencial"""

        result = await self.agent.run(prompt, deps=context)
        return result.output
