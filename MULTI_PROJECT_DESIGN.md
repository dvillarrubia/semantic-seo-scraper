# Diseño Multi-Proyecto y Multi-Universo

## 🎯 Objetivo

Crear una arquitectura de base de datos que permita:

1. **Múltiples clientes/proyectos**: Cliente A, Cliente B, etc.
2. **Múltiples fuentes por proyecto**: Cada cliente tiene su "universo" de datos:
   - Sitio web principal del cliente
   - Competidores (N sitios)
   - Reddit
   - Portales de reviews
   - Cualquier otra fuente

## 🗂️ Estructura de Datos

```
Proyecto: "Cliente A - E-commerce Moda"
├── Source: "cliente-principal" (www.clientea.com)
├── Source: "competidor-zara" (www.zara.com)
├── Source: "competidor-hm" (www.hm.com)
├── Source: "reddit-moda" (reddit.com/r/fashion)
└── Source: "reviews-trustpilot" (trustpilot.com)

Proyecto: "Cliente B - SaaS Marketing"
├── Source: "cliente-principal" (www.clienteb.io)
├── Source: "competidor-hubspot" (www.hubspot.com)
└── Source: "reddit-marketing" (reddit.com/r/marketing)
```

## 📊 Schema de Base de Datos

### Tabla: `projects`

Almacena los proyectos/clientes principales.

```sql
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    client_name TEXT,
    industry TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT true
);
```

**Ejemplos:**
- `name: "cliente-a-ecommerce"`, `client_name: "Cliente A S.L."`, `industry: "E-commerce Moda"`
- `name: "cliente-b-saas"`, `client_name: "Cliente B Inc."`, `industry: "SaaS Marketing"`

### Tabla: `sources`

Almacena las fuentes de datos dentro de cada proyecto.

```sql
CREATE TABLE sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (source_type IN (
        'client',        -- Sitio del cliente
        'competitor',    -- Competidor
        'reddit',        -- Reddit
        'reviews',       -- Portales de reviews
        'social',        -- Redes sociales
        'news',          -- Noticias/blogs
        'other'          -- Otros
    )),
    base_domain TEXT,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT true,

    -- Restricción de unicidad: nombre único por proyecto
    UNIQUE(project_id, name)
);
```

**Ejemplos para "cliente-a-ecommerce":**
- `name: "cliente-principal"`, `source_type: "client"`, `base_domain: "clientea.com"`
- `name: "competidor-zara"`, `source_type: "competitor"`, `base_domain: "zara.com"`
- `name: "reddit-moda"`, `source_type: "reddit"`, `base_domain: "reddit.com"`

### Tabla: `pages` (actualizada)

```sql
ALTER TABLE pages ADD COLUMN project_id UUID REFERENCES projects(id) ON DELETE CASCADE;
ALTER TABLE pages ADD COLUMN source_id UUID REFERENCES sources(id) ON DELETE CASCADE;
ALTER TABLE pages DROP CONSTRAINT pages_url_key;  -- Quitar unique de URL global
CREATE UNIQUE INDEX pages_url_source_unique ON pages(url, source_id);  -- URL única por source
```

Ahora cada página pertenece a:
- Un **proyecto** (cliente)
- Una **fuente** (cliente principal, competidor, reddit, etc.)

## 🔍 Casos de Uso

### 1. Crawlear sitio del cliente

```bash
python run_crawler.py crawl \
    --project "cliente-a-ecommerce" \
    --source "cliente-principal" \
    --domain clientea.com \
    --max-urls 100
```

### 2. Crawlear competidor

```bash
python run_crawler.py crawl \
    --project "cliente-a-ecommerce" \
    --source "competidor-zara" \
    --domain zara.com \
    --max-urls 50
```

### 3. Crawlear Reddit

```bash
python run_crawler.py crawl \
    --project "cliente-a-ecommerce" \
    --source "reddit-moda" \
    --sitemap "https://reddit.com/r/fashion.rss" \
    --max-urls 200
```

### 4. Búsqueda semántica dentro de un proyecto

```python
# Buscar en TODO el proyecto (cliente + competencia + reddit)
results = storage.search_similar_pages(
    query="mejores prácticas SEO para e-commerce",
    project_id="uuid-del-proyecto",
    limit=10
)

# Buscar SOLO en el sitio del cliente
results = storage.search_similar_pages(
    query="mejores prácticas SEO para e-commerce",
    project_id="uuid-del-proyecto",
    source_id="uuid-source-cliente",
    limit=10
)

# Buscar SOLO en competidores
results = storage.search_similar_pages(
    query="mejores prácticas SEO para e-commerce",
    project_id="uuid-del-proyecto",
    source_type="competitor",
    limit=10
)
```

### 5. Comparar cliente vs competencia

```python
# Análisis de gap de contenido
client_pages = storage.search_similar_pages(
    query="vestidos de verano 2024",
    source_type="client",
    project_id=project_id
)

competitor_pages = storage.search_similar_pages(
    query="vestidos de verano 2024",
    source_type="competitor",
    project_id=project_id
)

# Identificar temas que tiene la competencia pero no el cliente
```

## 🛠️ Gestión de Proyectos

### CLI para gestión

```bash
# Crear nuevo proyecto
python manage_projects.py create \
    --name "cliente-a-ecommerce" \
    --client "Cliente A S.L." \
    --industry "E-commerce Moda"

# Listar proyectos
python manage_projects.py list

# Agregar source a proyecto
python manage_projects.py add-source \
    --project "cliente-a-ecommerce" \
    --name "cliente-principal" \
    --type client \
    --domain clientea.com

# Listar sources de un proyecto
python manage_projects.py list-sources --project "cliente-a-ecommerce"
```

## 📈 Beneficios

1. **Aislamiento total**: Cada cliente está completamente separado
2. **Análisis comparativo**: Comparar cliente vs competencia fácilmente
3. **Flexibilidad**: Agregar nuevas fuentes sin límites
4. **Escalabilidad**: Soporta N clientes con N fuentes cada uno
5. **Organización**: Estructura clara y mantenible
6. **Multi-tenant**: Preparado para SaaS multi-cliente

## 🔒 Consideraciones de Seguridad

- RLS (Row Level Security) por proyecto si se expone como SaaS
- API keys por proyecto
- Límites de uso por proyecto
- Backups separados por proyecto (opcional)

## 📊 Estadísticas

```sql
-- Páginas por proyecto
SELECT p.name, COUNT(pg.id) as total_pages
FROM projects p
LEFT JOIN pages pg ON pg.project_id = p.id
GROUP BY p.id, p.name;

-- Páginas por source dentro de un proyecto
SELECT s.name, s.source_type, COUNT(pg.id) as total_pages
FROM sources s
LEFT JOIN pages pg ON pg.source_id = s.id
WHERE s.project_id = 'uuid-del-proyecto'
GROUP BY s.id, s.name, s.source_type;

-- Distribución por tipo de source
SELECT
    p.name as project,
    s.source_type,
    COUNT(pg.id) as pages
FROM projects p
JOIN sources s ON s.project_id = p.id
LEFT JOIN pages pg ON pg.source_id = s.id
GROUP BY p.id, p.name, s.source_type
ORDER BY p.name, pages DESC;
```
