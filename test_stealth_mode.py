"""
Test del modo stealth (anti-detección y user-agent rotation)
Demuestra cómo el sistema usa configuraciones de stealth para evitar detección
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from web_scraper import WebScraper

async def test_stealth_mode():
    """
    Compara scraping con y sin modo stealth
    """
    print("="*70)
    print("TEST DE MODO STEALTH")
    print("="*70)

    test_url = "https://example.com"

    # Test 1: Sin stealth mode (modo normal)
    print("\n1. SCRAPING SIN MODO STEALTH (modo normal):")
    print(f"   URL: {test_url}\n")

    scraper_normal = WebScraper(verbose=True, stealth=False)
    result_normal = await scraper_normal.scrape_url(test_url)

    print(f"\n   Resultado: {'✅ Exitoso' if result_normal.success else '❌ Fallido'}")
    if result_normal.success:
        print(f"   Status: {result_normal.status_code}")
        print(f"   Contenido: {result_normal.content_length} caracteres")

    # Test 2: Con stealth mode
    print("\n" + "="*70)
    print("2. SCRAPING CON MODO STEALTH (anti-detección):")
    print(f"   URL: {test_url}")
    print("   Características activadas:")
    print("   - User-agent aleatorio")
    print("   - Simulación de comportamiento humano")
    print("   - Override de navigator properties")
    print("   - Delays aleatorios\n")

    scraper_stealth = WebScraper(verbose=True, stealth=True)
    result_stealth = await scraper_stealth.scrape_url(test_url)

    print(f"\n   Resultado: {'✅ Exitoso' if result_stealth.success else '❌ Fallido'}")
    if result_stealth.success:
        print(f"   Status: {result_stealth.status_code}")
        print(f"   Contenido: {result_stealth.content_length} caracteres")

    # Test 3: Múltiples URLs con delays aleatorios
    print("\n" + "="*70)
    print("3. MÚLTIPLES URLs CON DELAYS ALEATORIOS:")
    print("   (Solo con stealth mode)")

    test_urls = [
        "https://example.com",
        "https://www.iana.org/domains/reserved"
    ]

    scraper_multi = WebScraper(verbose=True, stealth=True)
    results = await scraper_multi.scrape_urls(test_urls)

    print(f"\n   Procesadas: {sum(1 for r in results if r.success)}/{len(results)}")

    # Resumen
    print("\n" + "="*70)
    print("RESUMEN:")
    print(f"Modo normal: {'✅ Funcionando' if result_normal.success else '❌ Error'}")
    print(f"Modo stealth: {'✅ Funcionando' if result_stealth.success else '❌ Error'}")
    print(f"Batch con delays: {'✅ Funcionando' if all(r.success for r in results) else '⚠️  Algunos errores'}")
    print("\n💡 Notas:")
    print("   - El modo stealth agrega delays aleatorios entre requests")
    print("   - User-agent cambia en cada request")
    print("   - Simula comportamiento humano (movimientos de mouse, etc.)")
    print("   - Útil para evitar rate limiting y detección de bots")
    print("="*70)

if __name__ == "__main__":
    asyncio.run(test_stealth_mode())
