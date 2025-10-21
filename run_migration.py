"""
Script para ejecutar migraciones SQL
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import psycopg2
from pathlib import Path

def run_migration(migration_file: str):
    """Ejecuta un archivo de migración SQL"""
    try:
        # Conectar a la base de datos
        conn = psycopg2.connect(
            host='127.0.0.1',
            port=54323,
            database='postgres',
            user='postgres',
            password='S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY'
        )
        cursor = conn.cursor()

        # Leer y ejecutar el archivo SQL
        migration_path = Path(migration_file)
        if not migration_path.exists():
            print(f"❌ Error: Archivo no encontrado: {migration_file}")
            return False

        print(f"🔄 Ejecutando migración: {migration_path.name}")

        with open(migration_path, 'r', encoding='utf-8') as f:
            sql = f.read()

        cursor.execute(sql)
        conn.commit()

        print(f"✅ Migración ejecutada exitosamente: {migration_path.name}")

        cursor.close()
        conn.close()
        return True

    except Exception as e:
        print(f"❌ Error ejecutando migración: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        migration_file = sys.argv[1]
    else:
        migration_file = "migrations/001_add_incremental_crawling.sql"

    success = run_migration(migration_file)
    sys.exit(0 if success else 1)
