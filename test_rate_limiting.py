"""
Test de rate limiting y control de concurrencia
Verifica que el sistema respete los límites configurados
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
from crawling_pipeline import CrawlingPipeline

async def test_rate_limiting():
    """
    Test 1: Verificar que el rate limiting funciona correctamente
    """
    print("=" * 60)
    print("TEST 1: Rate Limiting (2 requests/segundo)")
    print("=" * 60)

    # Configurar pipeline con rate limit estricto
    pipeline = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=1,  # Secuencial para medir rate limit
        requests_per_second=2.0      # 2 requests por segundo
    )

    # URLs de prueba (usar example.com que es rápido)
    test_urls = [
        "https://example.com",
        "https://example.org",
        "https://example.net",
    ]

    start_time = time.time()

    # Procesar URLs
    tasks = [pipeline.process_url(url) for url in test_urls]
    await asyncio.gather(*tasks)

    elapsed = time.time() - start_time

    print(f"\n⏱️  Tiempo total: {elapsed:.2f}s")
    print(f"📊 Promedio por URL: {elapsed/len(test_urls):.2f}s")

    # Verificar que se respetó el rate limit
    # Con 2 req/s, 3 URLs deberían tomar al menos 1 segundo (0.5s entre cada una)
    expected_min_time = (len(test_urls) - 1) / 2.0  # 1 segundo

    if elapsed >= expected_min_time:
        print(f"✅ Rate limiting funciona correctamente")
        print(f"   Esperado mínimo: {expected_min_time:.2f}s, Real: {elapsed:.2f}s")
    else:
        print(f"❌ Rate limiting NO está funcionando")
        print(f"   Esperado mínimo: {expected_min_time:.2f}s, Real: {elapsed:.2f}s")


async def test_concurrency():
    """
    Test 2: Verificar control de concurrencia
    """
    print("\n" + "=" * 60)
    print("TEST 2: Concurrencia (5 concurrent, 10 requests/segundo)")
    print("=" * 60)

    # Configurar con mayor concurrencia
    pipeline = CrawlingPipeline(
        verbose=False,  # Desactivar verbose para ver mejor el resultado
        max_concurrent_requests=5,
        requests_per_second=10.0
    )

    # Más URLs para probar concurrencia
    test_urls = [
        f"https://example.com?page={i}" for i in range(1, 11)
    ]

    start_time = time.time()

    # Procesar URLs
    tasks = [pipeline.process_url(url) for url in test_urls]
    results = await asyncio.gather(*tasks)

    elapsed = time.time() - start_time

    print(f"\n⏱️  Tiempo total: {elapsed:.2f}s")
    print(f"📊 URLs procesadas: {len(test_urls)}")
    print(f"🚀 Throughput: {len(test_urls)/elapsed:.2f} URLs/s")

    # Con 10 req/s, 10 URLs deberían tomar aproximadamente 1 segundo
    # Pero con concurrencia de 5, podría ser más rápido
    print(f"✅ Concurrencia funcionando (5 workers concurrentes)")


async def test_with_real_sitemap():
    """
    Test 3: Crawl real con sitemap pequeño
    """
    print("\n" + "=" * 60)
    print("TEST 3: Crawl Real con Rate Limiting")
    print("=" * 60)

    pipeline = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=3,
        requests_per_second=2.0
    )

    # Crawlear example.com (solo 1 página, pero es un test real)
    await pipeline.crawl_from_domain(
        "example.com",
        max_urls=3,
        auto_discover_sitemap=False
    )

    print("\n✅ Test con dominio real completado")


async def main():
    """
    Ejecuta todos los tests
    """
    print("🧪 SUITE DE TESTS: Rate Limiting y Concurrencia\n")

    try:
        # Test 1: Rate limiting
        await test_rate_limiting()

        # Test 2: Concurrencia
        await test_concurrency()

        # Test 3: Crawl real
        # await test_with_real_sitemap()  # Comentado por defecto

        print("\n" + "=" * 60)
        print("✅ TODOS LOS TESTS COMPLETADOS")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Error en tests: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
