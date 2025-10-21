"""
Script de prueba para el crawling incremental
Demuestra cómo el sistema detecta páginas nuevas vs modificadas vs sin cambios
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from crawling_pipeline import CrawlingPipeline
from database_storage import DatabaseStorage
import psycopg2

def clean_test_urls():
    """Limpia las URLs de prueba de la base de datos"""
    try:
        conn = psycopg2.connect(
            host='127.0.0.1',
            port=54323,
            database='postgres',
            user='postgres',
            password='S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY'
        )
        cursor = conn.cursor()

        test_urls = [
            'https://example.com',
            'https://python.org'
        ]

        for url in test_urls:
            cursor.execute("DELETE FROM pages WHERE url = %s", (url,))
            print(f"🗑️  Limpiada URL: {url}")

        conn.commit()
        cursor.close()
        conn.close()
        print("✅ URLs de prueba limpiadas\n")

    except Exception as e:
        print(f"❌ Error limpiando URLs de prueba: {e}")

async def test_incremental_crawling():
    """
    Prueba el crawling incremental en 3 fases:
    1. Primera ejecución: URLs nuevas
    2. Segunda ejecución (inmediata): Sin cambios, debe saltarse
    3. Tercera ejecución (con flag incremental desactivado): Debe recrawlear todo
    """
    test_urls = [
        'https://example.com',
        'https://python.org'
    ]

    print("="*70)
    print("PRUEBA DE CRAWLING INCREMENTAL")
    print("="*70)

    # ========== FASE 1: Crawling inicial (URLs nuevas) ==========
    print("\n" + "="*70)
    print("FASE 1: Crawling inicial - Todas las URLs son nuevas")
    print("="*70)

    pipeline1 = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=2,
        requests_per_second=1.0,
        incremental=False  # Modo normal para primera carga
    )

    print("\n🚀 Iniciando primera ejecución (modo normal)...\n")

    for url in test_urls:
        await pipeline1.process_url(url)

    stats1 = pipeline1.stats
    print(f"\n📊 Estadísticas Fase 1:")
    print(f"   Procesadas: {stats1.scraped}")
    print(f"   Fallidas: {stats1.failed}")
    print(f"   Saltadas: {stats1.skipped}")

    # ========== FASE 2: Crawling incremental (sin cambios) ==========
    print("\n" + "="*70)
    print("FASE 2: Crawling incremental - Contenido sin cambios")
    print("="*70)

    pipeline2 = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=2,
        requests_per_second=1.0,
        incremental=True  # MODO INCREMENTAL ACTIVADO
    )

    print("\n🚀 Iniciando segunda ejecución (modo incremental)...\n")

    for url in test_urls:
        await pipeline2.process_url(url)

    stats2 = pipeline2.stats
    print(f"\n📊 Estadísticas Fase 2 (Incremental):")
    print(f"   Procesadas: {stats2.scraped}")
    print(f"   Fallidas: {stats2.failed}")
    print(f"   Saltadas: {stats2.skipped}")
    print(f"\n✅ Esperado: {len(test_urls)} URLs saltadas (sin cambios)")

    # ========== FASE 3: Crawling forzado (sin modo incremental) ==========
    print("\n" + "="*70)
    print("FASE 3: Crawling forzado - Modo incremental desactivado")
    print("="*70)

    pipeline3 = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=2,
        requests_per_second=1.0,
        incremental=False  # Modo normal - recrawlea todo
    )

    print("\n🚀 Iniciando tercera ejecución (modo normal, forzado)...\n")

    for url in test_urls:
        await pipeline3.process_url(url)

    stats3 = pipeline3.stats
    print(f"\n📊 Estadísticas Fase 3 (Forzado):")
    print(f"   Procesadas: {stats3.scraped}")
    print(f"   Fallidas: {stats3.failed}")
    print(f"   Saltadas: {stats3.skipped}")
    print(f"\n✅ Esperado: {len(test_urls)} URLs procesadas (recrawl completo)")

    # ========== VERIFICACIÓN EN BASE DE DATOS ==========
    print("\n" + "="*70)
    print("VERIFICACIÓN EN BASE DE DATOS")
    print("="*70)

    storage = DatabaseStorage(verbose=False)
    conn = storage._get_connection()
    cursor = conn.cursor()

    for url in test_urls:
        cursor.execute("""
            SELECT
                url,
                title,
                content_hash,
                last_crawled,
                updated_at,
                (SELECT COUNT(*) FROM embeddings WHERE page_id = pages.id) as num_embeddings
            FROM pages
            WHERE url = %s
        """, (url,))

        result = cursor.fetchone()
        if result:
            url_db, title, content_hash, last_crawled, updated_at, num_embeddings = result
            print(f"\n📄 {url}")
            print(f"   Title: {title}")
            print(f"   Content hash: {content_hash[:16] if content_hash else 'None'}...")
            print(f"   Last crawled: {last_crawled}")
            print(f"   Updated at: {updated_at}")
            print(f"   Embeddings: {num_embeddings}")

    cursor.close()
    conn.close()

    # ========== RESUMEN FINAL ==========
    print("\n" + "="*70)
    print("RESUMEN DE LA PRUEBA")
    print("="*70)
    print(f"✅ Fase 1 (Inicial): {stats1.scraped} URLs nuevas procesadas")
    print(f"✅ Fase 2 (Incremental): {stats2.skipped} URLs sin cambios saltadas")
    print(f"✅ Fase 3 (Forzado): {stats3.scraped} URLs recrawleadas")
    print("\n🎉 Prueba de crawling incremental completada!")
    print("="*70)

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Prueba de crawling incremental')
    parser.add_argument('--clean', action='store_true',
                       help='Limpiar URLs de prueba antes de ejecutar')

    args = parser.parse_args()

    if args.clean:
        print("\n🗑️  Limpiando URLs de prueba...\n")
        clean_test_urls()

    asyncio.run(test_incremental_crawling())
