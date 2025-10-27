-- ============================================================================
-- Migración: Multi-Proyecto y Multi-Universo
-- Versión: 001
-- Fecha: 2025-10-27
-- Descripción: Agrega soporte para múltiples proyectos/clientes con múltiples
--              fuentes de datos (cliente, competidores, reddit, reviews, etc.)
-- ============================================================================

BEGIN;

-- ============================================================================
-- 1. CREAR TABLA DE PROYECTOS
-- ============================================================================

CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,  -- URL-friendly identifier
    description TEXT,
    client_name TEXT,
    industry TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT true,

    CONSTRAINT name_not_empty CHECK (name <> ''),
    CONSTRAINT slug_not_empty CHECK (slug <> '')
);

-- Índices para projects
CREATE INDEX IF NOT EXISTS projects_slug_idx ON projects(slug);
CREATE INDEX IF NOT EXISTS projects_is_active_idx ON projects(is_active);
CREATE INDEX IF NOT EXISTS projects_created_at_idx ON projects(created_at DESC);

-- Comentarios
COMMENT ON TABLE projects IS 'Proyectos/clientes con sus propios universos de datos SEO';
COMMENT ON COLUMN projects.slug IS 'Identificador amigable para URLs (ej: cliente-a-ecommerce)';
COMMENT ON COLUMN projects.metadata IS 'Datos adicionales: contacto, límites, configuración, etc.';

-- ============================================================================
-- 2. CREAR TABLA DE SOURCES (FUENTES DE DATOS)
-- ============================================================================

CREATE TABLE IF NOT EXISTS sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    slug TEXT NOT NULL,  -- URL-friendly identifier
    source_type TEXT NOT NULL CHECK (source_type IN (
        'client',        -- Sitio web del cliente
        'competitor',    -- Competidor
        'reddit',        -- Reddit
        'reviews',       -- Portales de reviews (Trustpilot, G2, etc.)
        'social',        -- Redes sociales (Twitter, LinkedIn, etc.)
        'news',          -- Noticias, blogs, medios
        'marketplace',   -- Amazon, eBay, etc.
        'forum',         -- Foros especializados
        'other'          -- Otros tipos
    )),
    base_domain TEXT,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN DEFAULT true,

    -- Restricciones
    CONSTRAINT name_not_empty CHECK (name <> ''),
    CONSTRAINT slug_not_empty CHECK (slug <> ''),

    -- Nombre único por proyecto
    UNIQUE(project_id, name),
    -- Slug único por proyecto
    UNIQUE(project_id, slug)
);

-- Índices para sources
CREATE INDEX IF NOT EXISTS sources_project_id_idx ON sources(project_id);
CREATE INDEX IF NOT EXISTS sources_slug_idx ON sources(slug);
CREATE INDEX IF NOT EXISTS sources_source_type_idx ON sources(source_type);
CREATE INDEX IF NOT EXISTS sources_is_active_idx ON sources(is_active);
CREATE INDEX IF NOT EXISTS sources_base_domain_idx ON sources(base_domain);

-- Comentarios
COMMENT ON TABLE sources IS 'Fuentes de datos dentro de cada proyecto (cliente, competidores, reddit, etc.)';
COMMENT ON COLUMN sources.source_type IS 'Tipo de fuente: client, competitor, reddit, reviews, social, news, marketplace, forum, other';
COMMENT ON COLUMN sources.base_domain IS 'Dominio base de la fuente (ej: zara.com, reddit.com)';
COMMENT ON COLUMN sources.metadata IS 'Datos adicionales: crawl settings, rate limits, etc.';

-- ============================================================================
-- 3. MODIFICAR TABLA PAGES PARA MULTI-PROYECTO
-- ============================================================================

-- Agregar columnas de proyecto y source
ALTER TABLE pages ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE CASCADE;
ALTER TABLE pages ADD COLUMN IF NOT EXISTS source_id UUID REFERENCES sources(id) ON DELETE CASCADE;

-- Agregar columna content_hash si no existe (para detección de duplicados)
ALTER TABLE pages ADD COLUMN IF NOT EXISTS content_hash TEXT;

-- Quitar constraint de URL única global (permitir misma URL en diferentes sources)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'pages_url_key'
    ) THEN
        ALTER TABLE pages DROP CONSTRAINT pages_url_key;
    END IF;
END $$;

-- Crear índice único: URL única por source
CREATE UNIQUE INDEX IF NOT EXISTS pages_url_source_unique ON pages(url, source_id);

-- Índices adicionales
CREATE INDEX IF NOT EXISTS pages_project_id_idx ON pages(project_id);
CREATE INDEX IF NOT EXISTS pages_source_id_idx ON pages(source_id);
CREATE INDEX IF NOT EXISTS pages_content_hash_idx ON pages(content_hash);

-- Comentarios
COMMENT ON COLUMN pages.project_id IS 'Proyecto al que pertenece esta página';
COMMENT ON COLUMN pages.source_id IS 'Fuente específica dentro del proyecto';
COMMENT ON COLUMN pages.content_hash IS 'Hash SHA-256 del contenido para detección de duplicados';

-- ============================================================================
-- 4. ACTUALIZAR TRIGGERS
-- ============================================================================

-- Trigger para updated_at en projects
DROP TRIGGER IF EXISTS update_projects_updated_at ON projects;
CREATE TRIGGER update_projects_updated_at
    BEFORE UPDATE ON projects
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger para updated_at en sources
DROP TRIGGER IF EXISTS update_sources_updated_at ON sources;
CREATE TRIGGER update_sources_updated_at
    BEFORE UPDATE ON sources
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 5. ACTUALIZAR FUNCIONES DE BÚSQUEDA
-- ============================================================================

-- Función mejorada para buscar páginas similares con filtros de proyecto/source
CREATE OR REPLACE FUNCTION search_similar_pages(
    query_embedding VECTOR(384),
    match_threshold FLOAT DEFAULT 0.5,
    match_count INT DEFAULT 10,
    filter_project_id UUID DEFAULT NULL,
    filter_source_id UUID DEFAULT NULL,
    filter_source_type TEXT DEFAULT NULL
)
RETURNS TABLE (
    page_id UUID,
    url TEXT,
    title TEXT,
    similarity FLOAT,
    project_id UUID,
    source_id UUID,
    source_name TEXT,
    source_type TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        p.id,
        p.url,
        p.title,
        1 - (pc.centroid_embedding <=> query_embedding) AS similarity,
        p.project_id,
        p.source_id,
        s.name as source_name,
        s.source_type
    FROM page_centroids pc
    JOIN pages p ON p.id = pc.page_id
    LEFT JOIN sources s ON s.id = p.source_id
    WHERE
        1 - (pc.centroid_embedding <=> query_embedding) > match_threshold
        AND (filter_project_id IS NULL OR p.project_id = filter_project_id)
        AND (filter_source_id IS NULL OR p.source_id = filter_source_id)
        AND (filter_source_type IS NULL OR s.source_type = filter_source_type)
    ORDER BY pc.centroid_embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;

-- Función mejorada para buscar chunks similares con filtros
CREATE OR REPLACE FUNCTION search_similar_chunks(
    query_embedding VECTOR(384),
    match_threshold FLOAT DEFAULT 0.5,
    match_count INT DEFAULT 20,
    filter_project_id UUID DEFAULT NULL,
    filter_source_id UUID DEFAULT NULL,
    filter_source_type TEXT DEFAULT NULL
)
RETURNS TABLE (
    page_id UUID,
    url TEXT,
    chunk_text TEXT,
    chunk_index INTEGER,
    similarity FLOAT,
    project_id UUID,
    source_id UUID,
    source_name TEXT,
    source_type TEXT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        e.page_id,
        p.url,
        e.chunk_text,
        e.chunk_index,
        1 - (e.embedding <=> query_embedding) AS similarity,
        p.project_id,
        p.source_id,
        s.name as source_name,
        s.source_type
    FROM embeddings e
    JOIN pages p ON p.id = e.page_id
    LEFT JOIN sources s ON s.id = p.source_id
    WHERE
        1 - (e.embedding <=> query_embedding) > match_threshold
        AND (filter_project_id IS NULL OR p.project_id = filter_project_id)
        AND (filter_source_id IS NULL OR p.source_id = filter_source_id)
        AND (filter_source_type IS NULL OR s.source_type = filter_source_type)
    ORDER BY e.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION search_similar_pages IS 'Busca páginas similares con filtros opcionales por proyecto, source o tipo de source';
COMMENT ON FUNCTION search_similar_chunks IS 'Busca chunks similares con filtros opcionales por proyecto, source o tipo de source';

-- ============================================================================
-- 6. VISTAS ACTUALIZADAS
-- ============================================================================

-- Vista de estadísticas por proyecto
CREATE OR REPLACE VIEW project_stats AS
SELECT
    proj.id as project_id,
    proj.name as project_name,
    proj.slug as project_slug,
    COUNT(DISTINCT p.id) as total_pages,
    COUNT(DISTINCT CASE WHEN p.status = 'active' THEN p.id END) as active_pages,
    COUNT(DISTINCT CASE WHEN p.status = 'error' THEN p.id END) as error_pages,
    COUNT(DISTINCT s.id) as total_sources,
    COUNT(DISTINCT CASE WHEN s.source_type = 'client' THEN s.id END) as client_sources,
    COUNT(DISTINCT CASE WHEN s.source_type = 'competitor' THEN s.id END) as competitor_sources,
    AVG(p.content_length) as avg_content_length,
    MAX(p.scraped_at) as last_scrape,
    COUNT(DISTINCT e.page_id) as pages_with_embeddings,
    COUNT(e.id) as total_embeddings
FROM projects proj
LEFT JOIN sources s ON s.project_id = proj.id
LEFT JOIN pages p ON p.project_id = proj.id
LEFT JOIN embeddings e ON e.page_id = p.id
GROUP BY proj.id, proj.name, proj.slug;

COMMENT ON VIEW project_stats IS 'Estadísticas agregadas por proyecto';

-- Vista de estadísticas por source
CREATE OR REPLACE VIEW source_stats AS
SELECT
    s.id as source_id,
    s.project_id,
    proj.name as project_name,
    s.name as source_name,
    s.slug as source_slug,
    s.source_type,
    s.base_domain,
    COUNT(DISTINCT p.id) as total_pages,
    COUNT(DISTINCT CASE WHEN p.status = 'active' THEN p.id END) as active_pages,
    AVG(p.content_length) as avg_content_length,
    MAX(p.scraped_at) as last_scrape,
    COUNT(DISTINCT e.page_id) as pages_with_embeddings,
    COUNT(e.id) as total_embeddings
FROM sources s
JOIN projects proj ON proj.id = s.project_id
LEFT JOIN pages p ON p.source_id = s.id
LEFT JOIN embeddings e ON e.page_id = p.id
GROUP BY s.id, s.project_id, proj.name, s.name, s.slug, s.source_type, s.base_domain;

COMMENT ON VIEW source_stats IS 'Estadísticas agregadas por source';

-- ============================================================================
-- 7. INSERTAR PROYECTO Y SOURCE POR DEFECTO (RETROCOMPATIBILIDAD)
-- ============================================================================

-- Insertar proyecto "default" solo si hay páginas sin project_id
DO $$
DECLARE
    default_project_id UUID;
    default_source_id UUID;
    orphan_pages_count INT;
BEGIN
    -- Verificar si hay páginas sin project_id
    SELECT COUNT(*) INTO orphan_pages_count FROM pages WHERE project_id IS NULL;

    IF orphan_pages_count > 0 THEN
        -- Crear proyecto por defecto
        INSERT INTO projects (name, slug, description, is_active)
        VALUES (
            'Proyecto por Defecto',
            'default',
            'Proyecto creado automáticamente para páginas existentes antes de la migración multi-proyecto',
            true
        )
        ON CONFLICT (slug) DO NOTHING
        RETURNING id INTO default_project_id;

        -- Si ya existe, obtener su ID
        IF default_project_id IS NULL THEN
            SELECT id INTO default_project_id FROM projects WHERE slug = 'default';
        END IF;

        -- Crear source por defecto
        INSERT INTO sources (project_id, name, slug, source_type, description, is_active)
        VALUES (
            default_project_id,
            'Source por Defecto',
            'default',
            'other',
            'Source creado automáticamente para páginas existentes antes de la migración multi-proyecto',
            true
        )
        ON CONFLICT (project_id, slug) DO NOTHING
        RETURNING id INTO default_source_id;

        -- Si ya existe, obtener su ID
        IF default_source_id IS NULL THEN
            SELECT id INTO default_source_id FROM sources WHERE project_id = default_project_id AND slug = 'default';
        END IF;

        -- Asignar páginas huérfanas al proyecto y source por defecto
        UPDATE pages
        SET
            project_id = default_project_id,
            source_id = default_source_id
        WHERE project_id IS NULL OR source_id IS NULL;

        RAISE NOTICE 'Migradas % páginas al proyecto y source por defecto', orphan_pages_count;
    END IF;
END $$;

-- ============================================================================
-- 8. FUNCIONES AUXILIARES
-- ============================================================================

-- Función para obtener o crear proyecto
CREATE OR REPLACE FUNCTION get_or_create_project(
    p_name TEXT,
    p_slug TEXT DEFAULT NULL,
    p_description TEXT DEFAULT NULL,
    p_client_name TEXT DEFAULT NULL,
    p_industry TEXT DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    project_id UUID;
    generated_slug TEXT;
BEGIN
    -- Generar slug si no se proporciona
    IF p_slug IS NULL THEN
        generated_slug := lower(regexp_replace(p_name, '[^a-zA-Z0-9]+', '-', 'g'));
    ELSE
        generated_slug := p_slug;
    END IF;

    -- Intentar obtener proyecto existente
    SELECT id INTO project_id FROM projects WHERE slug = generated_slug;

    -- Si no existe, crearlo
    IF project_id IS NULL THEN
        INSERT INTO projects (name, slug, description, client_name, industry)
        VALUES (p_name, generated_slug, p_description, p_client_name, p_industry)
        RETURNING id INTO project_id;
    END IF;

    RETURN project_id;
END;
$$ LANGUAGE plpgsql;

-- Función para obtener o crear source
CREATE OR REPLACE FUNCTION get_or_create_source(
    p_project_id UUID,
    p_name TEXT,
    p_source_type TEXT,
    p_slug TEXT DEFAULT NULL,
    p_base_domain TEXT DEFAULT NULL,
    p_description TEXT DEFAULT NULL
)
RETURNS UUID AS $$
DECLARE
    source_id UUID;
    generated_slug TEXT;
BEGIN
    -- Generar slug si no se proporciona
    IF p_slug IS NULL THEN
        generated_slug := lower(regexp_replace(p_name, '[^a-zA-Z0-9]+', '-', 'g'));
    ELSE
        generated_slug := p_slug;
    END IF;

    -- Intentar obtener source existente
    SELECT id INTO source_id FROM sources
    WHERE project_id = p_project_id AND slug = generated_slug;

    -- Si no existe, crearlo
    IF source_id IS NULL THEN
        INSERT INTO sources (project_id, name, slug, source_type, base_domain, description)
        VALUES (p_project_id, p_name, generated_slug, p_source_type, p_base_domain, p_description)
        RETURNING id INTO source_id;
    END IF;

    RETURN source_id;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION get_or_create_project IS 'Obtiene o crea un proyecto (idempotente)';
COMMENT ON FUNCTION get_or_create_source IS 'Obtiene o crea un source dentro de un proyecto (idempotente)';

-- ============================================================================
-- FIN DE MIGRACIÓN
-- ============================================================================

COMMIT;

-- Verificación post-migración
DO $$
DECLARE
    projects_count INT;
    sources_count INT;
    pages_count INT;
BEGIN
    SELECT COUNT(*) INTO projects_count FROM projects;
    SELECT COUNT(*) INTO sources_count FROM sources;
    SELECT COUNT(*) INTO pages_count FROM pages WHERE project_id IS NOT NULL AND source_id IS NOT NULL;

    RAISE NOTICE '✅ Migración completada exitosamente';
    RAISE NOTICE '   - Proyectos: %', projects_count;
    RAISE NOTICE '   - Sources: %', sources_count;
    RAISE NOTICE '   - Páginas migradas: %', pages_count;
END $$;
