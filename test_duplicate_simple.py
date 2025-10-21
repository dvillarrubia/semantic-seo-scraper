"""
Test simple de detección de duplicados
"""
import sys
import os

if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from crawling_pipeline import CrawlingPipeline

async def test_duplicate():
    """Test simple: crawl la misma URL 2 veces con detección activada"""

    print("="*70)
    print("TEST SIMPLE DE DETECCIÓN DE DUPLICADOS")
    print("="*70)

    url = "https://example.com"

    # Primera vez: con detección activada
    print("\n1. Primera ejecución (con detección de duplicados):")
    print(f"   URL: {url}\n")

    pipeline = CrawlingPipeline(
        verbose=True,
        check_duplicates=True,
        duplicate_threshold=0.95
    )

    result1 = await pipeline.process_url(url)

    print(f"\n   Resultado: {'Procesada' if result1 else 'No procesada'}")

    # Segunda vez: misma URL, debería detectar duplicado
    print("\n2. Segunda ejecución (debería detectar duplicado):")
    print(f"   URL: {url}\n")

    result2 = await pipeline.process_url(url)

    print(f"\n   Resultado: {'Procesada' if result2 else 'Duplicado detectado'}")

    print("\n" + "="*70)
    print("RESUMEN:")
    print(f"Primera ejecución: {'✅ Almacenada' if result1 else '❌ Error'}")
    print(f"Segunda ejecución: {'❌ Duplicado no detectado' if result2 else '✅ Duplicado detectado'}")
    print("="*70)

if __name__ == "__main__":
    asyncio.run(test_duplicate())
