"""
Script de prueba para crawl4ai
Verifica que la instalación funciona correctamente
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from crawl4ai import AsyncWebCrawler

async def main():
    print("Iniciando prueba de crawl4ai...")
    print("-" * 50)

    async with AsyncWebCrawler(verbose=False) as crawler:
        print("\nCrawler inicializado exitosamente!")
        print("Realizando crawling de prueba en https://example.com")
        print("-" * 50)

        result = await crawler.arun("https://example.com")

        print("\nResultados del crawling:")
        print("-" * 50)
        print(f"Estado: {'Exitoso' if result.success else 'Fallido'}")
        print(f"URL: {result.url}")
        print(f"Código de estado: {result.status_code}")
        print(f"\nPrimeros 500 caracteres del contenido markdown:")
        print("-" * 50)
        print(result.markdown[:500])
        print("\n" + "-" * 50)
        print("¡Prueba completada exitosamente!")

if __name__ == "__main__":
    asyncio.run(main())
