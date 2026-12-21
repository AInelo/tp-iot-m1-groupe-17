# FRONTEND : tableau de bord du véhicule

Vite, React 19, TanStack Router et Query, shadcn/ui, Recharts. Point de départ : le gabarit shadcn-admin (licence MIT, voir `LICENSE`).

| Page | Contenu |
|---|---|
| Direct | les 4 mesures avec leur seuil, l'état (OK, ALERTE ou PANNE), les messages de réparation, la vue des moteurs, les tendances |
| Historique | courbes avec les seuils en pointillés |
| Alertes | PANNE, RAPPEL et RÉSOLU, et leur envoi sur Telegram |
| Pilotage | pavé de commandes (ou flèches, Z Q S D, espace = STOP), vitesse et durée bornées par `limites.json`, acquittements du robot |
| Limites matérielles | `shared/limites.json` et `seuils.json`, en lecture seule |
| Paramètres | URL du BACKEND, identifiant du robot, clé opérateur (gardés dans le navigateur) |

```bash
cd FRONTEND
pnpm install
pnpm dev          # http://localhost:3017 (le BACKEND doit tourner sur 8017)
pnpm build
```

L'URL du BACKEND vient de `VITE_API_URL` (voir `.env.example`) ; on peut aussi la changer dans Paramètres. La clé opérateur n'est jamais dans le code : elle se saisit dans Paramètres et reste dans le `localStorage` du navigateur.
