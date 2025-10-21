#!/usr/bin/env python
"""
Script CLI para ejecutar el crawler SEO y exportar datos
Uso:
    python run_crawler.py crawl --domain example.com --max-urls 10
    python run_crawler.py crawl --sitemap https://example.com/sitemap.xml
    python run_crawler.py export --format csv --output pages.csv
    python run_crawler.py export --format json --output data.json --filter-domain example.com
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
from pathlib import Path
from crawling_pipeline import CrawlingPipeline
from data_exporter import DataExporter


def handle_crawl_command(args):
    """Maneja el comando 'crawl'"""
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
        requests_per_second=args.requests_per_second,
        incremental=args.incremental,
        check_duplicates=args.check_duplicates,
        duplicate_threshold=args.duplicate_threshold,
        stealth=args.stealth
    )

    if verbose:
        print(f"⚙️  Configuración:")
        print(f"   Max concurrent requests: {args.max_concurrent}")
        print(f"   Requests per second: {args.requests_per_second}")
        print(f"   Modo incremental: {'✅ Activado' if args.incremental else '❌ Desactivado'}")
        print(f"   Detección duplicados: {'✅ Activado' if args.check_duplicates else '❌ Desactivado'}")
        if args.check_duplicates:
            print(f"   Umbral duplicados: {args.duplicate_threshold}")
        print(f"   Modo stealth: {'✅ Activado (anti-detección)' if args.stealth else '❌ Desactivado'}")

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


def handle_export_command(args):
    """Maneja el comando 'export'"""
    try:
        # Inicializar exporter
        exporter = DataExporter(verbose=not args.quiet)

        # Parsear fechas si se proporcionan
        date_from = None
        date_to = None
        if args.date_from:
            date_from = datetime.fromisoformat(args.date_from)
        if args.date_to:
            date_to = datetime.fromisoformat(args.date_to)

        # Parsear URLs si se proporcionan
        urls = None
        if args.urls:
            urls = args.urls.split(',')

        # Mostrar estadísticas si se solicita
        if args.stats:
            print("\n📊 Estadísticas de la base de datos:")
            print("="*60)
            stats = exporter.get_export_stats()
            print(f"  Páginas totales: {stats['total_pages']:,}")
            print(f"  Embeddings totales: {stats['total_embeddings']:,}")
            print(f"  Dominios únicos: {stats['unique_domains']}")
            print(f"  Rango de fechas: {stats['date_range']['from']} → {stats['date_range']['to']}")
            print(f"  Páginas por estado: {stats['pages_by_status']}")
            print("="*60)
            return 0

        # Validar formato
        if args.format not in ['csv', 'json', 'parquet']:
            print(f"❌ Formato no válido: {args.format}")
            print("   Formatos soportados: csv, json, parquet")
            return 1

        # Validar que se proporcionó output
        if not args.output:
            print("❌ Debes especificar --output con el nombre del archivo")
            return 1

        # Determinar qué exportar
        if args.embeddings:
            print(f"\n🔍 Exportando embeddings a {args.format.upper()}...")

            # Exportar embeddings
            result = exporter.export_embeddings(
                output_file=args.output,
                format=args.format,
                page_urls=urls,
                limit=args.limit
            )
        else:
            print(f"\n🔍 Exportando páginas a {args.format.upper()}...")

            # Aplicar filtros si se proporcionan
            if args.filter_domain:
                print(f"   Filtro dominio: {args.filter_domain}")
            if date_from:
                print(f"   Desde: {date_from}")
            if date_to:
                print(f"   Hasta: {date_to}")

            # Exportar páginas
            result = exporter.export_pages(
                output_file=args.output,
                format=args.format,
                filter_domain=args.filter_domain,
                date_from=date_from,
                date_to=date_to,
                urls=urls
            )

        # Mostrar resultado
        if result['success']:
            print(f"\n✅ Exportación exitosa:")
            print(f"   Archivo: {result['output_file']}")
            print(f"   Formato: {result['format']}")
            print(f"   Registros: {result['records_exported']:,}")
            print(f"   Tamaño: {result['file_size_mb']} MB")
            return 0
        else:
            print(f"\n❌ Exportación fallida:")
            print(f"   {result.get('message', 'Error desconocido')}")
            return 1

    except Exception as e:
        print(f"\n❌ Error durante la exportación: {e}")
        import traceback
        traceback.print_exc()
        return 1


def main():
    """Punto de entrada principal con subcomandos"""
    parser = argparse.ArgumentParser(
        description='Crawler SEO y exportador de datos',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Crear subparsers para comandos
    subparsers = parser.add_subparsers(dest='command', help='Comandos disponibles')

    # ========== SUBCOMANDO: crawl ==========
    crawl_parser = subparsers.add_parser(
        'crawl',
        help='Crawlear sitio web y almacenar en base de datos',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de crawling:

  # Crawl desde un dominio
  python run_crawler.py crawl --domain example.com --max-urls 10

  # Crawl desde un sitemap
  python run_crawler.py crawl --sitemap https://example.com/sitemap.xml --max-urls 20

  # Crawl con filtro (solo blog)
  python run_crawler.py crawl --domain example.com --filter "/blog/" --max-urls 50

  # Crawl con alta concurrencia
  python run_crawler.py crawl --domain example.com -c 20 -r 10.0
        """
    )

    # Argumentos para crawl
    group = crawl_parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--domain', '-d', type=str,
                      help='Dominio a crawlear (ej: example.com)')
    group.add_argument('--sitemap', '-s', type=str,
                      help='URL del sitemap XML')

    crawl_parser.add_argument('--max-urls', '-m', type=int, default=None,
                             help='Número máximo de URLs a procesar (default: sin límite)')
    crawl_parser.add_argument('--filter', '-f', type=str, default=None,
                             help='Filtro de URL: solo procesar URLs que contengan este texto')
    crawl_parser.add_argument('--quiet', '-q', action='store_true',
                             help='Modo silencioso (menos output)')
    crawl_parser.add_argument('--no-sitemap-discovery', action='store_true',
                             help='No intentar descubrir sitemap automáticamente')
    crawl_parser.add_argument('--max-concurrent', '-c', type=int, default=5,
                             help='Número máximo de requests concurrentes (default: 5)')
    crawl_parser.add_argument('--requests-per-second', '-r', type=float, default=2.0,
                             help='Tasa máxima de requests por segundo (default: 2.0)')
    crawl_parser.add_argument('--incremental', '-i', action='store_true',
                             help='Modo incremental: solo crawlear páginas nuevas o modificadas')
    crawl_parser.add_argument('--check-duplicates', action='store_true',
                             help='Detectar y evitar almacenar contenido duplicado (similarity > 0.95)')
    crawl_parser.add_argument('--duplicate-threshold', type=float, default=0.95,
                             help='Umbral de similitud para considerar duplicado (default: 0.95)')
    crawl_parser.add_argument('--stealth', action='store_true',
                             help='Modo stealth: anti-detección con user-agent rotation y delays aleatorios')

    # ========== SUBCOMANDO: export ==========
    export_parser = subparsers.add_parser(
        'export',
        help='Exportar datos a CSV, JSON o Parquet',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de exportación:

  # Exportar todas las páginas a CSV
  python run_crawler.py export --format csv --output pages.csv

  # Exportar a JSON con filtro de dominio
  python run_crawler.py export --format json --output data.json --filter-domain example.com

  # Exportar a Parquet (comprimido)
  python run_crawler.py export --format parquet --output data.parquet

  # Exportar páginas de un rango de fechas
  python run_crawler.py export --format csv --output recent.csv --date-from 2025-10-01

  # Exportar embeddings
  python run_crawler.py export --format csv --output embeddings.csv --embeddings

  # Ver estadísticas
  python run_crawler.py export --stats
        """
    )

    # Argumentos para export
    export_parser.add_argument('--format', type=str, choices=['csv', 'json', 'parquet'],
                              help='Formato de exportación')
    export_parser.add_argument('--output', '-o', type=str,
                              help='Archivo de salida')
    export_parser.add_argument('--filter-domain', type=str,
                              help='Filtrar por dominio (ej: example.com)')
    export_parser.add_argument('--date-from', type=str,
                              help='Fecha mínima (formato: YYYY-MM-DD)')
    export_parser.add_argument('--date-to', type=str,
                              help='Fecha máxima (formato: YYYY-MM-DD)')
    export_parser.add_argument('--urls', type=str,
                              help='URLs específicas separadas por coma')
    export_parser.add_argument('--embeddings', action='store_true',
                              help='Exportar embeddings en lugar de páginas')
    export_parser.add_argument('--limit', type=int,
                              help='Límite de registros a exportar')
    export_parser.add_argument('--stats', action='store_true',
                              help='Mostrar estadísticas de la base de datos')
    export_parser.add_argument('--quiet', '-q', action='store_true',
                              help='Modo silencioso')

    # Parsear argumentos
    args = parser.parse_args()

    # Si no se especificó comando, mostrar ayuda
    if not args.command:
        parser.print_help()
        return 1

    # Ejecutar comando correspondiente
    if args.command == 'crawl':
        return handle_crawl_command(args)
    elif args.command == 'export':
        return handle_export_command(args)
    else:
        print(f"❌ Comando desconocido: {args.command}")
        parser.print_help()
        return 1


if __name__ == "__main__":
    sys.exit(main())
