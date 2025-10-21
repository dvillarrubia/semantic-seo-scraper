"""
Benchmark de performance del sistema de reranking
Mide tiempos de ejecución y compara estrategias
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
from statistics import mean, stdev
from database_storage import DatabaseStorage


# Queries de prueba variadas
TEST_QUERIES = [
    "SEO técnico",
    "optimización de velocidad de carga",
    "mejores prácticas de desarrollo web",
    "cómo mejorar el posicionamiento en Google",
    "estructura de URLs optimizada para SEO",
    "Core Web Vitals y métricas de rendimiento",
    "marketing digital y redes sociales",
    "análisis de datos y métricas",
]


async def benchmark_vector_only(queries: list, limit: int = 10):
    """
    Benchmark de búsqueda solo con vectores (baseline)
    """
    storage = DatabaseStorage(verbose=False, enable_reranking=False)
    times = []

    print("\n🔍 Benchmark: Vector-Only Search")
    print(f"   Queries: {len(queries)}, Limit: {limit}")

    for i, query in enumerate(queries, 1):
        start = time.time()
        results = storage.search_similar_pages(
            query_text=query,
            similarity_threshold=0.0,
            limit=limit
        )
        elapsed = time.time() - start
        times.append(elapsed)

        print(f"   {i}/{len(queries)}: {elapsed:.3f}s ({len(results)} resultados)")

    avg_time = mean(times)
    std_time = stdev(times) if len(times) > 1 else 0

    print(f"\n   ⏱️  Promedio: {avg_time:.3f}s ± {std_time:.3f}s")
    print(f"   📊 Min: {min(times):.3f}s, Max: {max(times):.3f}s")

    return {
        'strategy': 'vector_only',
        'times': times,
        'avg': avg_time,
        'std': std_time,
        'min': min(times),
        'max': max(times)
    }


async def benchmark_with_reranking(queries: list, limit: int = 10, candidates: int = 50):
    """
    Benchmark de búsqueda con reranking
    """
    storage = DatabaseStorage(verbose=False, enable_reranking=True)
    times = []

    print(f"\n🔄 Benchmark: Reranked Search (top {candidates} → top {limit})")
    print(f"   Queries: {len(queries)}, Limit: {limit}")

    for i, query in enumerate(queries, 1):
        start = time.time()
        results = storage.search_similar_pages(
            query_text=query,
            similarity_threshold=0.0,
            limit=limit,
            use_reranking=True,
            rerank_candidates=candidates
        )
        elapsed = time.time() - start
        times.append(elapsed)

        print(f"   {i}/{len(queries)}: {elapsed:.3f}s ({len(results)} resultados)")

    avg_time = mean(times)
    std_time = stdev(times) if len(times) > 1 else 0

    print(f"\n   ⏱️  Promedio: {avg_time:.3f}s ± {std_time:.3f}s")
    print(f"   📊 Min: {min(times):.3f}s, Max: {max(times):.3f}s")

    return {
        'strategy': 'reranked',
        'times': times,
        'avg': avg_time,
        'std': std_time,
        'min': min(times),
        'max': max(times),
        'candidates': candidates
    }


async def benchmark_scalability():
    """
    Test de escalabilidad: cómo varía el tiempo con diferentes números de candidatos
    """
    print("\n📈 Benchmark: Escalabilidad del Reranking")
    print("   Variando número de candidatos...")

    query = "mejores prácticas de SEO técnico"
    candidate_counts = [10, 20, 50, 100, 200]
    results = []

    storage = DatabaseStorage(verbose=False, enable_reranking=True)

    for candidates in candidate_counts:
        times = []
        for _ in range(3):  # 3 repeticiones por cada count
            start = time.time()
            _ = storage.search_similar_pages(
                query_text=query,
                similarity_threshold=0.0,
                limit=10,
                use_reranking=True,
                rerank_candidates=candidates
            )
            elapsed = time.time() - start
            times.append(elapsed)

        avg_time = mean(times)
        results.append({
            'candidates': candidates,
            'avg_time': avg_time,
            'times': times
        })

        print(f"   {candidates} candidatos: {avg_time:.3f}s")

    return results


async def benchmark_chunks():
    """
    Benchmark de búsqueda de chunks con y sin reranking
    """
    print("\n🔍 Benchmark: Chunk Search")

    query = "optimización de velocidad y Core Web Vitals"
    iterations = 5

    # Sin reranking
    storage_baseline = DatabaseStorage(verbose=False, enable_reranking=False)
    times_baseline = []

    print(f"\n   Vector-Only Chunks:")
    for i in range(iterations):
        start = time.time()
        results = storage_baseline.search_similar_chunks(
            query_text=query,
            similarity_threshold=0.0,
            limit=20
        )
        elapsed = time.time() - start
        times_baseline.append(elapsed)
        print(f"   {i+1}/{iterations}: {elapsed:.3f}s ({len(results)} resultados)")

    avg_baseline = mean(times_baseline)

    # Con reranking
    storage_rerank = DatabaseStorage(verbose=False, enable_reranking=True)
    times_rerank = []

    print(f"\n   Reranked Chunks:")
    for i in range(iterations):
        start = time.time()
        results = storage_rerank.search_similar_chunks(
            query_text=query,
            similarity_threshold=0.0,
            limit=20,
            use_reranking=True,
            rerank_candidates=50
        )
        elapsed = time.time() - start
        times_rerank.append(elapsed)
        print(f"   {i+1}/{iterations}: {elapsed:.3f}s ({len(results)} resultados)")

    avg_rerank = mean(times_rerank)

    print(f"\n   📊 Vector-Only: {avg_baseline:.3f}s")
    print(f"   📊 Reranked: {avg_rerank:.3f}s")
    print(f"   📊 Overhead: {(avg_rerank - avg_baseline):.3f}s ({((avg_rerank/avg_baseline - 1) * 100):.1f}%)")

    return {
        'baseline': {'avg': avg_baseline, 'times': times_baseline},
        'reranked': {'avg': avg_rerank, 'times': times_rerank}
    }


def print_summary(vector_results, rerank_results):
    """
    Imprime un resumen comparativo de los benchmarks
    """
    print("\n" + "=" * 80)
    print("📊 RESUMEN DE BENCHMARKS")
    print("=" * 80)

    print(f"\n{'Estrategia':<30} {'Promedio':<15} {'Desv. Std':<15} {'Min':<10} {'Max':<10}")
    print("=" * 80)

    print(f"{'Vector-Only':<30} {vector_results['avg']:<15.3f} {vector_results['std']:<15.3f} "
          f"{vector_results['min']:<10.3f} {vector_results['max']:<10.3f}")

    print(f"{'Reranked (50 candidatos)':<30} {rerank_results['avg']:<15.3f} {rerank_results['std']:<15.3f} "
          f"{rerank_results['min']:<10.3f} {rerank_results['max']:<10.3f}")

    # Calcular overhead
    overhead_abs = rerank_results['avg'] - vector_results['avg']
    overhead_pct = (rerank_results['avg'] / vector_results['avg'] - 1) * 100

    print("\n" + "-" * 80)
    print(f"📈 Overhead de Reranking: {overhead_abs:+.3f}s ({overhead_pct:+.1f}%)")

    if overhead_abs < 0:
        print("   ✅ El reranking es más rápido (probablemente por cache)")
    elif overhead_abs < 0.5:
        print("   ✅ Overhead mínimo (<0.5s), aceptable para producción")
    elif overhead_abs < 1.0:
        print("   ⚠️  Overhead moderado, considerar optimización")
    else:
        print("   ⚠️  Overhead significativo, revisar configuración")

    # Análisis de throughput
    vector_throughput = 1 / vector_results['avg']
    rerank_throughput = 1 / rerank_results['avg']

    print(f"\n📊 Throughput:")
    print(f"   Vector-Only: {vector_throughput:.2f} queries/segundo")
    print(f"   Reranked: {rerank_throughput:.2f} queries/segundo")


async def main():
    """
    Ejecuta todos los benchmarks
    """
    print("🏁 SUITE DE BENCHMARKS: Sistema de Reranking")
    print("=" * 80)

    # Verificar conexión
    storage = DatabaseStorage(verbose=False)
    if not storage.test_connection():
        print("❌ No se pudo conectar a la base de datos")
        return

    # Benchmark 1: Vector-only
    vector_results = await benchmark_vector_only(TEST_QUERIES, limit=10)

    # Benchmark 2: Reranking
    rerank_results = await benchmark_with_reranking(TEST_QUERIES, limit=10, candidates=50)

    # Benchmark 3: Escalabilidad
    scalability_results = await benchmark_scalability()

    # Benchmark 4: Chunks
    chunks_results = await benchmark_chunks()

    # Resumen final
    print_summary(vector_results, rerank_results)

    # Análisis de escalabilidad
    print("\n" + "=" * 80)
    print("📈 ANÁLISIS DE ESCALABILIDAD")
    print("=" * 80)
    print(f"\n{'Candidatos':<15} {'Tiempo Promedio':<20} {'Overhead vs 10':<20}")
    print("-" * 55)

    baseline_time = scalability_results[0]['avg_time']
    for result in scalability_results:
        candidates = result['candidates']
        avg_time = result['avg_time']
        overhead = avg_time - baseline_time

        print(f"{candidates:<15} {avg_time:<20.3f}s {overhead:>+18.3f}s")

    print("\n💡 Recomendaciones:")
    print("   • Para búsquedas interactivas: 20-50 candidatos (balance speed/precision)")
    print("   • Para búsquedas batch: 100-200 candidatos (máxima precisión)")
    print("   • El overhead del reranking crece linealmente con candidatos")

    print("\n" + "=" * 80)
    print("✅ BENCHMARKS COMPLETADOS")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
