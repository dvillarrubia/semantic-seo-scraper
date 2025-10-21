# Subir a GitHub usando GitHub CLI

## Paso 1: Instalar GitHub CLI

### Windows

Descarga e instala desde: https://cli.github.com/

O usando winget:
```powershell
winget install --id GitHub.cli
```

O usando Chocolatey:
```powershell
choco install gh
```

Después de instalar, **reinicia tu terminal** para que el comando `gh` esté disponible.

## Paso 2: Verificar Instalación

```bash
gh --version
```

Deberías ver algo como: `gh version 2.x.x`

## Paso 3: Autenticarse en GitHub

```bash
gh auth login
```

Sigue las instrucciones:
1. Selecciona: `GitHub.com`
2. Selecciona: `HTTPS`
3. Selecciona: `Login with a web browser`
4. Copia el código que te muestra
5. Presiona Enter para abrir el navegador
6. Pega el código en GitHub
7. Autoriza GitHub CLI

## Paso 4: Preparar el Proyecto

⚠️ **IMPORTANTE: Cambiar credenciales primero**

```bash
cd "D:\Base de datos"

# Editar supabase-project/.env y cambiar TODAS las contraseñas
# NO uses las credenciales por defecto del proyecto
```

Genera contraseñas seguras con PowerShell:
```powershell
-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | % {[char]$_})
```

## Paso 5: Inicializar Git (si no está inicializado)

```bash
cd "D:\Base de datos"

# Verificar si ya está inicializado
git status

# Si no está inicializado:
git init
git add .
git status  # VERIFICAR que .env NO aparece en la lista
```

## Paso 6: Crear Commit Inicial

```bash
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

## Paso 7: Crear Repositorio en GitHub y Subir

### Opción A: Repositorio Privado (Recomendado)

```bash
gh repo create seo-semantic-crawler --private --source=. --remote=origin --push
```

### Opción B: Repositorio Público

```bash
gh repo create seo-semantic-crawler --public --source=. --remote=origin --push
```

Este comando:
- ✅ Crea el repositorio en GitHub
- ✅ Lo configura como privado/público
- ✅ Añade el remote "origin"
- ✅ Hace push automáticamente

## Paso 8: Añadir Descripción al Repositorio

```bash
gh repo edit --description "Sistema de web scraping semántico con vectorización para análisis SEO usando crawl4ai, sentence-transformers y PostgreSQL+pgvector"
```

## Paso 9: Añadir Topics (Etiquetas)

```bash
gh repo edit --add-topic python,web-scraping,seo,machine-learning,vector-database,postgresql,pgvector,crawl4ai,fastapi
```

## Paso 10: Añadir Colaborador

```bash
# Reemplaza USERNAME con el usuario de GitHub de tu compañero
gh repo add-collaborator USERNAME
```

Tu compañero recibirá una invitación por email.

## Paso 11: Ver el Repositorio

```bash
# Abrir en el navegador
gh repo view --web
```

## Comandos Útiles de GitHub CLI

```bash
# Ver información del repositorio
gh repo view

# Listar repositorios
gh repo list

# Ver issues
gh issue list

# Crear un issue
gh issue create

# Ver pull requests
gh pr list

# Crear pull request
gh pr create

# Ver estado de las Actions
gh run list

# Ver colaboradores
gh api repos/:owner/:repo/collaborators
```

## Verificación de Seguridad

Antes de compartir el repo, verifica:

```bash
# Ver qué archivos se subieron
gh repo view --web

# Verificar que .env NO está en el repo
# Navega a los archivos en GitHub y confirma que no ves:
# - .env
# - supabase-project/.env
# - crawl4ai_env/
```

## Instrucciones para tu Compañero

Tu compañero debe:

1. Aceptar la invitación de colaborador
2. Clonar el repositorio:
```bash
gh repo clone TU_USUARIO/seo-semantic-crawler
cd seo-semantic-crawler
```

3. Seguir las instrucciones en `README.md` y `CONTRIBUTING.md`

## Solución de Problemas

### "gh: command not found"
- Reinstala GitHub CLI
- Reinicia la terminal
- Verifica que está en el PATH

### "failed to create repository"
- Verifica que estás autenticado: `gh auth status`
- Vuelve a autenticarte: `gh auth login`

### "fatal: not a git repository"
- Ejecuta `git init` primero
- Verifica que estás en el directorio correcto

### "permission denied"
- Verifica permisos de autenticación: `gh auth status`
- Reautentica con scope completo: `gh auth refresh -h github.com -s repo`

---

## Resumen del Flujo Completo

```bash
# 1. Instalar GitHub CLI
winget install --id GitHub.cli

# 2. Reiniciar terminal

# 3. Autenticar
gh auth login

# 4. Ir al directorio del proyecto
cd "D:\Base de datos"

# 5. Cambiar credenciales en supabase-project/.env

# 6. Inicializar git (si no está)
git init
git add .

# 7. Commit inicial
git commit -m "chore: configuración inicial del proyecto"

# 8. Crear repo y subir (PRIVADO recomendado)
gh repo create seo-semantic-crawler --private --source=. --remote=origin --push

# 9. Añadir descripción
gh repo edit --description "Sistema de web scraping semántico con vectorización para análisis SEO"

# 10. Añadir colaborador
gh repo add-collaborator USERNAME_DE_TU_COMPANERO

# 11. Ver en el navegador
gh repo view --web
```

¡Listo! Tu proyecto está en GitHub de forma segura.
