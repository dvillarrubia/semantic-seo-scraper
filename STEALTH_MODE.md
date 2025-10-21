# Modo Stealth - Anti-Detección y User-Agent Rotation

## 📋 Descripción

El **modo stealth** es una funcionalidad que permite realizar scraping de forma menos detectable, utilizando técnicas de anti-detección para evitar que los sitios web identifiquen el crawler como un bot.

## 🎯 Características

### 1. User-Agent Rotation
- **Aleatorización automática**: Cambia el user-agent en cada request
- **User-agents realistas**: Usa strings de navegadores reales (Chrome, Firefox, Safari, Edge)
- **Configuración por plataforma**: Soporta Windows, macOS, Linux, iOS, Android

### 2. Simulación de Comportamiento Humano
- **Movimientos de mouse**: Simula movimientos naturales del cursor
- **Scroll progresivo**: Scrollea la página como un humano
- **Interacciones realistas**: Clicks, hovers, y otros eventos naturales

### 3. Ocultamiento de Propiedades de Navegador
- **Override de navigator**: Oculta propiedades que identifican automatización
- **Headless detection bypass**: Evita detección de modo headless
- **WebDriver flag**: Oculta `navigator.webdriver`

### 4. Delays Aleatorios
- **Entre requests**: 1-4 segundos aleatorios entre cada URL
- **Entre acciones**: Delays configurables dentro de cada página (2-5 segundos)
- **Variación natural**: Simula patrones de navegación humana

## 🚀 Uso

### Modo Básico (Sin Stealth)

```bash
# Crawling normal - más rápido pero detectable
python run_crawler.py crawl --domain example.com --max-urls 100
```

### Modo Stealth (Recomendado para Sitios con Rate Limiting)

```bash
# Activar modo stealth con flag --stealth
python run_crawler.py crawl --domain example.com --max-urls 100 --stealth
```

### Combinado con Otras Opciones

```bash
# Modo stealth + incremental + detección de duplicados
python run_crawler.py crawl \
  --domain example.com \
  --stealth \
  --incremental \
  --check-duplicates \
  --max-concurrent 3 \
  --requests-per-second 1.0 \
  --max-urls 500
```

## 📊 Comparación de Configuraciones

| Configuración | Sin Stealth | Con Stealth | Recomendación |
|---------------|-------------|-------------|---------------|
| **User-Agent** | Fijo (crawl4ai) | Aleatorio por request | ✅ Stealth |
| **Velocidad** | Máxima (5 req/s) | Moderada (1-2 req/s) | Depende del sitio |
| **Delays** | Mínimos | 1-4s aleatorios | ✅ Stealth |
| **Detección** | Alta probabilidad | Baja probabilidad | ✅ Stealth |
| **CPU/Memoria** | Bajo | Medio | Sin stealth |
| **Simulación humana** | ❌ No | ✅ Sí | ✅ Stealth |

## 🛠️ Configuración Técnica

### En Python (API)

```python
from web_scraper import WebScraper
from crawling_pipeline import CrawlingPipeline

# Opción 1: WebScraper directo
scraper = WebScraper(verbose=True, stealth=True)
result = await scraper.scrape_url("https://example.com")

# Opción 2: Pipeline completo
pipeline = CrawlingPipeline(
    verbose=True,
    stealth=True,
    max_concurrent_requests=3,
    requests_per_second=1.0
)
stats = await pipeline.crawl_from_domain("example.com", max_urls=100)
```

### Parámetros Internos de Stealth

El modo stealth utiliza estas configuraciones de `crawl4ai`:

```python
BrowserConfig(
    headless=True,
    verbose=False
)

CrawlerRunConfig(
    user_agent_mode="random",     # User agent aleatorio
    simulate_user=True,            # Simular comportamiento humano
    override_navigator=True,       # Ocultar propiedades de bot
    mean_delay=2.0,                # Delay promedio (segundos)
    max_range=3.0                  # Rango de variación de delay
)
```

## 📈 Performance y Métricas

### Velocidad de Crawling

**Sin Stealth:**
- Velocidad: 5-10 páginas/segundo
- Tiempo para 100 URLs: ~20-30 segundos
- Riesgo de bloqueo: Alto

**Con Stealth:**
- Velocidad: 1-2 páginas/segundo
- Tiempo para 100 URLs: ~2-3 minutos
- Riesgo de bloqueo: Bajo

### Casos de Uso Recomendados

#### ✅ Usar Stealth Cuando:
1. **Sitios con rate limiting estricto**
   - E-commerce grandes (Amazon, eBay)
   - Redes sociales
   - Sitios con protección anti-bot

2. **Scraping a gran escala**
   - Más de 1000 URLs del mismo dominio
   - Crawls frecuentes (diarios/semanales)

3. **Sitios que detectan bots**
   - Bloqueos previos
   - CAPTCHAs frecuentes
   - Error 429 (Too Many Requests)

#### ❌ No Usar Stealth Cuando:
1. **Scraping propio o permitido**
   - APIs públicas
   - Sitios con robots.txt permisivo
   - Documentación de tu propia empresa

2. **Volumen bajo**
   - Menos de 100 URLs
   - Scraping único/ocasional

3. **Máxima velocidad requerida**
   - Tests de desarrollo
   - Crawls de emergencia

## 🔧 Troubleshooting

### Problema: "Stealth mode no evita bloqueos"

**Posibles causas:**
1. IP bloqueada (usa proxy/VPN)
2. Rate limiting muy estricto (reduce `requests_per_second`)
3. Sitio con detección avanzada (considera proxies rotativos)

**Soluciones:**
```bash
# Reducir velocidad aún más
python run_crawler.py crawl --domain example.com --stealth \
  --max-concurrent 1 \
  --requests-per-second 0.5

# Combinar con incremental para reducir requests
python run_crawler.py crawl --domain example.com --stealth --incremental
```

### Problema: "Crawling muy lento con stealth"

**Solución:** El stealth mode es intencionalmente lento. Si necesitas velocidad:

```bash
# Aumentar concurrencia (con cuidado)
python run_crawler.py crawl --domain example.com --stealth \
  --max-concurrent 5 \
  --requests-per-second 2.0
```

### Problema: "User-agent no cambia"

**Verificación:** Revisa los logs de crawl4ai. Deberías ver diferentes user-agents en cada request.

**Causa común:** Bug en versión de crawl4ai. Actualiza:
```bash
crawl4ai_env\Scripts\pip install --upgrade crawl4ai
```

## 📚 Ejemplos Avanzados

### Ejemplo 1: E-commerce con Máxima Precaución

```bash
python run_crawler.py crawl \
  --sitemap https://ecommerce.com/sitemap.xml \
  --stealth \
  --incremental \
  --max-concurrent 2 \
  --requests-per-second 0.8 \
  --max-urls 5000 \
  --filter "/products/"
```

### Ejemplo 2: Blog/Noticias (Moderado)

```bash
python run_crawler.py crawl \
  --domain blog.example.com \
  --stealth \
  --max-concurrent 5 \
  --requests-per-second 2.0 \
  --max-urls 1000
```

### Ejemplo 3: Documentación Pública (Sin Stealth)

```bash
# No necesita stealth - sitio permisivo
python run_crawler.py crawl \
  --domain docs.example.com \
  --max-concurrent 10 \
  --requests-per-second 5.0 \
  --max-urls 2000
```

## 🔐 Consideraciones Éticas y Legales

### ⚠️ Advertencias

1. **Respeta robots.txt**: Siempre verifica y respeta las reglas de robots.txt
2. **Terms of Service**: Lee los términos de servicio del sitio
3. **Rate limiting razonable**: No abuses incluso con stealth mode
4. **Datos personales**: Ten cuidado con datos sensibles o personales

### ✅ Buenas Prácticas

- Identifícate con un user-agent descriptivo cuando sea apropiado
- Usa delays generosos por defecto
- Implementa circuit breakers para detectar bloqueos
- Contacta al sitio si necesitas scraping masivo (muchos ofrecen APIs)

## 📝 Testing

### Test Básico

```bash
# Ejecutar test de stealth mode
python test_stealth_mode.py
```

El test verifica:
1. ✅ Scraping sin stealth funciona
2. ✅ Scraping con stealth funciona
3. ✅ Delays aleatorios se aplican
4. ✅ User-agent rotation está activo

### Test en Producción

```bash
# Test con sitio real (usar URL de prueba)
python run_crawler.py crawl \
  --domain httpbin.org \
  --stealth \
  --max-urls 5 \
  --verbose
```

Verifica en logs:
- "CON stealth mode" en cada request
- Delays variables entre requests
- User-agents diferentes (si httpbin lo reporta)

## 🎓 Referencias Técnicas

### crawl4ai Stealth Configuration

Documentación oficial: https://crawl4ai.com/mkdocs/

Parámetros relevantes:
- `user_agent_mode`: "random" | "custom" | "default"
- `simulate_user`: bool - Simula comportamiento humano
- `override_navigator`: bool - Oculta propiedades de bot
- `mean_delay`, `max_range`: float - Control de timing

### BrowserConfig vs CrawlerRunConfig

- **BrowserConfig**: Configuración del navegador Playwright (headless, proxy, etc.)
- **CrawlerRunConfig**: Configuración de comportamiento del crawler (delays, user-agent, etc.)

---

**Versión**: 1.0.0
**Fecha**: 2025-10-19
**Autor**: Claude Code
