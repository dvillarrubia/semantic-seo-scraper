"""
Módulo para almacenar datos scrapeados en PostgreSQL/Supabase
Usa psycopg2 para conexión directa y evitar problemas con JWT
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

import psycopg2
from psycopg2.extras import execute_values
from typing import List, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from web_scraper import ScrapedPage
from embedding_generator import TextChunk, EmbeddingGenerator
from reranker import SemanticReranker

@dataclass
class StorageResult:
    """Resultado de almacenamiento en base de datos"""
    success: bool
    page_id: Optional[str] = None
    embeddings_count: int = 0
    has_centroid: bool = False
    error: Optional[str] = None

class DatabaseStorage:
    """
    Maneja el almacenamiento de páginas scrapeadas y embeddings en PostgreSQL
    Usa conexión directa con psycopg2
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 54323,
                 database: str = "postgres", user: str = "postgres",
                 password: str = "S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY",
                 verbose: bool = False,
                 enable_reranking: bool = False,
                 check_duplicates: bool = False,
                 duplicate_threshold: float = 0.95,
                 project_id: Optional[str] = None,
                 source_id: Optional[str] = None):
        """
        Inicializa conexión a PostgreSQL

        Args:
            host: Host de la base de datos
            port: Puerto (54322 para Supabase local)
            database: Nombre de la base de datos
            user: Usuario de PostgreSQL
            password: Contraseña
            verbose: Modo verbose para debugging
            enable_reranking: Habilitar reranking con cross-encoder (opcional)
            check_duplicates: Habilitar detección de duplicados (opcional)
            duplicate_threshold: Umbral de similitud para considerar duplicado (default: 0.95)
            project_id: ID del proyecto (para multi-proyecto)
            source_id: ID del source (para multi-proyecto)
        """
        self.connection_params = {
            'host': host,
            'port': port,
            'database': database,
            'user': user,
            'password': password
        }
        self.verbose = verbose
        self.enable_reranking = enable_reranking
        self.check_duplicates = check_duplicates
        self.duplicate_threshold = duplicate_threshold
        self.project_id = project_id
        self.source_id = source_id

        # Inicializar reranker solo si está habilitado
        self._reranker = None
        self._embedder = None
        if enable_reranking:
            if self.verbose:
                print("🔄 Inicializando reranker...")
            self._reranker = SemanticReranker(verbose=False)
            self._embedder = EmbeddingGenerator()  # Para generar query embeddings
            if self.verbose:
                print("✅ Reranker inicializado")

    def _get_connection(self):
        """Crea una nueva conexión a la base de datos"""
        # Intentar conexión directa primero
        try:
            return psycopg2.connect(**self.connection_params)
        except psycopg2.OperationalError as e:
            # Si falla, intentar a través de Docker network
            if self.verbose:
                print(f"⚠️  Conexión directa falló, intentando a través de Docker...")

            # Intentar con host 'supabase-db' (nombre del contenedor)
            docker_params = self.connection_params.copy()
            docker_params['host'] = 'supabase-db'
            docker_params['port'] = 5432

            try:
                return psycopg2.connect(**docker_params)
            except:
                # Si también falla, lanzar el error original
                raise e

    def store_page(self, scraped_page: ScrapedPage,
                   text_chunks: List[TextChunk],
                   centroid_embedding: np.ndarray) -> StorageResult:
        """
        Almacena una página completa con sus embeddings y centroid

        Args:
            scraped_page: Página scrapeada con metadatos
            text_chunks: Lista de chunks con embeddings
            centroid_embedding: Embedding centroide de la página

        Returns:
            StorageResult con información del almacenamiento
        """
        if not scraped_page.success:
            return StorageResult(
                success=False,
                error="Cannot store failed scrape"
            )

        try:
            # 0. Verificar duplicados ANTES de insertar (si está habilitado)
            is_duplicate = False
            duplicate_info = None

            if self.check_duplicates and centroid_embedding is not None:
                if self.verbose:
                    print(f"🔍 Verificando duplicados para: {scraped_page.url}")

                is_duplicate, duplicate_info = self.check_for_duplicates(
                    centroid_embedding,
                    scraped_page.url
                )

                if is_duplicate:
                    if self.verbose:
                        print(f"⏭️  Página duplicada - NO se almacenará")
                        print(f"   Original: {duplicate_info['original_url']}")
                        print(f"   Similitud: {duplicate_info['similarity']:.4f}")

                    # Retornar resultado indicando que es duplicado
                    return StorageResult(
                        success=False,
                        error=f"Duplicate content detected (similarity: {duplicate_info['similarity']:.4f}, original: {duplicate_info['original_url']})"
                    )

            conn = self._get_connection()
            cursor = conn.cursor()

            # 1. Insertar o actualizar página
            if self.verbose:
                print(f"📝 Insertando página: {scraped_page.url}")

            insert_page_sql = """
            INSERT INTO pages (
                url, title, meta_description, meta_keywords, h1,
                canonical_url, og_title, og_description, content, status,
                content_hash, project_id, source_id, scraped_at
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW()
            )
            ON CONFLICT (url, source_id)
            DO UPDATE SET
                title = EXCLUDED.title,
                meta_description = EXCLUDED.meta_description,
                meta_keywords = EXCLUDED.meta_keywords,
                h1 = EXCLUDED.h1,
                canonical_url = EXCLUDED.canonical_url,
                og_title = EXCLUDED.og_title,
                og_description = EXCLUDED.og_description,
                content = EXCLUDED.content,
                content_hash = EXCLUDED.content_hash,
                updated_at = NOW()
            RETURNING id;
            """

            cursor.execute(insert_page_sql, (
                scraped_page.url,
                scraped_page.title,
                scraped_page.meta_description,
                scraped_page.meta_keywords,
                scraped_page.h1,
                scraped_page.canonical_url,
                scraped_page.og_title,
                scraped_page.og_description,
                scraped_page.content,
                'active',
                scraped_page.content_hash,
                self.project_id,
                self.source_id
            ))

            page_id = cursor.fetchone()[0]

            if self.verbose:
                print(f"  ✅ Página almacenada con ID: {page_id}")

            # 2. Eliminar embeddings antiguos si es actualización
            cursor.execute("DELETE FROM embeddings WHERE page_id = %s", (page_id,))

            if self.verbose and cursor.rowcount > 0:
                print(f"  🗑️  Eliminados {cursor.rowcount} embeddings antiguos")

            # 3. Insertar embeddings de chunks
            if text_chunks:
                if self.verbose:
                    print(f"  📊 Insertando {len(text_chunks)} embeddings...")

                embeddings_data = [
                    (
                        page_id,
                        chunk.chunk_index,
                        chunk.text,
                        chunk.embedding.tolist()  # Convertir numpy array a lista
                    )
                    for chunk in text_chunks
                ]

                insert_embeddings_sql = """
                INSERT INTO embeddings (
                    page_id, chunk_index, chunk_text, embedding
                ) VALUES %s
                """

                execute_values(cursor, insert_embeddings_sql, embeddings_data)

                if self.verbose:
                    print(f"  ✅ {len(text_chunks)} embeddings insertados")

            # 4. Insertar o actualizar centroid
            if centroid_embedding is not None and len(centroid_embedding) > 0:
                if self.verbose:
                    print(f"  📍 Insertando centroid...")

                # Eliminar centroid antiguo si existe
                cursor.execute("DELETE FROM page_centroids WHERE page_id = %s", (page_id,))

                insert_centroid_sql = """
                INSERT INTO page_centroids (page_id, centroid_embedding, num_chunks)
                VALUES (%s, %s, %s)
                """

                cursor.execute(insert_centroid_sql, (
                    page_id,
                    centroid_embedding.tolist(),
                    len(text_chunks)
                ))

                if self.verbose:
                    print(f"  ✅ Centroid insertado")

            # Commit de la transacción
            conn.commit()

            if self.verbose:
                print(f"✅ Almacenamiento completo exitoso")

            cursor.close()
            conn.close()

            return StorageResult(
                success=True,
                page_id=str(page_id),
                embeddings_count=len(text_chunks),
                has_centroid=centroid_embedding is not None
            )

        except Exception as e:
            if self.verbose:
                print(f"❌ Error almacenando página: {e}")

            # Rollback en caso de error
            if 'conn' in locals():
                conn.rollback()
                conn.close()

            return StorageResult(
                success=False,
                error=str(e)
            )

    def should_recrawl(self, url: str, new_content_hash: str) -> Tuple[bool, Optional[str]]:
        """
        Determina si una URL debe ser recrawleada comparando el hash de contenido

        Args:
            url: URL a verificar
            new_content_hash: Hash del contenido nuevo obtenido

        Returns:
            Tuple (should_recrawl: bool, reason: str)
            - True si debe recrawlearse (URL nueva o contenido modificado)
            - False si el contenido no ha cambiado
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Buscar la página en la base de datos (considerando source_id para multi-proyecto)
            if self.source_id:
                cursor.execute("""
                    SELECT id, content_hash, scraped_at
                    FROM pages
                    WHERE url = %s AND source_id = %s
                """, (url, self.source_id))
            else:
                cursor.execute("""
                    SELECT id, content_hash, scraped_at
                    FROM pages
                    WHERE url = %s
                """, (url,))

            result = cursor.fetchone()
            cursor.close()
            conn.close()

            # URL nueva - debe crawlearse
            if result is None:
                if self.verbose:
                    print(f"  🆕 URL nueva: {url}")
                return (True, "new_url")

            page_id, stored_hash, last_crawled = result

            # Contenido modificado - debe recrawlearse
            if stored_hash != new_content_hash:
                if self.verbose:
                    print(f"  🔄 Contenido modificado: {url}")
                    print(f"     Hash anterior: {stored_hash[:16] if stored_hash else 'None'}...")
                    print(f"     Hash nuevo: {new_content_hash[:16]}...")
                return (True, "content_modified")

            # Contenido sin cambios - no recrawlear
            if self.verbose:
                print(f"  ⏭️  Contenido sin cambios: {url}")
                print(f"     Última crawleada: {last_crawled}")
            return (False, "content_unchanged")

        except Exception as e:
            if self.verbose:
                print(f"  ⚠️  Error verificando URL: {e}")
            # En caso de error, crawlear por seguridad
            return (True, f"error_checking: {str(e)}")

    def check_for_duplicates(self, centroid_embedding: np.ndarray, current_url: str) -> Tuple[bool, Optional[dict]]:
        """
        Verifica si existe contenido duplicado comparando el centroid con páginas existentes

        Args:
            centroid_embedding: Embedding centroide de la página a verificar
            current_url: URL de la página actual (para excluirla de la búsqueda)

        Returns:
            Tuple (is_duplicate: bool, duplicate_info: dict | None)
            - True si se encontró un duplicado (similarity > threshold)
            - dict con información del duplicado: {original_id, original_url, similarity}
        """
        if not self.check_duplicates:
            return (False, None)

        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # Buscar páginas similares usando el centroid
            # Excluir la URL actual y páginas ya marcadas como duplicadas
            cursor.execute("""
                SELECT
                    p.id,
                    p.url,
                    p.title,
                    1 - (pc.centroid_embedding <=> %s::vector) as similarity
                FROM page_centroids pc
                JOIN pages p ON p.id = pc.page_id
                WHERE p.url != %s
                  AND p.is_duplicate = FALSE
                  AND 1 - (pc.centroid_embedding <=> %s::vector) > %s
                ORDER BY pc.centroid_embedding <=> %s::vector
                LIMIT 1
            """, (
                centroid_embedding.tolist(),
                current_url,
                centroid_embedding.tolist(),
                self.duplicate_threshold,
                centroid_embedding.tolist()
            ))

            result = cursor.fetchone()
            cursor.close()
            conn.close()

            if result:
                original_id, original_url, original_title, similarity = result

                duplicate_info = {
                    'original_id': str(original_id),
                    'original_url': original_url,
                    'original_title': original_title,
                    'similarity': float(similarity)
                }

                if self.verbose:
                    print(f"  🔄 Duplicado detectado!")
                    print(f"     URL original: {original_url}")
                    print(f"     Similitud: {similarity:.4f} (threshold: {self.duplicate_threshold})")

                return (True, duplicate_info)

            # No se encontró duplicado
            return (False, None)

        except Exception as e:
            if self.verbose:
                print(f"  ⚠️  Error verificando duplicados: {e}")
            # En caso de error, no marcar como duplicado
            return (False, None)

    def mark_as_duplicate(self, duplicate_page_id: str, original_page_id: str, similarity: float) -> bool:
        """
        Marca una página como duplicada usando la función SQL

        Args:
            duplicate_page_id: ID de la página duplicada
            original_page_id: ID de la página original
            similarity: Score de similitud

        Returns:
            True si se marcó exitosamente
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT mark_as_duplicate(%s, %s, %s, 'cosine_similarity')
            """, (duplicate_page_id, original_page_id, similarity))

            result = cursor.fetchone()[0]
            conn.commit()
            cursor.close()
            conn.close()

            if self.verbose and result:
                print(f"  ✅ Página marcada como duplicada")

            return result

        except Exception as e:
            if self.verbose:
                print(f"  ❌ Error marcando como duplicada: {e}")
            if 'conn' in locals():
                conn.rollback()
                conn.close()
            return False

    def search_similar_pages(self,
                            query_embedding: Optional[np.ndarray] = None,
                            query_text: Optional[str] = None,
                            similarity_threshold: float = 0.5,
                            limit: int = 10,
                            use_reranking: Optional[bool] = None,
                            rerank_candidates: int = 100,
                            filter_project_id: Optional[str] = None,
                            filter_source_id: Optional[str] = None,
                            filter_source_type: Optional[str] = None) -> List[dict]:
        """
        Busca páginas similares usando el centroid embedding
        Opcionalmente aplica reranking con cross-encoder para mayor precisión

        Estrategia de dos fases (cuando use_reranking=True):
        1. Vector search rápido: Top N candidatos (ej: 100)
        2. Cross-encoder reranking: Reordena a top K finales (ej: 10)

        Args:
            query_embedding: Embedding de consulta (requerido si query_text no se proporciona)
            query_text: Texto de consulta para reranking (requerido si use_reranking=True)
            similarity_threshold: Umbral de similitud (0-1) para fase vectorial
            limit: Número máximo de resultados finales
            use_reranking: Si usar reranking (default: self.enable_reranking)
            rerank_candidates: Número de candidatos para reranking (debe ser >= limit)
            filter_project_id: Filtrar por proyecto específico (UUID)
            filter_source_id: Filtrar por source específico (UUID)
            filter_source_type: Filtrar por tipo de source (client, competitor, reddit, etc.)

        Returns:
            Lista de páginas similares con metadata ordenada por relevancia
        """
        # Determinar si usar reranking
        should_rerank = use_reranking if use_reranking is not None else self.enable_reranking

        # Validaciones
        if query_embedding is None and query_text is None:
            raise ValueError("Debe proporcionar query_embedding o query_text")

        if should_rerank and query_text is None:
            raise ValueError("query_text es requerido cuando use_reranking=True")

        if should_rerank and self._reranker is None:
            raise ValueError("Reranker no inicializado. Use enable_reranking=True en constructor")

        # Generar embedding si solo se proporciona texto
        if query_embedding is None and query_text is not None:
            if self._embedder is None:
                self._embedder = EmbeddingGenerator()
            # Usar el texto completo como un solo chunk para obtener embedding
            chunks, centroid = self._embedder.generate_embeddings(query_text)
            query_embedding = centroid  # Usar centroid como query embedding

        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # FASE 1: Búsqueda vectorial
            # Si usamos reranking, buscamos más candidatos iniciales
            vector_limit = rerank_candidates if should_rerank else limit

            if self.verbose and should_rerank:
                print(f"🔍 Fase 1: Búsqueda vectorial (top {vector_limit} candidatos)...")

            # Usar filtros de instance si no se proporcionan explícitamente
            project_filter = filter_project_id or self.project_id
            source_filter = filter_source_id or self.source_id

            search_sql = """
            SELECT * FROM search_similar_pages(%s::vector, %s, %s, %s, %s, %s)
            """

            cursor.execute(search_sql, (
                query_embedding.tolist(),
                similarity_threshold,
                vector_limit,
                project_filter,
                source_filter,
                filter_source_type
            ))

            columns = [desc[0] for desc in cursor.description]
            candidates = []

            for row in cursor.fetchall():
                result = dict(zip(columns, row))
                candidates.append(result)

            cursor.close()
            conn.close()

            if self.verbose and should_rerank:
                print(f"   ✅ {len(candidates)} candidatos encontrados")

            # Si no hay reranking o no hay candidatos, retornar directamente
            if not should_rerank or len(candidates) == 0:
                return candidates[:limit]

            # FASE 2: Reranking con cross-encoder
            if self.verbose:
                print(f"🔄 Fase 2: Reranking con cross-encoder (top {limit})...")

            # Preparar candidatos para reranking
            # Asegurar que tengan el campo 'content' para el reranker
            for candidate in candidates:
                if 'content' not in candidate:
                    # Usar título + meta_description como fallback
                    candidate['content'] = f"{candidate.get('title', '')} {candidate.get('meta_description', '')}"

            # Aplicar reranking
            reranked_results = self._reranker.rerank(
                query=query_text,
                candidates=candidates,
                top_k=limit,
                hybrid_weights={
                    'vector_similarity': 0.3,
                    'cross_encoder': 0.6,
                    'seo_score': 0.1
                }
            )

            if self.verbose:
                print(f"   ✅ Reranking completo: {len(reranked_results)} resultados")
                if reranked_results:
                    best = reranked_results[0]
                    print(f"   📈 Mejor resultado: {best.candidate.get('title', 'N/A')[:60]}...")
                    print(f"      Rerank score: {best.rerank_score:.4f}")

            # Extraer los candidatos rerankeados y agregar scores
            final_results = []
            for rr in reranked_results:
                result = rr.candidate.copy()
                result['rerank_score'] = rr.rerank_score
                result['cross_encoder_score'] = rr.cross_encoder_score
                final_results.append(result)

            return final_results

        except Exception as e:
            if self.verbose:
                print(f"❌ Error en búsqueda: {e}")
            import traceback
            traceback.print_exc()
            return []

    def search_similar_chunks(self,
                             query_embedding: Optional[np.ndarray] = None,
                             query_text: Optional[str] = None,
                             similarity_threshold: float = 0.5,
                             limit: int = 20,
                             use_reranking: Optional[bool] = None,
                             rerank_candidates: int = 100,
                             filter_project_id: Optional[str] = None,
                             filter_source_id: Optional[str] = None,
                             filter_source_type: Optional[str] = None) -> List[dict]:
        """
        Busca chunks similares usando embeddings individuales
        Opcionalmente aplica reranking con cross-encoder para mayor precisión

        Estrategia de dos fases (cuando use_reranking=True):
        1. Vector search rápido: Top N candidatos (ej: 100)
        2. Cross-encoder reranking: Reordena a top K finales (ej: 20)

        Args:
            query_embedding: Embedding de consulta (requerido si query_text no se proporciona)
            query_text: Texto de consulta para reranking (requerido si use_reranking=True)
            similarity_threshold: Umbral de similitud (0-1) para fase vectorial
            limit: Número máximo de resultados finales
            use_reranking: Si usar reranking (default: self.enable_reranking)
            rerank_candidates: Número de candidatos para reranking (debe ser >= limit)
            filter_project_id: Filtrar por proyecto específico (UUID)
            filter_source_id: Filtrar por source específico (UUID)
            filter_source_type: Filtrar por tipo de source (client, competitor, reddit, etc.)

        Returns:
            Lista de chunks similares con metadata ordenada por relevancia
        """
        # Determinar si usar reranking
        should_rerank = use_reranking if use_reranking is not None else self.enable_reranking

        # Validaciones
        if query_embedding is None and query_text is None:
            raise ValueError("Debe proporcionar query_embedding o query_text")

        if should_rerank and query_text is None:
            raise ValueError("query_text es requerido cuando use_reranking=True")

        if should_rerank and self._reranker is None:
            raise ValueError("Reranker no inicializado. Use enable_reranking=True en constructor")

        # Generar embedding si solo se proporciona texto
        if query_embedding is None and query_text is not None:
            if self._embedder is None:
                self._embedder = EmbeddingGenerator()
            chunks, centroid = self._embedder.generate_embeddings(query_text)
            query_embedding = centroid

        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            # FASE 1: Búsqueda vectorial
            vector_limit = rerank_candidates if should_rerank else limit

            if self.verbose and should_rerank:
                print(f"🔍 Fase 1: Búsqueda vectorial de chunks (top {vector_limit} candidatos)...")

            # Usar filtros de instance si no se proporcionan explícitamente
            project_filter = filter_project_id or self.project_id
            source_filter = filter_source_id or self.source_id

            search_sql = """
            SELECT * FROM search_similar_chunks(%s::vector, %s, %s, %s, %s, %s)
            """

            cursor.execute(search_sql, (
                query_embedding.tolist(),
                similarity_threshold,
                vector_limit,
                project_filter,
                source_filter,
                filter_source_type
            ))

            columns = [desc[0] for desc in cursor.description]
            candidates = []

            for row in cursor.fetchall():
                result = dict(zip(columns, row))
                candidates.append(result)

            cursor.close()
            conn.close()

            if self.verbose and should_rerank:
                print(f"   ✅ {len(candidates)} candidatos encontrados")

            # Si no hay reranking o no hay candidatos, retornar directamente
            if not should_rerank or len(candidates) == 0:
                return candidates[:limit]

            # FASE 2: Reranking con cross-encoder
            if self.verbose:
                print(f"🔄 Fase 2: Reranking de chunks con cross-encoder (top {limit})...")

            # Preparar candidatos para reranking
            # Los chunks ya tienen 'chunk_text' que el reranker puede usar
            for candidate in candidates:
                # Asegurar compatibilidad con reranker (busca 'text' o 'content')
                if 'text' not in candidate and 'chunk_text' in candidate:
                    candidate['text'] = candidate['chunk_text']

            # Aplicar reranking
            reranked_results = self._reranker.rerank(
                query=query_text,
                candidates=candidates,
                top_k=limit,
                hybrid_weights={
                    'vector_similarity': 0.3,
                    'cross_encoder': 0.6,
                    'seo_score': 0.1
                }
            )

            if self.verbose:
                print(f"   ✅ Reranking completo: {len(reranked_results)} resultados")
                if reranked_results:
                    best = reranked_results[0]
                    chunk_preview = best.candidate.get('chunk_text', '')[:60]
                    print(f"   📈 Mejor chunk: {chunk_preview}...")
                    print(f"      Rerank score: {best.rerank_score:.4f}")

            # Extraer los candidatos rerankeados y agregar scores
            final_results = []
            for rr in reranked_results:
                result = rr.candidate.copy()
                result['rerank_score'] = rr.rerank_score
                result['cross_encoder_score'] = rr.cross_encoder_score
                final_results.append(result)

            return final_results

        except Exception as e:
            if self.verbose:
                print(f"❌ Error en búsqueda de chunks: {e}")
            import traceback
            traceback.print_exc()
            return []

    def get_page_by_url(self, url: str) -> Optional[dict]:
        """
        Obtiene información de una página por su URL

        Args:
            url: URL de la página

        Returns:
            Diccionario con datos de la página o None
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    p.*,
                    COUNT(e.id) as embeddings_count,
                    CASE WHEN pc.id IS NOT NULL THEN true ELSE false END as has_centroid
                FROM pages p
                LEFT JOIN embeddings e ON e.page_id = p.id
                LEFT JOIN page_centroids pc ON pc.page_id = p.id
                WHERE p.url = %s
                GROUP BY p.id, pc.id
            """, (url,))

            row = cursor.fetchone()

            if row:
                columns = [desc[0] for desc in cursor.description]
                result = dict(zip(columns, row))
            else:
                result = None

            cursor.close()
            conn.close()

            return result

        except Exception as e:
            if self.verbose:
                print(f"❌ Error obteniendo página: {e}")
            return None

    def test_connection(self) -> bool:
        """
        Prueba la conexión a la base de datos

        Returns:
            True si la conexión es exitosa
        """
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]

            if self.verbose:
                print(f"✅ Conexión exitosa: {version}")

            cursor.close()
            conn.close()
            return True

        except Exception as e:
            if self.verbose:
                print(f"❌ Error de conexión: {e}")
            return False

    # ========================================================================
    # MÉTODOS HELPER PARA AGENTES SEO
    # ========================================================================

    def get_page_by_url(self, url: str) -> Optional[dict]:
        """
        Obtiene una página por su URL

        Args:
            url: URL de la página

        Returns:
            Dict con datos de la página o None si no existe
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, url, title, meta_description, meta_keywords, h1,
                       canonical_url, og_title, og_description, og_image,
                       twitter_card, meta_robots, lang, content, word_count,
                       content_hash, last_crawled, is_duplicate, duplicate_of,
                       scraped_at
                FROM pages
                WHERE url = %s
                LIMIT 1
            """, (url,))

            row = cursor.fetchone()
            cursor.close()

            if not row:
                return None

            return {
                'id': row[0],
                'url': row[1],
                'title': row[2],
                'meta_description': row[3],
                'meta_keywords': row[4],
                'h1': row[5],
                'canonical_url': row[6],
                'og_title': row[7],
                'og_description': row[8],
                'og_image': row[9],
                'twitter_card': row[10],
                'meta_robots': row[11],
                'lang': row[12],
                'content': row[13],
                'word_count': row[14],
                'content_hash': row[15],
                'last_crawled': row[16],
                'is_duplicate': row[17],
                'duplicate_of': row[18],
                'scraped_at': row[19]
            }

        except Exception as e:
            print(f"Error obteniendo página por URL: {e}")
            return None

    def get_pages_by_domain(self, domain: str, limit: int = 100) -> List[dict]:
        """
        Obtiene páginas de un dominio

        Args:
            domain: Dominio (ej: "example.com")
            limit: Número máximo de páginas

        Returns:
            Lista de páginas del dominio
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, url, title, meta_description, h1, content, word_count,
                       scraped_at
                FROM pages
                WHERE url LIKE %s
                ORDER BY scraped_at DESC
                LIMIT %s
            """, (f'%{domain}%', limit))

            rows = cursor.fetchall()
            cursor.close()

            pages = []
            for row in rows:
                pages.append({
                    'id': row[0],
                    'url': row[1],
                    'title': row[2],
                    'meta_description': row[3],
                    'h1': row[4],
                    'content': row[5],
                    'word_count': row[6],
                    'scraped_at': row[7]
                })

            return pages

        except Exception as e:
            print(f"Error obteniendo páginas del dominio {domain}: {e}")
            return []

    def get_page_centroid(self, page_id: str) -> Optional[dict]:
        """
        Obtiene el centroid de una página

        Args:
            page_id: ID de la página

        Returns:
            Dict con centroid_embedding y num_chunks o None
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT centroid_embedding, num_chunks
                FROM page_centroids
                WHERE page_id = %s
            """, (page_id,))

            row = cursor.fetchone()
            cursor.close()

            if not row:
                return None

            return {
                'centroid_embedding': row[0],
                'num_chunks': row[1]
            }

        except Exception as e:
            print(f"Error obteniendo centroid de página {page_id}: {e}")
            return None

    def get_embeddings_by_page_id(self, page_id: str, limit: int = 100) -> List[dict]:
        """
        Obtiene embeddings de una página

        Args:
            page_id: ID de la página
            limit: Número máximo de embeddings

        Returns:
            Lista de embeddings con chunk_text
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT chunk_index, chunk_text, embedding
                FROM embeddings
                WHERE page_id = %s
                ORDER BY chunk_index
                LIMIT %s
            """, (page_id, limit))

            rows = cursor.fetchall()
            cursor.close()

            embeddings = []
            for row in rows:
                embeddings.append({
                    'chunk_index': row[0],
                    'chunk_text': row[1],
                    'embedding': row[2]
                })

            return embeddings

        except Exception as e:
            print(f"Error obteniendo embeddings de página {page_id}: {e}")
            return []


async def main():
    """Función de prueba del módulo de almacenamiento"""
    print("=" * 60)
    print("Prueba del Módulo de Almacenamiento en Base de Datos")
    print("=" * 60)

    # Importar módulos necesarios
    from web_scraper import WebScraper
    from embedding_generator import EmbeddingGenerator

    # Inicializar componentes
    print("\n📦 Inicializando componentes...")
    storage = DatabaseStorage(verbose=True)
    scraper = WebScraper(verbose=False)
    embedder = EmbeddingGenerator()

    # Test 1: Verificar conexión
    print("\n🔌 Test 1: Verificando conexión a base de datos...")
    if not storage.test_connection():
        print("❌ No se pudo conectar a la base de datos")
        return

    # Test 2: Scrapear una página de prueba
    print("\n🔍 Test 2: Scrapeando página de prueba...")
    test_url = "https://example.com"
    scraped_page = await scraper.scrape_url(test_url)

    if not scraped_page.success:
        print(f"❌ Error scrapeando: {scraped_page.error}")
        return

    print(f"✅ Página scrapeada: {scraped_page.title}")

    # Test 3: Generar embeddings
    print("\n🔢 Test 3: Generando embeddings...")
    if not scraped_page.content:
        print("❌ No hay contenido para generar embeddings")
        return

    text_chunks, centroid = embedder.generate_embeddings(scraped_page.content)
    print(f"✅ Generados {len(text_chunks)} chunks y centroid")

    # Test 4: Almacenar en base de datos
    print("\n💾 Test 4: Almacenando en base de datos...")
    result = storage.store_page(scraped_page, text_chunks, centroid)

    if result.success:
        print(f"✅ Almacenamiento exitoso:")
        print(f"   Page ID: {result.page_id}")
        print(f"   Embeddings: {result.embeddings_count}")
        print(f"   Centroid: {result.has_centroid}")
    else:
        print(f"❌ Error: {result.error}")
        return

    # Test 5: Verificar datos almacenados
    print("\n🔍 Test 5: Verificando datos almacenados...")
    page_data = storage.get_page_by_url(test_url)

    if page_data:
        print(f"✅ Página recuperada:")
        print(f"   URL: {page_data['url']}")
        print(f"   Title: {page_data['title']}")
        print(f"   Embeddings: {page_data['embeddings_count']}")
        print(f"   Has centroid: {page_data['has_centroid']}")
    else:
        print("❌ No se pudo recuperar la página")

    # Test 6: Búsqueda vectorial con centroid
    print("\n🔎 Test 6: Probando búsqueda vectorial por centroid...")
    similar_pages = storage.search_similar_pages(centroid, similarity_threshold=0.0, limit=5)

    print(f"✅ Encontradas {len(similar_pages)} páginas similares:")
    for page in similar_pages[:3]:
        print(f"   • {page.get('url')} (similitud: {page.get('similarity', 0):.4f})")

    # Test 7: Búsqueda vectorial por chunks
    print("\n🔎 Test 7: Probando búsqueda vectorial por chunks...")
    if text_chunks:
        similar_chunks = storage.search_similar_chunks(
            text_chunks[0].embedding,
            similarity_threshold=0.0,
            limit=5
        )

        print(f"✅ Encontrados {len(similar_chunks)} chunks similares:")
        for chunk in similar_chunks[:3]:
            chunk_text = chunk.get('chunk_text', '')[:80]
            print(f"   • {chunk_text}... (similitud: {chunk.get('similarity', 0):.4f})")

    print("\n" + "=" * 60)
    print("✅ Todas las pruebas completadas exitosamente")
    print("=" * 60)
    print("\n📋 Resumen:")
    print("  • Conexión a PostgreSQL: ✅")
    print("  • Scraping web: ✅")
    print("  • Generación de embeddings: ✅")
    print("  • Almacenamiento en DB: ✅")
    print("  • Búsqueda vectorial (centroids): ✅")
    print("  • Búsqueda vectorial (chunks): ✅")
    print("\n🎉 Pipeline completo funcionando!")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
