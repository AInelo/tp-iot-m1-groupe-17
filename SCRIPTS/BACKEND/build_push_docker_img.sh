#!/bin/bash
# Construit l'image du BACKEND et la pousse sur Docker Hub ($DOCKERHUB_USERNAME/backend-tp-iot-groupe:latest).
# Le contexte de build est la racine du dépôt (l'API embarque shared/), voir BACKEND/Dockerfile.
set -euo pipefail

IMAGE_NAME="backend-tp-iot-groupe"
TAG="latest"
DOCKER_USERNAME="${DOCKERHUB_USERNAME:?VARIABLE DOCKERHUB_USERNAME NON DEFINIE}"
DOCKER_TOKEN="${DOCKERHUB_TOKEN:?VARIABLE DOCKERHUB_TOKEN NON DEFINIE}"
BUILD_COMPOSE_FILE="backend-tp-iot-groupe-docker-compose.build.yml"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/../../BACKEND" && pwd)"

echo "Build de l'image Docker depuis Docker Compose..."
cd "$BACKEND_DIR"
docker compose -f "$BUILD_COMPOSE_FILE" build

FULL_IMAGE_NAME="$DOCKER_USERNAME/$IMAGE_NAME:$TAG"
docker tag "$IMAGE_NAME:$TAG" "$FULL_IMAGE_NAME"

echo "Connexion à Docker Hub..."
printf '%s' "$DOCKER_TOKEN" | docker login -u "$DOCKER_USERNAME" --password-stdin

echo "Push de l'image Docker : $FULL_IMAGE_NAME"
docker push "$FULL_IMAGE_NAME"
