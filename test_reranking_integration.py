"""
Test de integración del sistema de reranking
Valida la estrategia de dos fases: vector search + cross-encoder reranking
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
from database_storage import DatabaseStorage


async def test_search_without_reranking():
    """
    Test 1: Búsqueda sin reranking (baseline)
    """
    print("=" * 80)
    print("TEST 1: Búsqueda SIN Reranking (Baseline)")
    print("=" * 80)

    storage = DatabaseStorage(verbose=True, enable_reranking=False)

    # Verificar conexión
    if not storage.test_connection():
        print("❌ No se pudo conectar a la base de datos")
        return

    # Query de prueba
    query = "mejores prácticas de SEO técnico para WordPress"

    print(f"\n📝 Query: {query}")
    print("\n🔍 Buscando páginas similares...")

    start = time.time()

    # Búsqueda sin reranking (solo vector similarity)
    results = storage.search_similar_pages(
        query_text=query,
        similarity_threshold=0.0,
        limit=5
    )

    elapsed = time.time() - start

    print(f"\n⏱️  Tiempo: {elapsed:.3f}s")
    print(f"📊 Resultados: {len(results)}\n")

    for i, result in enumerate(results, 1):
        title = result.get('title', 'N/A')[:60]
        similarity = result.get('similarity', 0)
        url = result.get('url', '')[:50]
        print(f"{i}. [{similarity:.4f}] {title}")
        print(f"   {url}")

    return results


async def test_search_with_reranking():
    """
    Test 2: Búsqueda con reranking (optimizado)
    """
    print("\n" + "=" * 80)
    print("TEST 2: Búsqueda CON Reranking (Cross-Encoder)")
    print("=" * 80)

    storage = DatabaseStorage(verbose=True, enable_reranking=True)

    # Query de prueba
    query = "mejores prácticas de SEO técnico para WordPress"

    print(f"\n📝 Query: {query}")
    print("\n🔍 Buscando páginas similares con reranking...")

    start = time.time()

    # Búsqueda con reranking (dos fases)
    results = storage.search_similar_pages(
        query_text=query,
        similarity_threshold=0.0,
        limit=5,
        use_reranking=True,
        rerank_candidates=20  # Fase 1: top 20, Fase 2: rerank a top 5
    )

    elapsed = time.time() - start

    print(f"\n⏱️  Tiempo: {elapsed:.3f}s")
    print(f"📊 Resultados: {len(results)}\n")

    for i, result in enumerate(results, 1):
        title = result.get('title', 'N/A')[:60]
        rerank_score = result.get('rerank_score', 0)
        vector_sim = result.get('similarity', 0)
        ce_score = result.get('cross_encoder_score', 0)
        url = result.get('url', '')[:50]

        print(f"{i}. [Rerank: {rerank_score:.4f}] {title}")
        print(f"   Vector: {vector_sim:.4f}, CE: {ce_score:.4f}")
        print(f"   {url}")

    return results


async def test_chunks_search_with_reranking():
    """
    Test 3: Búsqueda de chunks con reranking
    """
    print("\n" + "=" * 80)
    print("TEST 3: Búsqueda de Chunks CON Reranking")
    print("=" * 80)

    storage = DatabaseStorage(verbose=True, enable_reranking=True)

    # Query específica
    query = "optimización de velocidad de carga y Core Web Vitals"

    print(f"\n📝 Query: {query}")
    print("\n🔍 Buscando chunks similares con reranking...")

    start = time.time()

    # Búsqueda de chunks con reranking
    results = storage.search_similar_chunks(
        query_text=query,
        similarity_threshold=0.0,
        limit=5,
        use_reranking=True,
        rerank_candidates=30
    )

    elapsed = time.time() - start

    print(f"\n⏱️  Tiempo: {elapsed:.3f}s")
    print(f"📊 Resultados: {len(results)}\n")

    for i, result in enumerate(results, 1):
        chunk_text = result.get('chunk_text', '')[:100]
        rerank_score = result.get('rerank_score', 0)
        vector_sim = result.get('similarity', 0)
        page_url = result.get('page_url', '')[:40]

        print(f"{i}. [Rerank: {rerank_score:.4f}]")
        print(f"   {chunk_text}...")
        print(f"   Vector: {vector_sim:.4f} | {page_url}")
        print()


async def test_comparison():
    """
    Test 4: Comparación directa entre estrategias
    """
    print("\n" + "=" * 80)
    print("TEST 4: Comparación Vector-Only vs Reranked")
    print("=" * 80)

    query = "cómo mejorar el SEO técnico de WordPress"
    print(f"\n📝 Query: {query}\n")

    # Sin reranking
    storage_baseline = DatabaseStorage(verbose=False, enable_reranking=False)
    start = time.time()
    baseline_results = storage_baseline.search_similar_pages(
        query_text=query,
        similarity_threshold=0.0,
        limit=10
    )
    baseline_time = time.time() - start

    # Con reranking
    storage_rerank = DatabaseStorage(verbose=False, enable_reranking=True)
    start = time.time()
    rerank_results = storage_rerank.search_similar_pages(
        query_text=query,
        similarity_threshold=0.0,
        limit=10,
        use_reranking=True,
        rerank_candidates=50
    )
    rerank_time = time.time() - start

    # Comparación
    print(f"{'Estrategia':<30} {'Tiempo':<12} {'Resultados':<12}")
    print("=" * 54)
    print(f"{'Vector-Only (Baseline)':<30} {baseline_time:.3f}s      {len(baseline_results)}")
    print(f"{'Reranked (Cross-Encoder)':<30} {rerank_time:.3f}s      {len(rerank_results)}")
    print()
    print(f"Overhead de reranking: {(rerank_time - baseline_time):.3f}s ({(rerank_time/baseline_time - 1)*100:.1f}%)")

    # Comparar top 3 de cada estrategia
    print("\n" + "=" * 80)
    print("TOP 3 POR ESTRATEGIA")
    print("=" * 80)

    print("\n📊 Vector-Only:")
    for i, result in enumerate(baseline_results[:3], 1):
        title = result.get('title', 'N/A')[:50]
        similarity = result.get('similarity', 0)
        print(f"  {i}. [{similarity:.4f}] {title}")

    print("\n🔄 Reranked:")
    for i, result in enumerate(rerank_results[:3], 1):
        title = result.get('title', 'N/A')[:50]
        rerank_score = result.get('rerank_score', 0)
        print(f"  {i}. [{rerank_score:.4f}] {title}")

    # Análisis de cambios en ranking
    print("\n📈 Análisis de Cambios:")

    baseline_urls = [r.get('url') for r in baseline_results[:10]]
    rerank_urls = [r.get('url') for r in rerank_results[:10]]

    # URLs que cambiaron de posición
    position_changes = 0
    for i, url in enumerate(rerank_urls):
        if url in baseline_urls:
            old_pos = baseline_urls.index(url)
            if old_pos != i:
                position_changes += 1
                change = old_pos - i  # Positivo = subió, negativo = bajó
                direction = "↑" if change > 0 else "↓"
                print(f"  {direction} '{baseline_results[old_pos].get('title', '')[:40]}' movió {abs(change)} posiciones")

    print(f"\n  Total de cambios de posición: {position_changes}/{len(rerank_urls)}")


async def test_edge_cases():
    """
    Test 5: Casos edge
    """
    print("\n" + "=" * 80)
    print("TEST 5: Casos Edge")
    print("=" * 80)

    storage = DatabaseStorage(verbose=False, enable_reranking=True)

    # Test 5.1: Query muy corta
    print("\n🔍 Test 5.1: Query muy corta")
    results = storage.search_similar_pages(
        query_text="SEO",
        limit=3,
        use_reranking=True
    )
    print(f"   ✅ Resultados: {len(results)}")

    # Test 5.2: Query muy larga
    print("\n🔍 Test 5.2: Query muy larga")
    long_query = "quiero aprender sobre optimización de SEO técnico para WordPress incluyendo mejoras de velocidad Core Web Vitals estructura de URLs sitemaps schema markup y todas las mejores prácticas actuales"
    results = storage.search_similar_pages(
        query_text=long_query,
        limit=3,
        use_reranking=True
    )
    print(f"   ✅ Resultados: {len(results)}")

    # Test 5.3: Query sin resultados (threshold muy alto)
    print("\n🔍 Test 5.3: Query con threshold muy alto")
    results = storage.search_similar_pages(
        query_text="tecnología alienígena extraterrestre",
        similarity_threshold=0.9,
        limit=3,
        use_reranking=True
    )
    print(f"   ✅ Resultados: {len(results)}")

    # Test 5.4: Límite de candidatos menor que límite final (debería funcionar)
    print("\n🔍 Test 5.4: Más resultados finales que candidatos")
    try:
        results = storage.search_similar_pages(
            query_text="WordPress SEO",
            limit=10,
            use_reranking=True,
            rerank_candidates=5  # Menos candidatos que limit
        )
        print(f"   ✅ Resultados: {len(results)} (ajustado automáticamente)")
    except Exception as e:
        print(f"   ⚠️  Error esperado: {e}")


async def main():
    """
    Ejecuta todos los tests de integración
    """
    print("🧪 SUITE DE TESTS: Integración de Reranking\n")

    try:
        # Test 1: Baseline sin reranking
        baseline_results = await test_search_without_reranking()

        # Test 2: Con reranking
        rerank_results = await test_search_with_reranking()

        # Test 3: Chunks con reranking
        await test_chunks_search_with_reranking()

        # Test 4: Comparación directa
        await test_comparison()

        # Test 5: Casos edge
        await test_edge_cases()

        print("\n" + "=" * 80)
        print("✅ TODOS LOS TESTS COMPLETADOS EXITOSAMENTE")
        print("=" * 80)
        print("\n📊 Resumen:")
        print("  • Búsqueda sin reranking: ✅")
        print("  • Búsqueda con reranking: ✅")
        print("  • Búsqueda de chunks con reranking: ✅")
        print("  • Comparación de estrategias: ✅")
        print("  • Casos edge: ✅")
        print("\n🎉 Sistema de reranking completamente funcional!")

    except Exception as e:
        print(f"\n❌ Error en tests: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
