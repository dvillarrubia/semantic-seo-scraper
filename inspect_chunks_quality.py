"""
Script para inspeccionar la calidad de los chunks semánticos
Muestra páginas con sus chunks para verificar coherencia y relevancia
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
import random
from typing import List, Dict

# Configuración de PostgreSQL (conexión directa)
DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 54323,
    'database': 'postgres',
    'user': 'postgres',
    'password': 'S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY'
}

def get_connection():
    """Conectar a PostgreSQL"""
    return psycopg2.connect(**DB_CONFIG)

def get_pages_by_type(page_type: str, limit: int = 3) -> List[Dict]:
    """Obtener páginas por tipo"""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        cursor.execute("""
            SELECT id, url, title, meta_description, content_length, scraped_at
            FROM pages
            WHERE url ILIKE %s
            ORDER BY scraped_at DESC
            LIMIT %s
        """, (f"%{page_type}%", limit))

        return [dict(row) for row in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()

def get_chunks_for_page(page_id: str) -> List[Dict]:
    """Obtener todos los chunks de una página"""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        cursor.execute("""
            SELECT chunk_text, chunk_index
            FROM embeddings
            WHERE page_id = %s
            ORDER BY chunk_index
        """, (page_id,))

        rows = cursor.fetchall()
        # Calcular word_count manualmente
        result = []
        for row in rows:
            row_dict = dict(row)
            row_dict['word_count'] = len(row_dict['chunk_text'].split())
            result.append(row_dict)

        return result
    finally:
        cursor.close()
        conn.close()

def print_page_with_chunks(page: Dict, chunks: List[Dict]):
    """Imprime una página con sus chunks de forma legible"""
    print("\n" + "="*80)
    print(f"📄 URL: {page['url']}")
    print(f"📌 Título: {page['title']}")

    meta_desc = page['meta_description'] if page['meta_description'] else 'N/A'
    if len(meta_desc) > 100:
        meta_desc = meta_desc[:100] + "..."
    print(f"📝 Meta Description: {meta_desc}")

    print(f"📊 Content Length: {page['content_length']} caracteres")
    print(f"🕒 Scrapeado: {page['scraped_at']}")
    print(f"📦 Total Chunks: {len(chunks)}")
    print("="*80)

    for i, chunk in enumerate(chunks, 1):
        print(f"\n--- Chunk #{chunk['chunk_index'] + 1} ({chunk['word_count']} palabras) ---")
        print(chunk['chunk_text'])
        print()

        # Separador visual entre chunks
        if i < len(chunks):
            print("─" * 80)

def analyze_chunk_quality(chunks: List[Dict]) -> Dict:
    """Analiza la calidad de los chunks"""
    if not chunks:
        return {"error": "No chunks found"}

    word_counts = [c['word_count'] for c in chunks]
    chunk_lengths = [len(c['chunk_text']) for c in chunks]

    return {
        "total_chunks": len(chunks),
        "avg_words_per_chunk": sum(word_counts) / len(word_counts),
        "min_words": min(word_counts),
        "max_words": max(word_counts),
        "avg_chars_per_chunk": sum(chunk_lengths) / len(chunk_lengths),
        "total_words": sum(word_counts),
        "total_chars": sum(chunk_lengths)
    }

def get_statistics():
    """Obtener estadísticas generales de chunks"""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    try:
        # Obtener muestra de páginas
        cursor.execute("""
            SELECT id, url
            FROM pages
            WHERE url ILIKE '%aldi.es%'
            ORDER BY RANDOM()
            LIMIT 20
        """)

        sample_pages = cursor.fetchall()

        all_metrics = []
        for page in sample_pages:
            chunks = get_chunks_for_page(page['id'])
            if chunks:
                metrics = analyze_chunk_quality(chunks)
                all_metrics.append(metrics)

        if all_metrics:
            print("\n" + "="*80)
            print("📊 ESTADÍSTICAS GENERALES DE CHUNKS")
            print("="*80)
            print(f"Páginas analizadas: {len(all_metrics)}")
            print(f"\nPromedio de chunks por página: {sum(m['total_chunks'] for m in all_metrics) / len(all_metrics):.1f}")
            print(f"Promedio de palabras por chunk: {sum(m['avg_words_per_chunk'] for m in all_metrics) / len(all_metrics):.1f}")
            print(f"Palabras mínimas en chunk: {min(m['min_words'] for m in all_metrics)}")
            print(f"Palabras máximas en chunk: {max(m['max_words'] for m in all_metrics)}")
            print(f"Promedio de caracteres por chunk: {sum(m['avg_chars_per_chunk'] for m in all_metrics) / len(all_metrics):.0f}")
    finally:
        cursor.close()
        conn.close()

def main():
    """Función principal"""
    print("=" * 80)
    print("🔍 Inspector de Calidad de Chunks Semánticos")
    print("=" * 80)

    # Menú de opciones
    print("\n¿Qué quieres inspeccionar?")
    print("1. Productos/Ofertas")
    print("2. Páginas de tiendas/supermercados")
    print("3. Recetas")
    print("4. Páginas corporativas (somos-aldi)")
    print("5. Ver estadísticas generales de chunks")

    choice = input("\nElige opción (1-5): ").strip()

    pages = []

    if choice == "1":
        print("\n🛒 Obteniendo páginas de productos/ofertas...")
        pages = get_pages_by_type("ofertas", 3)

    elif choice == "2":
        print("\n🏪 Obteniendo páginas de supermercados...")
        pages = get_pages_by_type("supermercados", 3)

    elif choice == "3":
        print("\n🍳 Obteniendo páginas de recetas...")
        pages = get_pages_by_type("recetas", 3)

    elif choice == "4":
        print("\n🏢 Obteniendo páginas corporativas...")
        pages = get_pages_by_type("somos-aldi", 3)

    elif choice == "5":
        print("\n📊 Calculando estadísticas generales...")
        get_statistics()
        return

    else:
        print("❌ Opción no válida")
        return

    if not pages:
        print("❌ No se encontraron páginas")
        return

    print(f"\n✅ Encontradas {len(pages)} páginas\n")

    # Procesar cada página
    for i, page in enumerate(pages, 1):
        chunks = get_chunks_for_page(page['id'])

        if not chunks:
            print(f"⚠️  Página sin chunks: {page['url']}")
            continue

        # Analizar calidad
        quality = analyze_chunk_quality(chunks)

        # Mostrar página con chunks
        print_page_with_chunks(page, chunks)

        # Mostrar métricas de calidad
        print("\n" + "─"*80)
        print("📊 MÉTRICAS DE CALIDAD DE CHUNKS:")
        print(f"   Total chunks: {quality['total_chunks']}")
        print(f"   Promedio palabras/chunk: {quality['avg_words_per_chunk']:.1f}")
        print(f"   Rango palabras: {quality['min_words']} - {quality['max_words']}")
        print(f"   Promedio caracteres/chunk: {quality['avg_chars_per_chunk']:.0f}")
        print(f"   Total palabras: {quality['total_words']}")
        print("─"*80)

        # Preguntar si continuar
        if i < len(pages):
            input("\n▶ Presiona Enter para ver la siguiente página...")

if __name__ == "__main__":
    main()
