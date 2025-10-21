#!/usr/bin/env python
"""
Script CLI para ejecutar el crawler SEO y exportar datos
Uso:
    python run_crawler.py crawl --domain example.com --max-urls 10
    python run_crawler.py crawl --sitemap https://example.com/sitemap.xml
    python run_crawler.py export --format csv --output pages.csv
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
import argparse
from datetime import datetime
from crawling_pipeline import CrawlingPipeline
from data_exporter import DataExporter


def handle_crawl_command(args):
    """Maneja el comando 'crawl'"""
    parser = argparse.ArgumentParser(
        description='Crawler SEO con vectorización y almacenamiento en Supabase',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

  # Crawl desde un dominio (intenta encontrar sitemap automáticamente)
  python run_crawler.py --domain example.com --max-urls 10

  # Crawl desde un sitemap específico
  python run_crawler.py --sitemap https://example.com/sitemap.xml --max-urls 20

  # Crawl con filtro personalizado (solo páginas de blog)
  python run_crawler.py --domain example.com --filter "/blog/" --max-urls 50

  # Configurar rate limiting y concurrencia
  python run_crawler.py --domain example.com --max-concurrent 10 --requests-per-second 5.0

  # Crawl agresivo (alta concurrencia)
  python run_crawler.py --domain example.com -c 20 -r 10.0

  # Crawl conservador (bajo rate limiting)
  python run_crawler.py --domain example.com -c 2 -r 0.5

  # Modo silencioso
  python run_crawler.py --domain example.com --quiet

  # Crawl sin límite de URLs
  python run_crawler.py --sitemap https://example.com/sitemap.xml
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--domain', '-d', type=str,
                      help='Dominio a crawlear (ej: example.com)')
    group.add_argument('--sitemap', '-s', type=str,
                      help='URL del sitemap XML')

    parser.add_argument('--max-urls', '-m', type=int, default=None,
                       help='Número máximo de URLs a procesar (default: sin límite)')
    parser.add_argument('--filter', '-f', type=str, default=None,
                       help='Filtro de URL: solo procesar URLs que contengan este texto')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='Modo silencioso (menos output)')
    parser.add_argument('--no-sitemap-discovery', action='store_true',
                       help='No intentar descubrir sitemap automáticamente')

    # Parámetros de rate limiting y concurrencia
    parser.add_argument('--max-concurrent', '-c', type=int, default=5,
                       help='Número máximo de requests concurrentes (default: 5)')
    parser.add_argument('--requests-per-second', '-r', type=float, default=2.0,
                       help='Tasa máxima de requests por segundo (default: 2.0)')

    args = parser.parse_args()

    # Crear función de filtro si se especifica
    url_filter = None
    if args.filter:
        url_filter = lambda url: args.filter in url
        print(f"🔍 Filtro de URL activo: '{args.filter}'")

    # Inicializar pipeline con rate limiting configurado
    verbose = not args.quiet
    pipeline = CrawlingPipeline(
        verbose=verbose,
        max_concurrent_requests=args.max_concurrent,
        requests_per_second=args.requests_per_second
    )

    if verbose:
        print(f"⚙️  Configuración:")
        print(f"   Max concurrent requests: {args.max_concurrent}")
        print(f"   Requests per second: {args.requests_per_second}")

    # Ejecutar crawling
    try:
        if args.sitemap:
            print(f"\n🚀 Crawleando desde sitemap: {args.sitemap}")
            stats = asyncio.run(pipeline.crawl_from_sitemap(
                args.sitemap,
                max_urls=args.max_urls,
                url_filter=url_filter
            ))
        else:
            print(f"\n🚀 Crawleando dominio: {args.domain}")
            stats = asyncio.run(pipeline.crawl_from_domain(
                args.domain,
                max_urls=args.max_urls,
                url_filter=url_filter,
                auto_discover_sitemap=not args.no_sitemap_discovery
            ))

        # Mostrar resumen final
        print(f"\n{'='*60}")
        print("✅ CRAWLING COMPLETADO")
        print(f"{'='*60}")
        print(f"Total procesadas: {stats.scraped}/{stats.total_urls}")
        print(f"Tasa de éxito: {(stats.scraped/stats.total_urls*100) if stats.total_urls > 0 else 0:.1f}%")
        print(f"Duración: {stats.duration():.2f}s")
        print(f"{'='*60}\n")

        return 0

    except KeyboardInterrupt:
        print("\n\n⚠️  Crawling interrumpido por el usuario")
        return 1
    except Exception as e:
        print(f"\n\n❌ Error fatal: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
