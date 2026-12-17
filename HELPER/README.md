# HELPER : programmer l'ESP32 sous Linux, sans l'IDE Arduino

Tout s'installe dans `HELPER/.outils/` (ignoré par Git), rien n'est installé ailleurs sur le PC.

## 1. Installer (une seule fois, environ 10 min et 6 Go libres)

```bash
git pull
cd HELPER
./install.sh
```

Le mot de passe est demandé une fois, pour autoriser l'accès au port USB.

## 2. Vérifier la carte

Brancher l'ESP32 seul, avec un câble USB **qui transmet les données** (beaucoup ne font que la charge), puis :

```bash
./diagnostic.sh
./televerser.sh test_clignotement      # la LED bleue de la carte doit clignoter
```

## 3. Tester les moteurs

**Pour les premiers essais, poser le robot sur un support, roues en l'air.**

```bash
./televerser.sh test_moteurs
./moniteur.sh                          # Ctrl+C pour quitter
```

Dans le moniteur, taper une touche puis **Entrée** :

| Touche | Test |
|---|---|
| `1` | Côté gauche seul vers l'avant |
| `2` | Côté droit seul vers l'avant |
| `3` | Les deux côtés vers l'avant |
| `4` | Les deux côtés vers l'arrière |
| `5` | Tourner à gauche |
| `6` | Tourner à droite |
| `a` | Enchaîner les tests 1 à 6 |
| `r` | Rampe de vitesse : noter la valeur où les roues démarrent |
| `m` | Mesure au sol : avancer 3 s, puis vitesse = distance (m) / 3 |
| `+` / `-` | Vitesse +25 / −25 (de 0 à 255) |
| `0` | **STOP**, marche aussi pendant un test |

Chaque test dure 2 s.

### Câblage attendu (docs/02, § 3.1)

| L298N | ESP32 |
|---|---|
| IN1 / IN2 (moteur gauche) | GPIO 25 / 26 |
| IN3 / IN4 (moteur droit) | GPIO 27 / 33 |
| ENA / ENB (vitesse) | GPIO 32 / 13 |
| GND | GND de l'ESP32 **et** − des piles (masse commune obligatoire) |
| 12V | + des piles |

- **Retirer les cavaliers ENA et ENB** du L298N, sinon la vitesse ne change pas (toujours au maximum).
- Si un côté tourne à l'envers, passer `INVERSER_GAUCHE` ou `INVERSER_DROIT` à `true` en haut de `croquis/test_moteurs/test_moteurs.ino`, puis renvoyer le programme.
- Si rien ne tourne : vérifier les piles et la masse commune, puis lancer `r` (à faible vitesse, les moteurs jaunes ne démarrent pas).

## Problèmes fréquents

| Symptôme | Solution |
|---|---|
| `aucun ESP32 détecté` | Changer de câble USB, puis `./diagnostic.sh` |
| Carte à puce CH340 vue, mais aucun port | `sudo apt remove brltty`, puis rebrancher |
| `Failed to connect` pendant l'envoi | Maintenir le bouton **BOOT** de l'ESP32 pendant l'envoi |
| `port busy` | Fermer `./moniteur.sh` avant d'envoyer un programme |
| Caractères illisibles | Normal juste après un redémarrage ; sinon appuyer sur **EN** (reset) |

En cas de blocage, copier la sortie de `./diagnostic.sh` dans le groupe.

## Autres commandes

```bash
./televerser.sh scan_wifi                 # liste les réseaux Wi-Fi visibles (2,4 GHz)
./televerser.sh chemin/vers/mon_croquis   # n'importe quel programme Arduino
./televerser.sh test_moteurs /dev/ttyUSB1 # forcer le port
```
