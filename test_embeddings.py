"""
Script de prueba para sentence-transformers con modelo en español
Descarga y prueba el modelo para generar embeddings
"""
import sys
import os

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from sentence_transformers import SentenceTransformer

def test_spanish_embeddings():
    print("=" * 60)
    print("Prueba de Sentence Transformers - Modelo Español")
    print("=" * 60)

    # Modelos recomendados para español
    models_to_test = [
        "paraphrase-multilingual-MiniLM-L12-v2",  # Ligero, multilingüe
        # "distiluse-base-multilingual-cased-v2",  # Alternativa
    ]

    for model_name in models_to_test:
        print(f"\n📥 Cargando modelo: {model_name}")
        print("-" * 60)

        try:
            # Cargar modelo (se descarga automáticamente la primera vez)
            model = SentenceTransformer(model_name)
            print(f"✅ Modelo cargado exitosamente")
            print(f"   Dimensión de embedding: {model.get_sentence_embedding_dimension()}")

            # Textos de prueba en español
            sentences = [
                "Este es un ejemplo de texto en español sobre SEO.",
                "La optimización de motores de búsqueda es importante.",
                "El contenido de calidad mejora el posicionamiento web.",
                "Python es un lenguaje de programación versátil.",
            ]

            print(f"\n🔄 Generando embeddings para {len(sentences)} oraciones...")
            embeddings = model.encode(sentences)

            print(f"✅ Embeddings generados:")
            print(f"   Shape: {embeddings.shape}")
            print(f"   Tipo: {type(embeddings)}")

            # Calcular similitud entre primeras dos oraciones (sobre SEO)
            from sklearn.metrics.pairwise import cosine_similarity

            sim_seo = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
            sim_diferente = cosine_similarity([embeddings[0]], [embeddings[3]])[0][0]

            print(f"\n📊 Similitud coseno:")
            print(f"   Entre oraciones sobre SEO: {sim_seo:.4f}")
            print(f"   Entre oración SEO y Python: {sim_diferente:.4f}")

            # Verificar que funciona correctamente
            if sim_seo > sim_diferente:
                print(f"\n✅ ¡Prueba exitosa! El modelo detecta similitud semántica correctamente.")
            else:
                print(f"\n⚠️  Advertencia: Similitud inesperada.")

            print("\n" + "=" * 60)
            print(f"✅ Modelo {model_name} funcionando correctamente")
            print("=" * 60)

            return model_name  # Retornar el modelo que funcionó

        except Exception as e:
            print(f"❌ Error al cargar modelo {model_name}: {e}")
            continue

    return None

if __name__ == "__main__":
    working_model = test_spanish_embeddings()

    if working_model:
        print(f"\n🎉 Recomendación: Usar '{working_model}' para el proyecto")
    else:
        print(f"\n❌ No se pudo cargar ningún modelo")
