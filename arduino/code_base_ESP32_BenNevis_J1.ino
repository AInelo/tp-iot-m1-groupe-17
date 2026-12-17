/*
  PROJET IoT - Détection automatique des pannes d'un véhicule (châssis robot)
  Groupe 17 - Code de base ESP32

  Bibliothèques à installer (Gestionnaire de bibliothèques Arduino) :
   - OneWire
   - DallasTemperature
   - Adafruit MPU6050 (installe aussi Adafruit Unified Sensor et BusIO)

  Carte : "ESP32 Dev Module"

  BRANCHEMENTS
   DS18B20 (data)        -> GPIO 4  (+ résistance 4,7 kΩ entre data et 3,3 V)
   MPU6050 SDA / SCL     -> GPIO 21 / GPIO 22
   Capteur de pression   -> GPIO 34 (via pont diviseur 10k/20k, voir plus bas)
   Tension batterie      -> GPIO 35 (via pont diviseur 20k/10k, voir plus bas)
   Buzzer                -> GPIO 18
   LED rouge / verte     -> GPIO 19 / GPIO 23
   L298N : ENA 25, IN1 26, IN2 27, ENB 33, IN3 14, IN4 12

  PONTS DIVISEURS (l'ESP32 supporte 3,3 V maximum sur ses entrées !)
   Pression (sortie 0,5-4,5 V) : Capteur -> 20k -> GPIO34 -> 10k -> GND
        => tension lue = Vcapteur x 10/30... voir FACTEUR_PRESSION ci-dessous
   Batterie 7,4 V : Batterie+ -> 20k -> GPIO35 -> 10k -> GND
        => tension lue = Vbatterie / 3
*/

#include <OneWire.h>
#include <DallasTemperature.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

// ===================== MODE SIMULATION =====================
// true  = valeurs simulées (pour tester le code SANS matériel)
// false = lecture des vrais capteurs
const bool SIMULATION = false;

// ===================== BROCHES =====================
#define PIN_DS18B20   4
#define PIN_PRESSION  34
#define PIN_TENSION   35
#define PIN_BUZZER    18
#define PIN_LED_ROUGE 19
#define PIN_LED_VERTE 23
#define ENA 25
#define IN1 26
#define IN2 27
#define ENB 33
#define IN3 14
#define IN4 12

// ===================== SEUILS DE PANNE =====================
// Ajustez-les pour la démo (ex : TEMP_MAX plus bas pour déclencher vite)
const float TEMP_MAX       = 60.0;  // °C   -> surchauffe
const float TENSION_MIN    = 4.8;   // V    -> piles faibles (4 piles AA : ~6 V neuf)
const float PRESSION_MIN   = 1.0;   // bar  -> manque de pression d'huile
const float VIBRATION_MAX  = 3.0;   // m/s² -> vibration anormale

// ===================== FACTEURS DE CALIBRATION =====================
const float FACTEUR_TENSION  = 3.0;      // pont 20k/10k : Vbat = Vlue x 3 (pack 4 piles AA)
const float FACTEUR_PRESSION = 3.0;      // pont 20k/10k : Vcapteur = Vlue x 3
// Capteur 0-1,2 MPa, sortie 0,5-4,5 V  =>  0-12 bar

// ===================== OBJETS =====================
OneWire oneWire(PIN_DS18B20);
DallasTemperature capteurTemp(&oneWire);
Adafruit_MPU6050 mpu;

// ===================== VARIABLES =====================
float temperature = 0, tension = 0, pression = 0, vibration = 0;
bool robotArrete = false;

// ---------- Lecture des capteurs ----------
float lireTemperature() {
  capteurTemp.requestTemperatures();
  return capteurTemp.getTempCByIndex(0);
}

float lireTension() {
  float v = analogReadMilliVolts(PIN_TENSION) / 1000.0;
  return v * FACTEUR_TENSION;
}

float lirePression() {
  // POTENTIOMETRE branché entre 3,3 V et GND, curseur sur GPIO 34
  // 0 V -> 0 bar ; 3,3 V -> 6 bar (pression simulée)
  float v = analogReadMilliVolts(PIN_PRESSION) / 1000.0;
  return v * 6.0 / 3.3;
}

float lireVibration() {
  float maxVib = 0;
  for (int i = 0; i < 20; i++) {
    sensors_event_t a, g, t;
    mpu.getEvent(&a, &g, &t);
    float norme = sqrt(a.acceleration.x * a.acceleration.x +
                       a.acceleration.y * a.acceleration.y +
                       a.acceleration.z * a.acceleration.z);
    float ecart = fabs(norme - 9.81);
    if (ecart > maxVib) maxVib = ecart;
    delay(5);
  }
  return maxVib;
}

// ---------- Valeurs simulées (tapez une lettre dans le moniteur série) ----------
// n = normal | t = surchauffe | b = batterie faible | p = pression basse | v = vibrations
char scenario = 'n';

void simulerValeurs() {
  temperature = 35 + random(-10, 10) / 10.0;
  tension     = 7.4 + random(-5, 5) / 10.0;
  pression    = 4.0 + random(-5, 5) / 10.0;
  vibration   = 0.5 + random(0, 5) / 10.0;

  if (Serial.available()) scenario = Serial.read();
  if (scenario == 't') temperature = 75;
  if (scenario == 'b') tension = 5.9;
  if (scenario == 'p') pression = 0.4;
  if (scenario == 'v') vibration = 5.0;
}

// ---------- Moteurs ----------
void roulerAvant() {
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  digitalWrite(ENA, HIGH); digitalWrite(ENB, HIGH);
}

void arreterRobot() {
  digitalWrite(IN1, LOW); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW); digitalWrite(IN4, LOW);
  digitalWrite(ENA, LOW);  digitalWrite(ENB, LOW);
}

// ---------- Diagnostic ----------
// Retourne true s'il y a une panne grave (arrêt du robot)
bool diagnostiquer() {
  bool panneGrave = false;
  bool panne = false;

  if (temperature > TEMP_MAX) {
    Serial.println("PANNE : Surchauffe moteur");
    Serial.println("  -> Reparation : arreter le moteur, verifier le liquide de refroidissement et le ventilateur/radiateur.");
    panne = true; panneGrave = true;
  }
  if (tension < TENSION_MIN) {
    Serial.println("PANNE : Batterie faible");
    Serial.println("  -> Reparation : recharger ou remplacer la batterie, verifier l'alternateur et les connexions.");
    panne = true;
  }
  if (pression < PRESSION_MIN) {
    Serial.println("PANNE : Pression d'huile basse");
    Serial.println("  -> Reparation : verifier le niveau d'huile, chercher une fuite, controler la pompe a huile.");
    panne = true; panneGrave = true;
  }
  if (vibration > VIBRATION_MAX) {
    Serial.println("PANNE : Vibrations anormales");
    Serial.println("  -> Reparation : verifier l'equilibrage des roues, les roulements et la fixation du moteur.");
    panne = true;
  }

  digitalWrite(PIN_LED_ROUGE, panne ? HIGH : LOW);
  digitalWrite(PIN_LED_VERTE, panne ? LOW : HIGH);
  digitalWrite(PIN_BUZZER, panne ? HIGH : LOW);

  if (!panne) Serial.println("Etat : tout est normal");
  return panneGrave;
}

// ---------- Setup ----------
void setup() {
  Serial.begin(115200);

  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_LED_ROUGE, OUTPUT);
  pinMode(PIN_LED_VERTE, OUTPUT);
  pinMode(ENA, OUTPUT); pinMode(ENB, OUTPUT);
  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);

  if (!SIMULATION) {
    capteurTemp.begin();
    Wire.begin(21, 22);
    if (!mpu.begin()) {
      Serial.println("Erreur : MPU6050 non detecte, verifier le cablage I2C");
    }
    mpu.setAccelerometerRange(MPU6050_RANGE_8_G);
  } else {
    Serial.println("MODE SIMULATION - tapez n/t/b/p/v dans le moniteur serie");
    Serial.println("n=normal t=surchauffe b=batterie p=pression v=vibrations");
  }

  delay(1000);
}

// ---------- Boucle principale ----------
void loop() {
  if (SIMULATION) {
    simulerValeurs();
  } else {
    temperature = lireTemperature();
    tension     = lireTension();
    pression    = lirePression();
    vibration   = lireVibration();
  }

  Serial.println("----------------------------------");
  Serial.printf("Temperature : %.1f C\n", temperature);
  Serial.printf("Tension     : %.2f V\n", tension);
  Serial.printf("Pression    : %.2f bar\n", pression);
  Serial.printf("Vibration   : %.2f m/s2\n", vibration);

  bool panneGrave = diagnostiquer();

  if (panneGrave) {
    arreterRobot();
    if (!robotArrete) Serial.println(">>> ROBOT ARRETE (panne grave) <<<");
    robotArrete = true;
  } else {
    roulerAvant();
    robotArrete = false;
  }

  // TODO (Lionel - IoT) : envoyer temperature, tension, pression, vibration
  // et le message de panne vers Blynk ou ThingSpeak.

  delay(1000);
}
