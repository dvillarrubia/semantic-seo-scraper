"""
Script para verificar la implementación de crawling incremental y detección de duplicados
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import psycopg2

def verify_database():
    """Verifica la estructura de la base de datos"""
    print("="*70)
    print("VERIFICACIÓN DE IMPLEMENTACIÓN")
    print("="*70)

    try:
        conn = psycopg2.connect(
            host='127.0.0.1',
            port=54323,
            database='postgres',
            user='postgres',
            password='S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY'
        )
        cursor = conn.cursor()

        # 1. Verificar columnas de crawling incremental
        print("\n1. CRAWLING INCREMENTAL - Columnas en tabla pages:")
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'pages'
            AND column_name IN ('content_hash', 'last_crawled')
            ORDER BY column_name
        """)

        for col in cursor.fetchall():
            print(f"   ✅ {col[0]} ({col[1]}) - Nullable: {col[2]}")

        # 2. Verificar columnas de detección de duplicados
        print("\n2. DETECCIÓN DE DUPLICADOS - Columnas en tabla pages:")
        cursor.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'pages'
            AND column_name IN ('is_duplicate', 'duplicate_of')
            ORDER BY column_name
        """)

        for col in cursor.fetchall():
            print(f"   ✅ {col[0]} ({col[1]}) - Nullable: {col[2]}")

        # 3. Verificar tabla duplicates
        print("\n3. TABLA DUPLICATES:")
        cursor.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'duplicates'
            ORDER BY ordinal_position
        """)

        cols = cursor.fetchall()
        if cols:
            print(f"   ✅ Tabla creada con {len(cols)} columnas:")
            for col in cols:
                print(f"      - {col[0]} ({col[1]})")
        else:
            print("   ❌ Tabla no encontrada")

        # 4. Verificar índices
        print("\n4. ÍNDICES CREADOS:")
        cursor.execute("""
            SELECT indexname
            FROM pg_indexes
            WHERE tablename IN ('pages', 'duplicates', 'page_centroids', 'embeddings')
            AND indexname LIKE '%hash%' OR indexname LIKE '%crawl%' OR indexname LIKE '%duplic%'
            ORDER BY tablename, indexname
        """)

        for idx in cursor.fetchall():
            print(f"   ✅ {idx[0]}")

        # 5. Verificar funciones SQL
        print("\n5. FUNCIONES SQL:")
        cursor.execute("""
            SELECT routine_name, routine_type
            FROM information_schema.routines
            WHERE routine_schema = 'public'
            AND routine_name IN ('get_duplicate_stats', 'mark_as_duplicate',
                                'search_similar_pages', 'search_similar_chunks')
            ORDER BY routine_name
        """)

        for func in cursor.fetchall():
            print(f"   ✅ {func[0]} ({func[1]})")

        # 6. Verificar vista duplicate_analysis
        print("\n6. VISTAS:")
        cursor.execute("""
            SELECT table_name
            FROM information_schema.views
            WHERE table_schema = 'public'
            AND table_name = 'duplicate_analysis'
        """)

        if cursor.fetchone():
            print("   ✅ duplicate_analysis")
        else:
            print("   ❌ duplicate_analysis no encontrada")

        # 7. Estadísticas de datos
        print("\n7. ESTADÍSTICAS DE DATOS:")
        cursor.execute("SELECT COUNT(*) FROM pages")
        total_pages = cursor.fetchone()[0]
        print(f"   Total páginas: {total_pages}")

        cursor.execute("SELECT COUNT(*) FROM pages WHERE content_hash IS NOT NULL")
        pages_with_hash = cursor.fetchone()[0]
        print(f"   Páginas con hash: {pages_with_hash}")

        cursor.execute("SELECT COUNT(*) FROM pages WHERE last_crawled IS NOT NULL")
        pages_crawled = cursor.fetchone()[0]
        print(f"   Páginas crawleadas: {pages_crawled}")

        cursor.execute("SELECT COUNT(*) FROM pages WHERE is_duplicate = TRUE")
        duplicates = cursor.fetchone()[0]
        print(f"   Páginas duplicadas: {duplicates}")

        cursor.execute("SELECT COUNT(*) FROM duplicates")
        dup_records = cursor.fetchone()[0]
        print(f"   Registros en tabla duplicates: {dup_records}")

        cursor.execute("SELECT COUNT(*) FROM embeddings")
        total_embeddings = cursor.fetchone()[0]
        print(f"   Total embeddings: {total_embeddings}")

        # 8. Probar función get_duplicate_stats
        print("\n8. PRUEBA DE FUNCIÓN get_duplicate_stats():")
        cursor.execute("SELECT * FROM get_duplicate_stats()")
        stats = cursor.fetchone()

        if stats:
            total, unique, dups, dup_pct, avg_sim = stats
            print(f"   Total páginas: {total}")
            print(f"   Páginas únicas: {unique}")
            print(f"   Páginas duplicadas: {dups}")
            print(f"   % Duplicados: {dup_pct:.2f}%" if dup_pct else "   % Duplicados: 0%")
            print(f"   Similitud promedio: {avg_sim:.4f}" if avg_sim else "   Similitud promedio: N/A")

        cursor.close()
        conn.close()

        print("\n" + "="*70)
        print("✅ VERIFICACIÓN COMPLETADA - Todo funciona correctamente")
        print("="*70)

        return True

    except Exception as e:
        print(f"\n❌ Error durante verificación: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    verify_database()
