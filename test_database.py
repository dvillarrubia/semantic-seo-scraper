"""
Script para probar la conexión y estructura de la base de datos
Verifica que las tablas y funciones estén creadas correctamente
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from supabase import create_client, Client
import numpy as np

# Credenciales de Supabase
SUPABASE_URL = "http://localhost:8000"
# Usar ANON_KEY para operaciones normales (respeta RLS)
SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyAgCiAgICAicm9sZSI6ICJhbm9uIiwKICAgICJpc3MiOiAic3VwYWJhc2UtZGVtbyIsCiAgICAiaWF0IjogMTY0MTc2OTIwMCwKICAgICJleHAiOiAxNzk5NTM1NjAwCn0.dc_X5iR_VP_qT0zsiyj_I_OZ2T9FtRU2BBNWN8Bu4GE"

def test_database_connection():
    """
    Prueba la conexión y estructura de la base de datos
    """
    print("=" * 60)
    print("Prueba de Conexión a Base de Datos Supabase")
    print("=" * 60)

    try:
        # Conectar a Supabase
        print(f"\n🔌 Conectando a Supabase: {SUPABASE_URL}")
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_ANON_KEY)

        # Verificar tabla pages
        print("\n📊 Verificando tabla 'pages'...")
        result = supabase.table("pages").select("*").limit(1).execute()
        print(f"✅ Tabla 'pages' accesible (registros actuales: {len(result.data)})")

        # Verificar tabla embeddings
        print("\n📊 Verificando tabla 'embeddings'...")
        result = supabase.table("embeddings").select("*").limit(1).execute()
        print(f"✅ Tabla 'embeddings' accesible (registros actuales: {len(result.data)})")

        # Verificar tabla page_centroids
        print("\n📊 Verificando tabla 'page_centroids'...")
        result = supabase.table("page_centroids").select("*").limit(1).execute()
        print(f"✅ Tabla 'page_centroids' accesible (registros actuales: {len(result.data)})")

        # Insertar página de prueba
        print("\n📝 Insertando página de prueba...")
        test_page = {
            "url": "https://example.com/test",
            "title": "Página de Prueba",
            "meta_description": "Esta es una página de prueba para el scraper SEO",
            "meta_keywords": "prueba, seo, scraper",
            "h1": "Encabezado Principal de Prueba",
            "content": "Este es el contenido de prueba extraído entre H1 y footer. Contiene información relevante para análisis SEO semántico.",
            "status": "active"
        }

        result = supabase.table("pages").insert(test_page).execute()
        page_id = result.data[0]['id']
        print(f"✅ Página insertada con ID: {page_id}")

        # Insertar embedding de prueba
        print("\n🔢 Insertando embedding de prueba...")
        # Crear un vector de 384 dimensiones (todos ceros por ahora)
        test_embedding = [0.1] * 384  # Vector de prueba

        embedding_data = {
            "page_id": page_id,
            "chunk_index": 0,
            "chunk_text": "Este es el contenido de prueba extraído entre H1 y footer.",
            "embedding": test_embedding
        }

        result = supabase.table("embeddings").insert(embedding_data).execute()
        embedding_id = result.data[0]['id']
        print(f"✅ Embedding insertado con ID: {embedding_id}")

        # Insertar centroid de prueba
        print("\n📍 Insertando centroid de prueba...")
        centroid_data = {
            "page_id": page_id,
            "centroid_embedding": test_embedding,
            "num_chunks": 1
        }

        result = supabase.table("page_centroids").insert(centroid_data).execute()
        print(f"✅ Centroid insertado")

        # Verificar datos insertados
        print("\n🔍 Verificando datos insertados...")
        result = supabase.table("pages").select("*, embeddings(*), page_centroids(*)").eq("id", page_id).execute()

        if result.data:
            page = result.data[0]
            print(f"✅ Página recuperada:")
            print(f"   URL: {page['url']}")
            print(f"   Title: {page['title']}")
            print(f"   Embeddings: {len(page.get('embeddings', []))}")
            print(f"   Centroid: {'Sí' if page.get('page_centroids') else 'No'}")

        # Limpiar datos de prueba
        print("\n🗑️  Limpiando datos de prueba...")
        supabase.table("pages").delete().eq("id", page_id).execute()
        print("✅ Datos de prueba eliminados")

        print("\n" + "=" * 60)
        print("✅ ¡TODAS LAS PRUEBAS PASARON!")
        print("=" * 60)
        print("\n📋 Resumen:")
        print("  • Conexión a Supabase: ✅")
        print("  • Tabla pages: ✅")
        print("  • Tabla embeddings: ✅")
        print("  • Tabla page_centroids: ✅")
        print("  • Inserción de datos: ✅")
        print("  • Vectores pgvector (384 dim): ✅")
        print("\n🎉 Base de datos lista para el scraper SEO!")

        return True

    except Exception as e:
        print(f"\n❌ Error durante las pruebas: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_database_connection()

    if not success:
        sys.exit(1)
