#!/usr/bin/env python
"""
Test del nuevo extractor mejorado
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


async def test_extraction():
    """Probar extracción mejorada"""

    print("="*80)
    print("🧪 TEST DEL NUEVO EXTRACTOR DE CONTENIDO")
    print("="*80)

    test_urls = [
        "https://www.ilerna.es/es/experto-universitario-en-ia-1193",
        "https://www.ilerna.es/fp-madrid/tecnico-superior-en-protesis-dentales-en-madrid-561"
    ]

    scraper = WebScraper(verbose=True)

    for i, url in enumerate(test_urls, 1):
        print(f"\n{'='*80}")
        print(f"PRUEBA {i}: {url}")
        print(f"{'='*80}\n")

        result = await scraper.scrape_url(url)

        if result.success:
            print(f"\n✅ Extracción exitosa")
            print(f"📊 Estadísticas:")
            print(f"   - Title: {result.title}")
            print(f"   - H1: {result.h1}")
            print(f"   - Palabras extraídas: {len(result.content.split())}")
            print(f"   - Caracteres: {len(result.content)}")
            print(f"   - Método de extracción: {result.extraction_method}")

            print(f"\n📖 CONTENIDO EXTRAÍDO (primeros 1500 caracteres):")
            print("-"*80)
            print(result.content[:1500])
            print("-"*80)

            # Verificar que NO haya contenido de formularios
            form_keywords = ['nombre y apellidos', 'escribe tu nombre', 'e-mail',
                           'teléfono', 'código postal', 'descargar el dosier']
            form_found = any(keyword.lower() in result.content.lower() for keyword in form_keywords)

            if form_found:
                print("\n⚠️  ADVERTENCIA: Se detectó contenido de formulario")
                for keyword in form_keywords:
                    if keyword.lower() in result.content.lower():
                        print(f"   - Encontrado: '{keyword}'")
            else:
                print("\n✅ No se detectó contenido de formulario")

        else:
            print(f"\n❌ Error: {result.error}")

        print("\n" + "="*80)

    print("\n✅ PRUEBA COMPLETADA")


if __name__ == "__main__":
    asyncio.run(test_extraction())
