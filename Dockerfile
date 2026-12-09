# syntax=docker/dockerfile:1

# ---- Etape build : installation des dependances dans /install ----
FROM python:3.13-slim AS build

WORKDIR /build

# requirements.txt est copie seul avant le code : tant qu'il ne change pas,
# la couche d'installation des dependances est reprise depuis le cache.
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ---- Image finale : uniquement le resultat de l'etape build + le code ----
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VINCITASKS_DB=/tmp/vincitasks.db

# Correctifs de securite Debian publies apres la derniere reconstruction de
# l'image de base (ex. CVE-2026-124851 sur libzstd1), puis utilisateur dedie,
# non root, sans shell ni repertoire personnel
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin vincitasks

WORKDIR /app

COPY --from=build /install /usr/local
COPY app/ ./app/
COPY wsgi.py .

# Declare apres les couches lourdes : changer de version ne casse pas le cache
ARG APP_VERSION=0.0.0-dev
ENV APP_VERSION=${APP_VERSION}

USER 10001

EXPOSE 8000

# python:3.12-slim ne contient pas curl : le test passe par la bibliotheque standard
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]
