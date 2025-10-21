"""
Script para verificar TODOS los índices en tablas con columnas vector
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import psycopg2
from psycopg2.extras import RealDictCursor


def check_all_indexes():
    """Verifica todos los índices en tablas con columnas vector"""
    conn_params = {
        'host': "127.0.0.1",
        'port': 54323,
        'database': "postgres",
        'user': "postgres",
        'password': "S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY"
    }

    conn = psycopg2.connect(**conn_params)

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            print("="*80)
            print("VERIFICACIÓN DE TODOS LOS ÍNDICES")
            print("="*80)

            # Paso 1: Listar todas las tablas con columnas vector
            print("\n📋 Paso 1: Tablas con columnas vector")
            print("-"*80)

            cur.execute("""
                SELECT DISTINCT
                    c.relname AS table_name,
                    a.attname AS column_name,
                    t.typname AS data_type,
                    pg_size_pretty(pg_relation_size(c.oid)) AS table_size,
                    (SELECT COUNT(*) FROM pg_index WHERE indrelid = c.oid) AS index_count
                FROM pg_attribute a
                JOIN pg_class c ON c.oid = a.attrelid
                JOIN pg_type t ON t.oid = a.atttypid
                WHERE t.typname = 'vector'
                  AND a.attnum > 0
                  AND NOT a.attisdropped
                  AND c.relkind = 'r'
                ORDER BY c.relname, a.attname;
            """)

            tables_with_vector = cur.fetchall()

            for row in tables_with_vector:
                print(f"\n  📊 Tabla: {row['table_name']}")
                print(f"     Columna: {row['column_name']}")
                print(f"     Tipo: {row['data_type']}")
                print(f"     Tamaño: {row['table_size']}")
                print(f"     Índices totales: {row['index_count']}")

            # Paso 2: Listar TODOS los índices (de cualquier tipo) en estas tablas
            print("\n" + "="*80)
            print("📋 Paso 2: Todos los índices en tablas vector")
            print("="*80)

            for table_info in tables_with_vector:
                table_name = table_info['table_name']

                cur.execute("""
                    SELECT
                        i.indexrelid::regclass AS index_name,
                        am.amname AS index_type,
                        a.attname AS column_name,
                        pg_size_pretty(pg_relation_size(i.indexrelid)) AS index_size,
                        pg_get_indexdef(i.indexrelid) AS index_def
                    FROM pg_index i
                    JOIN pg_class c ON c.oid = i.indrelid
                    JOIN pg_am am ON am.oid = (SELECT relam FROM pg_class WHERE oid = i.indexrelid)
                    JOIN pg_attribute a ON a.attrelid = i.indrelid
                        AND a.attnum = ANY(i.indkey)
                    WHERE c.relname = %s
                    ORDER BY i.indexrelid;
                """, (table_name,))

                indexes = cur.fetchall()

                if indexes:
                    print(f"\n  📊 Tabla: {table_name}")
                    print(f"  {'='*76}")

                    for idx in indexes:
                        print(f"\n     🔍 Índice: {idx['index_name']}")
                        print(f"        Tipo: {idx['index_type']}")
                        print(f"        Columna: {idx['column_name']}")
                        print(f"        Tamaño: {idx['index_size']}")
                        print(f"        Definición: {idx['index_def']}")
                else:
                    print(f"\n  ⚠️  Tabla {table_name}: NO tiene índices")

            # Paso 3: Verificar extensión pgvector y versión
            print("\n" + "="*80)
            print("📋 Paso 3: Información de pgvector")
            print("="*80)

            cur.execute("""
                SELECT
                    extname AS extension_name,
                    extversion AS version
                FROM pg_extension
                WHERE extname = 'vector';
            """)

            ext_info = cur.fetchone()

            if ext_info:
                print(f"\n  ✅ Extensión pgvector instalada")
                print(f"     Versión: {ext_info['version']}")
            else:
                print(f"\n  ❌ Extensión pgvector NO instalada")

            # Paso 4: Verificar configuración HNSW
            print("\n" + "="*80)
            print("📋 Paso 4: Configuración HNSW")
            print("="*80)

            try:
                cur.execute("SHOW hnsw.ef_search;")
                ef_search = cur.fetchone()
                print(f"\n  ⚙️  hnsw.ef_search = {ef_search[0]}" if ef_search else "\n  ⚠️  hnsw.ef_search no configurado")
            except:
                print("\n  ⚠️  Configuración HNSW no disponible")

            # Paso 5: Contar registros en cada tabla
            print("\n" + "="*80)
            print("📋 Paso 5: Cantidad de registros")
            print("="*80)

            for table_info in tables_with_vector:
                table_name = table_info['table_name']

                cur.execute(f"SELECT COUNT(*) as count FROM {table_name};")
                count = cur.fetchone()

                print(f"\n  📊 {table_name}: {count['count']:,} registros")

    finally:
        conn.close()


if __name__ == "__main__":
    check_all_indexes()
