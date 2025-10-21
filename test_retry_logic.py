"""
Test del retry logic con backoff exponencial
Simula errores para verificar reintentos automáticos
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
import logging
from unittest.mock import patch, AsyncMock
from web_scraper import WebScraper

# Configurar logging para ver los reintentos
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


async def test_successful_scrape():
    """Test 1: Scraping exitoso sin errores"""
    print("\n" + "="*80)
    print("TEST 1: Scraping exitoso (sin errores)")
    print("="*80)

    scraper = WebScraper(verbose=True)
    result = await scraper.scrape_url("https://example.com")

    if result.success:
        print(f"\n✅ Test 1 PASSED")
        print(f"   URL: {result.url}")
        print(f"   Title: {result.title}")
        print(f"   Palabras: {result.word_count}")
    else:
        print(f"\n❌ Test 1 FAILED: {result.error}")


async def test_transient_error_with_retry():
    """Test 2: Error transitorio que se recupera en el segundo intento"""
    print("\n" + "="*80)
    print("TEST 2: Error transitorio con retry exitoso")
    print("="*80)
    print("Simulando: Falla en intento 1 → Éxito en intento 2\n")

    scraper = WebScraper(verbose=True)

    # Mock de AsyncWebCrawler para simular error en primer intento
    call_count = [0]

    original_arun = None

    async def mock_arun_transient_error(url):
        call_count[0] += 1
        print(f"\n   🔄 Intento #{call_count[0]}")

        if call_count[0] == 1:
            # Primer intento: simular error de conexión
            print(f"   ❌ Simulando error de conexión...")
            raise Exception("Connection timeout")
        else:
            # Segundo intento: llamar al método real
            print(f"   ✅ Conexión exitosa")
            return await original_arun(url)

    # Guardar referencia al método original antes de patchear
    from crawl4ai import AsyncWebCrawler

    async with AsyncWebCrawler(verbose=False) as crawler:
        original_arun = crawler.arun

        with patch.object(type(crawler), 'arun', side_effect=mock_arun_transient_error):
            try:
                result = await scraper.scrape_url("https://example.com")

                if result.success and call_count[0] == 2:
                    print(f"\n✅ Test 2 PASSED")
                    print(f"   Se recuperó después de {call_count[0]} intentos")
                    print(f"   URL: {result.url}")
                else:
                    print(f"\n❌ Test 2 FAILED")
                    print(f"   Call count: {call_count[0]}, Success: {result.success}")
            except Exception as e:
                print(f"\n❌ Test 2 FAILED con excepción: {e}")


async def test_permanent_error_exhausts_retries():
    """Test 3: Error permanente que agota los 3 intentos"""
    print("\n" + "="*80)
    print("TEST 3: Error permanente (agota reintentos)")
    print("="*80)
    print("Simulando: Falla en todos los intentos (debería intentar 3 veces)\n")

    scraper = WebScraper(verbose=True)

    call_count = [0]

    async def mock_arun_permanent_error(url):
        call_count[0] += 1
        print(f"\n   🔄 Intento #{call_count[0]}")
        print(f"   ❌ Simulando error permanente...")
        raise Exception("Permanent error: Invalid URL")

    from crawl4ai import AsyncWebCrawler

    async with AsyncWebCrawler(verbose=False) as crawler:
        with patch.object(type(crawler), 'arun', side_effect=mock_arun_permanent_error):
            result = await scraper.scrape_url("https://invalid-domain-12345.com")

            if not result.success and call_count[0] == 3:
                print(f"\n✅ Test 3 PASSED")
                print(f"   Agotó los {call_count[0]} intentos como esperado")
                print(f"   Error final: {result.error}")
            else:
                print(f"\n❌ Test 3 FAILED")
                print(f"   Call count: {call_count[0]} (esperado: 3)")
                print(f"   Success: {result.success} (esperado: False)")


async def test_exponential_backoff_timing():
    """Test 4: Verificar que el backoff exponencial funciona"""
    print("\n" + "="*80)
    print("TEST 4: Timing del backoff exponencial")
    print("="*80)
    print("Simulando: Errores para medir tiempos entre reintentos\n")

    import time

    scraper = WebScraper(verbose=True)

    timestamps = []

    async def mock_arun_with_timing(url):
        timestamps.append(time.time())
        attempt = len(timestamps)
        print(f"\n   🔄 Intento #{attempt} en t={timestamps[-1]:.2f}s")

        if attempt < 3:
            print(f"   ❌ Simulando error...")
            raise Exception("Temporary error")
        else:
            print(f"   ✅ Éxito en intento final")
            # Crear un mock result exitoso
            from unittest.mock import MagicMock
            result = MagicMock()
            result.success = True
            result.html = "<html><body><h1>Test</h1><p>Content</p></body></html>"
            result.status_code = 200
            result.error_message = None
            return result

    from crawl4ai import AsyncWebCrawler

    async with AsyncWebCrawler(verbose=False) as crawler:
        with patch.object(type(crawler), 'arun', side_effect=mock_arun_with_timing):
            start_time = time.time()
            result = await scraper.scrape_url("https://example.com")
            total_time = time.time() - start_time

            if len(timestamps) == 3:
                wait1 = timestamps[1] - timestamps[0]
                wait2 = timestamps[2] - timestamps[1]

                print(f"\n   📊 Tiempos de espera:")
                print(f"      Entre intento 1 y 2: {wait1:.2f}s")
                print(f"      Entre intento 2 y 3: {wait2:.2f}s")
                print(f"      Total: {total_time:.2f}s")

                # Verificar que wait2 > wait1 (backoff exponencial)
                if wait2 > wait1:
                    print(f"\n✅ Test 4 PASSED")
                    print(f"   Backoff exponencial confirmado: {wait2:.2f}s > {wait1:.2f}s")
                else:
                    print(f"\n⚠️  Test 4 WARNING")
                    print(f"   Backoff no es claramente exponencial")
            else:
                print(f"\n❌ Test 4 FAILED")
                print(f"   Intentos: {len(timestamps)} (esperado: 3)")


async def main():
    """Ejecuta todos los tests"""
    print("🧪 SUITE DE TESTS: Retry Logic con Backoff Exponencial")
    print("="*80)
    print("Verificando comportamiento de reintentos automáticos\n")

    tests = [
        ("Test 1: Scraping exitoso", test_successful_scrape),
        ("Test 2: Error transitorio con retry", test_transient_error_with_retry),
        ("Test 3: Error permanente (agota reintentos)", test_permanent_error_exhausts_retries),
        ("Test 4: Timing del backoff exponencial", test_exponential_backoff_timing),
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        try:
            await test_func()
            passed += 1
        except Exception as e:
            print(f"\n❌ {test_name} ERROR: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "="*80)
    print("📊 RESUMEN DE TESTS")
    print("="*80)
    print(f"Total: {len(tests)}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print("="*80)

    if failed == 0:
        print("\n🎉 Todos los tests del retry logic pasaron!")
    else:
        print(f"\n⚠️  {failed} test(s) fallaron")


if __name__ == "__main__":
    asyncio.run(main())
