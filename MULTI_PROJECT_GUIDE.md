# Guía de Usuario - Multi-Proyecto y Multi-Universo

## 📋 Índice

1. [Introducción](#introducción)
2. [Conceptos Clave](#conceptos-clave)
3. [Instalación y Migración](#instalación-y-migración)
4. [Gestión de Proyectos](#gestión-de-proyectos)
5. [Gestión de Sources](#gestión-de-sources)
6. [Crawling Multi-Proyecto](#crawling-multi-proyecto)
7. [Búsqueda y Análisis](#búsqueda-y-análisis)
8. [Casos de Uso](#casos-de-uso)
9. [API REST](#api-rest)
10. [Troubleshooting](#troubleshooting)

---

## Introducción

El sistema **Multi-Proyecto y Multi-Universo** te permite gestionar múltiples clientes con sus propios ecosistemas de datos SEO. Cada cliente puede tener:

- Su sitio web principal
- Sitios de la competencia
- Fuentes de contenido (Reddit, portales de reviews, etc.)
- Cualquier otra fuente relevante

Todo organizado y aislado por proyecto.

## Conceptos Clave

### Proyecto (Project)

Un **proyecto** representa a un cliente y todo su universo de datos SEO.

- **Identificadores**: ID (UUID), name, slug
- **Metadatos**: Descripción, nombre del cliente, industria
- **Ejemplo**: "Cliente A - E-commerce Moda"

### Source

Un **source** es una fuente de datos dentro de un proyecto.

- **Tipos disponibles**:
  - `client` - Sitio web del cliente
  - `competitor` - Sitios de la competencia
  - `reddit` - Contenido de Reddit
  - `reviews` - Portales de reviews (Trustpilot, G2, etc.)
  - `social` - Redes sociales
  - `news` - Noticias, blogs, medios
  - `marketplace` - Amazon, eBay, etc.
  - `forum` - Foros especializados
  - `other` - Otros tipos

### Relaciones

```
Proyecto "Cliente A"
├── Source "cliente-principal" (type: client)
│   ├── Página 1
│   ├── Página 2
│   └── ...
├── Source "competidor-zara" (type: competitor)
│   ├── Página 1
│   └── ...
└── Source "reddit-moda" (type: reddit)
    └── ...
```

---

## Instalación y Migración

### 1. Ejecutar Migración SQL

```bash
# Activar entorno virtual
crawl4ai_env\Scripts\activate  # Windows
source crawl4ai_env/bin/activate  # Unix/Mac

# Ejecutar migración
python run_migration_multi_project.py
```

**Salida esperada:**

```
================================================================================
MIGRACIÓN MULTI-PROYECTO
================================================================================

📄 Leyendo migración: migrations/001_add_multi_project.sql
✅ Migración leída (25842 caracteres)

🔌 Conectando a la base de datos...
✅ Conexión establecida

🚀 Ejecutando migración...
...
✅ Migración ejecutada exitosamente

🔍 Verificando tablas creadas...
   ✅ Tabla 'projects': 1 registros
   ✅ Tabla 'sources': 1 registros
   ✅ Nuevas columnas en 'pages': content_hash, project_id, source_id
   ✅ Funciones disponibles: get_or_create_project, get_or_create_source, ...
   ✅ Vistas disponibles: project_stats, source_stats

✅ MIGRACIÓN COMPLETADA EXITOSAMENTE
```

### 2. Verificar Instalación

```bash
# Listar proyectos (debería mostrar el proyecto "default")
python manage_projects.py list-projects

# Ver estadísticas
python manage_projects.py stats
```

---

## Gestión de Proyectos

### Crear Proyecto

```bash
python manage_projects.py create-project \
    --name "Cliente A - E-commerce Moda" \
    --client "Cliente A S.L." \
    --industry "E-commerce"
```

**Salida:**

```
✅ Proyecto creado exitosamente
   ID: 7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c
   Nombre: Cliente A - E-commerce Moda
   Slug: cliente-a-e-commerce-moda
   Cliente: Cliente A S.L.
   Industria: E-commerce
```

### Listar Proyectos

```bash
python manage_projects.py list-projects
```

**Salida:**

```
================================================================================
📁 PROYECTOS
================================================================================
+---------------------------+--------------------------+---------------+------------+
| Slug                      | Nombre                   | Cliente       | Industria  |
+---------------------------+--------------------------+---------------+------------+
| cliente-a-e-commerce-moda | Cliente A - E-commerce.. | Cliente A S.L.| E-commerce |
| cliente-b-saas            | Cliente B - SaaS Mark..  | Cliente B Inc.| SaaS       |
+---------------------------+--------------------------+---------------+------------+

Total: 2 proyecto(s)
```

### Ver Detalles de Proyecto

```bash
python manage_projects.py show-project --slug cliente-a-e-commerce-moda
```

**Salida:**

```
================================================================================
📁 PROYECTO: Cliente A - E-commerce Moda
================================================================================
ID:                7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c
Slug:              cliente-a-e-commerce-moda
Cliente:           Cliente A S.L.
Industria:         E-commerce
Descripción:       N/A
Estado:            ✅ Activo
Creado:            2025-10-27 20:30:15

--------------------------------------------------------------------------------
📊 ESTADÍSTICAS
--------------------------------------------------------------------------------
Total páginas:     1,250
  - Activas:       1,230
  - Con errores:   20
Total sources:     4
  - Cliente:       1
  - Competidores:  3
Embeddings:        15,780
Último scrape:     2025-10-27 21:15:42
```

### Eliminar Proyecto

```bash
python manage_projects.py delete-project --slug cliente-a-e-commerce-moda

# Con confirmación automática
python manage_projects.py delete-project --slug cliente-a-e-commerce-moda --yes
```

---

## Gestión de Sources

### Crear Source

```bash
# Source del cliente
python manage_projects.py create-source \
    --project cliente-a-e-commerce-moda \
    --name "Cliente Principal" \
    --type client \
    --domain clientea.com

# Source de competidor
python manage_projects.py create-source \
    --project cliente-a-e-commerce-moda \
    --name "Competidor Zara" \
    --type competitor \
    --domain zara.com \
    --description "Competidor principal en fast fashion"

# Source de Reddit
python manage_projects.py create-source \
    --project cliente-a-e-commerce-moda \
    --name "Reddit Moda" \
    --type reddit \
    --domain reddit.com \
    --description "Subreddit r/fashion"
```

### Listar Sources de un Proyecto

```bash
python manage_projects.py list-sources --project cliente-a-e-commerce-moda
```

**Salida:**

```
==================================================================================================================
📁 SOURCES - Proyecto: cliente-a-e-commerce-moda
==================================================================================================================
+-----------------------------+---------------------+------------+--------------+---------+---------+------------------+
| Slug                        | Nombre              | Tipo       | Dominio      | Páginas | Activas | Último Scrape    |
+-----------------------------+---------------------+------------+--------------+---------+---------+------------------+
| 🏢 cliente-principal        | Cliente Principal   | client     | clientea.com | 450     | 445     | 2025-10-27 21:00 |
| ⚔️ competidor-zara          | Competidor Zara     | competitor | zara.com     | 300     | 295     | 2025-10-27 20:45 |
| ⚔️ competidor-hm            | Competidor H&M      | competitor | hm.com       | 250     | 248     | 2025-10-27 20:30 |
| 🤖 reddit-moda              | Reddit Moda         | reddit     | reddit.com   | 250     | 242     | 2025-10-27 21:10 |
+-----------------------------+---------------------+------------+--------------+---------+---------+------------------+

Total: 4 source(s)
```

### Eliminar Source

```bash
python manage_projects.py delete-source \
    --project cliente-a-e-commerce-moda \
    --slug competidor-zara

# Con confirmación automática
python manage_projects.py delete-source \
    --project cliente-a-e-commerce-moda \
    --slug competidor-zara \
    --yes
```

---

## Crawling Multi-Proyecto

### Crawl del Sitio del Cliente

```bash
python run_crawler.py crawl \
    --domain clientea.com \
    --max-urls 500 \
    --project cliente-a-e-commerce-moda \
    --source cliente-principal \
    --source-type client
```

### Crawl de Competidor

```bash
python run_crawler.py crawl \
    --domain zara.com \
    --max-urls 300 \
    --filter "/es-es/mujer/" \
    --project cliente-a-e-commerce-moda \
    --source competidor-zara \
    --source-type competitor \
    --stealth
```

### Crawl de Reddit

```bash
python run_crawler.py crawl \
    --sitemap "https://www.reddit.com/r/fashion.rss" \
    --max-urls 200 \
    --project cliente-a-e-commerce-moda \
    --source reddit-moda \
    --source-type reddit
```

### Crawl con Modo Incremental

```bash
# Solo crawlea páginas nuevas o modificadas
python run_crawler.py crawl \
    --domain clientea.com \
    --max-urls 1000 \
    --project cliente-a-e-commerce-moda \
    --source cliente-principal \
    --source-type client \
    --incremental
```

### Crawl con Detección de Duplicados

```bash
# Evita almacenar contenido duplicado
python run_crawler.py crawl \
    --domain zara.com \
    --max-urls 500 \
    --project cliente-a-e-commerce-moda \
    --source competidor-zara \
    --source-type competitor \
    --check-duplicates \
    --duplicate-threshold 0.95
```

---

## Búsqueda y Análisis

### Búsqueda en Todo el Proyecto

```python
from database_storage import DatabaseStorage
from embedding_generator import EmbeddingGenerator

# Inicializar
storage = DatabaseStorage()
embedder = EmbeddingGenerator()

# Buscar en todo el proyecto
results = storage.search_similar_pages(
    query_text="mejores prácticas SEO para e-commerce de moda",
    filter_project_id="7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
    limit=10
)

for result in results:
    print(f"{result['url']} - Source: {result['source_name']} ({result['source_type']})")
```

### Búsqueda Solo en el Cliente

```python
# Buscar solo en el sitio del cliente
results = storage.search_similar_pages(
    query_text="vestidos de verano 2024",
    filter_project_id="7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
    filter_source_type="client",
    limit=10
)
```

### Búsqueda Solo en Competidores

```python
# Buscar solo en sitios de competencia
results = storage.search_similar_pages(
    query_text="tendencias primavera verano",
    filter_project_id="7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
    filter_source_type="competitor",
    limit=20
)
```

### Análisis de Gap de Contenido

```python
# Contenido que tiene la competencia pero no el cliente
client_results = storage.search_similar_pages(
    query_text="zapatos deportivos sostenibles",
    filter_source_type="client",
    project_id=project_id,
    limit=5
)

competitor_results = storage.search_similar_pages(
    query_text="zapatos deportivos sostenibles",
    filter_source_type="competitor",
    project_id=project_id,
    limit=20
)

# Identificar temas que cubren competidores pero no el cliente
# ...
```

---

## Casos de Uso

### Caso 1: Cliente de E-commerce con 3 Competidores

```bash
# 1. Crear proyecto
python manage_projects.py create-project \
    --name "TiendaModa - E-commerce" \
    --client "TiendaModa S.L." \
    --industry "E-commerce Moda"

# 2. Crear sources
python manage_projects.py create-source --project tiendamoda-e-commerce --name "Sitio Principal" --type client --domain tiendamoda.com
python manage_projects.py create-source --project tiendamoda-e-commerce --name "Zara" --type competitor --domain zara.com
python manage_projects.py create-source --project tiendamoda-e-commerce --name "H&M" --type competitor --domain hm.com
python manage_projects.py create-source --project tiendamoda-e-commerce --name "Mango" --type competitor --domain mango.com

# 3. Crawlear todos
python run_crawler.py crawl --domain tiendamoda.com --max-urls 1000 --project tiendamoda-e-commerce --source sitio-principal --source-type client
python run_crawler.py crawl --domain zara.com --max-urls 500 --project tiendamoda-e-commerce --source zara --source-type competitor --stealth
python run_crawler.py crawl --domain hm.com --max-urls 500 --project tiendamoda-e-commerce --source h-m --source-type competitor --stealth
python run_crawler.py crawl --domain mango.com --max-urls 500 --project tiendamoda-e-commerce --source mango --source-type competitor --stealth

# 4. Ver estadísticas
python manage_projects.py stats --project tiendamoda-e-commerce
```

### Caso 2: Monitoreo de Reviews y Redes Sociales

```bash
# Crear sources de monitoreo
python manage_projects.py create-source --project tiendamoda-e-commerce --name "Trustpilot" --type reviews --domain trustpilot.com
python manage_projects.py create-source --project tiendamoda-e-commerce --name "Reddit Fashion" --type reddit --domain reddit.com
python manage_projects.py create-source --project tiendamoda-e-commerce --name "Twitter Menciones" --type social --domain twitter.com

# Crawlear (ajustar según disponibilidad de sitemaps/feeds)
# ...
```

### Caso 3: Múltiples Clientes en Paralelo

```bash
# Cliente A
python manage_projects.py create-project --name "Cliente A" --client "A Inc."
python manage_projects.py create-source --project cliente-a --name "Principal" --type client --domain clientea.com
python run_crawler.py crawl --domain clientea.com --max-urls 500 --project cliente-a --source principal --source-type client

# Cliente B
python manage_projects.py create-project --name "Cliente B" --client "B Corp."
python manage_projects.py create-source --project cliente-b --name "Principal" --type client --domain clienteb.com
python run_crawler.py crawl --domain clienteb.com --max-urls 500 --project cliente-b --source principal --source-type client

# Totalmente aislados - no interferencia entre clientes
```

---

## API REST

### Búsqueda con Filtros de Proyecto

```bash
# Buscar en un proyecto específico
curl -X POST "http://localhost:8000/search/pages" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SEO best practices",
    "limit": 10,
    "project_id": "7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c"
  }'

# Buscar solo en sources tipo "competitor"
curl -X POST "http://localhost:8000/search/pages" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "product descriptions",
    "limit": 20,
    "project_id": "7f3a2b1c-4d5e-6f7a-8b9c-0d1e2f3a4b5c",
    "source_type": "competitor"
  }'
```

---

## Troubleshooting

### Error: "No se pudo configurar el proyecto/source"

**Causa**: Las funciones SQL no existen o la migración no se ejecutó correctamente.

**Solución**:

```bash
# Verificar que la migración se ejecutó
psql -h localhost -p 54323 -U postgres -d postgres -c "\df get_or_create_project"

# Si no existe, ejecutar migración
python run_migration_multi_project.py
```

### Error: "Debes especificar tanto --project como --source juntos"

**Causa**: Falta uno de los dos parámetros.

**Solución**:

```bash
# Incorrecto
python run_crawler.py crawl --domain example.com --project mi-proyecto

# Correcto
python run_crawler.py crawl --domain example.com --project mi-proyecto --source mi-source --source-type client
```

### Error: Conflicto de URLs entre sources

**Causa**: Se intentó insertar la misma URL en diferentes sources.

**Solución**: Esto es normal y permitido. La misma URL puede existir en múltiples sources (por ejemplo, el cliente y un competidor pueden tener contenido similar).

### Páginas no se asocian a proyecto/source

**Causa**: Se ejecutó el crawl sin especificar `--project` y `--source`.

**Solución**: Las páginas sin proyecto se asignan automáticamente al proyecto "default". Para asignarlas correctamente, usa los parámetros:

```bash
python run_crawler.py crawl \
    --domain example.com \
    --project mi-proyecto \
    --source mi-source \
    --source-type client
```

---

## FAQ

**P: ¿Puedo mover páginas de un source a otro?**

R: Actualmente no hay una función automática, pero puedes usar SQL:

```sql
UPDATE pages
SET source_id = 'nuevo-source-uuid'
WHERE source_id = 'viejo-source-uuid';
```

**P: ¿Cómo elimino todos los datos de un proyecto?**

R: Usa el comando de eliminación de proyecto (elimina en cascada):

```bash
python manage_projects.py delete-project --slug mi-proyecto --yes
```

**P: ¿Puedo tener el mismo dominio en diferentes sources?**

R: Sí, es el caso de uso principal. Puedes crawlear `zara.com` como competidor en múltiples proyectos.

**P: ¿Las búsquedas sin filtros buscan en todos los proyectos?**

R: Si inicializas `DatabaseStorage` sin `project_id`, las búsquedas abarcan todos los proyectos. Es recomendable siempre filtrar por proyecto.

---

## Recursos Adicionales

- [Diseño de Arquitectura](MULTI_PROJECT_DESIGN.md)
- [Script de Migración](migrations/001_add_multi_project.sql)
- [Gestión de Proyectos](manage_projects.py)
- [Crawler CLI](run_crawler.py)

---

**¿Preguntas?** Abre un issue en GitHub o consulta la documentación del proyecto.
