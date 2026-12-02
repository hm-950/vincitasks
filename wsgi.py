from app import create_app

app = create_app()

if __name__ == "__main__":
    # Lancement direct réservé au développement : écoute locale, sans mode debug.
    # En conteneur, c'est gunicorn qui sert l'application (voir Dockerfile).
    app.run(host="127.0.0.1", port=8000)
