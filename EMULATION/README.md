# EMULATION : voir tout le système tourner sans allumer les piles

Deux émulations complémentaires :

| Outil | Ce qu'il émule | Quand l'utiliser |
|---|---|---|
| `robot_virtuel.py` | **le robot vu du réseau** : mesures, pannes, commandes moteurs, piles qui se vident | tester BACKEND, FRONTEND et SIMULATION de bout en bout, sans aucun matériel |
| `wokwi/` | **l'ESP32 lui-même**, avec le vrai code Arduino et les capteurs virtuels | vérifier le code du firmware (brochage, diagnostic, LED, buzzer) avant de téléverser |

## 1. Robot virtuel (Python + MQTT)

```bash
cd BACKEND && docker compose up -d          # courtier MQTT Mosquitto sur localhost:1883
cd ../EMULATION
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python robot_virtuel.py            # --periode 5 pour le rythme réel de l'ESP32
```

Il publie toutes les secondes, par exemple :
`T=31.2C V=0.07g P=69.8% B=9.47V PWM=[0, 0] | OK`

Pour injecter une panne, tapez une touche puis Entrée :

| Touche | Effet | Réaction attendue |
|---|---|---|
| `t` | température 74,5 °C | PANNE, moteurs arrêtés |
| `v` | vibrations 2,3 g | PANNE, moteurs arrêtés |
| `p` | pression 12 % | ALERTE, les moteurs continuent |
| `b` | batterie 6,8 V | ALERTE |
| `x` | batterie 6,2 V | PANNE (sous `arret_v`) |
| `c` | DS18B20 débranché (−127 °C) | PANNE, capteur hors service |
| `n` | retour à la normale | OK, alerte RÉSOLU |
| `r` | piles neuves | |
| `q` | quitter : le testament « hors_ligne » est publié | |

Les pannes s'injectent aussi depuis le réseau : publier `{"panne":"surchauffe"}` sur `vehicule/robot-17/emulation`.

Les commandes (`vehicule/robot-17/commande`) sont traitées **comme sur l'ESP32**, avec `shared/limites.json` :
- vitesse et durée ramenées dans les bornes ;
- PWM plafonné pour que les moteurs ne reçoivent jamais plus de 6 V ;
- rampe d'accélération et pause avant une inversion de sens ;
- arrêt automatique à la fin de la durée, à la perte de connexion ou en cas de panne.

Physique simplifiée (ordres de grandeur, à affiner avec des mesures réelles) : 6 piles salines (9,6 V à vide, résistance interne ≈ 2,4 Ω), chute de tension sous le courant des moteurs, pointe au démarrage, échauffement des moteurs avec la vitesse.

## 2. Wokwi (le vrai firmware sur un ESP32 simulé)

`wokwi/diagram.json` reproduit le câblage du code de Caleb (`arduino/code_base_ESP32_BenNevis_J1.ino`) : DS18B20 sur 4, MPU6050 sur 21/22, deux potentiomètres sur 34 (pression) et 35 (batterie), LED rouge 19, LED verte 23, buzzer 18. Le L298N n'existe pas dans Wokwi : six LED bleues montrent ENA, IN1, IN2, ENB, IN3 et IN4.

```bash
HELPER/install.sh                 # une seule fois
EMULATION/wokwi/compiler.sh       # produit wokwi/build/firmware.{bin,elf}
```

Ensuite, au choix :
- **VS Code** : extension « Wokwi Simulator », ouvrir `EMULATION/wokwi/diagram.json`, puis F1 → *Wokwi: Start Simulator* ;
- **ligne de commande** : `wokwi-cli EMULATION/wokwi` (exige un jeton gratuit `WOKWI_CLI_TOKEN`, à garder hors de Git).

En cliquant sur les composants pendant la simulation, on règle la température du DS18B20, l'accélération du MPU6050 et la position des potentiomètres.

> Le Wi-Fi de Wokwi s'appelle `Wokwi-GUEST`, sans mot de passe. Pour joindre un courtier MQTT sur votre PC depuis Wokwi, il faut la passerelle privée (Wokwi Club) ou un courtier public de test.

> **Limite** : la compilation a été vérifiée (325 ko, 24 % de la flash). L'exécution dans Wokwi n'a pas été testée ici, faute de jeton.

## Contre le courtier de production

```bash
read -rs MQTT_MOT_DE_PASSE_ROBOT && export MQTT_MOT_DE_PASSE_ROBOT   # mot de passe de .env.prod, jamais dans Git
python robot_virtuel.py --hote backend-tp-iot-groupe.totonlionel.com --port 8883 --tls
```

Les mesures apparaissent alors sur https://tp-iot-groupe.totonlionel.com.
