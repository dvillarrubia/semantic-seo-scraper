# Guía de Contribución

Gracias por tu interés en contribuir al **Crawler SEO Semántico**. Esta guía te ayudará a configurar tu entorno de desarrollo y entender el flujo de trabajo del proyecto.

## 📋 Tabla de Contenidos

- [Configuración Inicial](#-configuración-inicial)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [Flujo de Desarrollo](#-flujo-de-desarrollo)
- [Estándares de Código](#-estándares-de-código)
- [Testing](#-testing)
- [Commits y Pull Requests](#-commits-y-pull-requests)
- [Áreas de Contribución](#-áreas-de-contribución)

## 🚀 Configuración Inicial

### Prerequisitos

- Python 3.10+
- Docker y Docker Compose
- Git
- Editor de código (recomendado: VS Code)

### Setup del Entorno

1. **Fork y Clone del Repositorio**

```bash
# Hacer fork del repositorio en GitHub
# Luego clonar tu fork
git clone https://github.com/TU_USUARIO/nombre-del-proyecto.git
cd nombre-del-proyecto

# Añadir el repositorio original como upstream
git remote add upstream https://github.com/USUARIO_ORIGINAL/nombre-del-proyecto.git
```

2. **Configurar Variables de Entorno**

```bash
# Copiar plantilla de variables de entorno
cp .env.example supabase-project/.env

# Para desarrollo local, puedes usar las credenciales de ejemplo
# Edita supabase-project/.env si necesitas cambiar algo
```

3. **Crear Entorno Virtual Python**

```bash
python -m venv crawl4ai_env

# Activar entorno
# Windows:
crawl4ai_env\Scripts\activate
# Linux/Mac:
source crawl4ai_env/bin/activate

# Instalar dependencias
pip install -r requirements.txt
playwright install
```

4. **Iniciar Servicios de Base de Datos**

```bash
cd supabase-project
docker compose up -d
cd ..

# Esperar ~30 segundos para que se inicialicen todos los servicios
# Verificar que todo está corriendo:
cd supabase-project && docker compose ps && cd ..
```

5. **Inicializar Schema de Base de Datos**

```bash
python setup_database.py
```

6. **Verificar Instalación**

```bash
python test_end_to_end.py
```

Si todos los tests pasan, estás listo para contribuir.

## 📁 Estructura del Proyecto

```
├── web_scraper.py              # Scraper web unificado con crawl4ai
├── content_extractor_simple.py # Extracción de contenido H1-to-footer
├── seo_metadata_extractor.py   # Extracción de metadatos SEO
├── semantic_chunker.py         # División semántica de texto
├── embedding_generator.py      # Generación de embeddings
├── database_storage.py         # Capa de almacenamiento PostgreSQL
├── crawling_pipeline.py        # Pipeline completo de crawling
├── run_crawler.py             # CLI principal
├── seo_agents.py              # Agentes de análisis SEO
├── seo_agents_part2.py        # Funciones auxiliares de agentes
├── api_server.py              # API REST (FastAPI)
├── api_models.py              # Modelos Pydantic
├── reranker.py                # Re-ranking de resultados
├── logger_config.py           # Configuración de logging
├── schema.sql                 # Schema de base de datos
├── test_*.py                  # Tests unitarios y de integración
├── CLAUDE.md                  # Guía para desarrollo con IA
└── ARCHITECTURE.md            # Documentación de arquitectura
```

### Componentes Clave

- **Scraping**: `web_scraper.py`, `content_extractor_simple.py`
- **Procesamiento**: `semantic_chunker.py`, `embedding_generator.py`
- **Almacenamiento**: `database_storage.py`, `schema.sql`
- **Orquestación**: `crawling_pipeline.py`, `run_crawler.py`
- **API**: `api_server.py`, `api_models.py`
- **Análisis**: `seo_agents.py`, `seo_agents_part2.py`

## 💻 Flujo de Desarrollo

### 1. Sincronizar con el Repositorio Principal

```bash
git checkout main
git fetch upstream
git merge upstream/main
git push origin main
```

### 2. Crear una Rama para tu Feature

```bash
# Usar nombres descriptivos
git checkout -b feature/nombre-descriptivo
# o
git checkout -b fix/nombre-del-bug
```

### 3. Desarrollar y Testear

```bash
# Activar entorno virtual si no está activo
crawl4ai_env\Scripts\activate  # Windows
source crawl4ai_env/bin/activate  # Linux/Mac

# Hacer cambios en el código
# Ejecutar tests relevantes frecuentemente
python test_<modulo>.py

# Test completo antes de commit
python test_end_to_end.py
```

### 4. Commit de Cambios

```bash
git add <archivos-modificados>
git commit -m "tipo: descripción breve

Descripción más detallada si es necesario.
Explica el 'por qué' más que el 'qué'.
"
```

### 5. Push y Pull Request

```bash
git push origin feature/nombre-descriptivo
```

Luego abre un Pull Request en GitHub desde tu fork hacia el repositorio principal.

## 📝 Estándares de Código

### Estilo Python

- Seguir **PEP 8** para estilo de código
- Usar **type hints** cuando sea posible
- Máximo 100 caracteres por línea (flexible)
- Nombres descriptivos en español para variables de negocio

### Documentación

```python
def funcion_ejemplo(parametro: str) -> dict:
    """
    Descripción breve de lo que hace la función.

    Args:
        parametro: Descripción del parámetro

    Returns:
        Diccionario con la estructura esperada

    Raises:
        ValueError: Cuando el parámetro es inválido
    """
    pass
```

### Imports

```python
# Estándar de Python
import sys
import os
from typing import List, Dict

# Terceros
import asyncio
from bs4 import BeautifulSoup

# Módulos del proyecto
from embedding_generator import EmbeddingGenerator
```

### Encoding (Importante para Windows)

Todos los scripts deben incluir al inicio:

```python
import sys
import os

# Required for Windows to handle crawl4ai's rich output
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
```

## 🧪 Testing

### Ejecutar Tests

```bash
# Test individual
python test_database.py

# Test de integración
python test_end_to_end.py

# Test específico de un módulo
python test_embeddings.py
```

### Escribir Tests

- Crear archivo `test_<nombre_modulo>.py`
- Usar nombres descriptivos para las funciones de test
- Incluir docstrings explicando qué se está probando
- Limpiar recursos después del test (base de datos, archivos, etc.)

Ejemplo:

```python
def test_extraccion_metadatos():
    """
    Verifica que se extraigan correctamente los metadatos SEO
    de una página HTML simple.
    """
    html = "<html><head><title>Test</title></head></html>"
    metadata = extract_seo_metadata(html)

    assert metadata['title'] == 'Test'
    assert 'meta_description' in metadata
```

## 📤 Commits y Pull Requests

### Formato de Commits

Usar **Conventional Commits**:

```
tipo: descripción breve

[Descripción detallada opcional]

[Footer opcional]
```

**Tipos comunes:**
- `feat`: Nueva funcionalidad
- `fix`: Corrección de bug
- `docs`: Cambios en documentación
- `refactor`: Refactorización sin cambio de funcionalidad
- `test`: Añadir o modificar tests
- `chore`: Tareas de mantenimiento
- `perf`: Mejora de performance

**Ejemplos:**

```
feat: añadir soporte para crawling incremental

Implementa detección de contenido duplicado y actualización
selectiva de páginas modificadas.

Closes #123
```

```
fix: corregir encoding en Windows para output de crawl4ai

Añade configuración UTF-8 para stdout/stderr en Windows.
```

### Pull Requests

**Título del PR**: Usar el mismo formato que commits

**Descripción del PR debe incluir:**

```markdown
## Descripción
Breve resumen de los cambios

## Tipo de Cambio
- [ ] Bug fix
- [ ] Nueva feature
- [ ] Refactorización
- [ ] Documentación

## Checklist
- [ ] He probado los cambios localmente
- [ ] He añadido/actualizado tests
- [ ] He actualizado la documentación
- [ ] Los tests pasan (`python test_end_to_end.py`)
- [ ] El código sigue los estándares del proyecto

## Testing
Describir cómo se probaron los cambios

## Screenshots (si aplica)
```

## 🎯 Áreas de Contribución

### Nivel Principiante

- Mejorar documentación
- Añadir tests unitarios
- Corregir bugs menores
- Mejorar mensajes de error y logging

### Nivel Intermedio

- Implementar nuevos extractores de metadatos
- Optimizar queries de base de datos
- Añadir features a la API REST
- Mejorar manejo de errores

### Nivel Avanzado

- Implementar nuevos algoritmos de chunking
- Optimizar performance de vectorización
- Añadir soporte para crawling distribuido
- Implementar clustering de contenido

### Ideas de Features

Ver el archivo [README.md](README.md) sección "Próximos Pasos / Roadmap":

- API REST para búsqueda semántica
- Dashboard web para visualización
- Sistema de colas para procesamiento por lotes
- Detección de contenido duplicado mejorada
- Crawler incremental optimizado
- Análisis de sentimiento
- Clustering de contenido

## 🐛 Reportar Bugs

Al reportar un bug, incluye:

1. **Descripción clara** del problema
2. **Pasos para reproducir** el bug
3. **Comportamiento esperado** vs comportamiento actual
4. **Entorno**: SO, versión de Python, versión de Docker
5. **Logs relevantes** (usa modo verbose si es necesario)
6. **Screenshots** si es aplicable

## 💬 Comunicación

- **Issues**: Para bugs, features, y preguntas técnicas
- **Pull Requests**: Para discutir implementaciones específicas
- **Comentarios en código**: Para aclaraciones durante code review

## 🔒 Seguridad

Si encuentras una vulnerabilidad de seguridad:

1. **NO** abras un issue público
2. Contacta a los maintainers directamente
3. Proporciona detalles del problema y posibles soluciones
4. Espera confirmación antes de divulgar públicamente

## 📚 Recursos Adicionales

- [CLAUDE.md](CLAUDE.md): Guía para desarrollo asistido con IA
- [ARCHITECTURE.md](ARCHITECTURE.md): Documentación detallada de arquitectura
- [README.md](README.md): Documentación general del proyecto
- [crawl4ai docs](https://github.com/unclecode/crawl4ai): Documentación del scraper
- [pgvector docs](https://github.com/pgvector/pgvector): Documentación de vectores en PostgreSQL
- [sentence-transformers](https://www.sbert.net/): Documentación de embeddings

---

Gracias por contribuir al proyecto. Cada contribución cuenta, sin importar su tamaño.
