import os


class Config:
    DATABASE = os.environ.get("VINCITASKS_DB", "vincitasks.db")
    APP_VERSION = os.environ.get("APP_VERSION", "0.1.0")
    # Secrets fournis par l'environnement d'execution (secret GitHub d'environnement
    # transmis au conteneur), jamais ecrits dans le code ni dans l'historique Git.
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    STORAGE_ACCESS_KEY_ID = os.environ.get("STORAGE_ACCESS_KEY_ID", "")
    STORAGE_SECRET_ACCESS_KEY = os.environ.get("STORAGE_SECRET_ACCESS_KEY", "")
