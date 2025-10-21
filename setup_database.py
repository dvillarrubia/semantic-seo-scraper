"""
Script para crear el esquema de base de datos en Supabase
Ejecuta el archivo schema.sql en la base de datos
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from supabase import create_client, Client
from pathlib import Path

# Credenciales de Supabase (desde .env del proyecto)
SUPABASE_URL = "http://localhost:8000"
SUPABASE_SERVICE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyAgCiAgICAicm9sZSI6ICJzZXJ2aWNlX3JvbGUiLAogICAgImlzcyI6ICJzdXBhYmFzZS1kZW1vIiwKICAgICJpYXQiOiAxNjQxNzY5MjAwLAogICAgImV4cCI6IDE3OTk1MzU2MDAKfQ.DaYlNEoUrrEn2Ig7tqibS-PHK5vgusbcbo7X36XVt4Q"

def setup_database():
    """
    Crea el esquema de base de datos ejecutando SQL directamente
    """
    print("=" * 60)
    print("Configuración de Base de Datos para SEO Scraper")
    print("=" * 60)

    # Leer archivo SQL
    schema_path = Path(__file__).parent / "schema.sql"

    if not schema_path.exists():
        print(f"❌ Error: No se encontró el archivo schema.sql en {schema_path}")
        return False

    with open(schema_path, 'r', encoding='utf-8') as f:
        schema_sql = f.read()

    print(f"\n📄 Leyendo schema desde: {schema_path}")
    print(f"   Tamaño del script: {len(schema_sql)} caracteres")

    try:
        # Conectar a Supabase
        print(f"\n🔌 Conectando a Supabase: {SUPABASE_URL}")
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

        # Nota: El cliente Python de Supabase no soporta ejecución directa de SQL
        # Necesitamos usar psycopg2 para conectar directamente a PostgreSQL
        print("\n⚠️  El cliente de Supabase no soporta ejecución directa de SQL.")
        print("    Para crear el esquema, sigue estos pasos:")
        print("\n" + "=" * 60)
        print("OPCIÓN 1: Usar Supabase Studio (Recomendado)")
        print("=" * 60)
        print("1. Abre http://localhost:8000 en tu navegador")
        print("2. Inicia sesión con:")
        print("   Usuario: admin")
        print("   Contraseña: Admin2025!SecurePassword#Supabase")
        print("3. Ve a 'SQL Editor' en el menú lateral")
        print("4. Copia y pega el contenido del archivo 'schema.sql'")
        print("5. Haz clic en 'Run' para ejecutar el script")

        print("\n" + "=" * 60)
        print("OPCIÓN 2: Usar psql (Línea de comandos)")
        print("=" * 60)
        print("Ejecuta este comando en tu terminal:")
        print(f"psql -h localhost -p 5432 -U postgres -d postgres -f schema.sql")
        print("\nContraseña de PostgreSQL:")
        print("S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY")

        print("\n" + "=" * 60)
        print("📋 Resumen del Schema")
        print("=" * 60)
        print("Tablas que se crearán:")
        print("  • pages - Páginas scrapeadas con metadatos SEO")
        print("  • embeddings - Vectores de chunks de contenido (384 dim)")
        print("  • page_centroids - Vectores promedio por página")
        print("\nÍndices HNSW para búsqueda vectorial eficiente")
        print("Funciones SQL:")
        print("  • search_similar_pages() - Buscar páginas similares")
        print("  • search_similar_chunks() - Buscar chunks similares")
        print("\nVista:")
        print("  • scraping_stats - Estadísticas de scraping")
        print("=" * 60)

        return True

    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = setup_database()

    if success:
        print("\n✅ Instrucciones mostradas correctamente")
        print("\n💡 Después de ejecutar el schema, puedes probar la conexión")
        print("   ejecutando: python test_database.py")
    else:
        print("\n❌ Falló la configuración")
        sys.exit(1)
