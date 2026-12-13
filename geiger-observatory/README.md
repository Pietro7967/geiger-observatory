<p align="center"><img src="app/geiger/assets/geiger-observatory.svg" width="110" alt="Icona"></p>

# Geiger Observatory

![License: MIT](https://img.shields.io/badge/license-MIT-red) ![Platform: Linux](https://img.shields.io/badge/platform-Linux-black)

Contatore Geiger con Arduino UNO, RadiationD-v1.1 (CAJOE) e app desktop: CPM con incertezza di Poisson, stima in µSv/h, grafico, allarme, registrazione CSV e modalità demo.

## Avvio
1. Monta l'hardware: vedi [hardware/README.md](hardware/README.md).
2. Carica `arduino/geiger_counter/geiger_counter.ino` con l'Arduino IDE (scheda UNO) e chiudi il monitor seriale.
3. Installa l'app su Linux (Debian/Ubuntu: `sudo apt install python3-venv libxcb-cursor0`):

```bash
./packaging/install.sh
```

Poi aprila dal menu delle applicazioni. Per rimuoverla: `./packaging/uninstall.sh`.

Se la porta seriale è negata: `sudo usermod -aG dialout $USER`, poi esci e rientra (su Arch il gruppo è `uucp`).

## Struttura
| Cartella | Contenuto |
|---|---|
| `app/` | applicazione desktop e test |
| `arduino/` | firmware |
| `hardware/` | schema e montaggio |
| `packaging/` | installazione Linux |

## Protocollo
115200 baud. `P,intervallo_us` a ogni impulso e, una volta al secondo, `D,sequenza,intervallo_ms,conteggi,temperatura_C,umidità_%` (campi vuoti senza sensore).

## Registrazioni
Il pulsante *Record* crea una sottocartella per sessione in `~/GeigerData` (modificabile con *Data folder…*):

| File | Contenuto |
|---|---|
| `data.csv` | un campione al secondo |
| `intervals.csv` | tempi tra impulsi |
| `metadata.json` | luogo, note, fattore, inizio e fine |

La scheda *Long term* rilegge un `data.csv` salvato.

## Limiti
Il fattore 0,00812 µSv/h per CPM è un valore nominale per il J305: fonti diverse ne riportano altri. Il fondo proprio del tubo non è sottratto. La dose è indicativa e lo strumento non va usato per decisioni di sicurezza. Il tubo rileva beta e gamma, non identifica gli isotopi.

Test: `cd app && pip install pytest && python -m pytest`
