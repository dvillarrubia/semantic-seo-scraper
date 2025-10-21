#!/usr/bin/env python
"""
Script para inspeccionar el contenido scrapeado y almacenado en la BD
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from web_scraper import WebScraper
from database_storage import DatabaseStorage


async def inspect_stored_content():
    """Inspeccionar contenido almacenado en la BD"""

    db = DatabaseStorage()

    # Verificar conexión
    if not db.test_connection():
        print("❌ No se pudo conectar a la base de datos")
        return

    print("✅ Conectado a la base de datos\n")

    # Obtener las últimas 5 páginas de Ilerna
    print("="*80)
    print("📄 PÁGINAS ALMACENADAS DE ILERNA.ES")
    print("="*80)

    query = """
        SELECT
            id,
            url,
            title,
            h1,
            meta_description,
            LENGTH(main_content) as content_length,
            word_count,
            seo_score,
            main_content
        FROM pages
        WHERE url LIKE '%ilerna.es%'
        ORDER BY scraped_at DESC
        LIMIT 5
    """

    result = db.client.table('pages').select('*').like('url', '%ilerna.es%').order('scraped_at', desc=True).limit(5).execute()

    if not result.data:
        print("⚠️  No se encontraron páginas de Ilerna.es")
        return

    for i, page in enumerate(result.data, 1):
        print(f"\n{'='*80}")
        print(f"PÁGINA {i}: {page['url']}")
        print(f"{'='*80}")
        print(f"📌 ID: {page['id']}")
        print(f"📝 Title: {page.get('title', 'N/A')}")
        print(f"🏷️  H1: {page.get('h1', 'N/A')}")
        print(f"📄 Meta Description: {page.get('meta_description', 'N/A')[:100] if page.get('meta_description') else 'N/A'}...")
        print(f"📊 Palabras: {page.get('word_count', 0)}")
        print(f"⭐ SEO Score: {page.get('seo_score', 0)}/100")
        print(f"📏 Longitud contenido: {len(page.get('main_content', ''))} caracteres")

        # Mostrar preview del contenido
        content = page.get('main_content', '')
        print(f"\n📖 PREVIEW DEL CONTENIDO (primeros 500 caracteres):")
        print("-"*80)
        print(content[:500] + "..." if len(content) > 500 else content)
        print("-"*80)

        # Mostrar estadísticas de embeddings
        embeddings_result = db.client.table('embeddings').select('id').eq('page_id', page['id']).execute()
        print(f"\n🔢 Embeddings: {len(embeddings_result.data) if embeddings_result.data else 0}")


async def compare_live_vs_stored():
    """Comparar contenido en vivo vs almacenado"""

    print("\n" + "="*80)
    print("🔍 COMPARACIÓN: CONTENIDO EN VIVO VS ALMACENADO")
    print("="*80)

    # Tomar una URL de ejemplo
    test_url = "https://www.ilerna.es/es/experto-universitario-en-ia-1193"

    print(f"\n🌐 URL de prueba: {test_url}")

    # Scrapear en vivo
    print("\n📥 Scrapeando contenido en vivo...")
    scraper = WebScraper()
    result = await scraper.scrape_url(test_url)

    if result['success']:
        print(f"✅ Scraping exitoso")
        print(f"📊 Contenido en vivo:")
        print(f"   - Title: {result['data']['seo_metadata']['title']}")
        print(f"   - H1: {result['data']['seo_metadata']['h1']}")
        print(f"   - Palabras: {result['data']['word_count']}")
        print(f"   - Longitud: {len(result['data']['main_content'])} caracteres")
        print(f"   - Método extracción: {result['data']['extraction_method']}")

        print(f"\n📖 Preview contenido en vivo (primeros 1000 caracteres):")
        print("-"*80)
        print(result['data']['main_content'][:1000])
        print("-"*80)

        # Comparar con BD
        db = DatabaseStorage()
        stored = db.client.table('pages').select('*').eq('url', test_url).execute()

        if stored.data:
            stored_page = stored.data[0]
            print(f"\n💾 Contenido almacenado en BD:")
            print(f"   - Title: {stored_page.get('title')}")
            print(f"   - H1: {stored_page.get('h1')}")
            print(f"   - Palabras: {stored_page.get('word_count')}")
            print(f"   - Longitud: {len(stored_page.get('main_content', ''))} caracteres")

            print(f"\n📖 Preview contenido almacenado (primeros 1000 caracteres):")
            print("-"*80)
            print(stored_page.get('main_content', '')[:1000])
            print("-"*80)

            # Comparar diferencias
            print(f"\n📊 DIFERENCIAS:")
            live_length = len(result['data']['main_content'])
            stored_length = len(stored_page.get('main_content', ''))
            diff = abs(live_length - stored_length)
            diff_percent = (diff / live_length * 100) if live_length > 0 else 0

            print(f"   - Diferencia de longitud: {diff} caracteres ({diff_percent:.1f}%)")
            print(f"   - Contenido igual: {'✅' if result['data']['main_content'] == stored_page.get('main_content') else '❌'}")
    else:
        print(f"❌ Error al scrapear: {result['error']}")

    await scraper.close()


async def analyze_extraction_methods():
    """Analizar qué método de extracción se está usando"""

    print("\n" + "="*80)
    print("🔬 ANÁLISIS DE MÉTODOS DE EXTRACCIÓN")
    print("="*80)

    # Probar con una página de Ilerna
    test_url = "https://www.ilerna.es/fp-madrid/tecnico-superior-en-protesis-dentales-en-madrid-561"

    scraper = WebScraper()
    result = await scraper.scrape_url(test_url)

    if result['success']:
        data = result['data']
        print(f"\n📄 URL: {test_url}")
        print(f"✅ Método de extracción: {data['extraction_method']}")
        print(f"📊 Estadísticas:")
        print(f"   - H1 encontrado: {'✅' if data['seo_metadata'].get('h1') else '❌'}")
        print(f"   - Footer encontrado: {'✅' if 'footer' in data['extraction_method'] else '❌'}")
        print(f"   - Contenido extraído: {len(data['main_content'])} caracteres")
        print(f"   - Palabras: {data['word_count']}")

        # Mostrar HTML original para debugging
        print(f"\n🔍 Debugging - Estructura HTML:")
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(data.get('raw_html', ''), 'html.parser')

        # Buscar todos los headings
        headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        print(f"   - Total headings encontrados: {len(headings)}")
        if headings:
            print(f"   - Primer heading: <{headings[0].name}>{headings[0].get_text(strip=True)[:50]}...")

        # Buscar footers
        footers = soup.find_all('footer')
        print(f"   - Footers encontrados: {len(footers)}")

        # Buscar elementos con class/id footer
        footer_like = soup.find_all(class_=lambda x: x and 'footer' in x.lower() if x else False)
        print(f"   - Elementos con class 'footer': {len(footer_like)}")

        # Mostrar todo el texto visible de la página
        print(f"\n📄 TODO EL TEXTO VISIBLE (primeros 2000 caracteres):")
        print("-"*80)
        all_text = soup.get_text(separator=' ', strip=True)
        print(all_text[:2000])
        print("-"*80)
        print(f"Total caracteres de texto visible: {len(all_text)}")

    await scraper.close()


async def main():
    """Función principal"""

    print("="*80)
    print("🔍 INSPECCIÓN DE CONTENIDO SCRAPEADO")
    print("="*80)

    # 1. Ver contenido almacenado
    await inspect_stored_content()

    # 2. Comparar en vivo vs almacenado
    await compare_live_vs_stored()

    # 3. Analizar métodos de extracción
    await analyze_extraction_methods()

    print("\n" + "="*80)
    print("✅ INSPECCIÓN COMPLETADA")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
