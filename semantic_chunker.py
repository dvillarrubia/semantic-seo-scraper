"""
Chunking semántico basado en similitud de embeddings
Agrupa oraciones por coherencia semántica usando similitud de coseno
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from typing import List, Tuple
import re
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from dataclasses import dataclass


@dataclass
class SemanticChunk:
    """Representa un chunk semántico"""
    text: str
    sentences: List[str]
    chunk_index: int
    avg_similarity: float
    word_count: int


class SemanticChunker:
    """
    Divide texto en chunks basándose en similitud semántica entre oraciones

    Proceso:
    1. Divide texto en oraciones
    2. Genera embeddings para cada oración
    3. Calcula similitud de coseno entre oraciones consecutivas
    4. Agrupa oraciones cuando similitud > threshold
    5. Crea nuevo chunk cuando similitud cae por debajo del threshold
    """

    def __init__(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2",
                 similarity_threshold: float = 0.5,
                 min_sentences_per_chunk: int = 3,
                 max_sentences_per_chunk: int = 10):
        """
        Inicializa el chunker semántico

        Args:
            model_name: Modelo de sentence-transformers
            similarity_threshold: Umbral de similitud (0-1) para crear cortes
            min_sentences_per_chunk: Mínimo de oraciones por chunk
            max_sentences_per_chunk: Máximo de oraciones por chunk
        """
        print(f"📥 Cargando modelo: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.similarity_threshold = similarity_threshold
        self.min_sentences = min_sentences_per_chunk
        self.max_sentences = max_sentences_per_chunk
        print(f"✅ Modelo cargado")

    def split_into_sentences(self, text: str) -> List[str]:
        """
        Divide texto en oraciones

        Args:
            text: Texto completo

        Returns:
            Lista de oraciones
        """
        # Patrones de fin de oración
        sentence_endings = r'(?<!\b[A-Z])(?<!\bDr)(?<!\bSr)(?<!\bSra)(?<!\bEtc)\.(?!\w)|[!?]'

        # Dividir
        sentences = re.split(sentence_endings, text)

        # Limpiar y filtrar oraciones muy cortas (< 5 palabras)
        sentences = [s.strip() for s in sentences if s and len(s.split()) >= 5]

        return sentences

    def create_semantic_chunks(self, text: str) -> List[SemanticChunk]:
        """
        Crea chunks semánticos basados en similitud de embeddings

        Args:
            text: Texto completo a dividir

        Returns:
            Lista de SemanticChunk
        """
        # Paso 1: Dividir en oraciones
        sentences = self.split_into_sentences(text)

        if not sentences:
            return []

        print(f"📝 Procesando {len(sentences)} oraciones...")

        # Paso 2: Generar embeddings para todas las oraciones
        embeddings = self.model.encode(sentences, convert_to_numpy=True, show_progress_bar=False)

        # Paso 3: Calcular similitudes entre oraciones consecutivas
        similarities = []
        for i in range(len(embeddings) - 1):
            sim = cosine_similarity([embeddings[i]], [embeddings[i + 1]])[0][0]
            similarities.append(sim)

        # Paso 4: Agrupar oraciones en chunks
        chunks = []
        current_chunk_sentences = [sentences[0]]
        chunk_index = 0

        for i in range(len(similarities)):
            similarity = similarities[i]

            # Condiciones para crear un nuevo chunk:
            # 1. Similitud cae por debajo del threshold
            # 2. Se alcanza el máximo de oraciones por chunk
            should_split = (similarity < self.similarity_threshold or
                           len(current_chunk_sentences) >= self.max_sentences)

            if should_split and len(current_chunk_sentences) >= self.min_sentences:
                # Crear chunk con las oraciones actuales
                chunk_text = ' '.join(current_chunk_sentences)
                avg_sim = np.mean([similarities[j] for j in range(max(0, i - len(current_chunk_sentences)), i)])

                chunk = SemanticChunk(
                    text=chunk_text,
                    sentences=current_chunk_sentences.copy(),
                    chunk_index=chunk_index,
                    avg_similarity=float(avg_sim) if not np.isnan(avg_sim) else 0.0,
                    word_count=len(chunk_text.split())
                )
                chunks.append(chunk)

                # Iniciar nuevo chunk
                current_chunk_sentences = []
                chunk_index += 1

            # Agregar siguiente oración al chunk actual
            current_chunk_sentences.append(sentences[i + 1])

        # Agregar el último chunk
        if current_chunk_sentences and len(current_chunk_sentences) >= self.min_sentences:
            chunk_text = ' '.join(current_chunk_sentences)
            chunk = SemanticChunk(
                text=chunk_text,
                sentences=current_chunk_sentences,
                chunk_index=chunk_index,
                avg_similarity=0.0,
                word_count=len(chunk_text.split())
            )
            chunks.append(chunk)

        print(f"✅ Creados {len(chunks)} chunks semánticos")

        return chunks


def main():
    """Función de prueba"""
    test_text = """
    La inteligencia artificial está transformando múltiples industrias.
    Los algoritmos de machine learning permiten analizar grandes volúmenes de datos.
    Las redes neuronales profundas han revolucionado el reconocimiento de patrones.

    Por otro lado, la seguridad informática es crucial en la era digital.
    Los ataques cibernéticos están aumentando en frecuencia y sofisticación.
    Es fundamental implementar medidas de protección robustas.

    El comercio electrónico ha crecido exponencialmente en los últimos años.
    Las plataformas online facilitan las transacciones globales.
    Los consumidores valoran la comodidad de comprar desde casa.
    """

    print("=" * 60)
    print("Prueba de Chunking Semántico")
    print("=" * 60)

    chunker = SemanticChunker(similarity_threshold=0.6)
    chunks = chunker.create_semantic_chunks(test_text)

    print(f"\n📦 Chunks generados: {len(chunks)}\n")

    for chunk in chunks:
        print(f"Chunk {chunk.chunk_index}:")
        print(f"  Oraciones: {len(chunk.sentences)}")
        print(f"  Palabras: {chunk.word_count}")
        print(f"  Similitud promedio: {chunk.avg_similarity:.3f}")
        print(f"  Texto: {chunk.text[:150]}...")
        print()

    print("=" * 60)


if __name__ == "__main__":
    main()
