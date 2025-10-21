-- Schema para SEO Scraper con vectorización
-- Base de datos: Supabase PostgreSQL con pgvector

-- Habilitar la extensión pgvector si no está habilitada
CREATE EXTENSION IF NOT EXISTS vector;

-- Tabla principal de páginas scrapeadas
CREATE TABLE IF NOT EXISTS pages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    url TEXT NOT NULL UNIQUE,
    title TEXT,
    meta_description TEXT,
    meta_keywords TEXT,
    og_title TEXT,
    og_description TEXT,
    canonical_url TEXT,
    h1 TEXT,
    content TEXT NOT NULL,  -- Contenido extraído entre H1 y footer
    content_length INTEGER GENERATED ALWAYS AS (length(content)) STORED,
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'archived', 'error')),
    error_message TEXT,

    -- Índices para búsqueda rápida
    CONSTRAINT url_not_empty CHECK (url <> ''),
    CONSTRAINT content_not_empty CHECK (content <> '')
);

-- Tabla de embeddings vectoriales
CREATE TABLE IF NOT EXISTS embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    page_id UUID NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL DEFAULT 0,
    chunk_text TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,  -- Dimensión del modelo paraphrase-multilingual-MiniLM-L12-v2
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Índice único para evitar duplicados
    UNIQUE(page_id, chunk_index)
);

-- Tabla para embeddings de contenido completo (centroides)
CREATE TABLE IF NOT EXISTS page_centroids (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    page_id UUID NOT NULL UNIQUE REFERENCES pages(id) ON DELETE CASCADE,
    centroid_embedding VECTOR(384) NOT NULL,  -- Vector promedio de todos los chunks
    num_chunks INTEGER NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Crear índices para búsqueda vectorial eficiente usando HNSW
-- HNSW (Hierarchical Navigable Small World) es óptimo para búsqueda de vecinos cercanos

-- Índice HNSW para embeddings de chunks con distancia coseno
CREATE INDEX IF NOT EXISTS embeddings_embedding_idx
ON embeddings
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Índice HNSW para centroides con distancia coseno
CREATE INDEX IF NOT EXISTS page_centroids_embedding_idx
ON page_centroids
USING hnsw (centroid_embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Índices adicionales para búsqueda y filtrado
CREATE INDEX IF NOT EXISTS pages_url_idx ON pages(url);
CREATE INDEX IF NOT EXISTS pages_scraped_at_idx ON pages(scraped_at DESC);
CREATE INDEX IF NOT EXISTS pages_status_idx ON pages(status);
CREATE INDEX IF NOT EXISTS embeddings_page_id_idx ON embeddings(page_id);

-- Función para actualizar el timestamp de updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger para actualizar updated_at en pages
CREATE TRIGGER update_pages_updated_at
    BEFORE UPDATE ON pages
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger para actualizar updated_at en page_centroids
CREATE TRIGGER update_centroids_updated_at
    BEFORE UPDATE ON page_centroids
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Función para buscar páginas similares por embedding (usando centroides)
CREATE OR REPLACE FUNCTION search_similar_pages(
    query_embedding VECTOR(384),
    match_threshold FLOAT DEFAULT 0.5,
    match_count INT DEFAULT 10
)
RETURNS TABLE (
    page_id UUID,
    url TEXT,
    title TEXT,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        p.id,
        p.url,
        p.title,
        1 - (pc.centroid_embedding <=> query_embedding) AS similarity
    FROM page_centroids pc
    JOIN pages p ON p.id = pc.page_id
    WHERE 1 - (pc.centroid_embedding <=> query_embedding) > match_threshold
    ORDER BY pc.centroid_embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;

-- Función para buscar chunks similares
CREATE OR REPLACE FUNCTION search_similar_chunks(
    query_embedding VECTOR(384),
    match_threshold FLOAT DEFAULT 0.5,
    match_count INT DEFAULT 20
)
RETURNS TABLE (
    page_id UUID,
    url TEXT,
    chunk_text TEXT,
    chunk_index INTEGER,
    similarity FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        e.page_id,
        p.url,
        e.chunk_text,
        e.chunk_index,
        1 - (e.embedding <=> query_embedding) AS similarity
    FROM embeddings e
    JOIN pages p ON p.id = e.page_id
    WHERE 1 - (e.embedding <=> query_embedding) > match_threshold
    ORDER BY e.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql;

-- Vista para estadísticas de scraping
CREATE OR REPLACE VIEW scraping_stats AS
SELECT
    COUNT(*) as total_pages,
    COUNT(DISTINCT CASE WHEN status = 'active' THEN id END) as active_pages,
    COUNT(DISTINCT CASE WHEN status = 'error' THEN id END) as error_pages,
    AVG(content_length) as avg_content_length,
    MAX(scraped_at) as last_scrape,
    COUNT(DISTINCT e.page_id) as pages_with_embeddings,
    COUNT(e.id) as total_embeddings
FROM pages p
LEFT JOIN embeddings e ON e.page_id = p.id;

-- Comentarios para documentación
COMMENT ON TABLE pages IS 'Almacena páginas web scrapeadas con metadatos SEO';
COMMENT ON TABLE embeddings IS 'Almacena embeddings vectoriales de chunks de contenido';
COMMENT ON TABLE page_centroids IS 'Almacena centroides (promedios) de embeddings por página';
COMMENT ON COLUMN pages.content IS 'Contenido extraído entre el primer encabezado y el footer';
COMMENT ON COLUMN embeddings.embedding IS 'Vector de 384 dimensiones generado con paraphrase-multilingual-MiniLM-L12-v2';
COMMENT ON FUNCTION search_similar_pages IS 'Busca páginas similares usando centroides con distancia coseno';
COMMENT ON FUNCTION search_similar_chunks IS 'Busca chunks de texto similares con distancia coseno';
