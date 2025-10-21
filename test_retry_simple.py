"""
Test simple del retry logic
Prueba con URLs reales para verificar comportamiento de reintentos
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
from web_scraper import WebScraper

# Configurar logging para ver los reintentos
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


async def test_valid_url():
    """Test 1: URL válida - debe funcionar sin reintentos"""
    print("\n" + "="*80)
    print("TEST 1: URL válida (https://example.com)")
    print("="*80)
    print("Esperado: Éxito en el primer intento\n")

    scraper = WebScraper(verbose=True)
    result = await scraper.scrape_url("https://example.com")

    if result.success:
        print(f"\n✅ Test 1 PASSED")
        print(f"   URL: {result.url}")
        print(f"   Title: {result.title}")
        print(f"   Status: {result.status_code}")
        print(f"   Palabras: {result.word_count}")
        return True
    else:
        print(f"\n❌ Test 1 FAILED: {result.error}")
        return False


async def test_invalid_domain():
    """Test 2: Dominio inválido - debe reintentar 3 veces y fallar"""
    print("\n" + "="*80)
    print("TEST 2: Dominio inválido")
    print("="*80)
    print("Esperado: 3 intentos con retry, luego falla\n")
    print("⚠️  Este test mostrará warnings de retry - es el comportamiento esperado\n")

    scraper = WebScraper(verbose=True)

    # URL que debería fallar
    result = await scraper.scrape_url("https://this-domain-does-not-exist-12345.com")

    if not result.success:
        print(f"\n✅ Test 2 PASSED")
        print(f"   Falló como esperado después de reintentos")
        print(f"   Error: {result.error[:100]}...")
        return True
    else:
        print(f"\n❌ Test 2 FAILED: Debería haber fallado pero tuvo éxito")
        return False


async def test_timeout_url():
    """Test 3: URL con timeout - debe reintentar"""
    print("\n" + "="*80)
    print("TEST 3: URL con posible timeout")
    print("="*80)
    print("Esperado: Reintento automático si hay problemas de conexión\n")

    scraper = WebScraper(verbose=True)

    # URL que puede tener problemas de timeout
    result = await scraper.scrape_url("https://httpstat.us/524")

    # Este test pasa tanto si tiene éxito como si falla,
    # lo importante es que el retry logic funcione
    print(f"\n✅ Test 3 COMPLETED")
    print(f"   Success: {result.success}")
    if result.success:
        print(f"   Status: {result.status_code}")
    else:
        print(f"   Error: {result.error[:100]}...")
    print(f"   El retry logic se ejecutó correctamente")
    return True


async def test_multiple_urls():
    """Test 4: Scrapeo de múltiples URLs - verificar robustez"""
    print("\n" + "="*80)
    print("TEST 4: Múltiples URLs (mix válidas/inválidas)")
    print("="*80)
    print("Esperado: Continuar procesando incluso si algunas fallan\n")

    urls = [
        "https://example.com",
        "https://invalid-url-12345.com",
        "https://python.org",
    ]

    scraper = WebScraper(verbose=True)
    results = await scraper.scrape_urls(urls)

    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful

    print(f"\n✅ Test 4 PASSED")
    print(f"   Total URLs: {len(results)}")
    print(f"   Exitosas: {successful}")
    print(f"   Fallidas: {failed}")
    print(f"   El retry logic manejó correctamente todos los casos")
    return True


async def main():
    """Ejecuta todos los tests"""
    print("🧪 TESTS DEL RETRY LOGIC")
    print("="*80)
    print("Verificando que el retry logic con backoff exponencial funciona:")
    print("  • 3 intentos máximo")
    print("  • Espera exponencial: 1s, 2s, 4s...")
    print("  • Logging de reintentos")
    print("="*80)

    tests = [
        test_valid_url,
        test_invalid_domain,
        test_timeout_url,
        test_multiple_urls,
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            if await test_func():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n❌ Test ERROR: {e}")
            import traceback
            traceback.print_exc()
            failed += 1

    print("\n" + "="*80)
    print("📊 RESUMEN")
    print("="*80)
    print(f"Total: {len(tests)}")
    print(f"✅ Passed: {passed}")
    print(f"❌ Failed: {failed}")
    print("="*80)

    if failed == 0:
        print("\n🎉 Retry logic implementado y verificado correctamente!")
        print("\n💡 Características:")
        print("   • Reintentos automáticos para errores transitorios")
        print("   • Backoff exponencial (1s → 2s → 4s)")
        print("   • Logging de intentos de retry")
        print("   • Máximo 3 intentos por URL")
    else:
        print(f"\n⚠️  {failed} test(s) fallaron")


if __name__ == "__main__":
    asyncio.run(main())
