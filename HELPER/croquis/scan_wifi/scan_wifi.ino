// Liste les réseaux Wi-Fi 2,4 GHz visibles, toutes les 10 secondes (aucun mot de passe)
#include <WiFi.h>

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  delay(100);
}

void loop() {
  int n = WiFi.scanNetworks();
  if (n < 0) {
    Serial.printf("Erreur de scan : %d\n", n);
  } else {
    Serial.printf("%d reseau(x) trouve(s)\n", n);
    for (int i = 0; i < n; i++) {
      Serial.printf("%2d | %4d dBm | canal %2d | %s | %s\n", i + 1, (int)WiFi.RSSI(i), (int)WiFi.channel(i),
                    WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? "ouvert  " : "securise", WiFi.SSID(i).c_str());
    }
  }
  Serial.println("--- fin du scan ---");
  WiFi.scanDelete();
  delay(10000);
}
