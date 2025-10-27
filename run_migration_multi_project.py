#!/usr/bin/env python
"""
Script para ejecutar la migración multi-proyecto en la base de datos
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
from config import DatabaseConfig


def run_migration():
    """Ejecuta el script de migración SQL"""
    print("="*80)
    print("MIGRACIÓN MULTI-PROYECTO")
    print("="*80)

    # Leer el archivo SQL
    migration_file = Path(__file__).parent / "migrations" / "001_add_multi_project.sql"

    if not migration_file.exists():
        print(f"❌ No se encontró el archivo de migración: {migration_file}")
        return False

    print(f"\n📄 Leyendo migración: {migration_file}")

    with open(migration_file, 'r', encoding='utf-8') as f:
        sql_script = f.read()

    print(f"✅ Migración leída ({len(sql_script)} caracteres)")

    # Conectar a la base de datos
    print("\n🔌 Conectando a la base de datos...")

    try:
        config = DatabaseConfig()
        conn = psycopg2.connect(
            host=config.db_host,
            port=config.db_port,
            database=config.db_name,
            user=config.db_user,
            password=config.db_password
        )

        print("✅ Conexión establecida")

        # Ejecutar migración
        print("\n🚀 Ejecutando migración...")
        print("-"*80)

        cursor = conn.cursor()

        # Capturar mensajes de NOTICE/INFO
        def notice_receiver(notice):
            if notice.severity in ('NOTICE', 'INFO'):
                print(f"   {notice.message_primary}")

        conn.notices = []

        # Ejecutar el script
        cursor.execute(sql_script)

        # Mostrar notices
        for notice in conn.notices:
            print(f"   {notice.rstrip()}")

        conn.commit()
        cursor.close()
        conn.close()

        print("-"*80)
        print("\n✅ Migración ejecutada exitosamente")

        # Verificar tablas creadas
        print("\n🔍 Verificando tablas creadas...")

        conn = psycopg2.connect(
            host=config.db_host,
            port=config.db_port,
            database=config.db_name,
            user=config.db_user,
            password=config.db_password
        )

        cursor = conn.cursor()

        # Verificar projects
        cursor.execute("SELECT COUNT(*) FROM projects")
        projects_count = cursor.fetchone()[0]
        print(f"   ✅ Tabla 'projects': {projects_count} registros")

        # Verificar sources
        cursor.execute("SELECT COUNT(*) FROM sources")
        sources_count = cursor.fetchone()[0]
        print(f"   ✅ Tabla 'sources': {sources_count} registros")

        # Verificar columnas en pages
        cursor.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'pages' AND column_name IN ('project_id', 'source_id', 'content_hash')
            ORDER BY column_name
        """)
        new_columns = [row[0] for row in cursor.fetchall()]
        print(f"   ✅ Nuevas columnas en 'pages': {', '.join(new_columns)}")

        # Verificar funciones
        cursor.execute("""
            SELECT routine_name
            FROM information_schema.routines
            WHERE routine_schema = 'public'
            AND routine_name IN ('get_or_create_project', 'get_or_create_source', 'search_similar_pages', 'search_similar_chunks')
            ORDER BY routine_name
        """)
        functions = [row[0] for row in cursor.fetchall()]
        print(f"   ✅ Funciones disponibles: {', '.join(functions)}")

        # Verificar vistas
        cursor.execute("""
            SELECT table_name
            FROM information_schema.views
            WHERE table_schema = 'public'
            AND table_name IN ('project_stats', 'source_stats')
            ORDER BY table_name
        """)
        views = [row[0] for row in cursor.fetchall()]
        print(f"   ✅ Vistas disponibles: {', '.join(views)}")

        cursor.close()
        conn.close()

        print("\n" + "="*80)
        print("✅ MIGRACIÓN COMPLETADA EXITOSAMENTE")
        print("="*80)
        print("\n📚 Próximos pasos:")
        print("   1. Crear proyectos: python manage_projects.py create-project --name \"Mi Proyecto\"")
        print("   2. Crear sources: python manage_projects.py create-source --project mi-proyecto --name \"Cliente Principal\" --type client")
        print("   3. Crawlear con proyectos: python run_crawler.py crawl --domain example.com --project mi-proyecto --source cliente-principal")
        print()

        return True

    except psycopg2.Error as e:
        print(f"\n❌ Error de base de datos:")
        print(f"   {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

    except Exception as e:
        print(f"\n❌ Error inesperado:")
        print(f"   {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
