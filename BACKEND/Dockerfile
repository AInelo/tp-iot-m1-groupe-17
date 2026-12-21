# Image de production du BACKEND (FastAPI + pont MQTT).
# Contexte de build = RACINE du dépôt, car l'API importe shared/vehicule_commun
# (voir backend-tp-iot-groupe-docker-compose.build.yml et le .dockerignore racine).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv
COPY BACKEND/requirements.txt BACKEND/requirements.txt
RUN pip install -r BACKEND/requirements.txt

# Même arborescence que le dépôt : app/__init__.py cherche shared/ deux dossiers au-dessus.
COPY shared ./shared
COPY BACKEND/app ./BACKEND/app

# Utilisateur non root par défaut ; en production, le compose impose l'UID du compte
# de déploiement pour pouvoir écrire dans le volume SQLite monté sur /data.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin api \
    && mkdir -p /data && chown api /data
USER api

WORKDIR /srv/BACKEND
ENV BASE_DE_DONNEES=/data/vehicule.db
EXPOSE 8017

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8017/api/health', timeout=3)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8017", "--proxy-headers", "--forwarded-allow-ips=*"]
