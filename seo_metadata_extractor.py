"""
Módulo para extraer metadatos SEO de páginas web
Extrae: title, meta description, meta keywords, Open Graph, H1, canonical URL
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from bs4 import BeautifulSoup
from typing import Dict, Optional
from urllib.parse import urljoin

def extract_seo_metadata(html: str, base_url: str = "") -> Dict[str, Optional[str]]:
    """
    Extrae metadatos SEO de una página HTML

    Args:
        html: HTML completo de la página
        base_url: URL base para resolver URLs relativas

    Returns:
        Diccionario con metadatos SEO
    """
    soup = BeautifulSoup(html, 'html.parser')

    metadata = {
        'title': None,
        'meta_description': None,
        'meta_keywords': None,
        'og_title': None,
        'og_description': None,
        'og_image': None,
        'og_url': None,
        'canonical_url': None,
        'h1': None,
        'h1_count': 0,
        'meta_robots': None,
        'lang': None,
    }

    # Extraer <title>
    title_tag = soup.find('title')
    if title_tag:
        metadata['title'] = title_tag.get_text().strip()

    # Extraer meta description
    meta_desc = soup.find('meta', attrs={'name': 'description'})
    if meta_desc:
        metadata['meta_description'] = meta_desc.get('content', '').strip()

    # Extraer meta keywords
    meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
    if meta_keywords:
        metadata['meta_keywords'] = meta_keywords.get('content', '').strip()

    # Extraer Open Graph tags
    og_title = soup.find('meta', property='og:title')
    if og_title:
        metadata['og_title'] = og_title.get('content', '').strip()

    og_description = soup.find('meta', property='og:description')
    if og_description:
        metadata['og_description'] = og_description.get('content', '').strip()

    og_image = soup.find('meta', property='og:image')
    if og_image:
        metadata['og_image'] = og_image.get('content', '').strip()

    og_url = soup.find('meta', property='og:url')
    if og_url:
        metadata['og_url'] = og_url.get('content', '').strip()

    # Extraer canonical URL
    canonical = soup.find('link', rel='canonical')
    if canonical:
        canonical_url = canonical.get('href', '').strip()
        # Resolver URL relativa si es necesario
        if base_url and canonical_url:
            metadata['canonical_url'] = urljoin(base_url, canonical_url)
        else:
            metadata['canonical_url'] = canonical_url

    # Extraer H1 principal
    h1_tags = soup.find_all('h1')
    metadata['h1_count'] = len(h1_tags)

    if h1_tags:
        # Usar el primer H1
        metadata['h1'] = h1_tags[0].get_text().strip()

    # Extraer meta robots
    meta_robots = soup.find('meta', attrs={'name': 'robots'})
    if meta_robots:
        metadata['meta_robots'] = meta_robots.get('content', '').strip()

    # Extraer idioma
    html_tag = soup.find('html')
    if html_tag:
        metadata['lang'] = html_tag.get('lang', None)

    return metadata

def extract_twitter_card_metadata(html: str) -> Dict[str, Optional[str]]:
    """
    Extrae metadatos de Twitter Card

    Args:
        html: HTML completo de la página

    Returns:
        Diccionario con metadatos de Twitter Card
    """
    soup = BeautifulSoup(html, 'html.parser')

    twitter_metadata = {
        'twitter_card': None,
        'twitter_site': None,
        'twitter_creator': None,
        'twitter_title': None,
        'twitter_description': None,
        'twitter_image': None,
    }

    # Extraer Twitter Card tags
    twitter_card = soup.find('meta', attrs={'name': 'twitter:card'})
    if twitter_card:
        twitter_metadata['twitter_card'] = twitter_card.get('content', '').strip()

    twitter_site = soup.find('meta', attrs={'name': 'twitter:site'})
    if twitter_site:
        twitter_metadata['twitter_site'] = twitter_site.get('content', '').strip()

    twitter_creator = soup.find('meta', attrs={'name': 'twitter:creator'})
    if twitter_creator:
        twitter_metadata['twitter_creator'] = twitter_creator.get('content', '').strip()

    twitter_title = soup.find('meta', attrs={'name': 'twitter:title'})
    if twitter_title:
        twitter_metadata['twitter_title'] = twitter_title.get('content', '').strip()

    twitter_description = soup.find('meta', attrs={'name': 'twitter:description'})
    if twitter_description:
        twitter_metadata['twitter_description'] = twitter_description.get('content', '').strip()

    twitter_image = soup.find('meta', attrs={'name': 'twitter:image'})
    if twitter_image:
        twitter_metadata['twitter_image'] = twitter_image.get('content', '').strip()

    return twitter_metadata

def extract_all_metadata(html: str, base_url: str = "") -> Dict[str, any]:
    """
    Extrae todos los metadatos SEO (básicos, Open Graph y Twitter Card)

    Args:
        html: HTML completo de la página
        base_url: URL base para resolver URLs relativas

    Returns:
        Diccionario completo con todos los metadatos
    """
    # Combinar todos los metadatos
    metadata = extract_seo_metadata(html, base_url)
    twitter_metadata = extract_twitter_card_metadata(html)

    # Unir ambos diccionarios
    all_metadata = {**metadata, **twitter_metadata}

    return all_metadata

def validate_seo_metadata(metadata: Dict[str, any]) -> Dict[str, any]:
    """
    Valida y genera recomendaciones sobre los metadatos SEO

    Args:
        metadata: Diccionario con metadatos extraídos

    Returns:
        Diccionario con validaciones y recomendaciones
    """
    validation = {
        'has_title': metadata.get('title') is not None,
        'has_meta_description': metadata.get('meta_description') is not None,
        'has_h1': metadata.get('h1') is not None,
        'has_canonical': metadata.get('canonical_url') is not None,
        'has_og_tags': any([
            metadata.get('og_title'),
            metadata.get('og_description'),
            metadata.get('og_image')
        ]),
        'h1_count_ok': metadata.get('h1_count', 0) == 1,
        'recommendations': []
    }

    # Generar recomendaciones
    if not validation['has_title']:
        validation['recommendations'].append('Agregar tag <title>')

    if not validation['has_meta_description']:
        validation['recommendations'].append('Agregar meta description')

    if not validation['has_h1']:
        validation['recommendations'].append('Agregar H1 principal')

    if not validation['has_canonical']:
        validation['recommendations'].append('Agregar URL canonical')

    if not validation['has_og_tags']:
        validation['recommendations'].append('Agregar Open Graph tags para redes sociales')

    if metadata.get('h1_count', 0) > 1:
        validation['recommendations'].append(f'Reducir H1s a uno solo (actualmente: {metadata.get("h1_count")})')

    if metadata.get('title') and len(metadata['title']) > 60:
        validation['recommendations'].append(f'Title muy largo ({len(metadata["title"])} chars, recomendado: 50-60)')

    if metadata.get('meta_description') and len(metadata['meta_description']) > 160:
        validation['recommendations'].append(f'Meta description muy larga ({len(metadata["meta_description"])} chars, recomendado: 150-160)')

    validation['seo_score'] = sum([
        validation['has_title'],
        validation['has_meta_description'],
        validation['has_h1'],
        validation['has_canonical'],
        validation['has_og_tags'],
        validation['h1_count_ok']
    ]) / 6 * 100

    return validation

if __name__ == "__main__":
    # Ejemplo de uso
    test_html = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <title>Ejemplo de SEO Semántico | Guía Completa 2025</title>
        <meta name="description" content="Aprende todo sobre SEO semántico con nuestra guía completa. Técnicas avanzadas y ejemplos prácticos.">
        <meta name="keywords" content="seo, semantico, posicionamiento, google">
        <meta name="robots" content="index, follow">

        <meta property="og:title" content="Guía Completa de SEO Semántico 2025">
        <meta property="og:description" content="Domina el SEO semántico con técnicas avanzadas">
        <meta property="og:image" content="https://example.com/image.jpg">
        <meta property="og:url" content="https://example.com/seo-semantico">

        <meta name="twitter:card" content="summary_large_image">
        <meta name="twitter:title" content="Guía de SEO Semántico">

        <link rel="canonical" href="https://example.com/seo-semantico">
    </head>
    <body>
        <h1>Guía Completa de SEO Semántico</h1>
        <p>Contenido principal aquí...</p>
    </body>
    </html>
    """

    print("=" * 60)
    print("Prueba del Extractor de Metadatos SEO")
    print("=" * 60)

    metadata = extract_all_metadata(test_html, "https://example.com")

    print("\n📊 Metadatos Básicos:")
    print(f"  Title: {metadata['title']}")
    print(f"  Meta Description: {metadata['meta_description']}")
    print(f"  Meta Keywords: {metadata['meta_keywords']}")
    print(f"  H1: {metadata['h1']}")
    print(f"  H1 Count: {metadata['h1_count']}")
    print(f"  Canonical: {metadata['canonical_url']}")
    print(f"  Lang: {metadata['lang']}")

    print("\n📱 Open Graph:")
    print(f"  OG Title: {metadata['og_title']}")
    print(f"  OG Description: {metadata['og_description']}")
    print(f"  OG Image: {metadata['og_image']}")

    print("\n🐦 Twitter Card:")
    print(f"  Card Type: {metadata['twitter_card']}")
    print(f"  Title: {metadata['twitter_title']}")

    validation = validate_seo_metadata(metadata)

    print(f"\n✅ Validación SEO:")
    print(f"  Score: {validation['seo_score']:.1f}/100")
    print(f"  Recomendaciones:")
    if validation['recommendations']:
        for rec in validation['recommendations']:
            print(f"    • {rec}")
    else:
        print(f"    • ¡Todo está bien!")

    print("=" * 60)
