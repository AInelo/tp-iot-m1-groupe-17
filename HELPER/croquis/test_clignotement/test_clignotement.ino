// Test de la carte : LED sur GPIO 2 (si présente) et message série chaque seconde
void setup() {
  Serial.begin(115200);
  pinMode(2, OUTPUT);
}

void loop() {
  static bool allumee = false;
  allumee = !allumee;
  digitalWrite(2, allumee);
  Serial.println("ESP32 OK");
  delay(1000);
}
