# Guía de Configuración para GitHub

Esta guía te ayudará a configurar el repositorio en GitHub para colaborar con tu compañero de forma segura.

## 📋 Prerequisitos

- Git instalado en tu sistema
- Cuenta de GitHub
- Acceso al proyecto local en: `D:\Base de datos`

## 🚀 Paso 1: Preparar el Repositorio Local

### 1.1 Cambiar Credenciales de Desarrollo

**CRÍTICO:** Antes de subir el código, cambia las credenciales en `supabase-project/.env`:

```bash
cd "D:\Base de datos\supabase-project"

# Edita el archivo .env y cambia estos valores:
# - POSTGRES_PASSWORD
# - JWT_SECRET
# - ANON_KEY
# - SERVICE_ROLE_KEY
# - DASHBOARD_PASSWORD
# - SECRET_KEY_BASE
# - VAULT_ENC_KEY
# - PG_META_CRYPTO_KEY
```

**Genera contraseñas seguras** con este comando (Git Bash o Linux):

```bash
# Generar contraseña aleatoria
openssl rand -base64 32

# O en PowerShell:
-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | % {[char]$_})
```

### 1.2 Verificar .gitignore

Asegúrate de que el archivo `.gitignore` existe y contiene las exclusiones correctas:

```bash
cd "D:\Base de datos"
cat .gitignore

# Debe incluir:
# .env
# supabase-project/.env
# crawl4ai_env/
# logs/
# exports/
# etc.
```

### 1.3 Verificar que no hay Archivos Sensibles

```bash
cd "D:\Base de datos"

# Verificar que .env no será incluido
git status

# Si ves archivos .env listados, algo está mal con .gitignore
```

## 📦 Paso 2: Inicializar Git

```bash
cd "D:\Base de datos"

# Inicializar repositorio (si no está inicializado)
git init

# Añadir todos los archivos respetando .gitignore
git add .

# Verificar qué se va a incluir
git status

# IMPORTANTE: Verificar que NO aparecen:
# - .env
# - supabase-project/.env
# - crawl4ai_env/
# - logs/
# - exports/
```

## 🔍 Paso 3: Crear el Primer Commit

```bash
# Crear commit inicial
git commit -m "chore: configuración inicial del proyecto

- Sistema de web scraping semántico con crawl4ai
- Vectorización con sentence-transformers (español)
- Base de datos PostgreSQL + pgvector
- API REST con FastAPI
- Agentes de análisis SEO
- Pipeline completo de crawling
- Documentación y guías de contribución

Configuración de seguridad:
- .gitignore para proteger credenciales
- .env.example como plantilla
- config.py para configuración centralizada
- SECURITY_NOTICE.md con advertencias de seguridad
"
```

## 🌐 Paso 4: Crear Repositorio en GitHub

### 4.1 Crear Repositorio en GitHub

1. Ve a https://github.com/new
2. Configura el repositorio:
   - **Nombre:** `seo-semantic-crawler` (o el que prefieras)
   - **Descripción:** "Sistema de web scraping semántico con vectorización para análisis SEO"
   - **Visibilidad:**
     - ⚠️ **Privado** (recomendado) si contiene lógica de negocio sensible
     - 🌍 **Público** solo si estás seguro de que no hay información sensible
   - **NO** marques "Initialize with README" (ya tienes uno)
   - **NO** añadas .gitignore (ya tienes uno)
   - **NO** añadas licencia por ahora (puedes añadirla después)

3. Haz clic en **"Create repository"**

### 4.2 Conectar Repositorio Local con GitHub

GitHub te mostrará instrucciones. Usa estas (adapta la URL):

```bash
cd "D:\Base de datos"

# Añadir remote
git remote add origin https://github.com/TU_USUARIO/seo-semantic-crawler.git

# Verificar remote
git remote -v

# Hacer push inicial
git branch -M main
git push -u origin main
```

Si tienes autenticación de dos factores, necesitarás un **Personal Access Token**:

1. Ve a GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token (classic)
3. Selecciona scopes: `repo` (full control)
4. Copia el token
5. Úsalo como contraseña al hacer push

## 👥 Paso 5: Añadir Colaborador

1. Ve al repositorio en GitHub
2. Settings → Collaborators → Add people
3. Busca el usuario de tu compañero
4. Envía la invitación

Tu compañero recibirá un email y debe aceptar la invitación.

## 📝 Paso 6: Instrucciones para tu Compañero

Tu compañero debe seguir estos pasos:

### 6.1 Clonar el Repositorio

```bash
git clone https://github.com/TU_USUARIO/seo-semantic-crawler.git
cd seo-semantic-crawler
```

### 6.2 Configurar Variables de Entorno

```bash
# Copiar plantilla
cp .env.example supabase-project/.env

# Editar y rellenar con sus propias credenciales
# (puede usar valores de desarrollo local o los que tú le proporciones)
```

### 6.3 Setup del Entorno Python

```bash
# Crear entorno virtual
python -m venv crawl4ai_env

# Activar
# Windows:
crawl4ai_env\Scripts\activate
# Linux/Mac:
source crawl4ai_env/bin/activate

# Instalar dependencias
pip install -r requirements.txt
playwright install
```

### 6.4 Iniciar Supabase

```bash
cd supabase-project
docker compose up -d
cd ..
```

### 6.5 Inicializar Base de Datos

```bash
python setup_database.py
```

### 6.6 Verificar Instalación

```bash
python test_end_to_end.py
```

## 🔐 Seguridad - Checklist Final

Antes de compartir el repositorio, verifica:

- [ ] Has cambiado TODAS las contraseñas en `supabase-project/.env`
- [ ] El archivo `.env` está en `.gitignore`
- [ ] El archivo `.env` NO aparece en `git status`
- [ ] Has creado `.env.example` sin credenciales reales
- [ ] Has leído `SECURITY_NOTICE.md`
- [ ] Has verificado que no hay credenciales en el código fuente
- [ ] El repositorio es privado (si contiene lógica sensible)
- [ ] Has añadido a tu colaborador como colaborador del repositorio

## 📚 Recursos Adicionales

### Archivos de Documentación

- `README.md` - Documentación general y uso
- `CONTRIBUTING.md` - Guía para contribuir
- `CLAUDE.md` - Guía para desarrollo con IA
- `ARCHITECTURE.md` - Arquitectura del sistema
- `SECURITY_NOTICE.md` - Avisos de seguridad
- `.env.example` - Plantilla de variables de entorno

### Comandos Git Útiles

```bash
# Ver estado
git status

# Ver cambios
git diff

# Añadir archivos
git add archivo.py

# Commit
git commit -m "tipo: descripción"

# Push
git push

# Pull (obtener cambios)
git pull

# Ver ramas
git branch

# Crear rama
git checkout -b feature/nombre-feature

# Cambiar de rama
git checkout main

# Ver historial
git log --oneline
```

## 🐛 Solución de Problemas

### Error: "remote origin already exists"

```bash
git remote remove origin
git remote add origin https://github.com/TU_USUARIO/seo-semantic-crawler.git
```

### Error: "failed to push some refs"

```bash
# Hacer pull primero
git pull origin main --rebase

# Luego push
git push origin main
```

### Error: Credenciales incorrectas

- Si tienes 2FA, usa un Personal Access Token como contraseña
- Genera uno en GitHub → Settings → Developer settings → Personal access tokens

### Subí credenciales por error

1. **INMEDIATAMENTE** cambia las credenciales en tu servidor/base de datos
2. Sigue esta guía: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository
3. Considera el repositorio comprometido

## 🎯 Próximos Pasos

Una vez configurado el repositorio:

1. Tu compañero clona y configura su entorno
2. Crean issues para las tareas pendientes
3. Trabajan en ramas separadas (`feature/*`, `fix/*`)
4. Hacen Pull Requests para revisar código
5. Hacen merge después de revisión

## 📞 Ayuda

Si tienes problemas:

1. Revisa `CONTRIBUTING.md` para flujo de trabajo
2. Revisa `README.md` para setup e instalación
3. Consulta `SECURITY_NOTICE.md` para temas de seguridad
4. Abre un issue en GitHub describiendo el problema

---

**¡Listo!** Ahora tienes un repositorio configurado de forma segura para colaborar.
