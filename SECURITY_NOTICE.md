# Aviso de Seguridad - Credenciales en el Código

## Estado Actual

Este proyecto contiene **credenciales hardcodeadas en múltiples archivos** para facilitar el desarrollo local con Supabase. Esto es **INSEGURO** para entornos de producción.

## Archivos con Credenciales

Los siguientes archivos contienen la contraseña de PostgreSQL hardcodeada:

- `database_storage.py`
- `setup_database.py`
- `inspect_chunks_quality.py`
- `verify_implementation.py`
- `test_incremental_crawling.py`
- `run_migration.py`
- `data_exporter.py`
- `hnsw_final_report.py`
- `check_all_indexes.py`
- `optimize_hnsw_indexes.py`
- `show_latest_chunks.py`
- `inspect_content_simple.py`
- `test_duplicate_detection.py`

## Solución Implementada

Se ha creado el archivo `config.py` que centraliza la configuración y permite usar variables de entorno:

```python
from config import DatabaseConfig

# Obtener configuración (usa variables de entorno si están disponibles)
config = DatabaseConfig.get_config()

# Usar en DatabaseStorage
storage = DatabaseStorage(**config)
```

## Para Desarrollo Local

Las credenciales hardcodeadas funcionan con la configuración por defecto de Supabase en Docker. **Solo para desarrollo local**.

## Para Producción

**OBLIGATORIO:**

1. Establecer variables de entorno:
```bash
export DB_HOST=tu-host-produccion
export DB_PORT=5432
export DB_NAME=tu-database
export DB_USER=tu-usuario
export DB_PASSWORD=tu-password-segura
```

2. Usar `config.py` en lugar de credenciales hardcodeadas:
```python
from config import DatabaseConfig
config = DatabaseConfig.get_config()
```

## Tareas Pendientes

- [ ] Refactorizar todos los archivos listados arriba para usar `config.py`
- [ ] Eliminar credenciales hardcodeadas de todos los scripts
- [ ] Añadir validación para rechazar credenciales por defecto en producción
- [ ] Implementar secrets management (Azure Key Vault, AWS Secrets Manager, etc.)

## Riesgos

Si subes este código a un repositorio público **sin cambiar las credenciales**:

- ❌ Las credenciales estarán expuestas públicamente
- ❌ Cualquiera podrá acceder a tu base de datos
- ❌ Podrían eliminar o robar datos
- ❌ Podrían usar recursos a tu costa

## Recomendaciones Inmediatas

1. **Antes de subir a GitHub:**
   - Cambiar TODAS las contraseñas en `supabase-project/.env`
   - Asegurar que `.env` está en `.gitignore`
   - Revisar el historial de Git para credenciales expuestas

2. **Para colaboradores:**
   - Proporcionar `.env.example` (sin credenciales reales)
   - Documentar en README cómo configurar variables de entorno
   - Cada desarrollador debe tener su propia instancia de Supabase local

3. **Para producción:**
   - Usar variables de entorno exclusivamente
   - Implementar secrets management
   - Rotar credenciales regularmente
   - Usar conexiones cifradas (SSL/TLS)
   - Implementar autenticación de múltiples factores

## Verificación

Antes de hacer commit, ejecuta:

```bash
# Buscar contraseñas en el código
grep -r "S8kP9mN3vT2xQ7rW" *.py

# Verificar que .env no está trackeado
git status

# Verificar que .gitignore incluye .env
cat .gitignore | grep .env
```

## Recursos

- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [12 Factor App - Config](https://12factor.net/config)
- [GitHub - Removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

---

**ÚLTIMA ACTUALIZACIÓN:** 2025-10-20

**ESTADO:** ⚠️ CREDENCIALES HARDCODEADAS - NO USAR EN PRODUCCIÓN
