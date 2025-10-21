#!/usr/bin/env python
"""
Script simple para inspeccionar el contenido scrapeado
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import psycopg2
import asyncio
from web_scraper import WebScraper


def inspect_database():
    """Inspeccionar contenido en la base de datos"""

    print("="*80)
    print("📊 INSPECCIÓN DE BASE DE DATOS - ILERNA.ES")
    print("="*80)

    try:
        conn = psycopg2.connect(
            host="127.0.0.1",
            port=54323,
            database="postgres",
            user="postgres",
            password="S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY"
        )
        cursor = conn.cursor()

        # Obtener páginas de Ilerna
        cursor.execute("""
            SELECT
                id,
                url,
                title,
                h1,
                meta_description,
                LENGTH(content) as content_length,
                content
            FROM pages
            WHERE url LIKE '%ilerna.es%'
            ORDER BY created_at DESC
            LIMIT 3
        """)

        rows = cursor.fetchall()

        if not rows:
            print("⚠️  No se encontraron páginas de Ilerna.es")
            return

        for i, row in enumerate(rows, 1):
            page_id, url, title, h1, meta_desc, content_len, content = row

            print(f"\n{'='*80}")
            print(f"PÁGINA {i}")
            print(f"{'='*80}")
            print(f"🔗 URL: {url}")
            print(f"📝 Title: {title}")
            print(f"🏷️  H1: {h1}")
            print(f"📄 Meta Desc: {meta_desc[:100] if meta_desc else 'N/A'}...")
            print(f"📏 Longitud contenido: {content_len} caracteres")

            print(f"\n📖 CONTENIDO COMPLETO:")
            print("-"*80)
            print(content if content else "⚠️ VACÍO")
            print("-"*80)

            # Contar embeddings
            cursor.execute("SELECT COUNT(*) FROM embeddings WHERE page_id = %s", (page_id,))
            emb_count = cursor.fetchone()[0]
            print(f"\n🔢 Embeddings: {emb_count}")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


async def compare_with_live():
    """Comparar con scraping en vivo"""

    print("\n" + "="*80)
    print("🔍 COMPARACIÓN CON SCRAPING EN VIVO")
    print("="*80)

    test_url = "https://www.ilerna.es/es/experto-universitario-en-ia-1193"

    print(f"\n🌐 URL: {test_url}")
    print("\n📥 Scrapeando en vivo...")

    scraper = WebScraper(verbose=True)
    result = await scraper.scrape_url(test_url)

    if result.success:
        print(f"\n✅ Scraping exitoso")
        print(f"📊 Estadísticas:")
        print(f"   - Title: {result.title}")
        print(f"   - H1: {result.h1}")
        print(f"   - Contenido: {len(result.content)} caracteres")
        print(f"   - Palabras: {len(result.content.split()) if result.content else 0}")

        print(f"\n📖 CONTENIDO EXTRAÍDO (completo):")
        print("-"*80)
        print(result.content)
        print("-"*80)

        # Comparar con BD
        try:
            conn = psycopg2.connect(
                host="127.0.0.1",
                port=54323,
                database="postgres",
                user="postgres",
                password="S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY"
            )
            cursor = conn.cursor()

            cursor.execute("SELECT content, LENGTH(content) FROM pages WHERE url = %s", (test_url,))
            row = cursor.fetchone()

            if row:
                stored_content, stored_len = row
                print(f"\n💾 CONTENIDO EN BD:")
                print(f"   - Longitud: {stored_len} caracteres")
                print("-"*80)
                print(stored_content)
                print("-"*80)

                # Comparación
                print(f"\n📊 COMPARACIÓN:")
                print(f"   - En vivo: {len(result.content)} caracteres")
                print(f"   - En BD: {stored_len} caracteres")
                print(f"   - Diferencia: {abs(len(result.content) - stored_len)} caracteres")
                print(f"   - ¿Son iguales? {'✅ SÍ' if result.content == stored_content else '❌ NO'}")

            cursor.close()
            conn.close()

        except Exception as e:
            print(f"❌ Error BD: {e}")

    else:
        print(f"❌ Error scrapeando: {result.error}")

    await scraper.close()


async def analyze_extraction():
    """Analizar el proceso de extracción"""

    print("\n" + "="*80)
    print("🔬 ANÁLISIS DEL PROCESO DE EXTRACCIÓN")
    print("="*80)

    from content_extractor import ContentExtractor
    from bs4 import BeautifulSoup

    # Scrapear una página
    test_url = "https://www.ilerna.es/fp-madrid/tecnico-superior-en-protesis-dentales-en-madrid-561"

    print(f"\n🌐 URL: {test_url}")
    print("📥 Scrapeando...")

    scraper = WebScraper(verbose=False)
    result = await scraper.scrape_url(test_url)

    if result.success:
        # Analizar HTML
        soup = BeautifulSoup(result.raw_html, 'html.parser')

        # Buscar headings
        all_headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        print(f"\n🏷️  Headings encontrados: {len(all_headings)}")
        for i, h in enumerate(all_headings[:10], 1):  # Primeros 10
            text = h.get_text(strip=True)[:80]
            print(f"   {i}. <{h.name}> {text}")

        # Buscar footers
        footers = soup.find_all('footer')
        print(f"\n👣 Footers encontrados: {len(footers)}")

        # Buscar elementos con class/id footer-like
        footer_divs = soup.find_all(attrs={'class': lambda x: x and 'footer' in str(x).lower() if x else False})
        print(f"📦 DIVs con 'footer' en class: {len(footer_divs)}")

        footer_ids = soup.find_all(attrs={'id': lambda x: x and 'footer' in str(x).lower() if x else False})
        print(f"🆔 Elementos con 'footer' en id: {len(footer_ids)}")

        # Obtener TODO el texto visible
        all_text = soup.get_text(separator=' ', strip=True)
        print(f"\n📄 Todo el texto visible: {len(all_text)} caracteres")
        print(f"   Palabras totales: {len(all_text.split())}")

        # Mostrar fragmento del texto completo
        print(f"\n📖 FRAGMENTO DEL TEXTO COMPLETO (primeros 2000 chars):")
        print("-"*80)
        print(all_text[:2000])
        print("-"*80)

        # Contenido extraído por ContentExtractor
        print(f"\n✂️  CONTENIDO EXTRAÍDO POR ContentExtractor:")
        print(f"   Longitud: {len(result.content)} caracteres")
        print(f"   Palabras: {len(result.content.split())}")
        print("-"*80)
        print(result.content[:2000] if result.content else "⚠️ VACÍO")
        print("-"*80)

        # Calcular diferencia
        diff = len(all_text) - len(result.content)
        diff_percent = (diff / len(all_text) * 100) if len(all_text) > 0 else 0
        print(f"\n⚠️  DIFERENCIA:")
        print(f"   - Texto total en HTML: {len(all_text)} chars")
        print(f"   - Texto extraído: {len(result.content)} chars")
        print(f"   - Perdido: {diff} chars ({diff_percent:.1f}%)")

    await scraper.close()


async def main():
    # 1. Inspeccionar BD
    inspect_database()

    # 2. Comparar con vivo
    await compare_with_live()

    # 3. Analizar extracción
    await analyze_extraction()

    print("\n" + "="*80)
    print("✅ INSPECCIÓN COMPLETADA")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
