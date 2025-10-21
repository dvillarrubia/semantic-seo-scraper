"""
Extractor simple: captura TODO el contenido sin filtrado
El chunking semántico se encargará de separar ruido de contenido relevante
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from bs4 import BeautifulSoup, Comment
from typing import Tuple
import re


def extract_all_content(html: str) -> Tuple[str, dict]:
    """
    Extrae TODO el contenido visible de la página
    Sin filtrado, sin heurísticas - solo limpieza básica

    Args:
        html: HTML completo de la página

    Returns:
        Tupla (contenido_completo, metadata)
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Metadata
    metadata = {
        'extraction_method': 'extract_all',
        'content_length': 0,
        'word_count': 0
    }

    # SOLO eliminar elementos que nunca son contenido visible:
    # 1. Scripts y estilos
    for element in soup(['script', 'style', 'noscript']):
        element.decompose()

    # 2. Comentarios HTML
    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()

    # 3. Elementos ocultos con CSS (opcional, pero útil)
    for element in soup.find_all(style=re.compile(r'display:\s*none', re.IGNORECASE)):
        element.decompose()

    for element in soup.find_all(attrs={'hidden': True}):
        element.decompose()

    # Extraer TODO el texto visible
    body = soup.find('body')
    if body:
        content = body.get_text(separator=' ', strip=True)
    else:
        content = soup.get_text(separator=' ', strip=True)

    # Limpieza mínima: normalizar espacios
    content = re.sub(r'\s+', ' ', content).strip()

    # Actualizar metadata
    metadata['content_length'] = len(content)
    metadata['word_count'] = len(content.split())

    return content, metadata


if __name__ == "__main__":
    test_html = """
    <!DOCTYPE html>
    <html>
    <head><title>Test</title><script>alert('test');</script></head>
    <body>
        <header><nav><a href="/">Home</a></nav></header>
        <main>
            <h1>Título Principal</h1>
            <p>Este es contenido relevante del artículo.</p>
        </main>
        <footer><p>Copyright 2025</p></footer>
    </body>
    </html>
    """

    content, metadata = extract_all_content(test_html)

    print("=" * 60)
    print("Extractor Simple - Captura TODO")
    print("=" * 60)
    print(f"\nMetadata:")
    for key, value in metadata.items():
        print(f"  {key}: {value}")
    print(f"\nContenido:")
    print(content)
    print("=" * 60)
