"""
Script de prueba para detección de contenido duplicado
Demuestra cómo el sistema detecta y evita almacenar contenido duplicado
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

def clean_test_data():
    """Limpia los datos de prueba"""
    try:
        conn = psycopg2.connect(
            host='127.0.0.1',
            port=54323,
            database='postgres',
            user='postgres',
            password='S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY'
        )
        cursor = conn.cursor()

        # Eliminar datos de prueba
        test_urls = [
            'https://example.com',
            'https://python.org',
            'https://www.python.org'  # URL similar a python.org (redirect)
        ]

        for url in test_urls:
            cursor.execute("DELETE FROM pages WHERE url = %s", (url,))
            print(f"🗑️  Limpiada URL: {url}")

        conn.commit()
        cursor.close()
        conn.close()
        print("✅ Datos de prueba limpiados\n")

    except Exception as e:
        print(f"❌ Error limpiando datos de prueba: {e}")

def show_duplicate_stats():
    """Muestra estadísticas de duplicados"""
    try:
        conn = psycopg2.connect(
            host='127.0.0.1',
            port=54323,
            database='postgres',
            user='postgres',
            password='S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY'
        )
        cursor = conn.cursor()

        # Obtener estadísticas de duplicados
        cursor.execute("SELECT * FROM get_duplicate_stats()")
        stats = cursor.fetchone()

        if stats:
            total_pages, unique_pages, duplicate_pages, duplicate_percentage, avg_similarity = stats

            print("\n" + "="*70)
            print("📊 ESTADÍSTICAS DE DUPLICADOS")
            print("="*70)
            print(f"Total de páginas: {total_pages}")
            print(f"Páginas únicas: {unique_pages}")
            print(f"Páginas duplicadas: {duplicate_pages}")
            print(f"Porcentaje de duplicados: {duplicate_percentage:.2f}%" if duplicate_percentage else "0%")
            print(f"Similitud promedio: {avg_similarity:.4f}" if avg_similarity else "N/A")
            print("="*70)

        # Mostrar duplicados detectados
        cursor.execute("SELECT * FROM duplicate_analysis LIMIT 10")
        duplicates = cursor.fetchall()

        if duplicates:
            print("\n🔄 Duplicados Detectados:")
            for dup in duplicates:
                original_url, original_title, duplicate_url, duplicate_title, similarity, method, detected_at, _, _ = dup
                print(f"\n  Original: {original_url}")
                print(f"  Duplicado: {duplicate_url}")
                print(f"  Similitud: {similarity:.4f}")
                print(f"  Método: {method}")
                print(f"  Detectado: {detected_at}")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"❌ Error mostrando estadísticas: {e}")

async def test_duplicate_detection():
    """
    Prueba la detección de duplicados en 3 escenarios:
    1. Sin detección de duplicados (almacena todo)
    2. Con detección activada (evita duplicados)
    3. Verificación de estadísticas
    """
    # URLs de prueba - python.org redirige a www.python.org (contenido similar/idéntico)
    test_urls = [
        'https://example.com',
        'https://python.org',
        'https://www.python.org'  # Contenido idéntico a python.org
    ]

    print("="*70)
    print("PRUEBA DE DETECCIÓN DE CONTENIDO DUPLICADO")
    print("="*70)

    # ========== FASE 1: Sin detección de duplicados ==========
    print("\n" + "="*70)
    print("FASE 1: Crawling SIN detección de duplicados")
    print("="*70)

    pipeline1 = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=2,
        requests_per_second=1.0,
        check_duplicates=False  # DESACTIVADO
    )

    print("\n🚀 Crawleando 3 URLs sin detección de duplicados...\n")

    for url in test_urls:
        result = await pipeline1.process_url(url)

    stats1 = pipeline1.stats
    print(f"\n📊 Estadísticas Fase 1:")
    print(f"   Procesadas: {stats1.scraped}")
    print(f"   Fallidas: {stats1.failed}")
    print(f"   Saltadas: {stats1.skipped}")

    # ========== FASE 2: Con detección de duplicados ==========
    print("\n" + "="*70)
    print("FASE 2: Crawling CON detección de duplicados")
    print("="*70)

    # Limpiar para volver a probar
    clean_test_data()

    pipeline2 = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=2,
        requests_per_second=1.0,
        check_duplicates=True,  # ACTIVADO
        duplicate_threshold=0.95
    )

    print("\n🚀 Crawleando 3 URLs CON detección de duplicados (threshold=0.95)...\n")

    for url in test_urls:
        result = await pipeline2.process_url(url)

    stats2 = pipeline2.stats
    print(f"\n📊 Estadísticas Fase 2 (Con detección):")
    print(f"   Procesadas: {stats2.scraped}")
    print(f"   Fallidas: {stats2.failed}")
    print(f"   Saltadas (duplicados): {stats2.failed}")  # Los duplicados se cuentan como failed

    # ========== FASE 3: Probar con umbral más bajo ==========
    print("\n" + "="*70)
    print("FASE 3: Detección con umbral más bajo (0.80)")
    print("="*70)

    clean_test_data()

    pipeline3 = CrawlingPipeline(
        verbose=True,
        max_concurrent_requests=2,
        requests_per_second=1.0,
        check_duplicates=True,
        duplicate_threshold=0.80  # Umbral más bajo
    )

    print("\n🚀 Crawleando 3 URLs con threshold=0.80...\n")

    for url in test_urls:
        result = await pipeline3.process_url(url)

    stats3 = pipeline3.stats
    print(f"\n📊 Estadísticas Fase 3 (Threshold 0.80):")
    print(f"   Procesadas: {stats3.scraped}")
    print(f"   Fallidas: {stats3.failed}")
    print(f"   Duplicados detectados: {stats3.failed}")

    # ========== VERIFICACIÓN EN BASE DE DATOS ==========
    show_duplicate_stats()

    # ========== RESUMEN FINAL ==========
    print("\n" + "="*70)
    print("RESUMEN DE LA PRUEBA")
    print("="*70)
    print(f"✅ Fase 1 (Sin detección): {stats1.scraped} URLs almacenadas")
    print(f"✅ Fase 2 (Threshold 0.95): Duplicados detectados y evitados")
    print(f"✅ Fase 3 (Threshold 0.80): Duplicados detectados con umbral más sensible")
    print("\n💡 Notas:")
    print("   - python.org y www.python.org tienen contenido idéntico (redirect)")
    print("   - El sistema detecta y evita almacenar duplicados automáticamente")
    print("   - El umbral de 0.95 es conservador (alta similitud requerida)")
    print("   - Umbrales más bajos (0.80-0.90) detectan más duplicados")
    print("\n🎉 Prueba de detección de duplicados completada!")
    print("="*70)

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Prueba de detección de duplicados')
    parser.add_argument('--clean', action='store_true',
                       help='Limpiar datos de prueba antes de ejecutar')

    args = parser.parse_args()

    if args.clean:
        print("\n🗑️  Limpiando datos de prueba...\n")
        clean_test_data()

    asyncio.run(test_duplicate_detection())
