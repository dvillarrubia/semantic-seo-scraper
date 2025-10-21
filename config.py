"""
Configuración centralizada del proyecto.

Este módulo maneja la configuración de base de datos y otras variables
de entorno de forma segura, permitiendo sobrescribirlas mediante variables
de entorno para producción.
"""

import os
from typing import Dict

# =============================================================================
# CONFIGURACIÓN DE BASE DE DATOS
# =============================================================================

class DatabaseConfig:
    """Configuración de base de datos PostgreSQL."""

    # Valores por defecto para desarrollo local con Supabase
    # En producción, estas variables DEBEN sobrescribirse con variables de entorno
    DEFAULT_HOST = "127.0.0.1"
    DEFAULT_PORT = 54323
    DEFAULT_DATABASE = "postgres"
    DEFAULT_USER = "postgres"
    DEFAULT_PASSWORD = "S8kP9mN3vT2xQ7rW5jH4fL1aZ6cV0bN8yM3xR5pK9wT2sD7gF4hJ6lA1qE3uI8oY"

    @staticmethod
    def get_config() -> Dict[str, any]:
        """
        Obtiene la configuración de base de datos desde variables de entorno
        o valores por defecto.

        Returns:
            Diccionario con la configuración de base de datos

        Environment Variables:
            DB_HOST: Host de PostgreSQL
            DB_PORT: Puerto de PostgreSQL
            DB_NAME: Nombre de la base de datos
            DB_USER: Usuario de PostgreSQL
            DB_PASSWORD: Contraseña de PostgreSQL
        """
        return {
            "host": os.getenv("DB_HOST", DatabaseConfig.DEFAULT_HOST),
            "port": int(os.getenv("DB_PORT", DatabaseConfig.DEFAULT_PORT)),
            "database": os.getenv("DB_NAME", DatabaseConfig.DEFAULT_DATABASE),
            "user": os.getenv("DB_USER", DatabaseConfig.DEFAULT_USER),
            "password": os.getenv("DB_PASSWORD", DatabaseConfig.DEFAULT_PASSWORD),
        }


# =============================================================================
# CONFIGURACIÓN DE EMBEDDINGS
# =============================================================================

class EmbeddingConfig:
    """Configuración para el modelo de embeddings."""

    # Modelo por defecto: español de España
    DEFAULT_MODEL = "hiiamsid/sentence_similarity_spanish_es"

    @staticmethod
    def get_model_name() -> str:
        """
        Obtiene el nombre del modelo de embeddings.

        Returns:
            Nombre del modelo de sentence-transformers

        Environment Variables:
            EMBEDDING_MODEL: Nombre del modelo a usar
        """
        return os.getenv("EMBEDDING_MODEL", EmbeddingConfig.DEFAULT_MODEL)


# =============================================================================
# CONFIGURACIÓN DE LOGGING
# =============================================================================

class LogConfig:
    """Configuración de logging."""

    DEFAULT_LEVEL = "INFO"
    DEFAULT_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    @staticmethod
    def get_level() -> str:
        """
        Obtiene el nivel de logging.

        Returns:
            Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)

        Environment Variables:
            LOG_LEVEL: Nivel de logging
        """
        return os.getenv("LOG_LEVEL", LogConfig.DEFAULT_LEVEL)


# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

def get_db_connection_string() -> str:
    """
    Genera una cadena de conexión PostgreSQL.

    Returns:
        Cadena de conexión en formato PostgreSQL
    """
    config = DatabaseConfig.get_config()
    return (
        f"postgresql://{config['user']}:{config['password']}"
        f"@{config['host']}:{config['port']}/{config['database']}"
    )


def print_config_info():
    """Imprime información de configuración (sin mostrar contraseñas)."""
    db_config = DatabaseConfig.get_config()

    print("=" * 60)
    print("CONFIGURACIÓN ACTUAL")
    print("=" * 60)
    print(f"Database Host: {db_config['host']}")
    print(f"Database Port: {db_config['port']}")
    print(f"Database Name: {db_config['database']}")
    print(f"Database User: {db_config['user']}")
    print(f"Database Password: {'*' * len(db_config['password'])}")
    print(f"Embedding Model: {EmbeddingConfig.get_model_name()}")
    print(f"Log Level: {LogConfig.get_level()}")
    print("=" * 60)


if __name__ == "__main__":
    # Test de la configuración
    print_config_info()

    # Ejemplo de uso
    print("\nEjemplo de uso:")
    print("-" * 60)
    print("from config import DatabaseConfig")
    print("config = DatabaseConfig.get_config()")
    print("storage = DatabaseStorage(**config)")
