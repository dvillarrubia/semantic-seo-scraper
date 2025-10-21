"""
Sistema de reranking para búsqueda semántica
Mejora la precisión usando cross-encoders después de la búsqueda vectorial inicial
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import List, Dict, Optional
from functools import lru_cache
from sentence_transformers import CrossEncoder
import numpy as np
from dataclasses import dataclass


@dataclass
class RerankResult:
    """Resultado de reranking con scores detallados"""
    candidate: dict
    rerank_score: float
    vector_similarity: float
    cross_encoder_score: float
    seo_score: float


class SemanticReranker:
    """
    Reordena resultados de búsqueda vectorial usando cross-encoder

    Proceso:
    1. Búsqueda vectorial inicial → Top N candidatos
    2. Cross-encoder evalúa cada par (query, document)
    3. Combina scores: vector_sim + cross_encoder + metadata
    4. Reordena por score híbrido → Top K finales
    """

    def __init__(
        self,
        model_name: str = "cross-encoder/ms-marco-MiniLM-L-12-v2",
        verbose: bool = False
    ):
        """
        Inicializa reranker con cross-encoder

        Args:
            model_name: Modelo de cross-encoder para reranking
                Opciones:
                - cross-encoder/ms-marco-MiniLM-L-6-v2 (rápido)
                - cross-encoder/ms-marco-MiniLM-L-12-v2 (balanceado, default)
                - cross-encoder/ms-marco-TinyBERT-L-6 (muy rápido)
            verbose: Modo verbose para debugging
        """
        self.verbose = verbose

        if self.verbose:
            print(f"📥 Cargando cross-encoder: {model_name}")

        self.cross_encoder = CrossEncoder(model_name)
        self.model_name = model_name

        if self.verbose:
            print(f"✅ Cross-encoder cargado")

    def rerank(
        self,
        query: str,
        candidates: List[dict],
        top_k: int = 10,
        hybrid_weights: Optional[Dict[str, float]] = None,
        min_rerank_score: float = 0.0
    ) -> List[RerankResult]:
        """
        Reordena candidatos por relevancia usando cross-encoder

        Args:
            query: Query del usuario
            candidates: Lista de candidatos con campos:
                - 'text' o 'content': Texto del documento
                - 'similarity': Score de vector similarity (0-1)
                - 'seo_score': Score SEO opcional (0-100)
                - Otros campos se preservan
            top_k: Número de resultados finales a retornar
            hybrid_weights: Pesos para scoring híbrido
                {
                    'vector_similarity': 0.4,  # Peso del embedding similarity
                    'cross_encoder': 0.5,      # Peso del cross-encoder
                    'seo_score': 0.1          # Peso del SEO score
                }
            min_rerank_score: Score mínimo para incluir en resultados

        Returns:
            Lista de RerankResult ordenada por rerank_score descendente
        """
        if not candidates:
            return []

        # Pesos por defecto si no se especifican
        if hybrid_weights is None:
            hybrid_weights = {
                'vector_similarity': 0.4,
                'cross_encoder': 0.5,
                'seo_score': 0.1
            }

        if self.verbose:
            print(f"\n🔄 Reranking {len(candidates)} candidatos...")
            print(f"   Pesos: {hybrid_weights}")

        # Extraer texto de candidatos
        texts = []
        for candidate in candidates:
            # Intentar varios campos posibles para el texto
            text = candidate.get('text') or candidate.get('content') or \
                   candidate.get('chunk_text') or candidate.get('title', '')
            texts.append(text)

        # Preparar pares query-document para cross-encoder
        pairs = [[query, text] for text in texts]

        # Obtener scores del cross-encoder (batch processing)
        if self.verbose:
            print(f"   📊 Evaluando con cross-encoder...")

        ce_scores = self.cross_encoder.predict(pairs, show_progress_bar=self.verbose)

        # Calcular scores híbridos
        results = []
        for i, candidate in enumerate(candidates):
            # Normalizar scores a rango 0-1
            vector_sim = candidate.get('similarity', 0.0)
            ce_score = float(ce_scores[i])
            seo_score = candidate.get('seo_score', 70.0) / 100.0  # Normalizar 0-100 a 0-1

            # Clip CE score a rango razonable (puede ser negativo)
            ce_score = max(0.0, min(1.0, (ce_score + 1) / 2))  # -1,1 → 0,1

            # Score híbrido ponderado
            hybrid_score = (
                vector_sim * hybrid_weights.get('vector_similarity', 0.4) +
                ce_score * hybrid_weights.get('cross_encoder', 0.5) +
                seo_score * hybrid_weights.get('seo_score', 0.1)
            )

            # Filtrar por score mínimo
            if hybrid_score < min_rerank_score:
                continue

            result = RerankResult(
                candidate=candidate,
                rerank_score=hybrid_score,
                vector_similarity=vector_sim,
                cross_encoder_score=ce_score,
                seo_score=seo_score
            )
            results.append(result)

        # Ordenar por rerank_score descendente
        results.sort(key=lambda x: x.rerank_score, reverse=True)

        if self.verbose:
            print(f"   ✅ Reranking completo: {len(results)} resultados")
            if results:
                print(f"   📈 Mejor score: {results[0].rerank_score:.4f}")
                print(f"      Vector: {results[0].vector_similarity:.4f}, "
                      f"CE: {results[0].cross_encoder_score:.4f}, "
                      f"SEO: {results[0].seo_score:.4f}")

        return results[:top_k]

    @lru_cache(maxsize=1000)
    def _cached_cross_encoder_score(self, query: str, text: str) -> float:
        """
        Versión cacheada del cross-encoder para queries frecuentes

        Args:
            query: Query del usuario
            text: Texto del documento

        Returns:
            Score del cross-encoder
        """
        score = self.cross_encoder.predict([[query, text]])[0]
        return float(score)

    def rerank_with_cache(
        self,
        query: str,
        candidates: List[dict],
        top_k: int = 10,
        hybrid_weights: Optional[Dict[str, float]] = None
    ) -> List[RerankResult]:
        """
        Versión optimizada de rerank que usa cache para queries repetidas

        Útil cuando muchas queries son similares o repetidas.
        Trade-off: Usa más memoria pero es más rápido.

        Args:
            (Mismos que rerank())

        Returns:
            Lista de RerankResult ordenada
        """
        if not candidates:
            return []

        if hybrid_weights is None:
            hybrid_weights = {
                'vector_similarity': 0.4,
                'cross_encoder': 0.5,
                'seo_score': 0.1
            }

        results = []
        for candidate in candidates:
            text = candidate.get('text') or candidate.get('content') or \
                   candidate.get('chunk_text') or candidate.get('title', '')

            # Usar versión cacheada
            ce_score = self._cached_cross_encoder_score(query, text[:512])  # Truncar para cache
            ce_score = max(0.0, min(1.0, (ce_score + 1) / 2))

            vector_sim = candidate.get('similarity', 0.0)
            seo_score = candidate.get('seo_score', 70.0) / 100.0

            hybrid_score = (
                vector_sim * hybrid_weights.get('vector_similarity', 0.4) +
                ce_score * hybrid_weights.get('cross_encoder', 0.5) +
                seo_score * hybrid_weights.get('seo_score', 0.1)
            )

            result = RerankResult(
                candidate=candidate,
                rerank_score=hybrid_score,
                vector_similarity=vector_sim,
                cross_encoder_score=ce_score,
                seo_score=seo_score
            )
            results.append(result)

        results.sort(key=lambda x: x.rerank_score, reverse=True)
        return results[:top_k]

    def get_cache_info(self) -> dict:
        """
        Obtiene estadísticas del cache de cross-encoder

        Returns:
            Dict con hits, misses, size, maxsize
        """
        info = self._cached_cross_encoder_score.cache_info()
        return {
            'hits': info.hits,
            'misses': info.misses,
            'size': info.currsize,
            'maxsize': info.maxsize,
            'hit_rate': info.hits / (info.hits + info.misses) if (info.hits + info.misses) > 0 else 0
        }

    def clear_cache(self):
        """Limpia el cache del cross-encoder"""
        self._cached_cross_encoder_score.cache_clear()


def compare_ranking_strategies(
    query: str,
    candidates: List[dict],
    reranker: SemanticReranker
) -> Dict[str, List]:
    """
    Compara diferentes estrategias de ranking para análisis

    Args:
        query: Query del usuario
        candidates: Lista de candidatos
        reranker: Instancia de SemanticReranker

    Returns:
        Dict con rankings de diferentes estrategias:
        - 'vector_only': Ordenado solo por vector similarity
        - 'cross_encoder_only': Ordenado solo por cross-encoder
        - 'hybrid': Ordenado por score híbrido (recomendado)
    """
    # Strategy 1: Solo vector similarity
    vector_only = sorted(candidates, key=lambda x: x.get('similarity', 0), reverse=True)

    # Strategy 2: Solo cross-encoder
    texts = [c.get('text') or c.get('content', '') for c in candidates]
    pairs = [[query, text] for text in texts]
    ce_scores = reranker.cross_encoder.predict(pairs)

    ce_only = []
    for i, candidate in enumerate(candidates):
        ce_only.append({
            **candidate,
            'ce_score': float(ce_scores[i])
        })
    ce_only.sort(key=lambda x: x['ce_score'], reverse=True)

    # Strategy 3: Híbrido (rerank completo)
    hybrid = reranker.rerank(query, candidates, top_k=len(candidates))

    return {
        'vector_only': vector_only,
        'cross_encoder_only': ce_only,
        'hybrid': [r.candidate for r in hybrid]
    }


async def main():
    """Función de prueba del reranker"""
    print("=" * 60)
    print("Prueba del Sistema de Reranking")
    print("=" * 60)

    # Inicializar reranker
    reranker = SemanticReranker(verbose=True)

    # Candidatos de ejemplo
    # Simulamos resultados de una búsqueda vectorial
    query = "cómo optimizar SEO técnico en WordPress"

    candidates = [
        {
            'url': 'https://example.com/seo-wordpress',
            'title': 'Guía completa de SEO para WordPress',
            'text': 'WordPress es una excelente plataforma para SEO. Incluye optimización técnica, plugins como Yoast, velocidad de carga y estructura de URLs.',
            'similarity': 0.82,
            'seo_score': 85.0
        },
        {
            'url': 'https://example.com/wordpress-plugins',
            'title': 'Los mejores plugins de WordPress',
            'text': 'Lista de plugins esenciales para WordPress: contacto, seguridad, backup, y optimización de imágenes.',
            'similarity': 0.75,
            'seo_score': 70.0
        },
        {
            'url': 'https://example.com/seo-tecnico',
            'title': 'SEO Técnico: Guía Completa 2025',
            'text': 'Optimización técnica SEO: crawlability, indexabilidad, Core Web Vitals, structured data, sitemaps XML y robots.txt.',
            'similarity': 0.88,
            'seo_score': 95.0
        },
        {
            'url': 'https://example.com/wordpress-hosting',
            'title': 'Mejor hosting para WordPress',
            'text': 'Comparativa de hosting: velocidad, uptime, soporte y precios. Incluye VPS y hosting compartido.',
            'similarity': 0.65,
            'seo_score': 60.0
        }
    ]

    print(f"\n📝 Query: {query}")
    print(f"📊 Candidatos iniciales: {len(candidates)}")

    # Ordenamiento solo por vector similarity (baseline)
    print("\n" + "=" * 60)
    print("BASELINE: Ordenamiento por Vector Similarity")
    print("=" * 60)
    baseline = sorted(candidates, key=lambda x: x['similarity'], reverse=True)
    for i, c in enumerate(baseline[:3], 1):
        print(f"{i}. [{c['similarity']:.3f}] {c['title']}")

    # Reranking con cross-encoder
    print("\n" + "=" * 60)
    print("RERANKING: Con Cross-Encoder (Híbrido)")
    print("=" * 60)

    results = reranker.rerank(
        query=query,
        candidates=candidates,
        top_k=3,
        hybrid_weights={
            'vector_similarity': 0.3,
            'cross_encoder': 0.6,
            'seo_score': 0.1
        }
    )

    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result.candidate['title']}")
        print(f"   Rerank Score: {result.rerank_score:.4f}")
        print(f"   - Vector Sim:  {result.vector_similarity:.4f}")
        print(f"   - Cross-Enc:   {result.cross_encoder_score:.4f}")
        print(f"   - SEO Score:   {result.seo_score:.4f}")

    # Comparación de estrategias
    print("\n" + "=" * 60)
    print("COMPARACIÓN DE ESTRATEGIAS")
    print("=" * 60)

    comparison = compare_ranking_strategies(query, candidates, reranker)

    print("\nTop 3 por cada estrategia:")
    print("\n1️⃣  Vector Only:")
    for i, c in enumerate(comparison['vector_only'][:3], 1):
        print(f"   {i}. {c['title']}")

    print("\n2️⃣  Cross-Encoder Only:")
    for i, c in enumerate(comparison['cross_encoder_only'][:3], 1):
        print(f"   {i}. {c['title']}")

    print("\n3️⃣  Hybrid (Recomendado):")
    for i, c in enumerate(comparison['hybrid'][:3], 1):
        print(f"   {i}. {c['title']}")

    # Stats de cache
    print("\n" + "=" * 60)
    print("📊 Cache Stats")
    print("=" * 60)
    cache_info = reranker.get_cache_info()
    print(f"Hits: {cache_info['hits']}, Misses: {cache_info['misses']}")
    print(f"Hit Rate: {cache_info['hit_rate']:.2%}")
    print(f"Cache Size: {cache_info['size']}/{cache_info['maxsize']}")

    print("\n" + "=" * 60)
    print("✅ Prueba completada")
    print("=" * 60)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
