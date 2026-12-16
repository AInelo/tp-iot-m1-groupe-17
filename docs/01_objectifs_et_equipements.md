# Projet IoT véhicule – Groupe 17

**Cours :** Introduction à l'IoT – Master 1 Intelligence Artificielle, IFRI (UAC), 2026-2027
**Thème :** système IoT de détection automatique des pannes d'un véhicule (châssis robot) et d'aide à la réparation
**Dépôt :** `git@github.com:AInelo/tp-iot-m1-groupe-17.git` (public)
**Drive :** https://drive.google.com/drive/folders/1m_HlXHlHahI3dh-FsENmklCAT8gU7Ngl

> **État d'avancement (16/12/2026) :** le dépôt ne contient pour l'instant que la **structure de fichiers vides** décrite dans `02_architecture_detaillee.md`. Le code sera écrit à partir de maintenant, module par module.

---

## 1. Problématique

Un véhicule tombe souvent en panne sans prévenir. Le conducteur ne sait pas ce qui ne va pas, continue à rouler et aggrave les dégâts. Le mécanicien, lui, n'a ni l'historique ni les mesures au moment de la panne.

**Question :** comment un véhicule peut-il surveiller lui-même son état, s'arrêter avant d'aggraver une panne, dire quoi réparer et prévenir à distance ?

## 2. Objectif général

Concevoir et réaliser, sur un châssis robot, un système IoT qui :
1. **mesure** l'état du véhicule avec 4 capteurs ;
2. **détecte** automatiquement une panne en comparant les mesures à des seuils ;
3. **agit** en arrêtant le robot en cas de panne grave ;
4. **guide** la réparation avec un message clair ;
5. **transmet** les données par Wi-Fi vers un tableau de bord web et une alerte sur téléphone.

## 3. Objectifs spécifiques

| # | Objectif | Indicateur de réussite |
|---|---|---|
| O1 | Lire les 4 capteurs sur l'ESP32 | Valeurs cohérentes affichées sur le moniteur série |
| O2 | Détecter 4 types de panne | Chaque panne simulée est reconnue (voir § 6) |
| O3 | Arrêter automatiquement le robot | Les moteurs s'arrêtent en moins d'1 s après la détection |
| O4 | Afficher un message de réparation | Un message précis par type de panne |
| O5 | Envoyer les données par Wi-Fi | Les mesures arrivent sur le serveur toutes les 5 à 10 s |
| O6 | Tableau de bord web | Les 4 mesures, l'état et l'historique visibles en direct |
| O7 | Alerte sur téléphone | Une notification (Telegram) par panne, sans répétition |
| O8 | Fonctionner sans Internet | Le robot s'arrête même si le Wi-Fi est coupé (décision locale) |
| O9 | Simuler avant le matériel | Les 12 scénarios testés dans Wokwi et sur la page de simulation |

## 4. Fonctionnement attendu

```
Capteurs ──► ESP32 : lire → comparer aux seuils → message → arrêter les moteurs si panne
                │
                └──Wi-Fi──► API (serveur) ──► Tableau de bord React
                                         └──► Alerte Telegram sur le téléphone
```

**Principe clé :** la décision de sécurité (arrêter les moteurs) est prise **sur l'ESP32**, pas dans le cloud. Internet ne sert qu'à surveiller et à prévenir.

## 5. Équipements

Légende du statut : ✅ confirmé dans la répartition des tâches · 📷 vu sur les photos du 16/12 · ❓ à confirmer (modèle ou quantité)

### 5.1 Électronique et capteurs

| Équipement | Rôle | Statut | Remarque |
|---|---|---|---|
| ESP32 DevKit (30 broches, USB) | Microcontrôleur, Wi-Fi intégré | ✅ 📷 | **Logique 3,3 V : ne jamais envoyer 5 V sur une entrée** |
| DS18B20 | Température (moteur / batterie) | ✅ | Bus 1-Wire, résistance de tirage 4,7 kΩ |
| MPU6050 | Accéléromètre + gyroscope (vibrations, chocs) | ✅ 📷 | Bus I²C |
| Capteur de pression | Pression (pneu / circuit simulé) | ✅ ❓ | Remplaçable par un potentiomètre |
| Potentiomètre(s) | Simulation de la pression, de la batterie | ✅ ❓ | Règle du groupe : remplace tout composant manquant |
| Résistances (pont diviseur) | Ramener la tension batterie sous 3,3 V | ✅ 📷 | Valeurs à calculer selon la batterie (voir doc 02) |
| LED + résistances 220–330 Ω | Indicateurs d'état (OK / panne) | 📷 | LED jaune testée le 16/12 |
| Breadboard | Montage sans soudure | 📷 | L'ESP32 est large : à cheval sur 2 breadboards, ou fils femelle-mâle |
| Fils Dupont | Câblage | 📷 | Mâle-mâle et femelle-mâle |
| Câble USB | Programmation, alimentation en test | 📷 | |
| Écran OLED / buzzer | Affichage du message, alarme sonore | ❓ | Optionnel |

### 5.2 Mécanique et puissance

| Équipement | Rôle | Statut | Remarque |
|---|---|---|---|
| Kit châssis robot (plaque acrylique, entretoises, visserie) | Structure du véhicule | ✅ 📷 | Monté par Onesimes |
| Moteurs à réducteur (jaunes) + roues | Propulsion | ✅ 📷 | 2 ou 4 moteurs ❓ |
| Pont en H L298N | Commande des moteurs (actionneur) | ✅ | Entrées IN1–IN4, ENA/ENB en PWM |
| Boîtier de piles (4 emplacements) | Alimentation des moteurs | 📷 ❓ | **4 × AA ≈ 6 V, ou 2 × 18650 ≈ 7,4 V : à vérifier**, cela change le seuil batterie |
| Interrupteur | Marche / arrêt | 📷 ❓ | |

### 5.3 Logiciel et services

| Outil | Rôle |
|---|---|
| IDE Arduino (C++) avec le support ESP32 | Programme de la carte |
| Wokwi (navigateur ou VS Code) | Simulation graphique du circuit et du code |
| Python 3 + FastAPI + SQLite | API qui reçoit, stocke et diffuse les mesures |
| React (Vite) | Tableau de bord et page de simulation |
| Bot Telegram | Alertes sur téléphone |
| GitHub | Centralisation du code |
| Serveur personnel (sous-domaine) | Hébergement de l'API et du tableau de bord |

## 6. Pannes surveillées (seuils provisoires)

> Ces seuils sont des **valeurs de départ**. Caleb et Ricky les fixent définitivement après les tests des capteurs. Une seule source de vérité : `shared/seuils.json` (voir doc 02).

| Panne | Capteur | Seuil provisoire | Action du robot | Message de réparation |
|---|---|---|---|---|
| Surchauffe | DS18B20 | > 60 °C | Arrêt + alerte | Moteur trop chaud : arrêter, laisser refroidir 10 min, vérifier que rien ne bloque les roues. |
| Vibrations anormales | MPU6050 | écart > 1,5 g | Arrêt + alerte | Vibrations fortes : resserrer les vis des roues et du support moteur. |
| Pression basse | Pression / potentiomètre | < 30 % de la plage | Alerte + ralentir | Pression basse : chercher la fuite, regonfler. |
| Batterie faible | Pont diviseur | < 6,6 V (pack 7,4 V) ou < 5,0 V (pack 6 V) | Alerte, puis arrêt | Batterie faible : recharger avant de repartir. |
| Capteur défaillant | Tous | valeur impossible (ex. DS18B20 = −127 °C) | Arrêt + alerte | Capteur X ne répond pas : vérifier son câblage. |

## 7. Scénarios de validation (simulation puis matériel)

1. Fonctionnement normal
2. Surchauffe
3. Vibrations
4. Pression basse
5. Batterie faible
6. Pannes multiples (les deux messages, la plus grave en premier)
7. Valeur exactement au seuil (règle : la panne commence **strictement au-delà** du seuil)
8. Capteur débranché
9. Retour à la normale (une alerte « résolu »)
10. Panne qui dure (une seule alerte, pas de spam)
11. Wi-Fi coupé (le robot s'arrête quand même, puis se reconnecte)
12. Serveur indisponible (l'ESP32 ne plante pas et réessaie)

## 8. Équipe et responsabilités

| Membre | Rôle | Livrables |
|---|---|---|
| Ben Nevis AWELE | Chef de projet | Planning, achats, assemblage final |
| Destinos | Électronique | DS18B20 et MPU6050 câblés et testés |
| Jennyy | Électronique | Capteur de pression ou potentiomètre, pont diviseur |
| Onesimes | Châssis et présentation | Robot qui roule, banc de pannes, slides, vidéo |
| Caleb | Code | Lecture des 4 capteurs, seuils |
| Ricky | Code | Messages de réparation, arrêt automatique |
| Lionel TOTON | IoT | Wi-Fi, API, tableau de bord React, alertes, simulation |
| Justin SI | Rapport | Assemblage du rapport |

## 9. Calendrier

| Jour | Étape |
|---|---|
| J1 | Achats et organisation |
| J2 | Capteurs testés, robot monté, compte et interface IoT créés |
| J3 | 4 capteurs sur l'ESP32 |
| J4 | Wi-Fi et alertes fonctionnelles |
| J5 | Intégration générale (tout le monde) – plus aucune nouveauté ensuite |
| J6 | Tests complets et rapport final |
| J7 | Répétition de la démo |

## 10. Règles du groupe

- Nommage des fichiers : `type_sujet_Prénom_Jour` (ex. `code_capteurs_Caleb_J2.ino`).
- Chaque soir, 2 lignes : ce que j'ai fait / ce qui me bloque.
- Un composant manque : on le remplace par un potentiomètre, sans attendre.
- **Dépôt public : aucun mot de passe Wi-Fi, clé d'API ou token Telegram dans Git.** Les secrets vont dans `secrets.h` / `.env`, listés dans `.gitignore`.
