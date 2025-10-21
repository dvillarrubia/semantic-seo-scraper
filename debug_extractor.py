#!/usr/bin/env python
"""Debug del extractor"""
import sys
import os
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from web_scraper import WebScraper
from bs4 import BeautifulSoup, Comment
import re

async def debug():
    url = "https://www.ilerna.es/es/experto-universitario-en-ia-1193"

    scraper = WebScraper(verbose=False)
    result = await scraper.scrape_url(url)

    if result.success:
        soup = BeautifulSoup(result.raw_html, 'html.parser')

        print("="*80)
        print("ANTES DE LIMPIAR")
        print("="*80)

        # Buscar H1
        h1_original = soup.find('h1')
        print(f"H1 encontrado: {h1_original.get_text() if h1_original else 'NO'}")

        # Buscar footer
        footer_original = soup.find('footer')
        print(f"Footer encontrado: {'SÍ' if footer_original else 'NO'}")

        # Ahora limpiar
        print("\n" + "="*80)
        print("LIMPIANDO...")
        print("="*80)

        # Eliminar scripts, styles
        for element in soup(['script', 'style', 'noscript', 'svg', 'iframe']):
            element.decompose()

        # Eliminar comentarios
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()

        # Eliminar formularios
        forms_removed = len(soup.find_all('form'))
        for form in soup.find_all('form'):
            form.decompose()
        print(f"Formularios eliminados: {forms_removed}")

        # Eliminar navegación
        navs_removed = len(soup.find_all('nav'))
        for nav in soup.find_all('nav'):
            nav.decompose()
        print(f"Navs eliminados: {navs_removed}")

        # Eliminar por patrones
        unwanted_patterns = [
            r'form', r'contact', r'newsletter', r'subscribe', r'signup',
            r'menu', r'nav', r'navigation', r'breadcrumb',
            r'popup', r'modal', r'cookie', r'banner',
            r'sidebar', r'widget', r'advertisement', r'ad-',
            r'social', r'share', r'follow', r'promo',
            r'download', r'cta', r'call-to-action'
        ]

        total_removed = 0
        for pattern in unwanted_patterns:
            by_class = soup.find_all(attrs={'class': re.compile(pattern, re.IGNORECASE)})
            by_id = soup.find_all(attrs={'id': re.compile(pattern, re.IGNORECASE)})
            total_removed += len(by_class) + len(by_id)
            for elem in by_class + by_id:
                elem.decompose()

        print(f"Elementos eliminados por patrones: {total_removed}")

        print("\n" + "="*80)
        print("DESPUÉS DE LIMPIAR")
        print("="*80)

        # Buscar H1 después
        h1_after = soup.find('h1')
        print(f"H1 encontrado: {h1_after.get_text() if h1_after else 'NO'}")

        # Buscar footer después
        footer_after = soup.find('footer')
        print(f"Footer encontrado: {'SÍ' if footer_after else 'NO'}")

        # Contar cuánto contenido queda
        body = soup.find('body')
        if body:
            text = body.get_text(strip=True)
            print(f"Caracteres restantes en body: {len(text)}")
            print(f"Palabras restantes: {len(text.split())}")

            print(f"\nPrimeros 500 caracteres del contenido:")
            print("-"*80)
            print(text[:500])
            print("-"*80)

if __name__ == "__main__":
    asyncio.run(debug())
