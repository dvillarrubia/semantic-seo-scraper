"""
Tests para InterlinkingAgent
Verifica análisis de enlaces internos, detección de huérfanas y PageRank
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import asyncio
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator
from interlinking_agent import InterlinkingAgent
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from rich.markdown import Markdown
import json

console = Console()


def print_interlinking_results(analysis):
    """Imprime resultados del análisis de interlinking de forma bonita"""

    # Header
    console.print(f"\n[bold cyan]{'=' * 80}[/bold cyan]")
    console.print(f"[bold cyan]INTERLINKING ANALYSIS - {analysis.url}[/bold cyan]")
    console.print(f"[bold cyan]{'=' * 80}[/bold cyan]\n")

    # Métricas generales
    metrics_table = Table(title="📊 Métricas Generales", show_header=True)
    metrics_table.add_column("Métrica", style="cyan")
    metrics_table.add_column("Valor", style="yellow")

    metrics_table.add_row("Dominio", analysis.domain)
    metrics_table.add_row("Total enlaces internos", str(analysis.total_internal_links))
    metrics_table.add_row("Promedio enlaces/página", f"{analysis.avg_links_per_page:.2f}")
    metrics_table.add_row("Health Score", f"{analysis.interlinking_health_score:.1f}/100")

    console.print(metrics_table)
    console.print()

    # PageRank Metrics
    pr = analysis.pagerank_metrics
    pagerank_table = Table(title="🎯 PageRank Interno", show_header=True)
    pagerank_table.add_column("Métrica", style="cyan")
    pagerank_table.add_column("Valor", style="yellow")

    pagerank_table.add_row("PageRank Score", f"{pr.internal_pagerank:.1f}/100")
    pagerank_table.add_row("Enlaces entrantes", str(pr.incoming_links))
    pagerank_table.add_row("Enlaces salientes", str(pr.outgoing_links))
    pagerank_table.add_row("Hub Score", f"{pr.hub_score:.1f}/100")
    pagerank_table.add_row("Authority Score", f"{pr.authority_score:.1f}/100")

    console.print(pagerank_table)
    console.print()

    # Recommended Links
    if analysis.recommended_links:
        console.print(Panel("[bold green]🔗 ENLACES RECOMENDADOS[/bold green]"))
        for i, link in enumerate(analysis.recommended_links[:5], 1):
            console.print(f"\n[bold]{i}. {link.target_title}[/bold]")
            console.print(f"   [dim]URL:[/dim] {link.target_url}")
            console.print(f"   [cyan]Similitud:[/cyan] {link.similarity_score:.3f} | [cyan]Relevancia:[/cyan] {link.relevance_score:.1f}/100")
            console.print(f"   [yellow]Razón:[/yellow] {link.reason}")
            console.print(f"   [green]Anchor texts sugeridos:[/green]")
            for anchor in link.anchor_text_suggestions[:3]:
                console.print(f"      • {anchor}")
        console.print()

    # Orphan Pages
    if analysis.orphan_pages:
        console.print(Panel("[bold red]🏝️  PÁGINAS HUÉRFANAS[/bold red]"))
        orphan_table = Table(show_header=True)
        orphan_table.add_column("URL", style="cyan")
        orphan_table.add_column("Título", style="white")
        orphan_table.add_column("Palabras", style="yellow", justify="right")
        orphan_table.add_column("Prioridad", style="red")

        for orphan in analysis.orphan_pages[:5]:
            priority_color = {
                "high": "red",
                "medium": "yellow",
                "low": "green"
            }.get(orphan.priority.lower(), "white")

            orphan_table.add_row(
                orphan.url[:50] + "..." if len(orphan.url) > 50 else orphan.url,
                orphan.title[:40] + "..." if len(orphan.title) > 40 else orphan.title,
                str(orphan.word_count),
                f"[{priority_color}]{orphan.priority}[/{priority_color}]"
            )

        console.print(orphan_table)
        console.print()

    # Missed Opportunities
    if analysis.missed_opportunities:
        console.print(Panel("[bold yellow]⚠️  OPORTUNIDADES PERDIDAS[/bold yellow]"))
        for i, opp in enumerate(analysis.missed_opportunities[:5], 1):
            impact_emoji = {"high": "🔥", "medium": "⭐", "low": "💡"}.get(opp.impact.lower(), "•")
            console.print(f"\n{impact_emoji} [bold]{i}. Oportunidad {opp.impact.upper()}[/bold]")
            console.print(f"   [dim]Desde:[/dim] {opp.from_url}")
            console.print(f"   [dim]Hacia:[/dim] {opp.to_url}")
            console.print(f"   [cyan]Score:[/cyan] {opp.opportunity_score:.1f}/100 | [cyan]Similitud:[/cyan] {opp.semantic_similarity:.3f}")
            console.print(f"   [yellow]Placement:[/yellow] {opp.suggested_placement}")
            console.print(f"   [green]Anchor text:[/green] \"{opp.anchor_text}\"")
        console.print()

    # Strategy Recommendations
    if analysis.strategy_recommendations:
        console.print(Panel("[bold magenta]📋 ESTRATEGIA DE INTERLINKING[/bold magenta]"))
        for i, rec in enumerate(analysis.strategy_recommendations, 1):
            console.print(f"   {i}. {rec}")
        console.print()

    # Quick Wins
    if analysis.quick_wins:
        console.print(Panel("[bold green]🚀 QUICK WINS[/bold green]"))
        for i, win in enumerate(analysis.quick_wins, 1):
            console.print(f"   ✓ {win}")
        console.print()

    # Priority Actions
    if analysis.priority_actions:
        console.print(Panel("[bold red]🎯 ACCIONES PRIORITARIAS[/bold red]"))
        for i, action in enumerate(analysis.priority_actions, 1):
            console.print(f"   {i}. {action}")
        console.print()


async def test_single_url():
    """Test análisis de una URL individual"""
    console.print("\n[bold blue]TEST 1: Análisis de URL Individual[/bold blue]\n")

    # Inicializar componentes
    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    # Crear agente
    agent = InterlinkingAgent(verbose=True)

    # Obtener una URL de ejemplo de la BD
    with storage._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT url, title
            FROM pages
            WHERE word_count > 500
            ORDER BY scraped_at DESC
            LIMIT 1
        """)
        result = cursor.fetchone()

    if not result:
        console.print("[red]No se encontraron páginas en la BD para analizar[/red]")
        return

    test_url = result[0]
    test_title = result[1]

    console.print(f"[cyan]Analizando:[/cyan] {test_title}")
    console.print(f"[dim]URL:[/dim] {test_url}\n")

    # Ejecutar análisis
    try:
        analysis = await agent.analyze(
            url=test_url,
            storage=storage,
            embedder=embedder,
            similarity_threshold=0.7,
            max_recommendations=10
        )

        # Mostrar resultados
        print_interlinking_results(analysis)

        # Guardar en JSON
        output_file = "interlinking_analysis.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(analysis.model_dump(), f, indent=2, ensure_ascii=False)

        console.print(f"\n[green]✓ Análisis guardado en: {output_file}[/green]\n")

        return True

    except Exception as e:
        console.print(f"\n[red]✗ Error durante el análisis: {e}[/red]\n")
        import traceback
        traceback.print_exc()
        return False


async def test_domain_analysis():
    """Test análisis de dominio completo"""
    console.print("\n[bold blue]TEST 2: Análisis de Dominio Completo[/bold blue]\n")

    # Inicializar componentes
    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    # Crear agente
    agent = InterlinkingAgent(verbose=True)

    # Obtener un dominio de ejemplo
    with storage._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DISTINCT SUBSTRING(url FROM 'https?://([^/]+)') as domain,
                   COUNT(*) as page_count
            FROM pages
            GROUP BY domain
            HAVING COUNT(*) > 2
            ORDER BY page_count DESC
            LIMIT 1
        """)
        result = cursor.fetchone()

    if not result:
        console.print("[red]No se encontraron dominios con múltiples páginas[/red]")
        return

    test_domain = result[0]
    page_count = result[1]

    console.print(f"[cyan]Dominio:[/cyan] {test_domain}")
    console.print(f"[cyan]Páginas:[/cyan] {page_count}\n")

    # Ejecutar análisis
    try:
        result = await agent.analyze_domain(
            domain=test_domain,
            storage=storage,
            embedder=embedder,
            similarity_threshold=0.7
        )

        if "error" in result:
            console.print(f"[red]Error: {result['error']}[/red]")
            return False

        # Mostrar resumen
        console.print(f"\n[green]✓ Análisis de dominio completado[/green]")
        console.print(f"[cyan]Páginas analizadas:[/cyan] {result['total_pages_analyzed']}\n")

        # Guardar resultados
        output_file = f"domain_interlinking_{test_domain.replace('.', '_')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        console.print(f"[green]✓ Resultados guardados en: {output_file}[/green]\n")

        return True

    except Exception as e:
        console.print(f"\n[red]✗ Error durante análisis de dominio: {e}[/red]\n")
        import traceback
        traceback.print_exc()
        return False


async def test_related_pages():
    """Test herramienta de páginas relacionadas"""
    console.print("\n[bold blue]TEST 3: Búsqueda de Páginas Relacionadas[/bold blue]\n")

    storage = DatabaseStorage()
    embedder = EmbeddingGenerator()

    # Obtener URL de prueba
    with storage._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT url, title
            FROM pages
            WHERE word_count > 300
            ORDER BY RANDOM()
            LIMIT 1
        """)
        result = cursor.fetchone()

    if not result:
        console.print("[red]No se encontraron páginas[/red]")
        return False

    test_url, title = result

    console.print(f"[cyan]URL de prueba:[/cyan] {title}")
    console.print(f"[dim]{test_url}[/dim]\n")

    # Buscar páginas relacionadas
    from urllib.parse import urlparse
    domain = urlparse(test_url).netloc

    page = storage.get_page_by_url(test_url)
    if not page:
        console.print("[red]Página no encontrada[/red]")
        return False

    centroid = storage.get_page_centroid(page['id'])
    if not centroid:
        console.print("[red]No hay centroid[/red]")
        return False

    # Buscar similares
    similar_pages = storage.search_similar_pages(
        centroid['centroid_embedding'],
        limit=10,
        use_reranking=False
    )

    # Filtrar por dominio
    related = [p for p in similar_pages
               if urlparse(p['url']).netloc == domain and p['url'] != test_url]

    # Mostrar resultados
    console.print(f"[green]✓ Encontradas {len(related)} páginas relacionadas[/green]\n")

    if related:
        table = Table(title="Páginas Relacionadas", show_header=True)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Título", style="white")
        table.add_column("Similitud", style="yellow", justify="right")

        for i, page in enumerate(related[:5], 1):
            table.add_row(
                str(i),
                page['title'][:60] + "..." if len(page['title']) > 60 else page['title'],
                f"{page['similarity']:.3f}"
            )

        console.print(table)
        console.print()

    return len(related) > 0


async def run_all_tests():
    """Ejecuta todos los tests"""
    console.print("\n[bold magenta]═══════════════════════════════════════════════════════════[/bold magenta]")
    console.print("[bold magenta]          INTERLINKING AGENT - TEST SUITE                  [/bold magenta]")
    console.print("[bold magenta]═══════════════════════════════════════════════════════════[/bold magenta]\n")

    results = {}

    # Test 1: URL individual
    try:
        results['single_url'] = await test_single_url()
    except Exception as e:
        console.print(f"[red]Test 1 falló: {e}[/red]")
        results['single_url'] = False

    # Test 2: Dominio completo
    try:
        results['domain_analysis'] = await test_domain_analysis()
    except Exception as e:
        console.print(f"[red]Test 2 falló: {e}[/red]")
        results['domain_analysis'] = False

    # Test 3: Páginas relacionadas
    try:
        results['related_pages'] = await test_related_pages()
    except Exception as e:
        console.print(f"[red]Test 3 falló: {e}[/red]")
        results['related_pages'] = False

    # Resumen
    console.print("\n[bold cyan]═══════════════════════════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]                    RESUMEN DE TESTS                        [/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════════════════════════[/bold cyan]\n")

    summary_table = Table(show_header=True)
    summary_table.add_column("Test", style="cyan")
    summary_table.add_column("Resultado", style="white")

    for test_name, passed in results.items():
        status = "[green]✓ PASSED[/green]" if passed else "[red]✗ FAILED[/red]"
        summary_table.add_row(test_name.replace('_', ' ').title(), status)

    console.print(summary_table)

    total_tests = len(results)
    passed_tests = sum(1 for v in results.values() if v)

    console.print(f"\n[bold]Total:[/bold] {passed_tests}/{total_tests} tests passed\n")

    if passed_tests == total_tests:
        console.print("[bold green]🎉 ¡Todos los tests pasaron exitosamente![/bold green]\n")
    else:
        console.print("[bold yellow]⚠️  Algunos tests fallaron. Revisa los errores arriba.[/bold yellow]\n")


if __name__ == "__main__":
    asyncio.run(run_all_tests())
