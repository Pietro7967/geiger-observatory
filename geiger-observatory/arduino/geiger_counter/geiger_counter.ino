// Arduino UNO + RadiationD-v1.1 (pulses on D2) + SHT31 on I2C (A4=SDA, A5=SCL), optional.
// Serial 115200:  P,<interval_us>                       one per pulse
//                 D,<seq>,<ms>,<counts>,<temp_C>,<rh%>  once per second
#include <Wire.h>

const uint8_t PULSE_PIN = 2, SHT_ADDR = 0x44, SIZE = 64;
const unsigned long DEAD_US = 150;

volatile uint16_t counts = 0;
volatile unsigned long ring[SIZE], lastUs = 0;
volatile uint8_t head = 0;
volatile bool seen = false;
uint8_t tail = 0;
unsigned long lastMs = 0, seq = 0;

void onPulse() {
  unsigned long now = micros(), dt = now - lastUs;
  if (seen && dt < DEAD_US) return;
  counts++;
  uint8_t next = (head + 1) % SIZE;
  if (seen && next != tail) { ring[head] = dt; head = next; }  // full: sample dropped
  lastUs = now;
  seen = true;
}

// I2C keeps interrupts enabled, so no pulses are lost while reading.
void startSht() {
  Wire.beginTransmission(SHT_ADDR);
  Wire.write(0x24); Wire.write(0x00);
  Wire.endTransmission();
}

bool readSht(float &t, float &h) {
  if (Wire.requestFrom(SHT_ADDR, (uint8_t)6) != 6) return false;
  uint8_t b[6];
  for (uint8_t i = 0; i < 6; i++) b[i] = Wire.read();
  t = -45 + 175.0 * ((uint16_t)(b[0] << 8 | b[1])) / 65535.0;
  h = 100.0 * ((uint16_t)(b[3] << 8 | b[4])) / 65535.0;
  return true;
}

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Wire.setWireTimeout(3000, true);
  pinMode(PULSE_PIN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PULSE_PIN), onPulse, FALLING);
  startSht();
  lastMs = millis();
}

void loop() {
  if (tail != head) {
    noInterrupts();
    unsigned long dt = ring[tail];
    tail = (tail + 1) % SIZE;
    interrupts();
    Serial.print(F("P,")); Serial.println(dt);
  }
  unsigned long now = millis();
  if (now - lastMs < 1000) return;
  noInterrupts();
  uint16_t n = counts;
  counts = 0;
  interrupts();
  float t, h;
  bool ok = readSht(t, h);
  Serial.print(F("D,")); Serial.print(seq++); Serial.print(',');
  Serial.print(now - lastMs); Serial.print(',');
  Serial.print(n); Serial.print(',');
  if (ok) Serial.print(t, 2);
  Serial.print(',');
  if (ok) Serial.print(h, 1);
  Serial.println();
  startSht();
  lastMs = now;
}
