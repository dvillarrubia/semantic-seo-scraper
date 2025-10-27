#!/usr/bin/env python
"""
Script CLI para gestionar proyectos y sources en el sistema multi-proyecto

Uso:
    # Proyectos
    python manage_projects.py create-project --name "Cliente A - Ecommerce" --client "Cliente A S.L." --industry "E-commerce"
    python manage_projects.py list-projects
    python manage_projects.py show-project --slug cliente-a-ecommerce
    python manage_projects.py delete-project --slug cliente-a-ecommerce

    # Sources
    python manage_projects.py create-source --project cliente-a-ecommerce --name "Cliente Principal" --type client --domain clientea.com
    python manage_projects.py list-sources --project cliente-a-ecommerce
    python manage_projects.py delete-source --project cliente-a-ecommerce --slug cliente-principal

    # Estadísticas
    python manage_projects.py stats
    python manage_projects.py stats --project cliente-a-ecommerce
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import argparse
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Optional, List, Dict, Any
from datetime import datetime
from tabulate import tabulate
from config import DatabaseConfig


class ProjectManager:
    """Gestor de proyectos y sources"""

    def __init__(self, verbose: bool = True):
        """
        Inicializa el gestor de proyectos

        Args:
            verbose: Mostrar mensajes detallados
        """
        self.verbose = verbose
        self.config = DatabaseConfig()
        self.conn = None

    def connect(self):
        """Conectar a la base de datos"""
        try:
            self.conn = psycopg2.connect(
                host=self.config.db_host,
                port=self.config.db_port,
                database=self.config.db_name,
                user=self.config.db_user,
                password=self.config.db_password
            )
            if self.verbose:
                print("✅ Conectado a la base de datos")
        except Exception as e:
            print(f"❌ Error conectando a la base de datos: {e}")
            sys.exit(1)

    def close(self):
        """Cerrar conexión"""
        if self.conn:
            self.conn.close()
            if self.verbose:
                print("🔌 Conexión cerrada")

    def _generate_slug(self, name: str) -> str:
        """
        Genera un slug desde un nombre

        Args:
            name: Nombre a convertir

        Returns:
            Slug generado
        """
        import re
        slug = name.lower()
        slug = re.sub(r'[^a-z0-9]+', '-', slug)
        slug = slug.strip('-')
        return slug

    # ========================================================================
    # GESTIÓN DE PROYECTOS
    # ========================================================================

    def create_project(
        self,
        name: str,
        slug: Optional[str] = None,
        description: Optional[str] = None,
        client_name: Optional[str] = None,
        industry: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Optional[str]:
        """
        Crea un nuevo proyecto

        Args:
            name: Nombre del proyecto
            slug: Slug (auto-generado si no se proporciona)
            description: Descripción
            client_name: Nombre del cliente
            industry: Industria/sector
            metadata: Metadatos adicionales (JSON)

        Returns:
            UUID del proyecto creado
        """
        if not slug:
            slug = self._generate_slug(name)

        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO projects (name, slug, description, client_name, industry, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (name, slug, description, client_name, industry, psycopg2.extras.Json(metadata or {})))

                project_id = cur.fetchone()[0]
                self.conn.commit()

                print(f"\n✅ Proyecto creado exitosamente")
                print(f"   ID: {project_id}")
                print(f"   Nombre: {name}")
                print(f"   Slug: {slug}")
                if client_name:
                    print(f"   Cliente: {client_name}")
                if industry:
                    print(f"   Industria: {industry}")

                return str(project_id)

        except psycopg2.IntegrityError as e:
            self.conn.rollback()
            if 'unique constraint' in str(e).lower():
                print(f"❌ Error: Ya existe un proyecto con el slug '{slug}'")
            else:
                print(f"❌ Error de integridad: {e}")
            return None
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Error creando proyecto: {e}")
            return None

    def list_projects(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """
        Lista todos los proyectos

        Args:
            include_inactive: Incluir proyectos inactivos

        Returns:
            Lista de proyectos
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = """
                    SELECT
                        proj.*,
                        COUNT(DISTINCT s.id) as sources_count,
                        COUNT(DISTINCT p.id) as pages_count
                    FROM projects proj
                    LEFT JOIN sources s ON s.project_id = proj.id
                    LEFT JOIN pages p ON p.project_id = proj.id
                """

                if not include_inactive:
                    query += " WHERE proj.is_active = true"

                query += """
                    GROUP BY proj.id
                    ORDER BY proj.created_at DESC
                """

                cur.execute(query)
                projects = cur.fetchall()

                if not projects:
                    print("\n📭 No hay proyectos")
                    return []

                # Formatear para tabla
                table_data = []
                for proj in projects:
                    status = "✅ Activo" if proj['is_active'] else "❌ Inactivo"
                    table_data.append([
                        proj['slug'],
                        proj['name'],
                        proj['client_name'] or '-',
                        proj['industry'] or '-',
                        proj['sources_count'],
                        proj['pages_count'],
                        status,
                        proj['created_at'].strftime('%Y-%m-%d')
                    ])

                print("\n" + "="*100)
                print("📁 PROYECTOS")
                print("="*100)
                print(tabulate(
                    table_data,
                    headers=['Slug', 'Nombre', 'Cliente', 'Industria', 'Sources', 'Páginas', 'Estado', 'Creado'],
                    tablefmt='grid'
                ))
                print(f"\nTotal: {len(projects)} proyecto(s)")

                return [dict(p) for p in projects]

        except Exception as e:
            print(f"❌ Error listando proyectos: {e}")
            return []

    def show_project(self, slug: str) -> Optional[Dict[str, Any]]:
        """
        Muestra detalles de un proyecto

        Args:
            slug: Slug del proyecto

        Returns:
            Datos del proyecto
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Obtener proyecto
                cur.execute("SELECT * FROM projects WHERE slug = %s", (slug,))
                project = cur.fetchone()

                if not project:
                    print(f"❌ No se encontró el proyecto '{slug}'")
                    return None

                # Obtener estadísticas
                cur.execute("""
                    SELECT * FROM project_stats WHERE project_slug = %s
                """, (slug,))
                stats = cur.fetchone()

                # Mostrar información
                print("\n" + "="*80)
                print(f"📁 PROYECTO: {project['name']}")
                print("="*80)
                print(f"ID:                {project['id']}")
                print(f"Slug:              {project['slug']}")
                print(f"Cliente:           {project['client_name'] or 'N/A'}")
                print(f"Industria:         {project['industry'] or 'N/A'}")
                print(f"Descripción:       {project['description'] or 'N/A'}")
                print(f"Estado:            {'✅ Activo' if project['is_active'] else '❌ Inactivo'}")
                print(f"Creado:            {project['created_at'].strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"Actualizado:       {project['updated_at'].strftime('%Y-%m-%d %H:%M:%S')}")

                if stats:
                    print("\n" + "-"*80)
                    print("📊 ESTADÍSTICAS")
                    print("-"*80)
                    print(f"Total páginas:     {stats['total_pages']}")
                    print(f"  - Activas:       {stats['active_pages']}")
                    print(f"  - Con errores:   {stats['error_pages']}")
                    print(f"Total sources:     {stats['total_sources']}")
                    print(f"  - Cliente:       {stats['client_sources']}")
                    print(f"  - Competidores:  {stats['competitor_sources']}")
                    print(f"Embeddings:        {stats['total_embeddings']}")
                    print(f"Último scrape:     {stats['last_scrape'].strftime('%Y-%m-%d %H:%M:%S') if stats['last_scrape'] else 'N/A'}")

                return dict(project)

        except Exception as e:
            print(f"❌ Error mostrando proyecto: {e}")
            return None

    def delete_project(self, slug: str, confirm: bool = False) -> bool:
        """
        Elimina un proyecto (y todos sus sources y páginas)

        Args:
            slug: Slug del proyecto
            confirm: Confirmar eliminación

        Returns:
            True si se eliminó exitosamente
        """
        try:
            # Verificar que existe
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT
                        proj.id,
                        proj.name,
                        COUNT(DISTINCT p.id) as pages_count,
                        COUNT(DISTINCT s.id) as sources_count
                    FROM projects proj
                    LEFT JOIN pages p ON p.project_id = proj.id
                    LEFT JOIN sources s ON s.project_id = proj.id
                    WHERE proj.slug = %s
                    GROUP BY proj.id, proj.name
                """, (slug,))

                project = cur.fetchone()

                if not project:
                    print(f"❌ No se encontró el proyecto '{slug}'")
                    return False

                # Confirmar eliminación
                if not confirm:
                    print(f"\n⚠️  ADVERTENCIA: Vas a eliminar el proyecto '{project['name']}'")
                    print(f"   Esto eliminará:")
                    print(f"   - {project['sources_count']} sources")
                    print(f"   - {project['pages_count']} páginas")
                    print(f"   - Todos los embeddings asociados")
                    print(f"\n   Esta operación NO SE PUEDE DESHACER")

                    response = input(f"\n   ¿Confirmar eliminación? (escribe 'SI' para confirmar): ")
                    if response != 'SI':
                        print("❌ Eliminación cancelada")
                        return False

                # Eliminar
                cur.execute("DELETE FROM projects WHERE slug = %s", (slug,))
                self.conn.commit()

                print(f"\n✅ Proyecto '{project['name']}' eliminado exitosamente")
                return True

        except Exception as e:
            self.conn.rollback()
            print(f"❌ Error eliminando proyecto: {e}")
            return False

    # ========================================================================
    # GESTIÓN DE SOURCES
    # ========================================================================

    def create_source(
        self,
        project_slug: str,
        name: str,
        source_type: str,
        slug: Optional[str] = None,
        base_domain: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Optional[str]:
        """
        Crea un nuevo source en un proyecto

        Args:
            project_slug: Slug del proyecto
            name: Nombre del source
            source_type: Tipo (client, competitor, reddit, reviews, social, news, marketplace, forum, other)
            slug: Slug (auto-generado si no se proporciona)
            base_domain: Dominio base
            description: Descripción
            metadata: Metadatos adicionales (JSON)

        Returns:
            UUID del source creado
        """
        if not slug:
            slug = self._generate_slug(name)

        # Validar source_type
        valid_types = ['client', 'competitor', 'reddit', 'reviews', 'social', 'news', 'marketplace', 'forum', 'other']
        if source_type not in valid_types:
            print(f"❌ Tipo de source inválido. Opciones: {', '.join(valid_types)}")
            return None

        try:
            with self.conn.cursor() as cur:
                # Obtener project_id
                cur.execute("SELECT id FROM projects WHERE slug = %s", (project_slug,))
                result = cur.fetchone()

                if not result:
                    print(f"❌ No se encontró el proyecto '{project_slug}'")
                    return None

                project_id = result[0]

                # Crear source
                cur.execute("""
                    INSERT INTO sources (project_id, name, slug, source_type, base_domain, description, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (project_id, name, slug, source_type, base_domain, description, psycopg2.extras.Json(metadata or {})))

                source_id = cur.fetchone()[0]
                self.conn.commit()

                print(f"\n✅ Source creado exitosamente")
                print(f"   ID: {source_id}")
                print(f"   Proyecto: {project_slug}")
                print(f"   Nombre: {name}")
                print(f"   Slug: {slug}")
                print(f"   Tipo: {source_type}")
                if base_domain:
                    print(f"   Dominio: {base_domain}")

                return str(source_id)

        except psycopg2.IntegrityError as e:
            self.conn.rollback()
            if 'unique constraint' in str(e).lower():
                print(f"❌ Error: Ya existe un source con el slug '{slug}' en este proyecto")
            else:
                print(f"❌ Error de integridad: {e}")
            return None
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Error creando source: {e}")
            return None

    def list_sources(self, project_slug: str, include_inactive: bool = False) -> List[Dict[str, Any]]:
        """
        Lista todos los sources de un proyecto

        Args:
            project_slug: Slug del proyecto
            include_inactive: Incluir sources inactivos

        Returns:
            Lista de sources
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                query = """
                    SELECT * FROM source_stats
                    WHERE project_name = (SELECT name FROM projects WHERE slug = %s)
                """

                if not include_inactive:
                    query += " AND is_active = true"  # Asumir que hay columna is_active en la vista

                query += " ORDER BY source_type, source_name"

                cur.execute(query, (project_slug,))
                sources = cur.fetchall()

                if not sources:
                    print(f"\n📭 No hay sources en el proyecto '{project_slug}'")
                    return []

                # Formatear para tabla
                table_data = []
                for src in sources:
                    # Emoji por tipo
                    type_emoji = {
                        'client': '🏢',
                        'competitor': '⚔️',
                        'reddit': '🤖',
                        'reviews': '⭐',
                        'social': '📱',
                        'news': '📰',
                        'marketplace': '🛒',
                        'forum': '💬',
                        'other': '📂'
                    }.get(src['source_type'], '📂')

                    table_data.append([
                        f"{type_emoji} {src['source_slug']}",
                        src['source_name'],
                        src['source_type'],
                        src['base_domain'] or '-',
                        src['total_pages'],
                        src['active_pages'],
                        src['last_scrape'].strftime('%Y-%m-%d %H:%M') if src['last_scrape'] else 'Nunca'
                    ])

                print("\n" + "="*120)
                print(f"📁 SOURCES - Proyecto: {project_slug}")
                print("="*120)
                print(tabulate(
                    table_data,
                    headers=['Slug', 'Nombre', 'Tipo', 'Dominio', 'Páginas', 'Activas', 'Último Scrape'],
                    tablefmt='grid'
                ))
                print(f"\nTotal: {len(sources)} source(s)")

                return [dict(s) for s in sources]

        except Exception as e:
            print(f"❌ Error listando sources: {e}")
            import traceback
            traceback.print_exc()
            return []

    def delete_source(self, project_slug: str, source_slug: str, confirm: bool = False) -> bool:
        """
        Elimina un source (y todas sus páginas)

        Args:
            project_slug: Slug del proyecto
            source_slug: Slug del source
            confirm: Confirmar eliminación

        Returns:
            True si se eliminó exitosamente
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Verificar que existe
                cur.execute("""
                    SELECT
                        s.id,
                        s.name,
                        COUNT(p.id) as pages_count
                    FROM sources s
                    JOIN projects proj ON proj.id = s.project_id
                    LEFT JOIN pages p ON p.source_id = s.id
                    WHERE proj.slug = %s AND s.slug = %s
                    GROUP BY s.id, s.name
                """, (project_slug, source_slug))

                source = cur.fetchone()

                if not source:
                    print(f"❌ No se encontró el source '{source_slug}' en el proyecto '{project_slug}'")
                    return False

                # Confirmar eliminación
                if not confirm:
                    print(f"\n⚠️  ADVERTENCIA: Vas a eliminar el source '{source['name']}'")
                    print(f"   Esto eliminará:")
                    print(f"   - {source['pages_count']} páginas")
                    print(f"   - Todos los embeddings asociados")
                    print(f"\n   Esta operación NO SE PUEDE DESHACER")

                    response = input(f"\n   ¿Confirmar eliminación? (escribe 'SI' para confirmar): ")
                    if response != 'SI':
                        print("❌ Eliminación cancelada")
                        return False

                # Eliminar
                cur.execute("DELETE FROM sources WHERE id = %s", (source['id'],))
                self.conn.commit()

                print(f"\n✅ Source '{source['name']}' eliminado exitosamente")
                return True

        except Exception as e:
            self.conn.rollback()
            print(f"❌ Error eliminando source: {e}")
            return False

    # ========================================================================
    # ESTADÍSTICAS
    # ========================================================================

    def show_stats(self, project_slug: Optional[str] = None):
        """
        Muestra estadísticas generales o de un proyecto específico

        Args:
            project_slug: Slug del proyecto (opcional)
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                if project_slug:
                    # Estadísticas de un proyecto específico
                    cur.execute("SELECT * FROM project_stats WHERE project_slug = %s", (project_slug,))
                    stats = cur.fetchone()

                    if not stats:
                        print(f"❌ No se encontró el proyecto '{project_slug}'")
                        return

                    print("\n" + "="*80)
                    print(f"📊 ESTADÍSTICAS - Proyecto: {stats['project_name']}")
                    print("="*80)
                    print(f"Total páginas:           {stats['total_pages']:,}")
                    print(f"  - Activas:             {stats['active_pages']:,}")
                    print(f"  - Con errores:         {stats['error_pages']:,}")
                    print(f"Total sources:           {stats['total_sources']:,}")
                    print(f"  - Cliente:             {stats['client_sources']:,}")
                    print(f"  - Competidores:        {stats['competitor_sources']:,}")
                    print(f"Páginas con embeddings:  {stats['pages_with_embeddings']:,}")
                    print(f"Total embeddings:        {stats['total_embeddings']:,}")
                    print(f"Longitud promedio:       {int(stats['avg_content_length']) if stats['avg_content_length'] else 0:,} caracteres")
                    print(f"Último scrape:           {stats['last_scrape'].strftime('%Y-%m-%d %H:%M:%S') if stats['last_scrape'] else 'N/A'}")

                else:
                    # Estadísticas generales
                    cur.execute("SELECT * FROM project_stats ORDER BY total_pages DESC")
                    all_stats = cur.fetchall()

                    if not all_stats:
                        print("\n📭 No hay datos")
                        return

                    # Totales globales
                    total_projects = len(all_stats)
                    total_pages = sum(s['total_pages'] for s in all_stats)
                    total_embeddings = sum(s['total_embeddings'] for s in all_stats)
                    total_sources = sum(s['total_sources'] for s in all_stats)

                    print("\n" + "="*80)
                    print("📊 ESTADÍSTICAS GLOBALES")
                    print("="*80)
                    print(f"Total proyectos:         {total_projects:,}")
                    print(f"Total sources:           {total_sources:,}")
                    print(f"Total páginas:           {total_pages:,}")
                    print(f"Total embeddings:        {total_embeddings:,}")

                    # Tabla por proyecto
                    print("\n" + "-"*80)
                    print("Por proyecto:")
                    print("-"*80)

                    table_data = []
                    for s in all_stats:
                        table_data.append([
                            s['project_name'],
                            s['total_sources'],
                            s['total_pages'],
                            s['active_pages'],
                            s['total_embeddings'],
                            s['last_scrape'].strftime('%Y-%m-%d') if s['last_scrape'] else 'Nunca'
                        ])

                    print(tabulate(
                        table_data,
                        headers=['Proyecto', 'Sources', 'Páginas', 'Activas', 'Embeddings', 'Último Scrape'],
                        tablefmt='grid'
                    ))

        except Exception as e:
            print(f"❌ Error mostrando estadísticas: {e}")
            import traceback
            traceback.print_exc()


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Gestión de proyectos y sources multi-proyecto",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  # Crear proyecto
  python manage_projects.py create-project --name "Cliente A - Ecommerce" --client "Cliente A S.L." --industry "E-commerce"

  # Listar proyectos
  python manage_projects.py list-projects

  # Ver proyecto
  python manage_projects.py show-project --slug cliente-a-ecommerce

  # Crear source
  python manage_projects.py create-source --project cliente-a-ecommerce --name "Cliente Principal" --type client --domain clientea.com

  # Listar sources
  python manage_projects.py list-sources --project cliente-a-ecommerce

  # Estadísticas
  python manage_projects.py stats
  python manage_projects.py stats --project cliente-a-ecommerce
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Comando a ejecutar')

    # create-project
    create_proj = subparsers.add_parser('create-project', help='Crear nuevo proyecto')
    create_proj.add_argument('--name', required=True, help='Nombre del proyecto')
    create_proj.add_argument('--slug', help='Slug (auto-generado si no se proporciona)')
    create_proj.add_argument('--client', dest='client_name', help='Nombre del cliente')
    create_proj.add_argument('--industry', help='Industria/sector')
    create_proj.add_argument('--description', help='Descripción')

    # list-projects
    list_proj = subparsers.add_parser('list-projects', help='Listar todos los proyectos')
    list_proj.add_argument('--all', action='store_true', help='Incluir proyectos inactivos')

    # show-project
    show_proj = subparsers.add_parser('show-project', help='Mostrar detalles de un proyecto')
    show_proj.add_argument('--slug', required=True, help='Slug del proyecto')

    # delete-project
    del_proj = subparsers.add_parser('delete-project', help='Eliminar un proyecto')
    del_proj.add_argument('--slug', required=True, help='Slug del proyecto')
    del_proj.add_argument('--yes', action='store_true', help='Confirmar sin preguntar')

    # create-source
    create_src = subparsers.add_parser('create-source', help='Crear nuevo source')
    create_src.add_argument('--project', dest='project_slug', required=True, help='Slug del proyecto')
    create_src.add_argument('--name', required=True, help='Nombre del source')
    create_src.add_argument('--type', dest='source_type', required=True,
                           choices=['client', 'competitor', 'reddit', 'reviews', 'social', 'news', 'marketplace', 'forum', 'other'],
                           help='Tipo de source')
    create_src.add_argument('--slug', help='Slug (auto-generado si no se proporciona)')
    create_src.add_argument('--domain', dest='base_domain', help='Dominio base')
    create_src.add_argument('--description', help='Descripción')

    # list-sources
    list_src = subparsers.add_parser('list-sources', help='Listar sources de un proyecto')
    list_src.add_argument('--project', dest='project_slug', required=True, help='Slug del proyecto')
    list_src.add_argument('--all', action='store_true', help='Incluir sources inactivos')

    # delete-source
    del_src = subparsers.add_parser('delete-source', help='Eliminar un source')
    del_src.add_argument('--project', dest='project_slug', required=True, help='Slug del proyecto')
    del_src.add_argument('--slug', dest='source_slug', required=True, help='Slug del source')
    del_src.add_argument('--yes', action='store_true', help='Confirmar sin preguntar')

    # stats
    stats_cmd = subparsers.add_parser('stats', help='Mostrar estadísticas')
    stats_cmd.add_argument('--project', dest='project_slug', help='Slug del proyecto (opcional)')

    # Parsear argumentos
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Inicializar gestor
    manager = ProjectManager(verbose=True)
    manager.connect()

    try:
        # Ejecutar comando
        if args.command == 'create-project':
            manager.create_project(
                name=args.name,
                slug=args.slug,
                description=args.description,
                client_name=args.client_name,
                industry=args.industry
            )

        elif args.command == 'list-projects':
            manager.list_projects(include_inactive=args.all)

        elif args.command == 'show-project':
            manager.show_project(slug=args.slug)

        elif args.command == 'delete-project':
            manager.delete_project(slug=args.slug, confirm=args.yes)

        elif args.command == 'create-source':
            manager.create_source(
                project_slug=args.project_slug,
                name=args.name,
                source_type=args.source_type,
                slug=args.slug,
                base_domain=args.base_domain,
                description=args.description
            )

        elif args.command == 'list-sources':
            manager.list_sources(project_slug=args.project_slug, include_inactive=args.all)

        elif args.command == 'delete-source':
            manager.delete_source(
                project_slug=args.project_slug,
                source_slug=args.source_slug,
                confirm=args.yes
            )

        elif args.command == 'stats':
            manager.show_stats(project_slug=args.project_slug)

    finally:
        manager.close()


if __name__ == "__main__":
    main()
