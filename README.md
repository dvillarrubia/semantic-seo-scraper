# 🕷️ Crawler SEO Semántico con Vector Database

Sistema completo de scraping web, vectorización de contenido y almacenamiento en base de datos vectorial para análisis SEO semántico.

## 🌟 Características

- ✅ **Web Scraping Asíncrono** con crawl4ai y Playwright
- ✅ **Extracción Inteligente** de contenido H1-to-footer
- ✅ **Metadatos SEO Completos** (title, description, Open Graph, Twitter Cards)
- ✅ **Chunking Semántico** para división inteligente de texto
- ✅ **Vectorización con IA** usando sentence-transformers (modelo español)
- ✅ **Base de Datos Vectorial** PostgreSQL + pgvector
- ✅ **Búsqueda Semántica** con índices HNSW
- ✅ **Sitemap Parser** con descubrimiento automático
- ✅ **CLI Amigable** para uso fácil

## 📋 Requisitos

- Python 3.10+ (probado con 3.13.1)
- PostgreSQL 15+ con extensión pgvector
- Docker (para Supabase local)
- Windows/Linux/Mac

## 🚀 Instalación

### 1. Clonar el Repositorio

```bash
git clone <URL_DEL_REPOSITORIO>
cd <nombre-del-proyecto>
```

### 2. Configurar Variables de Entorno

```bash
# Copiar el archivo de ejemplo
cp .env.example supabase-project/.env

# Editar el archivo .env y configurar las credenciales
# Para desarrollo local, puedes usar las credenciales de ejemplo
# Para producción, DEBES cambiar todas las contraseñas y secretos
```

### 3. Configurar Entorno Virtual Python

```bash
# Crear entorno virtual
python -m venv crawl4ai_env

# Activar entorno virtual
# Windows:
crawl4ai_env\Scripts\activate

# Linux/Mac:
source crawl4ai_env/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Instalar navegadores de Playwright
playwright install
```

### 4. Iniciar Base de Datos con Docker

```bash
cd supabase-project
docker compose up -d
```

Espera unos 30 segundos para que todos los servicios se inicialicen.

**Puntos de Acceso:**
- **Studio Dashboard**: http://localhost:8000
  - Usuario: `admin`
  - Contraseña: (la configurada en `.env`)
- **PostgreSQL Directo**: localhost:54323
  - Usuario: `postgres`
  - Contraseña: (la configurada en `.env`)
- **REST API**: http://localhost:8000/rest/v1/
- **Auth API**: http://localhost:8000/auth/v1/

### 5. Inicializar el Schema de Base de Datos

```bash
# Volver al directorio raíz
cd ..

# Ejecutar script de setup
python setup_database.py
```

Este script creará todas las tablas, funciones y índices necesarios.

### 6. Verificar Instalación

```bash
# Test completo end-to-end
python test_end_to_end.py

# Si todo está correcto, verás:
# ✓ Scraper funcionando
# ✓ Embeddings generados
# ✓ Datos guardados en base de datos
# ✓ Búsqueda semántica funcionando
```

## 📖 Uso

### Modo CLI (Recomendado)

#### Crawl desde un dominio:

```bash
python run_crawler.py --domain example.com --max-urls 10
```

#### Crawl desde un sitemap específico:

```bash
python run_crawler.py --sitemap https://example.com/sitemap.xml --max-urls 20
```

#### Con filtros personalizados:

```bash
# Solo páginas de blog
python run_crawler.py --domain example.com --filter "/blog/" --max-urls 50

# Solo páginas de productos
python run_crawler.py --domain example.com --filter "/products/" --max-urls 100
```

#### Modo silencioso:

```bash
python run_crawler.py --domain example.com --quiet
```

#### Sin límite de URLs:

```bash
python run_crawler.py --sitemap https://example.com/sitemap.xml
```

### Modo Programático

```python
import asyncio
from crawling_pipeline import CrawlingPipeline

async def main():
    pipeline = CrawlingPipeline(verbose=True)

    # Crawl desde dominio
    stats = await pipeline.crawl_from_domain(
        "example.com",
        max_urls=10
    )

    # Crawl desde sitemap
    stats = await pipeline.crawl_from_sitemap(
        "https://example.com/sitemap.xml",
        max_urls=20,
        url_filter=lambda url: "/blog/" in url
    )

    print(f"Procesadas: {stats.scraped}/{stats.total_urls}")

asyncio.run(main())
```

## 🏗️ Arquitectura

### Componentes Principales

```
┌─────────────────────────────────────────────────────────────┐
│                     run_crawler.py (CLI)                    │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│              crawling_pipeline.py (Orquestador)             │
│  • SitemapParser: Descubrimiento y parseo de sitemaps      │
│  • CrawlingPipeline: Coordinación del flujo completo       │
└──┬──────────────────┬──────────────────┬───────────────────┘
   │                  │                  │
   ▼                  ▼                  ▼
┌──────────┐   ┌──────────┐      ┌──────────┐
│ Scraper  │   │Embeddings│      │ Storage  │
│ Module   │   │ Module   │      │ Module   │
└──────────┘   └──────────┘      └──────────┘
   │                  │                  │
   ▼                  ▼                  ▼
┌──────────┐   ┌──────────┐      ┌──────────┐
│web_scraper.py│embedding_│    │database_  │
│content_    │  │generator.│    │storage.py│
│extractor.py│  │py        │    │          │
│seo_metadata│  │          │    │          │
│extractor.py│  │          │    │          │
└──────────┘   └──────────┘      └──────────┘
```

### Flujo de Datos

```
URL/Sitemap → Scraping → Extracción → Chunking → Vectorización → Storage
                ↓           ↓            ↓           ↓              ↓
            AsyncWeb    H1-to-footer  Semantic   Sentence-    PostgreSQL
            Crawler     + SEO Meta    Chunks     Transformers   + pgvector
```

## 📊 Estructura de Base de Datos

### Tablas

#### `pages`
```sql
- id: UUID (PK)
- url: TEXT (UNIQUE)
- title, meta_description, meta_keywords, h1
- canonical_url, og_title, og_description, og_image
- content: TEXT
- status: VARCHAR
- created_at, updated_at: TIMESTAMP
```

#### `embeddings`
```sql
- id: BIGSERIAL (PK)
- page_id: UUID (FK → pages)
- chunk_index: INTEGER
- chunk_text: TEXT
- embedding: VECTOR(384)
- created_at: TIMESTAMP
```

#### `page_centroids`
```sql
- id: BIGSERIAL (PK)
- page_id: UUID (FK → pages)
- centroid_embedding: VECTOR(384)
- num_chunks: INTEGER
- created_at: TIMESTAMP
```

### Funciones SQL

#### `search_similar_pages(query_vector, threshold, limit)`
Busca páginas similares usando el centroid embedding.

#### `search_similar_chunks(query_vector, threshold, limit)`
Busca chunks de texto similares usando embeddings individuales.

## 🔧 Configuración

### Variables de Entorno

Las configuraciones principales están en:
- `supabase-project/.env` - Credenciales de base de datos
- `CLAUDE.md` - Documentación del proyecto

### Personalización

#### Cambiar modelo de embeddings:

```python
# En embedding_generator.py
embedder = EmbeddingGenerator(
    model_name="sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
)
```

#### Ajustar chunking:

```python
# En embedding_generator.py
chunks, centroid = embedder.generate_embeddings(
    text,
    max_chunk_size=512,  # Palabras por chunk
    overlap_sentences=2   # Oraciones de solapamiento
)
```

#### Configurar conexión DB:

```python
# En database_storage.py
storage = DatabaseStorage(
    host="127.0.0.1",
    port=54323,
    database="postgres",
    user="postgres",
    password="tu_password",
    verbose=True
)
```

## 🧪 Testing

### Ejecutar todas las pruebas:

```bash
python test_end_to_end.py
```

### Pruebas individuales:

```bash
# Test scraper
python web_scraper.py

# Test embeddings
python embedding_generator.py

# Test database
python database_storage.py
```

## 📝 Archivos del Proyecto

```
D:\Base de datos\
├── crawl4ai_env/              # Entorno virtual Python
├── supabase-project/          # Docker Supabase
│   ├── docker-compose.yml
│   ├── .env
│   └── volumes/
├── web_scraper.py            # Scraper unificado
├── content_extractor.py      # Extracción H1-to-footer
├── seo_metadata_extractor.py # Extracción metadatos SEO
├── embedding_generator.py    # Chunking + vectorización
├── database_storage.py       # Almacenamiento PostgreSQL
├── crawling_pipeline.py      # Pipeline completo
├── run_crawler.py           # CLI principal
├── test_end_to_end.py       # Tests completos
├── schema.sql               # Esquema base de datos
├── CLAUDE.md                # Documentación del proyecto
└── README.md                # Este archivo
```

## 🐛 Troubleshooting

### Error: No se puede conectar a la base de datos

```bash
# Verificar que Supabase esté corriendo
cd supabase-project
docker compose ps

# Si no está corriendo:
docker compose up -d

# Ver logs
docker logs supabase-db
```

### Error: Pooler reiniciándose

```bash
# Ya está solucionado - el archivo pooler.exs tiene formato LF correcto
# Si ves el error nuevamente:
cd supabase-project
docker compose restart supavisor
```

### Error: Puerto 54323 en uso

```bash
# Cambiar puerto en docker-compose.yml y database_storage.py
# O detener el servicio que usa el puerto
```

### Error: ModuleNotFoundError

```bash
# Activar entorno virtual
crawl4ai_env\Scripts\activate  # Windows
source crawl4ai_env/bin/activate  # Linux/Mac

# Reinstalar dependencias si es necesario
pip install -r requirements.txt
```

## 🚀 Próximos Pasos / Roadmap

- [ ] API REST para búsqueda semántica
- [ ] Dashboard web para visualización
- [ ] Sistema de colas para procesamiento por lotes
- [ ] Detección de contenido duplicado
- [ ] Exportación de datos (CSV, JSON)
- [ ] Crawler incremental (solo páginas nuevas/modificadas)
- [ ] Soporte para más idiomas
- [ ] Análisis de sentimiento
- [ ] Clustering de contenido

## 📄 Licencia

Este proyecto es de uso interno y educativo.

## 👥 Contribuciones

¿Quieres contribuir al proyecto? Revisa nuestra [guía de contribución](CONTRIBUTING.md).

Desarrollado con Claude Code (claude.ai/code)

## 📞 Soporte

Para problemas o preguntas:
1. Revisar este README
2. Revisar `CLAUDE.md` para detalles técnicos
3. Consultar `CONTRIBUTING.md` para guías de desarrollo
4. Ejecutar `python test_end_to_end.py` para diagnóstico
5. Abrir un issue en GitHub describiendo el problema

## 🔒 Seguridad

**IMPORTANTE:** Este proyecto usa credenciales y secretos sensibles.

- NUNCA subas el archivo `.env` al repositorio
- NUNCA hagas commit de contraseñas o claves API
- Cambia TODAS las credenciales por defecto antes de producción
- Revisa el archivo `.gitignore` antes de hacer commit

Si encuentras credenciales expuestas en el repositorio, repórtalas inmediatamente.

---

**Hecho con ❤️ usando crawl4ai, sentence-transformers, PostgreSQL y pgvector**
