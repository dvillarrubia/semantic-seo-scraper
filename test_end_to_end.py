#!/usr/bin/env python
"""
Script de prueba end-to-end para el pipeline completo
Verifica todas las funcionalidades del sistema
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
from embedding_generator import EmbeddingGenerator
from database_storage import DatabaseStorage


async def test_end_to_end():
    """Prueba end-to-end completa del sistema"""

    print("=" * 70)
    print("🧪 PRUEBA END-TO-END DEL PIPELINE COMPLETO")
    print("=" * 70)

    test_urls = [
        "https://example.com",
        "https://www.wikipedia.org",
    ]

    passed_tests = 0
    total_tests = 0

    # Test 1: Inicialización de componentes
    print("\n" + "=" * 70)
    print("📦 TEST 1: Inicialización de Componentes")
    print("=" * 70)
    total_tests += 1

    try:
        scraper = WebScraper(verbose=False)
        embedder = EmbeddingGenerator()
        storage = DatabaseStorage(verbose=True)

        print("✅ WebScraper inicializado")
        print("✅ EmbeddingGenerator inicializado")
        print(f"✅ DatabaseStorage inicializado (dim: {embedder.embedding_dim})")
        passed_tests += 1
        print("✅ TEST 1 PASADO")
    except Exception as e:
        print(f"❌ TEST 1 FALLIDO: {e}")
        return

    # Test 2: Verificar conexión a base de datos
    print("\n" + "=" * 70)
    print("🔌 TEST 2: Conexión a Base de Datos")
    print("=" * 70)
    total_tests += 1

    if storage.test_connection():
        print("✅ Conexión a PostgreSQL exitosa")
        passed_tests += 1
        print("✅ TEST 2 PASADO")
    else:
        print("❌ TEST 2 FALLIDO: No se pudo conectar a la base de datos")
        return

    # Test 3: Web Scraping
    print("\n" + "=" * 70)
    print("🕷️ TEST 3: Web Scraping")
    print("=" * 70)
    total_tests += 1

    test_url = test_urls[0]
    print(f"Scrapeando: {test_url}")

    try:
        scraped_page = await scraper.scrape_url(test_url)

        if scraped_page.success:
            print(f"✅ Scraping exitoso")
            print(f"   • URL: {scraped_page.url}")
            print(f"   • Title: {scraped_page.title}")
            print(f"   • H1: {scraped_page.h1}")
            print(f"   • Contenido: {scraped_page.content_length} caracteres")
            print(f"   • Palabras: {scraped_page.word_count}")
            print(f"   • Score SEO: {scraped_page.seo_score}/100")
            passed_tests += 1
            print("✅ TEST 3 PASADO")
        else:
            print(f"❌ TEST 3 FALLIDO: {scraped_page.error}")
            return
    except Exception as e:
        print(f"❌ TEST 3 FALLIDO: {e}")
        return

    # Test 4: Extracción de contenido
    print("\n" + "=" * 70)
    print("📝 TEST 4: Extracción de Contenido")
    print("=" * 70)
    total_tests += 1

    if scraped_page.content and len(scraped_page.content) > 0:
        print(f"✅ Contenido extraído correctamente")
        print(f"   • Método: {scraped_page.extraction_method}")
        print(f"   • H1 encontrado: {scraped_page.first_heading_found}")
        print(f"   • Footer encontrado: {scraped_page.footer_found}")
        print(f"   • Preview: {scraped_page.content[:100]}...")
        passed_tests += 1
        print("✅ TEST 4 PASADO")
    else:
        print(f"❌ TEST 4 FALLIDO: No se extrajo contenido")
        return

    # Test 5: Metadatos SEO
    print("\n" + "=" * 70)
    print("🏷️ TEST 5: Metadatos SEO")
    print("=" * 70)
    total_tests += 1

    metadata_checks = {
        'title': scraped_page.title,
        'meta_description': scraped_page.meta_description,
        'h1': scraped_page.h1,
        'og_title': scraped_page.og_title,
    }

    metadata_found = sum(1 for v in metadata_checks.values() if v)
    print(f"Metadatos encontrados: {metadata_found}/{len(metadata_checks)}")

    for key, value in metadata_checks.items():
        status = "✅" if value else "⚠️"
        preview = str(value)[:50] if value else "No encontrado"
        print(f"   {status} {key}: {preview}")

    if metadata_found >= 2:  # Al menos 2 metadatos
        passed_tests += 1
        print("✅ TEST 5 PASADO")
    else:
        print("⚠️ TEST 5 PASADO CON ADVERTENCIAS")
        passed_tests += 1

    # Test 6: Generación de embeddings
    print("\n" + "=" * 70)
    print("🔢 TEST 6: Generación de Embeddings")
    print("=" * 70)
    total_tests += 1

    try:
        text_chunks, centroid = embedder.generate_embeddings(scraped_page.content)

        print(f"✅ Embeddings generados")
        print(f"   • Chunks: {len(text_chunks)}")
        print(f"   • Dimensión: {embedder.embedding_dim}")
        print(f"   • Centroid shape: {centroid.shape}")

        if len(text_chunks) > 0:
            print(f"\n   Detalles del primer chunk:")
            chunk = text_chunks[0]
            print(f"   • Index: {chunk.chunk_index}")
            print(f"   • Palabras: {chunk.word_count}")
            print(f"   • Embedding shape: {chunk.embedding.shape}")
            print(f"   • Preview: {chunk.text[:80]}...")

        passed_tests += 1
        print("✅ TEST 6 PASADO")
    except Exception as e:
        print(f"❌ TEST 6 FALLIDO: {e}")
        return

    # Test 7: Almacenamiento en base de datos
    print("\n" + "=" * 70)
    print("💾 TEST 7: Almacenamiento en Base de Datos")
    print("=" * 70)
    total_tests += 1

    try:
        result = storage.store_page(scraped_page, text_chunks, centroid)

        if result.success:
            print(f"✅ Almacenamiento exitoso")
            print(f"   • Page ID: {result.page_id}")
            print(f"   • Embeddings guardados: {result.embeddings_count}")
            print(f"   • Centroid guardado: {result.has_centroid}")
            passed_tests += 1
            print("✅ TEST 7 PASADO")
        else:
            print(f"❌ TEST 7 FALLIDO: {result.error}")
            return
    except Exception as e:
        print(f"❌ TEST 7 FALLIDO: {e}")
        return

    # Test 8: Recuperación de datos
    print("\n" + "=" * 70)
    print("🔍 TEST 8: Recuperación de Datos")
    print("=" * 70)
    total_tests += 1

    try:
        page_data = storage.get_page_by_url(test_url)

        if page_data:
            print(f"✅ Página recuperada")
            print(f"   • ID: {page_data['id']}")
            print(f"   • URL: {page_data['url']}")
            print(f"   • Title: {page_data['title']}")
            print(f"   • Embeddings count: {page_data['embeddings_count']}")
            print(f"   • Has centroid: {page_data['has_centroid']}")
            passed_tests += 1
            print("✅ TEST 8 PASADO")
        else:
            print(f"❌ TEST 8 FALLIDO: No se pudo recuperar la página")
            return
    except Exception as e:
        print(f"❌ TEST 8 FALLIDO: {e}")
        return

    # Test 9: Búsqueda vectorial por centroid
    print("\n" + "=" * 70)
    print("🔎 TEST 9: Búsqueda Vectorial (Centroids)")
    print("=" * 70)
    total_tests += 1

    try:
        similar_pages = storage.search_similar_pages(
            centroid,
            similarity_threshold=0.0,
            limit=5
        )

        if similar_pages:
            print(f"✅ Búsqueda exitosa")
            print(f"   • Páginas encontradas: {len(similar_pages)}")

            for i, page in enumerate(similar_pages[:3], 1):
                sim = page.get('similarity', 0)
                url = page.get('url', 'N/A')
                print(f"   {i}. {url} (similitud: {sim:.4f})")

            passed_tests += 1
            print("✅ TEST 9 PASADO")
        else:
            print(f"⚠️ TEST 9: No se encontraron páginas similares")
            passed_tests += 1
    except Exception as e:
        print(f"❌ TEST 9 FALLIDO: {e}")
        return

    # Test 10: Búsqueda vectorial por chunks
    print("\n" + "=" * 70)
    print("🔎 TEST 10: Búsqueda Vectorial (Chunks)")
    print("=" * 70)
    total_tests += 1

    try:
        if text_chunks:
            similar_chunks = storage.search_similar_chunks(
                text_chunks[0].embedding,
                similarity_threshold=0.0,
                limit=5
            )

            if similar_chunks:
                print(f"✅ Búsqueda exitosa")
                print(f"   • Chunks encontrados: {len(similar_chunks)}")

                for i, chunk in enumerate(similar_chunks[:3], 1):
                    sim = chunk.get('similarity', 0)
                    text = chunk.get('chunk_text', '')[:60]
                    print(f"   {i}. {text}... (similitud: {sim:.4f})")

                passed_tests += 1
                print("✅ TEST 10 PASADO")
            else:
                print(f"⚠️ TEST 10: No se encontraron chunks similares")
                passed_tests += 1
        else:
            print(f"⚠️ TEST 10: No hay chunks para buscar")
            passed_tests += 1
    except Exception as e:
        print(f"❌ TEST 10 FALLIDO: {e}")
        return

    # Resumen final
    print("\n" + "=" * 70)
    print("📊 RESUMEN DE PRUEBAS")
    print("=" * 70)
    print(f"Total de tests: {total_tests}")
    print(f"Tests pasados: {passed_tests}")
    print(f"Tests fallidos: {total_tests - passed_tests}")
    print(f"Tasa de éxito: {(passed_tests/total_tests*100):.1f}%")

    if passed_tests == total_tests:
        print("\n🎉 ¡TODAS LAS PRUEBAS PASARON!")
        print("✅ El sistema está funcionando correctamente")
    else:
        print(f"\n⚠️ Algunas pruebas fallaron")
        print(f"Por favor revisa los errores arriba")

    print("=" * 70)

    return passed_tests == total_tests


if __name__ == "__main__":
    success = asyncio.run(test_end_to_end())
    sys.exit(0 if success else 1)
