# Montaggio

![Schema](wiring.svg)

| RadiationD (P3) | Arduino UNO |
|---|---|
| 5V | 5V |
| GND | GND |
| VIN (in realtà l'uscita impulsi) | D2 |

## Temperatura e umidità (SHT31)

| Modulo SHT31 | Arduino UNO |
|---|---|
| VIN | 5V (usa un modulo che accetta 5 V) |
| GND | GND |
| SDA | A4 |
| SCL | A5 |

Il pin 5V di Arduino è già collegato alla scheda Geiger: collega entrambi i moduli tramite breadboard. Il sensore va lontano da fonti di calore.

Materiale: Arduino UNO, RadiationD-v1.1 con tubo J305, 3 cavetti Dupont, cavo USB, custodia isolante.

1. A tutto scollegato, controlla la serigrafia: i cloni possono differire. Sul connettore il segnale può essere indicato come `VIN` o `INT`.
2. Collega i tre fili. Non usare insieme l'alimentatore della scheda Geiger e il 5V di Arduino.
3. Rispetta la polarità del tubo (+ e -).
4. **Non toccare il tubo né la sezione ad alta tensione quando è alimentata.** Usa una custodia.
