"""
Generador de embeddings con chunking semántico
Utiliza sentence-transformers con modelo en español
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import List, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from dataclasses import dataclass
from semantic_chunker import SemanticChunker

@dataclass
class TextChunk:
    """Representa un chunk de texto con su embedding"""
    text: str
    chunk_index: int
    embedding: np.ndarray
    start_pos: int
    end_pos: int
    word_count: int

class EmbeddingGenerator:
    """
    Genera embeddings vectoriales de texto usando sentence-transformers
    Implementa chunking semántico basado en oraciones
    """

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2",
                 similarity_threshold: float = 0.5):
        """
        Inicializa el generador de embeddings con semantic chunker

        Args:
            model_name: Nombre del modelo de sentence-transformers
            similarity_threshold: Umbral de similitud para chunking semántico
        """
        print(f"📥 Cargando modelo: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()

        # Inicializar semantic chunker
        self.semantic_chunker = SemanticChunker(
            model_name=model_name,
            similarity_threshold=similarity_threshold,
            min_sentences_per_chunk=3,
            max_sentences_per_chunk=8
        )
        print(f"✅ Modelo cargado (dimensión: {self.embedding_dim})")

    def split_into_sentences(self, text: str) -> List[str]:
        """
        Divide texto en oraciones de forma semántica

        Args:
            text: Texto a dividir

        Returns:
            Lista de oraciones
        """
        # Limpiar texto
        text = text.strip()

        if not text:
            return []

        # Patrones para detectar fin de oración
        # Considera puntos, signos de exclamación e interrogación
        # Evita dividir en abreviaturas comunes
        sentence_endings = r'(?<!\b[A-Z])(?<!\bDr)(?<!\bSr)(?<!\bSra)(?<!\bEtc)\.(?!\w)|[!?]'

        # Dividir por patrones de fin de oración
        sentences = re.split(sentence_endings, text)

        # Limpiar y filtrar oraciones vacías
        sentences = [s.strip() for s in sentences if s and s.strip()]

        return sentences

    def create_semantic_chunks(
        self,
        text: str,
        max_chunk_size: int = 512,
        overlap_sentences: int = 1
    ) -> List[Tuple[str, int, int]]:
        """
        Crea chunks semánticos de texto basados en oraciones

        Args:
            text: Texto completo a dividir
            max_chunk_size: Tamaño máximo del chunk en palabras
            overlap_sentences: Número de oraciones de solapamiento entre chunks

        Returns:
            Lista de tuplas (texto_chunk, posicion_inicio, posicion_fin)
        """
        sentences = self.split_into_sentences(text)

        if not sentences:
            return []

        chunks = []
        current_chunk = []
        current_word_count = 0
        chunk_start_pos = 0

        for i, sentence in enumerate(sentences):
            sentence_word_count = len(sentence.split())

            # Si una sola oración excede el límite, la dividimos por palabras
            if sentence_word_count > max_chunk_size:
                # Si hay algo en el chunk actual, guardarlo primero
                if current_chunk:
                    chunk_text = ' '.join(current_chunk)
                    chunk_end_pos = chunk_start_pos + len(chunk_text)
                    chunks.append((chunk_text, chunk_start_pos, chunk_end_pos))
                    current_chunk = []
                    current_word_count = 0
                    chunk_start_pos = chunk_end_pos + 1

                # Dividir oración larga por palabras
                words = sentence.split()
                for j in range(0, len(words), max_chunk_size):
                    word_chunk = words[j:j + max_chunk_size]
                    chunk_text = ' '.join(word_chunk)
                    chunk_end_pos = chunk_start_pos + len(chunk_text)
                    chunks.append((chunk_text, chunk_start_pos, chunk_end_pos))
                    chunk_start_pos = chunk_end_pos + 1

            # Si agregar esta oración excede el límite, guardar chunk actual
            elif current_word_count + sentence_word_count > max_chunk_size:
                if current_chunk:
                    chunk_text = ' '.join(current_chunk)
                    chunk_end_pos = chunk_start_pos + len(chunk_text)
                    chunks.append((chunk_text, chunk_start_pos, chunk_end_pos))

                    # Preparar siguiente chunk con solapamiento
                    if overlap_sentences > 0 and len(current_chunk) > overlap_sentences:
                        current_chunk = current_chunk[-overlap_sentences:]
                        current_word_count = sum(len(s.split()) for s in current_chunk)
                        chunk_start_pos = chunk_end_pos + 1 - len(' '.join(current_chunk))
                    else:
                        current_chunk = []
                        current_word_count = 0
                        chunk_start_pos = chunk_end_pos + 1

                current_chunk.append(sentence)
                current_word_count += sentence_word_count

            # Agregar oración al chunk actual
            else:
                current_chunk.append(sentence)
                current_word_count += sentence_word_count

        # Agregar el último chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunk_end_pos = chunk_start_pos + len(chunk_text)
            chunks.append((chunk_text, chunk_start_pos, chunk_end_pos))

        return chunks

    def generate_embeddings(self, text: str) -> Tuple[List[TextChunk], np.ndarray]:
        """
        Genera embeddings para texto usando semantic chunking

        Args:
            text: Texto completo

        Returns:
            Tupla con (lista de TextChunk, centroid_embedding)
        """
        # Crear chunks semánticos basados en similitud
        semantic_chunks = self.semantic_chunker.create_semantic_chunks(text)

        if not semantic_chunks:
            # Retornar embedding vacío si no hay texto
            empty_embedding = np.zeros(self.embedding_dim)
            return [], empty_embedding

        # Extraer textos de chunks
        chunk_texts = [chunk.text for chunk in semantic_chunks]

        # Generar embeddings para todos los chunks
        embeddings = self.model.encode(chunk_texts, convert_to_numpy=True, show_progress_bar=False)

        # Crear objetos TextChunk compatibles con database_storage
        text_chunks = []
        for i, semantic_chunk in enumerate(semantic_chunks):
            text_chunk = TextChunk(
                text=semantic_chunk.text,
                chunk_index=i,
                embedding=embeddings[i],
                start_pos=0,  # No necesitamos posición exacta con semantic chunking
                end_pos=len(semantic_chunk.text),
                word_count=semantic_chunk.word_count
            )
            text_chunks.append(text_chunk)

        # Calcular centroid (promedio de todos los embeddings)
        centroid = np.mean(embeddings, axis=0)

        return text_chunks, centroid

    def generate_single_embedding(self, text: str) -> np.ndarray:
        """
        Genera un embedding único para un texto (sin chunking)

        Args:
            text: Texto a vectorizar

        Returns:
            Embedding como numpy array
        """
        if not text or not text.strip():
            return np.zeros(self.embedding_dim)

        embedding = self.model.encode(text, convert_to_numpy=True)
        return embedding

def main():
    """Función de prueba"""
    print("=" * 60)
    print("Prueba del Generador de Embeddings")
    print("=" * 60)

    # Texto de prueba en español
    test_text = """
    El SEO semántico es una evolución del SEO tradicional que se enfoca en comprender
    el significado y la intención detrás de las consultas de búsqueda. En lugar de
    simplemente optimizar para palabras clave específicas, el SEO semántico busca
    crear contenido que responda a las preguntas de los usuarios de manera integral.

    Los motores de búsqueda modernos, como Google, utilizan inteligencia artificial
    y procesamiento de lenguaje natural para entender el contexto y las relaciones
    entre conceptos. Esto significa que el contenido de calidad que cubre un tema
    en profundidad tiene más probabilidades de posicionarse bien.

    Para implementar SEO semántico efectivamente, es importante crear contenido
    estructurado y bien organizado. Esto incluye el uso de encabezados jerárquicos,
    listas, y la inclusión de términos relacionados semánticamente.
    """

    # Inicializar generador
    generator = EmbeddingGenerator()

    print("\n📝 Generando embeddings con chunking semántico...")
    chunks, centroid = generator.generate_embeddings(test_text, max_chunk_size=100)

    print(f"\n📊 Resultados:")
    print(f"   Chunks generados: {len(chunks)}")
    print(f"   Dimensión de embeddings: {generator.embedding_dim}")
    print(f"   Centroid shape: {centroid.shape}")

    print(f"\n📦 Detalles de chunks:")
    for chunk in chunks:
        print(f"   Chunk {chunk.chunk_index}:")
        print(f"     Palabras: {chunk.word_count}")
        print(f"     Posición: {chunk.start_pos}-{chunk.end_pos}")
        print(f"     Texto: {chunk.text[:80]}...")
        print(f"     Embedding shape: {chunk.embedding.shape}")
        print()

    # Probar similitud entre chunks
    if len(chunks) >= 2:
        from sklearn.metrics.pairwise import cosine_similarity

        sim = cosine_similarity([chunks[0].embedding], [chunks[1].embedding])[0][0]
        print(f"📊 Similitud entre chunk 0 y 1: {sim:.4f}")

    print("\n" + "=" * 60)
    print("✅ Prueba completada exitosamente")
    print("=" * 60)

if __name__ == "__main__":
    main()
