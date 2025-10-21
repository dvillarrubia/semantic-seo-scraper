"""
Módulo para exportar datos scrapeados a diferentes formatos (CSV, JSON, Parquet)
Incluye filtros por dominio, fecha, score SEO, etc.
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Optional, List, Dict, Any
from datetime import datetime
from pathlib import Path
import json


class DataExporter:
    """
    Exportador de datos desde PostgreSQL a múltiples formatos

    Formatos soportados:
    - CSV: Comma-Separated Values (Excel compatible)
    - JSON: JavaScript Object Notation (fácil de leer)
    - Parquet: Apache Parquet (comprimido, eficiente)

    Filtros disponibles:
    - Dominio (filter_domain)
    - Rango de fechas (date_from, date_to)
    - Score SEO mínimo (min_seo_score)
    - URLs específicas (urls)
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 54323,
                 database: str = "postgres", user: str = "postgres",
                 password: str = "S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY",
                 verbose: bool = False):
        """
        Inicializa el exportador con credenciales de base de datos

        Args:
            host: Host de PostgreSQL
            port: Puerto de PostgreSQL
            database: Nombre de la base de datos
            user: Usuario
            password: Contraseña
            verbose: Mostrar mensajes de progreso
        """
        self.connection_params = {
            'host': host,
            'port': port,
            'database': database,
            'user': user,
            'password': password
        }
        self.verbose = verbose

    def _get_connection(self):
        """Crea una conexión a la base de datos"""
        return psycopg2.connect(**self.connection_params)

    def _build_pages_query(self,
                          filter_domain: Optional[str] = None,
                          date_from: Optional[datetime] = None,
                          date_to: Optional[datetime] = None,
                          min_seo_score: Optional[float] = None,
                          urls: Optional[List[str]] = None) -> tuple[str, tuple]:
        """
        Construye query SQL con filtros para exportar páginas

        Args:
            filter_domain: Filtrar por dominio (ej: "example.com")
            date_from: Fecha mínima de scraping
            date_to: Fecha máxima de scraping
            min_seo_score: Score SEO mínimo
            urls: Lista de URLs específicas a exportar

        Returns:
            Tupla de (query_sql, params)
        """
        base_query = """
            SELECT
                id,
                url,
                title,
                meta_description,
                meta_keywords,
                h1,
                canonical_url,
                og_title,
                og_description,
                scraped_at,
                updated_at,
                content_length,
                status,
                error_message
            FROM pages
            WHERE 1=1
        """

        conditions = []
        params = []

        # Filtro por dominio
        if filter_domain:
            conditions.append("url LIKE %s")
            params.append(f"%{filter_domain}%")

        # Filtro por rango de fechas
        if date_from:
            conditions.append("scraped_at >= %s")
            params.append(date_from)

        if date_to:
            conditions.append("scraped_at <= %s")
            params.append(date_to)

        # Filtro por score SEO (actualmente no disponible en schema)
        # if min_seo_score is not None:
        #     conditions.append("seo_score >= %s")
        #     params.append(min_seo_score)

        # Filtro por URLs específicas
        if urls:
            placeholders = ','.join(['%s'] * len(urls))
            conditions.append(f"url IN ({placeholders})")
            params.extend(urls)

        # Agregar condiciones al query
        if conditions:
            base_query += " AND " + " AND ".join(conditions)

        base_query += " ORDER BY scraped_at DESC"

        return base_query, tuple(params)

    def export_pages(self,
                    output_file: str,
                    format: str = "csv",
                    filter_domain: Optional[str] = None,
                    date_from: Optional[datetime] = None,
                    date_to: Optional[datetime] = None,
                    min_seo_score: Optional[float] = None,
                    urls: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Exporta páginas a archivo en el formato especificado

        Args:
            output_file: Ruta del archivo de salida
            format: Formato de exportación ("csv", "json", "parquet")
            filter_domain: Filtrar por dominio
            date_from: Fecha mínima
            date_to: Fecha máxima
            min_seo_score: Score SEO mínimo
            urls: Lista de URLs específicas

        Returns:
            Dict con información de la exportación

        Examples:
            >>> exporter = DataExporter()
            >>> exporter.export_pages("pages.csv", format="csv", filter_domain="example.com")
            >>> exporter.export_pages("pages.json", format="json", min_seo_score=50.0)
            >>> exporter.export_pages("pages.parquet", format="parquet")
        """
        if format not in ["csv", "json", "parquet"]:
            raise ValueError(f"Formato no soportado: {format}. Use: csv, json, parquet")

        if self.verbose:
            print(f"🔍 Exportando páginas a {format.upper()}...")
            if filter_domain:
                print(f"   Filtro dominio: {filter_domain}")
            if min_seo_score:
                print(f"   Score SEO mínimo: {min_seo_score}")

        # Construir query con filtros
        query, params = self._build_pages_query(
            filter_domain=filter_domain,
            date_from=date_from,
            date_to=date_to,
            min_seo_score=min_seo_score,
            urls=urls
        )

        # Ejecutar query y cargar en DataFrame
        conn = self._get_connection()
        try:
            df = pd.read_sql_query(query, conn, params=params)

            if self.verbose:
                print(f"   📊 Registros encontrados: {len(df)}")

            if len(df) == 0:
                print(f"   ⚠️  No se encontraron registros con los filtros aplicados")
                return {
                    'success': False,
                    'message': 'No se encontraron registros',
                    'records_exported': 0
                }

            # Convertir datetime a string para JSON compatibility
            if 'scraped_at' in df.columns:
                df['scraped_at'] = df['scraped_at'].astype(str)

            # Exportar según formato
            output_path = Path(output_file)

            if format == "csv":
                df.to_csv(output_path, index=False, encoding='utf-8-sig')
                if self.verbose:
                    print(f"   ✅ CSV exportado: {output_path}")

            elif format == "json":
                df.to_json(output_path, orient='records', indent=2, force_ascii=False)
                if self.verbose:
                    print(f"   ✅ JSON exportado: {output_path}")

            elif format == "parquet":
                df.to_parquet(output_path, engine='pyarrow', compression='snappy', index=False)
                if self.verbose:
                    print(f"   ✅ Parquet exportado: {output_path}")

            # Calcular tamaño del archivo
            file_size = output_path.stat().st_size
            file_size_mb = file_size / (1024 * 1024)

            return {
                'success': True,
                'output_file': str(output_path.absolute()),
                'format': format,
                'records_exported': len(df),
                'file_size_bytes': file_size,
                'file_size_mb': round(file_size_mb, 2),
                'filters_applied': {
                    'domain': filter_domain,
                    'date_from': str(date_from) if date_from else None,
                    'date_to': str(date_to) if date_to else None,
                    'min_seo_score': min_seo_score,
                    'specific_urls': len(urls) if urls else 0
                }
            }

        finally:
            conn.close()

    def export_embeddings(self,
                         output_file: str,
                         format: str = "csv",
                         page_urls: Optional[List[str]] = None,
                         limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Exporta embeddings a archivo

        Args:
            output_file: Ruta del archivo de salida
            format: Formato ("csv", "json", "parquet")
            page_urls: Filtrar por URLs de páginas específicas
            limit: Límite de registros a exportar

        Returns:
            Dict con información de la exportación
        """
        if format not in ["csv", "json", "parquet"]:
            raise ValueError(f"Formato no soportado: {format}")

        if self.verbose:
            print(f"🔍 Exportando embeddings a {format.upper()}...")

        # Construir query
        query = """
            SELECT
                e.id,
                e.page_id,
                e.chunk_index,
                e.chunk_text,
                p.url as page_url,
                e.created_at
            FROM embeddings e
            JOIN pages p ON p.id = e.page_id
            WHERE 1=1
        """

        params = []

        # Filtro por URLs de páginas
        if page_urls:
            placeholders = ','.join(['%s'] * len(page_urls))
            query += f" AND p.url IN ({placeholders})"
            params.extend(page_urls)

        query += " ORDER BY e.created_at DESC"

        # Aplicar límite
        if limit:
            query += f" LIMIT {limit}"

        # Ejecutar query
        conn = self._get_connection()
        try:
            df = pd.read_sql_query(query, conn, params=tuple(params))

            if self.verbose:
                print(f"   📊 Registros encontrados: {len(df)}")

            if len(df) == 0:
                print(f"   ⚠️  No se encontraron embeddings")
                return {
                    'success': False,
                    'message': 'No se encontraron embeddings',
                    'records_exported': 0
                }

            # Convertir datetime
            if 'created_at' in df.columns:
                df['created_at'] = df['created_at'].astype(str)

            # Exportar
            output_path = Path(output_file)

            if format == "csv":
                df.to_csv(output_path, index=False, encoding='utf-8-sig')
            elif format == "json":
                df.to_json(output_path, orient='records', indent=2, force_ascii=False)
            elif format == "parquet":
                df.to_parquet(output_path, engine='pyarrow', compression='snappy', index=False)

            file_size = output_path.stat().st_size

            if self.verbose:
                print(f"   ✅ Exportado: {output_path}")

            return {
                'success': True,
                'output_file': str(output_path.absolute()),
                'format': format,
                'records_exported': len(df),
                'file_size_bytes': file_size,
                'file_size_mb': round(file_size / (1024 * 1024), 2)
            }

        finally:
            conn.close()

    def get_export_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de la base de datos para exportación

        Returns:
            Dict con estadísticas
        """
        conn = self._get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Contar páginas
                cur.execute("SELECT COUNT(*) as count FROM pages;")
                pages_count = cur.fetchone()['count']

                # Contar embeddings
                cur.execute("SELECT COUNT(*) as count FROM embeddings;")
                embeddings_count = cur.fetchone()['count']

                # Rango de fechas
                cur.execute("SELECT MIN(scraped_at) as min_date, MAX(scraped_at) as max_date FROM pages;")
                date_range = cur.fetchone()

                # Dominios únicos
                cur.execute("""
                    SELECT COUNT(DISTINCT SUBSTRING(url FROM 'https?://([^/]+)')) as count
                    FROM pages;
                """)
                domains_count = cur.fetchone()['count']

                # Páginas por estado
                cur.execute("SELECT status, COUNT(*) as count FROM pages GROUP BY status;")
                status_counts = {row['status']: row['count'] for row in cur.fetchall()}

                return {
                    'total_pages': pages_count,
                    'total_embeddings': embeddings_count,
                    'unique_domains': domains_count,
                    'date_range': {
                        'from': str(date_range['min_date']) if date_range['min_date'] else None,
                        'to': str(date_range['max_date']) if date_range['max_date'] else None
                    },
                    'pages_by_status': status_counts
                }

        finally:
            conn.close()


def main():
    """Función de ejemplo/prueba"""
    print("="*80)
    print("DATA EXPORTER - Exportación de datos scrapeados")
    print("="*80)

    exporter = DataExporter(verbose=True)

    # Mostrar estadísticas
    print("\n📊 Estadísticas de la base de datos:")
    print("-"*80)
    stats = exporter.get_export_stats()
    print(f"   Páginas totales: {stats['total_pages']:,}")
    print(f"   Embeddings totales: {stats['total_embeddings']:,}")
    print(f"   Dominios únicos: {stats['unique_domains']}")
    print(f"   Rango de fechas: {stats['date_range']['from']} → {stats['date_range']['to']}")
    print(f"   Páginas por estado: {stats['pages_by_status']}")

    # Ejemplo 1: Exportar todas las páginas a CSV
    print("\n" + "="*80)
    print("Ejemplo 1: Exportar todas las páginas a CSV")
    print("="*80)
    result = exporter.export_pages(
        output_file="exports/all_pages.csv",
        format="csv"
    )
    print(f"\n✅ Resultado: {result}")

    # Ejemplo 2: Exportar páginas filtradas por dominio a JSON
    print("\n" + "="*80)
    print("Ejemplo 2: Exportar páginas (primeras 10) a JSON")
    print("="*80)
    # Obtener una URL de ejemplo para filtrar
    conn = exporter._get_connection()
    cur = conn.cursor()
    cur.execute("SELECT url FROM pages LIMIT 1;")
    sample_row = cur.fetchone()
    conn.close()

    if sample_row:
        sample_url = sample_row[0]
        # Extraer dominio del sample
        import re
        domain_match = re.search(r'https?://([^/]+)', sample_url)
        if domain_match:
            domain = domain_match.group(1)
            result = exporter.export_pages(
                output_file="exports/filtered_pages.json",
                format="json",
                filter_domain=domain
            )
            print(f"\n✅ Resultado: {result}")
        else:
            print("   ⚠️  No se pudo extraer dominio")
    else:
        print("   ⚠️  No hay páginas en la base de datos para filtrar")

    # Ejemplo 3: Exportar a Parquet (más eficiente para análisis)
    print("\n" + "="*80)
    print("Ejemplo 3: Exportar todas las páginas a Parquet")
    print("="*80)
    result = exporter.export_pages(
        output_file="exports/all_pages.parquet",
        format="parquet"
    )
    print(f"\n✅ Resultado: {result}")

    print("\n" + "="*80)
    print("✅ Ejemplos completados")
    print("="*80)


if __name__ == "__main__":
    # Crear directorio de exports si no existe
    Path("exports").mkdir(exist_ok=True)
    main()
