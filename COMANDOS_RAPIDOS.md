# Comandos Rápidos para Subir a GitHub

## 🚀 Opción 1: Con GitHub CLI (MÁS RÁPIDO)

### Instalar GitHub CLI
```powershell
# En PowerShell como administrador
winget install --id GitHub.cli
```

**Reinicia tu terminal después de instalar**

### Subir el proyecto (TODO EN UNO)
```bash
cd "D:\Base de datos"

# Autenticar (solo la primera vez)
gh auth login

# Inicializar git si no está
git init
git add .
git commit -m "chore: configuración inicial del proyecto"

# Crear repositorio PRIVADO y subir
gh repo create seo-semantic-crawler --private --source=. --remote=origin --push

# Añadir colaborador
gh repo add-collaborator USERNAME_COMPANERO

# Abrir en navegador
gh repo view --web
```

---

## 🔧 Opción 2: Git Tradicional (SIN GitHub CLI)

### Inicializar y preparar
```bash
cd "D:\Base de datos"

git init
git add .
git commit -m "chore: configuración inicial del proyecto"
```

### Crear repositorio en GitHub
1. Ve a: https://github.com/new
2. Nombre: `seo-semantic-crawler`
3. Descripción: "Sistema de web scraping semántico con vectorización para análisis SEO"
4. Selecciona: **Privado**
5. NO marques ningún checkbox
6. Click en "Create repository"

### Conectar y subir
```bash
# Reemplaza TU_USUARIO con tu usuario de GitHub
git remote add origin https://github.com/TU_USUARIO/seo-semantic-crawler.git
git branch -M main
git push -u origin main
```

### Añadir colaborador
1. Ve al repositorio en GitHub
2. Settings → Collaborators
3. Add people
4. Busca el usuario de tu compañero
5. Send invitation

---

## ⚠️ IMPORTANTE: Antes de Subir

### 1. Verificar .gitignore
```bash
cat .gitignore | grep .env
# Debe mostrar: .env y supabase-project/.env
```

### 2. Verificar que .env NO se subirá
```bash
git status
# .env NO debe aparecer en la lista de archivos
```

### 3. Cambiar credenciales (OBLIGATORIO)
```bash
# Edita este archivo:
supabase-project\.env

# Cambia TODAS estas variables:
# - POSTGRES_PASSWORD
# - JWT_SECRET
# - DASHBOARD_PASSWORD
# - ANON_KEY
# - SERVICE_ROLE_KEY
```

### 4. Generar contraseñas seguras
```powershell
# En PowerShell, ejecuta esto 5 veces para generar 5 contraseñas:
-join ((48..57) + (65..90) + (97..122) | Get-Random -Count 32 | % {[char]$_})
```

---

## ✅ Verificación Post-Subida

```bash
# Abrir el repositorio en el navegador
# Opción 1: Con GitHub CLI
gh repo view --web

# Opción 2: Sin GitHub CLI
# Ve manualmente a: https://github.com/TU_USUARIO/seo-semantic-crawler

# Verificar en GitHub que NO están estos archivos:
# ❌ .env
# ❌ supabase-project/.env
# ❌ crawl4ai_env/
# ❌ logs/
```

---

## 👥 Tu Compañero: Cómo Clonar

### Con GitHub CLI
```bash
gh repo clone TU_USUARIO/seo-semantic-crawler
cd seo-semantic-crawler
```

### Sin GitHub CLI
```bash
git clone https://github.com/TU_USUARIO/seo-semantic-crawler.git
cd seo-semantic-crawler
```

### Setup inicial
```bash
# Copiar plantilla de configuración
cp .env.example supabase-project/.env

# Editar y rellenar credenciales (pedir al dueño del proyecto)

# Crear entorno virtual
python -m venv crawl4ai_env
crawl4ai_env\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
playwright install

# Iniciar Supabase
cd supabase-project
docker compose up -d
cd ..

# Setup base de datos
python setup_database.py

# Verificar
python test_end_to_end.py
```

---

## 🆘 Problemas Comunes

### "gh: command not found"
```bash
# Instalar GitHub CLI:
winget install --id GitHub.cli
# Luego REINICIAR la terminal
```

### "fatal: not a git repository"
```bash
git init
```

### "remote origin already exists"
```bash
git remote remove origin
git remote add origin https://github.com/TU_USUARIO/seo-semantic-crawler.git
```

### "Authentication failed"
- Si tienes 2FA, usa un Personal Access Token
- GitHub → Settings → Developer settings → Personal access tokens → Generate new token
- Selecciona scope: `repo`
- Usa el token como contraseña

---

## 📋 Checklist Final

Antes de compartir con tu compañero:

- [ ] Has cambiado TODAS las contraseñas en `supabase-project/.env`
- [ ] `.env` está en `.gitignore`
- [ ] Has verificado con `git status` que `.env` NO se va a subir
- [ ] Has hecho el commit inicial
- [ ] Has creado el repositorio en GitHub (privado recomendado)
- [ ] Has hecho push exitosamente
- [ ] Has verificado en GitHub que `.env` NO está visible
- [ ] Has añadido a tu compañero como colaborador
- [ ] Le has compartido el enlace del repositorio

---

## 🎯 Comando Ultra-Rápido (Una Línea)

Si ya tienes GitHub CLI instalado y autenticado:

```bash
cd "D:\Base de datos" && git init && git add . && git commit -m "chore: configuración inicial" && gh repo create seo-semantic-crawler --private --source=. --remote=origin --push && gh repo view --web
```

¡Listo! 🚀
