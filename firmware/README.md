# Firmware du véhicule (ESP32)

Programme lancé **à chaque mise sous tension** de l'ESP32. Au démarrage, `setup()` met les moteurs à
l'arrêt, initialise les capteurs, puis lance cinq tâches FreeRTOS qui tournent sans fin (l'équivalent
des services systemd sous Linux).

| Tâche | Cœur | Rôle |
|---|---|---|
| `reseau` | 0 | Se connecte au Wi-Fi (plusieurs points d'accès possibles, reconnexion automatique), règle l'heure (NTP), puis se connecte au serveur en MQTT chiffré |
| `led_reseau` | 0 | LED bleue : clignotement rapide = cherche le Wi-Fi, lent = cherche le serveur, fixe = **connecté** |
| `capteurs` | 1 | Toutes les 5 s : lit les 4 capteurs, établit le diagnostic, arrête les moteurs en cas de panne grave, envoie la mesure |
| `commandes` | 1 | Reçoit les commandes du tableau de bord, applique les limites, les exécute, renvoie un accusé de réception |
| `moteurs` | 1 | Toutes les 20 ms : rampe de vitesse, fin de la durée demandée, pause avant une inversion de sens |

Une fois la connexion établie, le tableau de bord (https://tp-iot-groupe.totonlionel.com) affiche
**« Connecté à l'ESP32 »**.

## Connexion au serveur

| | |
|---|---|
| Courtier | `backend-tp-iot-groupe.totonlionel.com:8883`, MQTT sur TLS, certificat vérifié (`certificats.h` : ISRG Root X1 et X2) |
| Identifiant | `robot-17` (`DEVICE_ID` dans `config.h`), mot de passe dans `secrets.h` |
| Publie | `vehicule/robot-17/mesures` (toutes les 5 s), `…/connexion` (`en_ligne`, testament `hors_ligne`), `…/ack` |
| Reçoit | `vehicule/robot-17/commande` |

La sécurité ne dépend pas du réseau. Une panne grave arrête les moteurs même hors ligne, et une perte
du serveur les arrête aussi (`ARRET_SI_HORS_LIGNE`).

## Mettre en place

1. Créer `secrets.h`. Il est ignoré par Git, car le dépôt est public. Le mot de passe MQTT est lu dans
   le `.env.prod` situé à la racine :
   ```bash
   firmware/tools/creer_secrets_h.sh "SSID 1" "mot de passe 1" "SSID 2" "mot de passe 2"
   ```
2. Compiler et envoyer : `cd HELPER && ./televerser.sh ../firmware/vehicule_iot`
3. Suivre le démarrage : `./moniteur.sh`. Attendu : `[wifi] CONNECTÉ…`, `[ntp] heure synchronisée`,
   puis `[mqtt] CONNECTÉ au serveur`.

Sans capteurs branchés, le robot signale honnêtement `CAPTEUR_HS` (les moteurs restent arrêtés).
Pour une démonstration avec la carte seule, compiler avec `-DCAPTEURS_SIMULES=1` (voir `config.h`).

## Fichiers

| Fichier | Contenu |
|---|---|
| `vehicule_iot.ino` | démarrage et tâches `capteurs` / `commandes` |
| `config.h` | identité, serveur, broches (celles du code de base de Caleb), réglages des tâches |
| `reseau.*` | Wi-Fi, NTP, MQTT (client esp-mqtt d'ESP-IDF), LED d'état |
| `capteurs.*` | DS18B20, MPU6050, potentiomètre de pression, tension des piles |
| `diagnostic.*` | même logique que `shared/vehicule_commun/diagnostic.py` (vérifiée sur 20 000 cas) |
| `actions.*` | moteurs L298N, LED, buzzer, contrôle des commandes (mêmes règles que `limites.py`) |
| `seuils.h`, `limites.h` | **générés** depuis `shared/` par `tools/generer_seuils_h.py` : ne pas les éditer |
| `certificats.h` | autorités racines publiques de Let's Encrypt |
| `secrets.example.h` | modèle de `secrets.h` |
