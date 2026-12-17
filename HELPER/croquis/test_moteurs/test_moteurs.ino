// Tests des moteurs via le pont en H L298N, commandés depuis le moniteur série.
// PREMIERS ESSAIS : robot posé sur un support, ROUES EN L'AIR.
// Taper une touche puis Entrée dans ./moniteur.sh. La touche 0 arrête tout, même pendant un test.

#include <Arduino.h>

// Brochage (docs/02_architecture_detaillee.md, § 3.1)
const int IN1 = 25, IN2 = 26;   // moteur gauche
const int IN3 = 27, IN4 = 33;   // moteur droit
const int ENA = 32, ENB = 13;   // vitesse (PWM)

// Si un côté tourne à l'envers pendant le test 1 ou 2, passer sa valeur à true et renvoyer le programme.
const bool INVERSER_GAUCHE = false;
const bool INVERSER_DROIT  = false;

const int PWM_FREQ_HZ = 1000;
const int PWM_BITS    = 8;      // vitesse de 0 à 255
const unsigned long DUREE_TEST_MS = 2000;
const unsigned long DUREE_MESURE_MS = 3000;

int vitesse = 200;              // vitesse des tests 1 à 6 (modifiable avec + et -)

enum Sens { ARRIERE = -1, STOP = 0, AVANT = 1 };

void commanderCote(int inA, int inB, int en, bool inverser, Sens sens, int v) {
  if (inverser) sens = (Sens)(-sens);
  digitalWrite(inA, sens == AVANT ? HIGH : LOW);
  digitalWrite(inB, sens == ARRIERE ? HIGH : LOW);
  ledcWrite(en, sens == STOP ? 0 : v);
}

void moteurs(Sens gauche, Sens droit, int v) {
  commanderCote(IN1, IN2, ENA, INVERSER_GAUCHE, gauche, v);
  commanderCote(IN3, IN4, ENB, INVERSER_DROIT, droit, v);
}

void toutArreter() { moteurs(STOP, STOP, 0); }

// Attend sans bloquer l'arrêt d'urgence : renvoie false si 0 ou espace a été tapé.
bool attendre(unsigned long ms) {
  unsigned long debut = millis();
  while (millis() - debut < ms) {
    while (Serial.available()) {
      char c = Serial.read();
      if (c == '0' || c == ' ' || c == 's') {
        toutArreter();
        Serial.println("   ARRET demande");
        return false;
      }
    }
    delay(5);
  }
  return true;
}

bool test(const char *nom, Sens gauche, Sens droit) {
  Serial.printf("-> %s (vitesse %d/255, %lu s)\n", nom, vitesse, DUREE_TEST_MS / 1000);
  moteurs(gauche, droit, vitesse);
  bool fini = attendre(DUREE_TEST_MS);
  toutArreter();
  return fini && attendre(800);   // courte pause entre deux tests
}

// Trouve la vitesse minimale de démarrage : noter la première valeur où les roues tournent.
void rampe() {
  Serial.println("-> Rampe : les deux cotes vers l'avant, de 0 a 255. Noter quand les roues demarrent.");
  for (int v = 0; v <= 255; v += 15) {
    Serial.printf("   vitesse %3d/255 (%3d %%)\n", v, v * 100 / 255);
    moteurs(AVANT, AVANT, v);
    if (!attendre(1500)) return;
  }
  toutArreter();
  Serial.println("   rampe terminee");
}

// Pour estimer la vitesse au sol : mesurer la distance parcourue en 3 s.
void mesureVitesse() {
  Serial.printf("-> Mesure : AVANT pendant %lu s a la vitesse %d/255. Robot AU SOL, marquer le depart.\n",
                DUREE_MESURE_MS / 1000, vitesse);
  for (int i = 3; i > 0; i--) {
    Serial.printf("   depart dans %d...\n", i);
    if (!attendre(1000)) return;
  }
  moteurs(AVANT, AVANT, vitesse);
  bool fini = attendre(DUREE_MESURE_MS);
  toutArreter();
  if (fini) Serial.printf("   Fini. Vitesse (m/s) = distance mesuree (m) / %lu\n", DUREE_MESURE_MS / 1000);
}

void menu() {
  Serial.println();
  Serial.println("===== TEST MOTEURS (L298N) =====");
  Serial.println(" 1  gauche seul, avant          2  droit seul, avant");
  Serial.println(" 3  les deux, avant             4  les deux, arriere");
  Serial.println(" 5  tourner a gauche            6  tourner a droite");
  Serial.println(" a  enchainer les tests 1 a 6");
  Serial.println(" r  rampe de vitesse (vitesse minimale de demarrage)");
  Serial.println(" m  mesure de vitesse au sol (3 s)");
  Serial.println(" +  / -   vitesse +25 / -25");
  Serial.println(" 0  STOP (marche aussi pendant un test)");
  Serial.println(" h  afficher ce menu");
  Serial.printf("Vitesse actuelle : %d/255\n", vitesse);
}

void setup() {
  Serial.begin(115200);
  int sorties[] = {IN1, IN2, IN3, IN4};
  for (int b : sorties) {
    pinMode(b, OUTPUT);
    digitalWrite(b, LOW);
  }
  ledcAttach(ENA, PWM_FREQ_HZ, PWM_BITS);
  ledcAttach(ENB, PWM_FREQ_HZ, PWM_BITS);
  toutArreter();
  delay(500);
  menu();
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  switch (c) {
    case '1': test("1. Gauche seul vers l'avant", AVANT, STOP); break;
    case '2': test("2. Droit seul vers l'avant", STOP, AVANT); break;
    case '3': test("3. Les deux vers l'avant", AVANT, AVANT); break;
    case '4': test("4. Les deux vers l'arriere", ARRIERE, ARRIERE); break;
    case '5': test("5. Tourner a gauche (gauche arriere, droit avant)", ARRIERE, AVANT); break;
    case '6': test("6. Tourner a droite (gauche avant, droit arriere)", AVANT, ARRIERE); break;
    case 'a':
      test("1. Gauche seul vers l'avant", AVANT, STOP) &&
      test("2. Droit seul vers l'avant", STOP, AVANT) &&
      test("3. Les deux vers l'avant", AVANT, AVANT) &&
      test("4. Les deux vers l'arriere", ARRIERE, ARRIERE) &&
      test("5. Tourner a gauche", ARRIERE, AVANT) &&
      test("6. Tourner a droite", AVANT, ARRIERE);
      Serial.println("Enchainement termine");
      break;
    case 'r': rampe(); break;
    case 'm': mesureVitesse(); break;
    case '+': vitesse = min(255, vitesse + 25); Serial.printf("Vitesse : %d/255\n", vitesse); break;
    case '-': vitesse = max(0, vitesse - 25);   Serial.printf("Vitesse : %d/255\n", vitesse); break;
    case '0': case ' ': case 's': toutArreter(); Serial.println("STOP"); break;
    case 'h': case '?': menu(); break;
    default: break;   // Entrée, retour chariot, touches inconnues
  }
}
