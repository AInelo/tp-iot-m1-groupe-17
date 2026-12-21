#!/bin/bash
# Pousse chaque variable de .env.prod (racine du dépôt, ignoré par Git) comme secret GitHub Actions
# du dépôt courant. Modèle : .env.prod.example. Les valeurs ne sont jamais affichées.
set -euo pipefail

ENV_FILE="$(cd "$(dirname "$0")" && pwd)/.env.prod"

if [ ! -f "$ENV_FILE" ]; then
  echo "❌ Fichier $ENV_FILE introuvable (copier .env.prod.example en .env.prod et le remplir)."
  exit 1
fi
chmod 600 "$ENV_FILE"

REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null || true)
if [ -z "$REPO" ]; then
  echo "❌ Impossible de détecter le dépôt GitHub. Être dans le bon répertoire et authentifié (gh auth login)."
  exit 1
fi

echo "🔐 Push des secrets vers : $REPO"
echo ""

# Variables sur une ligne. SSH_SERVEUR est traitée à part (multiligne) : la lecture s'arrête
# à sa ligne, ce qui évite de prendre le corps de la clé (lignes finissant par « = ») pour des variables.
while IFS= read -r line || [ -n "$line" ]; do
  [[ "$line" =~ ^[[:space:]]*# || -z "$line" || "$line" != *=* ]] && continue
  key="${line%%=*}"
  value="${line#*=}"
  [[ "$key" == "SSH_SERVEUR" ]] && break
  if [[ ! "$key" =~ ^[A-Z][A-Z0-9_]*$ ]]; then
    echo "  ⚠️  ligne ignorée (nom de variable invalide)"
    continue
  fi
  if [ -z "$value" ]; then
    echo "  ⚠️  $key est vide : ignoré"
    continue
  fi
  printf "  📤 %-40s" "$key"
  printf '%s' "$value" | gh secret set "$key" --repo "$REPO"
  echo "✅"
done < "$ENV_FILE"

# SSH_SERVEUR : clé privée complète (multiligne), en DERNIÈRE position du fichier.
echo ""
if grep -q '^SSH_SERVEUR=.' "$ENV_FILE"; then
  printf "  📤 %-40s" "SSH_SERVEUR (multiligne)"
  awk '/^SSH_SERVEUR=/{sub(/^SSH_SERVEUR=/, ""); print; found=1; next} found{print}' "$ENV_FILE" \
    | gh secret set SSH_SERVEUR --repo "$REPO"
  echo "✅"
else
  echo "  ⚠️  SSH_SERVEUR est vide : ignoré"
fi

echo ""
echo "✅ Secrets mis à jour sur $REPO. Vérifier avec : gh secret list"
