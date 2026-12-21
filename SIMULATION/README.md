# SIMULATION : piloter et tester le robot depuis le PC

Ces scripts parlent au robot **réel** (ESP32 connecté au Wi-Fi) ou au **robot virtuel** (`EMULATION/robot_virtuel.py`) : c'est le même protocole MQTT.

```bash
cd SIMULATION
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

| Script | Rôle |
|---|---|
| `piloter.py avancer --vitesse 40 --duree 1500` | une commande : avancer, reculer, gauche, droite ou stop |
| `piloter.py clavier` | conduite au clavier (z/q/s/d ou flèches, espace = stop, +/- = vitesse) |
| `piloter.py etat` | mesures en direct |
| `sequence_tests.py` | les 6 tests moteurs à distance, avec un bilan OK/ÉCHEC |
| `rejouer_scenarios.py` | envoie les 10 scénarios de panne au BACKEND et vérifie l'état calculé |

Options communes : `--hote` (courtier, défaut localhost), `--id` (défaut robot-17), `--api http://localhost:8017` pour passer par le BACKEND au lieu du MQTT direct. La clé opérateur se donne dans `$CLE_OPERATEUR`, jamais en argument (elle resterait dans l'historique du shell).

## Les limites (pour ne rien griller)

Toutes les valeurs sont dans **`shared/limites.json`**, le seul fichier à modifier. Elles sont appliquées à trois niveaux :

1. **ici, sur le PC**, avant l'envoi ;
2. **dans le BACKEND**, qui refuse ou borne les commandes ;
3. **sur le robot** (firmware, ou robot virtuel), qui reste la dernière barrière même si les deux premières sont contournées.

| Limite | Valeur | Ce qu'elle protège |
|---|---|---|
| Tension moteurs ≤ 6 V | PWM ≤ 201 avec des piles à 9,6 V, ≤ 255 sous 8 V | moteurs jaunes 3 à 6 V |
| PWM minimal de démarrage : 90 | en dessous, le moteur ne tourne pas et chauffe | moteurs, L298N |
| Rampe de 400 PWM/s, pause de 250 ms avant une inversion | pointes de courant | piles salines, régulateur, redémarrages de l'ESP32 |
| Durée de commande ≤ 5 s, arrêt automatique | robot qui fuit si le réseau tombe | tout |
| Une commande toutes les 100 ms au plus | inondation de commandes | ESP32, réseau |
| Arrêt sous 6,6 V (mesure moyennée sur 1,5 s) | décrochage du régulateur 5 V (il faut ≥ 7 V à l'entrée du L298N) | ESP32, piles |
| Pont diviseur 30 kΩ / 10 kΩ : 2,48 V au maximum sur GPIO 35 | entrée de l'ESP32 limitée à 3,3 V | ESP32 |
| LED : 220 Ω au minimum | courant de sortie GPIO limité à 20 mA | ESP32 |
| Pas de mouvement si le robot est en PANNE ou hors ligne ; `stop` toujours accepté | | tout |

Pour vérifier que le fichier reste cohérent après une modification : `cd BACKEND && .venv/bin/pytest tests/test_limites.py`.
