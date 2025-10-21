"""
Sistema de logging estructurado con loguru
Configuración centralizada para todo el proyecto
"""
import sys
import os
from pathlib import Path
from loguru import logger
from typing import Optional

# Configurar codificación UTF-8 para Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')


class LoggerConfig:
    """
    Configuración centralizada del sistema de logging

    Features:
    - Rotation diaria automática
    - Compresión de logs antiguos
    - Retención de 30 días
    - Niveles configurables (DEBUG/INFO según entorno)
    - Formato estructurado con contexto
    - Separación de logs por severidad
    """

    def __init__(
        self,
        log_dir: str = "./logs",
        level: str = "INFO",
        rotation: str = "1 day",
        retention: str = "30 days",
        compression: str = "zip",
        enable_console: bool = True
    ):
        """
        Inicializa la configuración de logging

        Args:
            log_dir: Directorio para almacenar logs
            level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            rotation: Frecuencia de rotación (ej: "1 day", "500 MB", "12:00")
            retention: Tiempo de retención de logs (ej: "30 days", "1 week")
            compression: Formato de compresión ("zip", "gz", "tar.gz")
            enable_console: Si mostrar logs en consola
        """
        self.log_dir = Path(log_dir)
        self.level = level
        self.rotation = rotation
        self.retention = retention
        self.compression = compression
        self.enable_console = enable_console

        # Crear directorio de logs si no existe
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def setup(self):
        """
        Configura el logger con todas las opciones

        Crea tres archivos de log:
        1. crawler_all.log - Todos los logs (INFO+)
        2. crawler_error.log - Solo errores (ERROR+)
        3. crawler_debug.log - Logs de debug (DEBUG+, solo si level=DEBUG)
        """
        # Remover handlers por defecto de loguru
        logger.remove()

        # Formato estructurado con contexto
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level> | "
            "{extra}"
        )

        # 1. Console output (opcional)
        if self.enable_console:
            logger.add(
                sys.stdout,
                format=log_format,
                level=self.level,
                colorize=True,
                backtrace=True,
                diagnose=True
            )

        # 2. Archivo principal - Todos los logs (INFO+)
        logger.add(
            self.log_dir / "crawler_all_{time:YYYY-MM-DD}.log",
            format=log_format,
            level="INFO",
            rotation=self.rotation,
            retention=self.retention,
            compression=self.compression,
            enqueue=True,  # Thread-safe
            backtrace=True,
            diagnose=True,
            encoding="utf-8"
        )

        # 3. Archivo de errores - Solo errores (ERROR+)
        logger.add(
            self.log_dir / "crawler_error_{time:YYYY-MM-DD}.log",
            format=log_format,
            level="ERROR",
            rotation=self.rotation,
            retention=self.retention,
            compression=self.compression,
            enqueue=True,
            backtrace=True,
            diagnose=True,
            encoding="utf-8"
        )

        # 4. Archivo de debug - Solo si nivel es DEBUG
        if self.level == "DEBUG":
            logger.add(
                self.log_dir / "crawler_debug_{time:YYYY-MM-DD}.log",
                format=log_format,
                level="DEBUG",
                rotation=self.rotation,
                retention=self.retention,
                compression=self.compression,
                enqueue=True,
                backtrace=True,
                diagnose=True,
                encoding="utf-8"
            )

        logger.info(f"Logger configurado - Nivel: {self.level}, Dir: {self.log_dir}")

        return logger


# Función helper para crear logger con contexto
def get_logger(
    environment: str = "production",
    enable_console: bool = True
) -> logger:
    """
    Crea y configura un logger según el entorno

    Args:
        environment: 'development' o 'production'
        enable_console: Si mostrar logs en consola

    Returns:
        Logger configurado

    Examples:
        >>> # Desarrollo
        >>> logger = get_logger(environment="development")
        >>> logger.debug("Mensaje de debug")

        >>> # Producción
        >>> logger = get_logger(environment="production")
        >>> logger.info("Sistema iniciado")

        >>> # Con contexto
        >>> logger = get_logger()
        >>> logger.bind(url="https://example.com").info("Scraping started")
    """
    # Determinar nivel según entorno
    level = "DEBUG" if environment == "development" else "INFO"

    # Configurar logger
    config = LoggerConfig(
        log_dir="./logs",
        level=level,
        rotation="1 day",
        retention="30 days",
        compression="zip",
        enable_console=enable_console
    )

    return config.setup()


# Función helper para logging con contexto de scraping
def log_scraping_event(
    logger_instance: logger,
    event: str,
    url: str,
    level: str = "INFO",
    **kwargs
):
    """
    Log estructurado para eventos de scraping

    Args:
        logger_instance: Instancia del logger
        event: Tipo de evento (scrape_start, scrape_success, scrape_error, etc)
        url: URL siendo scrapeada
        level: Nivel de log (INFO, WARNING, ERROR)
        **kwargs: Contexto adicional (duration, status_code, error, etc)

    Examples:
        >>> log_scraping_event(
        ...     logger,
        ...     "scrape_success",
        ...     "https://example.com",
        ...     duration=1.23,
        ...     status_code=200,
        ...     content_length=5000
        ... )
    """
    # Crear contexto estructurado
    context = {
        "event": event,
        "url": url,
        **kwargs
    }

    # Construir mensaje
    message = f"{event}: {url}"
    if "duration" in kwargs:
        message += f" (took {kwargs['duration']:.2f}s)"

    # Log con nivel apropiado
    log_func = getattr(logger_instance.bind(**context), level.lower())
    log_func(message)


# Ejemplo de uso
if __name__ == "__main__":
    print("=" * 80)
    print("Prueba del Sistema de Logging Estructurado")
    print("=" * 80)

    # Configuración para desarrollo
    print("\n1. Configurando logger para DESARROLLO...")
    dev_logger = get_logger(environment="development", enable_console=True)

    # Logs de diferentes niveles
    dev_logger.debug("Mensaje de DEBUG - solo visible en desarrollo")
    dev_logger.info("Mensaje de INFO - sistema iniciado")
    dev_logger.warning("Mensaje de WARNING - uso alto de memoria")
    dev_logger.error("Mensaje de ERROR - fallo en request")

    # Logs con contexto
    print("\n2. Logs con contexto estructurado...")
    dev_logger.bind(url="https://example.com", attempt=1).info("Scraping iniciado")
    dev_logger.bind(url="https://example.com", attempt=1, duration=1.23).success("Scraping exitoso")

    # Usando helper de scraping
    print("\n3. Usando helper log_scraping_event...")
    log_scraping_event(
        dev_logger,
        "scrape_start",
        "https://python.org",
        level="INFO"
    )

    log_scraping_event(
        dev_logger,
        "scrape_success",
        "https://python.org",
        level="INFO",
        duration=2.45,
        status_code=200,
        content_length=15000,
        word_count=2500
    )

    log_scraping_event(
        dev_logger,
        "scrape_error",
        "https://invalid-url.com",
        level="ERROR",
        error="Connection timeout",
        attempts=3
    )

    # Configuración para producción
    print("\n4. Configurando logger para PRODUCCIÓN...")
    prod_logger = get_logger(environment="production", enable_console=False)
    prod_logger.info("Logger de producción configurado (sin DEBUG)")
    prod_logger.debug("Este mensaje NO aparecerá en producción")

    print("\n" + "=" * 80)
    print("✅ Prueba completada")
    print(f"📁 Logs guardados en: {Path('./logs').absolute()}")
    print("=" * 80)
