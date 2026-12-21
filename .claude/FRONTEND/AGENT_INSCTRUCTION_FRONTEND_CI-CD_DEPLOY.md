# Instructions agent : push, suivi et vérification du déploiement FRONTEND

Périmètre : `FRONTEND/`, le tableau de bord du véhicule (Vite, React 19, TanStack Router et Query,
shadcn/ui, Recharts), géré avec pnpm 11 et Node 24. Le build produit `FRONTEND/dist`, servi par nginx
sur https://tp-iot-groupe.totonlionel.com.

Workflow : `.github/workflows/frontend-ci.yml` (« Deploy tp-iot-groupe.totonlionel.com (frontend) to VPS »).
Doc transverse à lire avant : [`../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`](../MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md).

## 0. Ce que fait le pipeline

Déclencheur : push sur `main` touchant `FRONTEND/**`, `SCRIPTS/FRONTEND/**`,
`NGINX/FRONTEND/tp-iot-groupe.totonlionel.com.conf` ou le workflow. Lancement manuel aussi possible :
`gh workflow run frontend-ci.yml`.

1. Installation de pnpm 11 (`pnpm/action-setup`) et de Node 24, avec un cache basé sur `FRONTEND/pnpm-lock.yaml`.
2. `SCRIPTS/FRONTEND/build.sh key.pem` : `pnpm install --frozen-lockfile`, puis `pnpm build`
   (`tsc -b && vite build`), puis `rsync --delete` de `dist/` vers
   `/var/www/tp-iot-groupe/tp-iot-groupe.totonlionel.com/`.
3. `SCRIPTS/FRONTEND/configure_ssl.sh key.pem` : certbot `standalone` si le certificat n'existe pas.
4. `SCRIPTS/FRONTEND/deploy_config.sh key.pem` : copie du vhost. `mv` écrase l'ancien, donc le
   domaine n'est jamais sans configuration. Lien dans `sites-enabled`.
5. `SCRIPTS/FRONTEND/reload_nginx.sh key.pem` : `nginx -t`, puis reload.
6. Vérification publique : `curl -f https://tp-iot-groupe.totonlionel.com/`.

La variable suivante est **figée dans le bundle au moment du build** :

| Variable | Valeur (écrite dans le workflow) | Rôle |
|---|---|---|
| `VITE_API_URL` | `https://backend-tp-iot-groupe.totonlionel.com` | Adresse de l'API, sans `/api` (le client l'ajoute) |

Ce n'est pas un secret. Pour changer l'URL, il faut un nouveau build, donc un push ou un lancement manuel.

Attention : la page Paramètres enregistre l'adresse de l'API dans le `localStorage` du navigateur
(zustand persist). Un navigateur qui a déjà enregistré une autre adresse la garde. Vider le champ
« Adresse de l'API » dans Paramètres puis enregistrer remet la valeur du build.

Le vhost sert l'application en SPA : toute route inconnue renvoie `index.html`, ce qui permet de
recharger `/historique` ou `/pilotage`. `index.html` est en `no-cache`, et `/assets/` (fichiers
empreints) en cache d'un an.

## 1. Avant de committer : build local

```bash
cd FRONTEND
pnpm install --frozen-lockfile
VITE_API_URL=https://backend-tp-iot-groupe.totonlionel.com pnpm build
```

`tsc -b` tourne avant `vite build` : une erreur TypeScript bloque le déploiement.
`src/routeTree.gen.ts` est commité. Après l'ajout d'une route, lancer `pnpm build` (ou `pnpm dev`)
pour le régénérer, puis le committer.

Pour tester le build local contre l'API de production :

```bash
pnpm preview --port 3017
```

Le CORS de production n'autorise que `https://tp-iot-groupe.totonlionel.com`. En local,
`http://localhost:3017` sera donc refusé par l'API de production. C'est normal : en local,
il faut utiliser le BACKEND local (`VITE_API_URL=http://localhost:8017`).

## 2. Commit et push

Suivre le protocole du §5 de `MAIN/AGENT_INSTRUCTION-ALL-TRIGGER.md`. Ne stager que les fichiers
voulus parmi `FRONTEND/...`, `NGINX/FRONTEND/...` et `SCRIPTS/FRONTEND/...`. Pousser seulement sur
demande explicite.

## 3. Suivre le run

```bash
gh run list --branch main --workflow frontend-ci.yml --limit 3
gh run watch <run-id> --exit-status
gh run view <run-id> --log-failed
```

## 4. Vérification réelle

Un run vert prouve que les scripts ont tourné. Il ne prouve pas que le contenu livré est le bon.

```bash
curl -s -o /dev/null -w 'tableau de bord -> HTTP %{http_code}\n' https://tp-iot-groupe.totonlionel.com/
curl -s -o /dev/null -w 'route SPA       -> HTTP %{http_code}\n' https://tp-iot-groupe.totonlionel.com/historique
ssh lionel_admin_serveur "stat -c '%y %n' /var/www/tp-iot-groupe/tp-iot-groupe.totonlionel.com/index.html"
ssh lionel_admin_serveur "grep -l 'backend-tp-iot-groupe.totonlionel.com' /var/www/tp-iot-groupe/tp-iot-groupe.totonlionel.com/assets/*.js | head -1"
```

Attendu :
- `200` et `200` ;
- un horodatage du jour du run ;
- un fichier JS qui contient l'URL de l'API, ce qui prouve que `VITE_API_URL` a bien été figée.

Dans le navigateur, sur https://tp-iot-groupe.totonlionel.com :
- la pastille de connexion de la barre latérale passe au vert dès que l'API répond ;
- les pages Direct, Historique, Alertes et Limites se chargent sans erreur dans la console ;
- le pilotage exige la clé opérateur. Elle est saisie dans Paramètres par l'utilisateur : ne jamais la taper à sa place.

**Ne pas comparer des hash de build.** Le bundle de la CI n'est jamais identique au build local.

## 5. Pièges connus

- **nginx arrêté sur le serveur partagé.** À la première émission du certificat, `configure_ssl.sh`
  arrête nginx quelques secondes, ce qui coupe tous les sites du serveur. Cela n'arrive qu'une fois.
- **`CERTBOT_EMAIL` vide** : l'étape SSL échoue avant toute modification du serveur.
- **`build.sh` donne `/var/www/tp-iot-groupe` au compte de déploiement** (`chown -R`), ce qui est
  nécessaire pour le rsync. Il ne touche à aucun autre dossier de `/var/www`.
- **Lockfile.** `--frozen-lockfile` échoue si `package.json` a changé sans mise à jour de
  `pnpm-lock.yaml`. Il faut alors lancer `pnpm install` en local et committer le lockfile.
- **Builds natifs bloqués par pnpm 11.** `pnpm-workspace.yaml` (`allowBuilds`) autorise esbuild et
  @swc/core. Une nouvelle dépendance à build natif doit y être ajoutée, sinon
  `ERR_PNPM_IGNORED_BUILDS`.

## 6. Actions qui demandent une autorisation explicite

- Pousser sur `main`.
- Supprimer ou modifier à la main les fichiers de `/var/www/tp-iot-groupe/`.
- Toute modification de `/etc/nginx/` sur le serveur en dehors du pipeline.
