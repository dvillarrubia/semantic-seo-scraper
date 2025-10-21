"""
Script para analizar y optimizar índices HNSW en pgvector
Verifica índices actuales, crea/optimiza con parámetros óptimos, y hace benchmark
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import psycopg2
from psycopg2.extras import RealDictCursor
import time
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class IndexInfo:
    """Información de un índice"""
    index_name: str
    table_name: str
    column_name: str
    index_type: str
    index_size: str
    index_def: str


@dataclass
class BenchmarkResult:
    """Resultado de benchmark"""
    query_type: str
    avg_time: float
    min_time: float
    max_time: float
    iterations: int


class HNSWOptimizer:
    """
    Optimizador de índices HNSW para pgvector

    Parámetros HNSW:
    - m (max connections): Número máximo de conexiones por nodo en el grafo
      * Valores comunes: 8-64
      * Default: 16
      * Mayor m = mejor recall pero más memoria y build time

    - ef_construction (build quality): Número de candidatos durante construcción
      * Valores comunes: 32-200
      * Default: 64
      * Mayor ef_construction = mejor calidad del índice pero build más lento

    Recomendaciones por caso de uso:
    - High recall (calidad): m=32, ef_construction=128
    - Balanced (recomendado): m=16, ef_construction=64
    - Fast build (velocidad): m=8, ef_construction=32
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 54323,
                 database: str = "postgres", user: str = "postgres",
                 password: str = "S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY",
                 verbose: bool = True):
        """Inicializa conexión a PostgreSQL"""
        self.connection_params = {
            'host': host,
            'port': port,
            'database': database,
            'user': user,
            'password': password
        }
        self.verbose = verbose

    def _get_connection(self):
        """Crea nueva conexión a la base de datos"""
        return psycopg2.connect(**self.connection_params)

    def analyze_current_indexes(self) -> List[IndexInfo]:
        """Analiza índices HNSW actuales en la base de datos"""
        if self.verbose:
            print("\n" + "="*80)
            print("ANÁLISIS DE ÍNDICES HNSW ACTUALES")
            print("="*80)

        conn = self._get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Query para encontrar todos los índices HNSW
                cur.execute("""
                    SELECT
                        i.indexrelid::regclass AS index_name,
                        i.indrelid::regclass AS table_name,
                        a.attname AS column_name,
                        am.amname AS index_type,
                        pg_size_pretty(pg_relation_size(i.indexrelid)) AS index_size,
                        pg_get_indexdef(i.indexrelid) AS index_def
                    FROM pg_index i
                    JOIN pg_class c ON c.oid = i.indrelid
                    JOIN pg_am am ON am.oid = c.relam
                    JOIN pg_attribute a ON a.attrelid = i.indrelid
                        AND a.attnum = ANY(i.indkey)
                    WHERE am.amname = 'hnsw'
                    ORDER BY c.relname, i.indexrelid;
                """)

                indexes = []
                for row in cur.fetchall():
                    index = IndexInfo(
                        index_name=row['index_name'],
                        table_name=row['table_name'],
                        column_name=row['column_name'],
                        index_type=row['index_type'],
                        index_size=row['index_size'],
                        index_def=row['index_def']
                    )
                    indexes.append(index)

                    if self.verbose:
                        print(f"\n📊 Índice: {index.index_name}")
                        print(f"   Tabla: {index.table_name}")
                        print(f"   Columna: {index.column_name}")
                        print(f"   Tipo: {index.index_type}")
                        print(f"   Tamaño: {index.index_size}")
                        print(f"   Definición: {index.index_def}")

                if not indexes:
                    print("\n⚠️  No se encontraron índices HNSW")
                else:
                    print(f"\n✅ Se encontraron {len(indexes)} índice(s) HNSW")

                return indexes

        finally:
            conn.close()

    def check_tables_need_indexes(self) -> List[Dict[str, str]]:
        """Verifica qué tablas con columnas vector no tienen índices HNSW"""
        if self.verbose:
            print("\n" + "="*80)
            print("VERIFICANDO TABLAS SIN ÍNDICES HNSW")
            print("="*80)

        conn = self._get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Encontrar columnas vector sin índices HNSW
                cur.execute("""
                    SELECT DISTINCT
                        c.relname AS table_name,
                        a.attname AS column_name,
                        t.typname AS data_type,
                        pg_size_pretty(pg_relation_size(c.oid)) AS table_size
                    FROM pg_attribute a
                    JOIN pg_class c ON c.oid = a.attrelid
                    JOIN pg_type t ON t.oid = a.atttypid
                    WHERE t.typname = 'vector'
                      AND a.attnum > 0
                      AND NOT a.attisdropped
                      AND c.relkind = 'r'
                      AND NOT EXISTS (
                          SELECT 1
                          FROM pg_index i
                          JOIN pg_am am ON am.oid = (SELECT relam FROM pg_class WHERE oid = i.indexrelid)
                          WHERE i.indrelid = c.oid
                            AND am.amname = 'hnsw'
                            AND a.attnum = ANY(i.indkey)
                      )
                    ORDER BY c.relname, a.attname;
                """)

                tables_without_indexes = []
                for row in cur.fetchall():
                    tables_without_indexes.append(dict(row))

                    if self.verbose:
                        print(f"\n⚠️  Tabla sin índice HNSW:")
                        print(f"   Tabla: {row['table_name']}")
                        print(f"   Columna: {row['column_name']}")
                        print(f"   Tipo: {row['data_type']}")
                        print(f"   Tamaño tabla: {row['table_size']}")

                if not tables_without_indexes:
                    print("\n✅ Todas las tablas con columnas vector tienen índices HNSW")
                else:
                    print(f"\n📝 {len(tables_without_indexes)} tabla(s) necesitan índices HNSW")

                return tables_without_indexes

        finally:
            conn.close()

    def create_optimized_index(self, table_name: str, column_name: str,
                              distance_op: str = "vector_cosine_ops",
                              m: int = 16, ef_construction: int = 64,
                              index_name: Optional[str] = None) -> bool:
        """
        Crea un índice HNSW optimizado

        Args:
            table_name: Nombre de la tabla
            column_name: Nombre de la columna vector
            distance_op: Operador de distancia (vector_cosine_ops, vector_l2_ops, vector_ip_ops)
            m: Max connections (8-64, default: 16)
            ef_construction: Build quality (32-200, default: 64)
            index_name: Nombre del índice (auto-generado si None)

        Returns:
            True si se creó exitosamente
        """
        if index_name is None:
            index_name = f"{table_name}_{column_name}_hnsw_idx"

        if self.verbose:
            print(f"\n🔨 Creando índice HNSW optimizado:")
            print(f"   Tabla: {table_name}")
            print(f"   Columna: {column_name}")
            print(f"   Operador: {distance_op}")
            print(f"   Parámetros: m={m}, ef_construction={ef_construction}")

        conn = self._get_connection()
        try:
            start_time = time.time()

            with conn.cursor() as cur:
                # Crear índice HNSW con parámetros optimizados
                create_sql = f"""
                    CREATE INDEX {index_name}
                    ON {table_name}
                    USING hnsw ({column_name} {distance_op})
                    WITH (m = {m}, ef_construction = {ef_construction});
                """

                if self.verbose:
                    print(f"\n📝 SQL: {create_sql}")

                cur.execute(create_sql)
                conn.commit()

            elapsed = time.time() - start_time

            if self.verbose:
                print(f"\n✅ Índice creado exitosamente en {elapsed:.2f}s")

            return True

        except psycopg2.Error as e:
            conn.rollback()
            if self.verbose:
                print(f"\n❌ Error al crear índice: {e}")
            return False
        finally:
            conn.close()

    def drop_index(self, index_name: str) -> bool:
        """Elimina un índice"""
        if self.verbose:
            print(f"\n🗑️  Eliminando índice: {index_name}")

        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(f"DROP INDEX IF EXISTS {index_name};")
                conn.commit()

            if self.verbose:
                print(f"✅ Índice eliminado")

            return True

        except psycopg2.Error as e:
            conn.rollback()
            if self.verbose:
                print(f"❌ Error al eliminar índice: {e}")
            return False
        finally:
            conn.close()

    def benchmark_search_performance(self, iterations: int = 10) -> List[BenchmarkResult]:
        """
        Benchmark de performance de búsqueda

        Args:
            iterations: Número de iteraciones por benchmark

        Returns:
            Lista de resultados de benchmark
        """
        if self.verbose:
            print("\n" + "="*80)
            print("BENCHMARK DE PERFORMANCE")
            print("="*80)

        conn = self._get_connection()
        results = []

        try:
            with conn.cursor() as cur:
                # Test 1: Búsqueda en embeddings
                if self.verbose:
                    print(f"\n🔍 Test 1: Búsqueda en embeddings (cosine distance)")
                    print(f"   Iteraciones: {iterations}")

                times = []
                for i in range(iterations):
                    # Generar vector de consulta aleatorio (384 dimensiones)
                    cur.execute("SELECT embedding FROM embeddings LIMIT 1;")
                    sample = cur.fetchone()

                    if sample:
                        start = time.time()
                        cur.execute("""
                            SELECT page_id, embedding <=> %s AS distance
                            FROM embeddings
                            ORDER BY embedding <=> %s
                            LIMIT 10;
                        """, (sample[0], sample[0]))
                        cur.fetchall()
                        elapsed = time.time() - start
                        times.append(elapsed)

                        if self.verbose and i == 0:
                            print(f"   Primera query: {elapsed:.4f}s")

                if times:
                    result = BenchmarkResult(
                        query_type="embeddings_cosine_search",
                        avg_time=sum(times) / len(times),
                        min_time=min(times),
                        max_time=max(times),
                        iterations=len(times)
                    )
                    results.append(result)

                    if self.verbose:
                        print(f"\n   📊 Resultados:")
                        print(f"      Promedio: {result.avg_time:.4f}s")
                        print(f"      Min: {result.min_time:.4f}s")
                        print(f"      Max: {result.max_time:.4f}s")

                # Test 2: Búsqueda en page_centroids
                if self.verbose:
                    print(f"\n🔍 Test 2: Búsqueda en page_centroids")

                times = []
                for i in range(iterations):
                    cur.execute("SELECT centroid_embedding FROM page_centroids LIMIT 1;")
                    sample = cur.fetchone()

                    if sample:
                        start = time.time()
                        cur.execute("""
                            SELECT page_id, centroid_embedding <=> %s AS distance
                            FROM page_centroids
                            ORDER BY centroid_embedding <=> %s
                            LIMIT 10;
                        """, (sample[0], sample[0]))
                        cur.fetchall()
                        elapsed = time.time() - start
                        times.append(elapsed)

                if times:
                    result = BenchmarkResult(
                        query_type="centroids_cosine_search",
                        avg_time=sum(times) / len(times),
                        min_time=min(times),
                        max_time=max(times),
                        iterations=len(times)
                    )
                    results.append(result)

                    if self.verbose:
                        print(f"\n   📊 Resultados:")
                        print(f"      Promedio: {result.avg_time:.4f}s")
                        print(f"      Min: {result.min_time:.4f}s")
                        print(f"      Max: {result.max_time:.4f}s")

        finally:
            conn.close()

        return results


def main():
    """Función principal"""
    print("="*80)
    print("OPTIMIZADOR DE ÍNDICES HNSW PARA PGVECTOR")
    print("="*80)

    optimizer = HNSWOptimizer(verbose=True)

    # Fase 1: Analizar índices actuales
    current_indexes = optimizer.analyze_current_indexes()

    # Fase 2: Verificar tablas sin índices
    tables_without_indexes = optimizer.check_tables_need_indexes()

    # Fase 3: Benchmark ANTES de optimización
    print("\n" + "="*80)
    print("BENCHMARK ANTES DE OPTIMIZACIÓN")
    print("="*80)
    results_before = optimizer.benchmark_search_performance(iterations=5)

    # Fase 4: Crear/optimizar índices
    print("\n" + "="*80)
    print("OPTIMIZACIÓN DE ÍNDICES")
    print("="*80)

    # Parámetros recomendados para SEO semantic search
    # Balanced: buen recall + velocidad razonable
    recommended_m = 16
    recommended_ef_construction = 64

    print(f"\n💡 Parámetros recomendados:")
    print(f"   m = {recommended_m} (balanced)")
    print(f"   ef_construction = {recommended_ef_construction} (balanced)")
    print(f"\n   Estos valores ofrecen un buen balance entre:")
    print(f"   • Recall (precisión de búsqueda)")
    print(f"   • Velocidad de consulta")
    print(f"   • Tiempo de construcción del índice")
    print(f"   • Uso de memoria")

    # Crear índices para tablas sin ellos
    for table_info in tables_without_indexes:
        table_name = table_info['table_name']
        column_name = table_info['column_name']

        print(f"\n🔧 Creando índice HNSW para {table_name}.{column_name}...")

        optimizer.create_optimized_index(
            table_name=table_name,
            column_name=column_name,
            distance_op="vector_cosine_ops",  # Usamos cosine distance
            m=recommended_m,
            ef_construction=recommended_ef_construction
        )

    # Fase 5: Benchmark DESPUÉS de optimización
    print("\n" + "="*80)
    print("BENCHMARK DESPUÉS DE OPTIMIZACIÓN")
    print("="*80)
    results_after = optimizer.benchmark_search_performance(iterations=5)

    # Fase 6: Resumen comparativo
    print("\n" + "="*80)
    print("RESUMEN COMPARATIVO")
    print("="*80)

    if results_before and results_after:
        for before, after in zip(results_before, results_after):
            print(f"\n📊 {before.query_type}:")
            print(f"   Antes:  {before.avg_time:.4f}s (avg)")
            print(f"   Después: {after.avg_time:.4f}s (avg)")

            improvement = ((before.avg_time - after.avg_time) / before.avg_time) * 100
            if improvement > 0:
                print(f"   ✅ Mejora: {improvement:.1f}% más rápido")
            elif improvement < 0:
                print(f"   ⚠️  Cambio: {abs(improvement):.1f}% más lento")
            else:
                print(f"   ➖ Sin cambio significativo")

    # Fase 7: Recomendaciones finales
    print("\n" + "="*80)
    print("RECOMENDACIONES FINALES")
    print("="*80)

    print(f"\n💡 Índices HNSW configurados con parámetros óptimos")
    print(f"\n📝 Configuración aplicada:")
    print(f"   • Operador: vector_cosine_ops (distancia coseno)")
    print(f"   • m = {recommended_m}")
    print(f"   • ef_construction = {recommended_ef_construction}")

    print(f"\n🔧 Si necesitas ajustar el balance recall/velocidad:")
    print(f"   • Para MÁS precisión (recall): m=32, ef_construction=128")
    print(f"   • Para MÁS velocidad: m=8, ef_construction=32")

    print(f"\n⚙️  Configuración de query runtime:")
    print(f"   • SET hnsw.ef_search = 40; (default)")
    print(f"   • Mayor ef_search = mejor recall pero más lento")
    print(f"   • Menor ef_search = más rápido pero peor recall")

    print("\n" + "="*80)
    print("✅ OPTIMIZACIÓN COMPLETADA")
    print("="*80)


if __name__ == "__main__":
    main()
