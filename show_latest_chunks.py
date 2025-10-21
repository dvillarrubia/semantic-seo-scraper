#!/usr/bin/env python
"""
Mostrar los chunks de las últimas páginas extraídas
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


def show_latest_chunks():
    """Mostrar chunks de las últimas 5 páginas"""

    print("="*80)
    print("📊 CHUNKS DE LAS ÚLTIMAS EXTRACCIONES")
    print("="*80)

    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=54323,
            database="postgres",
            user="postgres",
            password="S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY",
            cursor_factory=RealDictCursor
        )
        cursor = conn.cursor()

        # Obtener las últimas 5 páginas
        cursor.execute("""
            SELECT
                id,
                url,
                title,
                h1,
                LENGTH(content) as content_length,
                scraped_at
            FROM pages
            ORDER BY scraped_at DESC
            LIMIT 5
        """)

        pages = cursor.fetchall()

        if not pages:
            print("⚠️  No se encontraron páginas")
            return

        for i, page in enumerate(pages, 1):
            print(f"\n{'='*80}")
            print(f"PÁGINA {i}: {page['title']}")
            print(f"{'='*80}")
            print(f"🔗 URL: {page['url']}")
            print(f"🏷️  H1: {page['h1']}")
            print(f"📏 Contenido: {page['content_length']} caracteres")
            print(f"🕒 Scrapeado: {page['scraped_at']}")

            # Obtener chunks de esta página
            cursor.execute("""
                SELECT
                    chunk_index,
                    chunk_text,
                    LENGTH(chunk_text) as chunk_length
                FROM embeddings
                WHERE page_id = %s
                ORDER BY chunk_index
            """, (page['id'],))

            chunks = cursor.fetchall()

            print(f"\n📦 Total de chunks: {len(chunks)}")

            for chunk in chunks:
                print(f"\n{'-'*80}")
                print(f"CHUNK #{chunk['chunk_index']} ({chunk['chunk_length']} caracteres)")
                print(f"{'-'*80}")

                # Mostrar el contenido completo del chunk
                print(chunk['chunk_text'])
                print(f"{'-'*80}")

            # Mostrar centroid info
            cursor.execute("""
                SELECT num_chunks
                FROM page_centroids
                WHERE page_id = %s
            """, (page['id'],))

            centroid = cursor.fetchone()
            if centroid:
                print(f"\n✅ Centroid generado (basado en {centroid['num_chunks']} chunks)")

        cursor.close()
        conn.close()

        print("\n" + "="*80)
        print("✅ VISUALIZACIÓN COMPLETADA")
        print("="*80)

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    show_latest_chunks()
