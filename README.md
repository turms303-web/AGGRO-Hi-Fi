<img width="220" height="220" alt="image_acb9ddc8" src="https://github.com/user-attachments/assets/c98bcad7-2972-4d0e-afe3-ac475647adde" />


# ⚓ Aggro Fortezza - Audio Control Center (SPA Reale)

![OS](https://img.shields.io/badge/OS-Linux%20%7C%20PipeWire-E95420?style=flat-square&logo=linux&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)
![Audio](https://img.shields.io/badge/Audio-Bit--Perfect%20SPA-2ea44f?style=flat-square)
![Audio](https://shields.io/badge/audio-JACK%2032--bit%20Float%20%7C%20audio(4)-8A2BE2)


**Aggro Fortezza** è un pannello di controllo grafico avanzato (GUI) sviluppato in Python/Tkinter per la gestione granulare e bit-perfect del server audio **PipeWire** e delle regole **WirePlumber** su sistemi Linux (ottimizzato per **Kubuntu 26.04 LTS**).

Il progetto utilizza esclusivamente **parametri reali e nativi supportati dal motore SPA (Simple Plugin API) di PipeWire**, offrendo un'interfaccia intuitiva per configurare il filtro FIR di ricampionamento, i profili di trasmissione streaming (TX), i clock hardware, il buffering, i client JACK, il dithering e i sink virtuali, mantenendo sincronizzati automaticamente i file dedicati per Server, Client, PulseAudio, JACK e WirePlumber.

---

## ✨ Caratteristiche Principali

* **Motore Nativo SPA & Controllo Filtro FIR (Controllo Ringing):**
  * Regolazione dinamica del livello di qualità del resampler nativo SPA (`resample.quality` da `0` a `14`, default `4`).
  * **Funzione Finestra (`resample.window`):** Scelta tra `exp` (esponenziale bilanciata), `blackman` (lobi laterali attenuati) e `kaiser` (parametrica ad alte prestazioni).
  * **Parametri Avanzati Finestra Kaiser (`resample.param.kaiser.*`):** Attivabili quando è selezionata la finestra `kaiser` (`0` = calcolo automatico di PipeWire), con controllo diretto di `transition-bandwidth` (da `0.00` a `0.50`) e `stopband-attenuation` in dB (da `0` a `200`).
  * **Frequenza di Taglio / Roll-off (`resample.cutoff`):** Controllo fine da `0.00` (automatico consigliato) a `1.00` rispetto alla frequenza di Nyquist per bilanciare estensione spettrale e riduzione del *pre/post-ringing* sui transienti.
  * **Lunghezza Filtro / Taps (`resample.n-taps`):** Impostazione manuale del numero di coefficienti del filtro FIR polifase (`0` = calcolo automatico in base alla qualità, fino a `2048`).
* **Scheda Dedicata Preset Streaming (TX 96 → 320 kbps):**
  * I precedenti due preset generici nella scheda SPA sono stati sostituiti da una **scheda dedicata (`Preset Streaming (TX)`)** con **6 profili calibrati** da `96 kbps` a `320 kbps` suddivisi per famiglie di campionamento (`48.0 kHz` e `44.1 kHz`), con indicatore visivo dell'ultimo preset caricato:
    * **Famiglia 48.0 kHz (Opus / Vorbis / AAC):**
      * **96 kbps TX — 48 kHz (Opus → Vorbis / Quality 2, Blackman):** Ancorato a `48000 Hz`, filtro ultra-morbido anti-ringing (`resample.quality = 2`, `resample.window = "blackman"`).
      * **192 kbps TX — 48 kHz (Standard Broadcast / Quality 4, Exp):** Ancorato a `48000 Hz`, filtro bilanciato (`resample.quality = 4`, `resample.window = "exp"`).
      * **320 kbps TX — 48 kHz (Master Studio / Quality 8, Kaiser):** Ancorato a `48000 Hz`, filtro ad alta precisione (`resample.quality = 8`, `resample.window = "kaiser"`).
    * **Famiglia 44.1 kHz (MP3 / CD-FLAC / AAC):**
      * **96 kbps TX — 44.1 kHz (MP3 / CD-FLAC / Quality 2, Blackman):** Ancorato a `44100 Hz`, filtro ultra-morbido anti-ringing (`resample.quality = 2`, `resample.window = "blackman"`).
      * **192 kbps TX — 44.1 kHz (Standard Broadcast / Quality 4, Exp):** Ancorato a `44100 Hz`, filtro bilanciato (`resample.quality = 4`, `resample.window = "exp"`).
      * **320 kbps TX — 44.1 kHz (MP3 320 CBR / Quality 8, Kaiser):** Ancorato a `44100 Hz`, filtro ad alta precisione (`resample.quality = 8`, `resample.window = "kaiser"`).
  * Ogni profilo imposta automaticamente `resample.disable = false`, `cutoff = 0.00`, `n-taps = 0`, `channelmix.disable = true`, blocco volume attivo, upmix disattivo e `dither.method = "none"`, allineando frequenza principale, clock e Virtual Sink.
* **Controllo Percorso Segnale & Minimo Intervento (Bit-Perfect):**
  * Bypass totale del resampler (`resample.disable`) quando la frequenza del flusso coincide con una di quelle abilitate nel clock master, sincronizzato automaticamente anche su `node.props.resample.disable` del Virtual Sink.
  * Bypass integrale della matrice di mixaggio canali (`channelmix.disable`) e blocco dell'upmixing stereo (`channelmix.upmix`).
  * Blocco del volume unitario su channelmix e nodi monitor (`channelmix.lock-volume` e `monitor.channel-volumes`).
* **Gestione Quarzi PLL & Frequenze di Campionamento:**
  * Selezione granulare delle frequenze supportate (`default.clock.allowed-rates`) suddivise per famiglia di oscillatore, con determinazione automatica della frequenza principale (`default.clock.rate`, JACK e Virtual Sink):
    * **Quarzo PLL 1 (Famiglia 44.1 kHz):** `44100`, `88200`, `176400`, `352800` Hz (DXD).
    * **Quarzo PLL 2 (Famiglia 48.0 kHz):** `48000`, `96000`, `192000`, `384000` Hz.
* **Controllo Dinamico Quantum, Buffer & Client JACK:**
  * Personalizzazione completa di `default.clock.quantum`, `min-quantum`, `max-quantum` e `quantum-limit` con pulsante di ripristino rapido dei valori base.
  * **Allineamento Dinamico PulseAudio (`pipewire-pulse.conf.d`):** Calcolo automatico di `pulse.min.req`, `pulse.default.req`, `pulse.min.quantum` e `pulse.max.quantum` sulla frequenza attiva (`quantum/base_rate`).
  * **Integrazione Client JACK (`jack.conf.d`):** Generazione dedicata per applicazioni JACK/pw-jack (es. **BUTT**, DAW, sintetizzatori) con allineamento automatico di `node.latency` (`quantum/rate`), priorità real-time (`rt.prio = 85`), blocco del quantum (`node.lock-quantum`), gestione autoconnessione (`jack.self-connect-mode`: `allow`, `fail-external`, `ignore-external`, `fail-all`, `ignore-all`) e anteprima in tempo reale.
* **Configurazione Avanzata del Dithering:**
  * Regole `node.rules` sui nodi `Audio/Sink` per applicare algoritmi di dithering (`none`, `rectangular`, `triangular`, `triangular-hf`, `wannamaker3`, `shaped5`) in base al formato di bit in uscita: **16-bit** (`S16LE`), **24-bit** (`S24LE` / `S24_32LE`) e **32-bit / Float** (`S32LE` / `F32LE` / `F64LE`).
* **⚓ AGGRO: Virtual Sink & Master Clock (PipeWire + WirePlumber):**
  * Creazione, attivazione (`10-virtual-sink.conf`) e disattivazione (`10-virtual-sink.disable`) con un clic di un sink audio virtuale stereo sempre attivo (`AGGRO.VirtualSink` con `node.passive = false` e `mode = dsp`).
  * **Ancoraggio Frequenza e Anti-Sospensione (`audio.rate` + `session.suspend-timeout-seconds = 0`):** Fissa `audio.rate` alla frequenza attiva ed evita la sospensione del nodo sia in `10-virtual-sink.conf` sia nella regola WirePlumber, garantendo che client come **BUTT** rilevino subito il samplerate già al primo avvio ed evitino ricampionamenti interni.
  * Sincronizzazione automatica della regola **WirePlumber** (`~/.config/wireplumber/wireplumber.conf.d/99-aggro-virtual-sink.conf`) per applicare in modo persistente la priorità del driver (`priority.driver`, replicata anche su `priority.session`) e decidere se usare il Virtual Sink (`2000`) o la scheda audio interna (`100`) come **Master Clock** del grafo audio.
* **Diagnostica Live & Enciclopedia Tecnica Integrata:**
  * Pulsante **Verifica Grafo Live (`pw-top`)** nella scheda di gestione per acquisire uno snapshot in tempo reale (`pw-top -b -n 2`) direttamente nel riquadro inferiore.
  * Riquadro informativo dinamico condiviso che illustra nel dettaglio il funzionamento dei parametri reali di PipeWire SPA per ogni singola opzione e preset selezionato.
* **Sincronizzazione 5 File Dedicati, Backup & Rimozione Pulita:**
  * Generazione e aggiornamento sincronizzato di file dedicati per **Server**, **Client**, **PulseAudio**, **JACK** e **WirePlumber**.
  * Backup automatico (`.bak`), ripristino completo, rimozione pulita di tutti i file generati e riavvio diretto dei servizi utente (`pipewire`, `pipewire-pulse`, `wireplumber`).

---

## 🛠️ Requisiti di Sistema

* **Sistema Operativo:** Linux con **PipeWire** e **WirePlumber** (ottimizzato per Kubuntu 26.04 LTS).
* **Python:** Python 3.8 o superiore.
* **Librerie Python:** `tkinter` (inclusa nell'installazione standard o installabile tramite gestore pacchetti).
* **Servizi Audio:** `pipewire`, `pipewire-pulse`, `wireplumber` e `rtkit` (per lo scheduling real-time).

### Installazione dipendenze su Ubuntu / Kubuntu / Debian
```bash
sudo apt update
sudo apt install python3 python3-tk pipewire pipewire-pulse wireplumber rtkit
```

---

## 🚀 Avvio dell'Applicazione

Spostati nella cartella del progetto e avvia lo script Python:
```bash
python3 aggro.py
```
*(Non sono richiesti privilegi di `root`: il programma opera esclusivamente nelle directory utente sotto `~/.config/pipewire/` e `~/.config/wireplumber/`).*

---

## 📂 Struttura dei File Gestiti

Al primo avvio, **Aggro Fortezza** inizializza automaticamente la configurazione principale, il backup, i file dedicati per Client e PulseAudio, il Virtual Sink sotto `~/.config/pipewire/` e la regola di priorità sotto `~/.config/wireplumber/`. Il file per **JACK**, invece, viene generato su richiesta abilitando l'apposita opzione nella scheda **Clock Quantum** e salvando (oppure tramite ripristino da backup):

| Percorso | Descrizione |
| :--- | :--- |
| `~/.config/pipewire/pipewire.conf.d/99-aggro-fortezza.conf` | File di configurazione principale del server (`context.properties`, `stream.properties` e `node.rules` per il dither dei sink), creato automaticamente al primo avvio. |
| `~/.config/pipewire/client.conf.d/99-aggro-fortezza.conf` | File dedicato sincronizzato automaticamente per i client nativi PipeWire (`stream.properties`). |
| `~/.config/pipewire/pipewire-pulse.conf.d/99-aggro-fortezza.conf` | File dedicato sincronizzato automaticamente per il layer di compatibilità PulseAudio (`pulse.properties` con quantum calcolato su `base_rate` e `stream.properties`). |
| `~/.config/pipewire/jack.conf.d/99-aggro-fortezza.conf` | Configurazione dedicata ai client JACK (`jack.properties`, `node.latency`, `node.lock-quantum`, `jack.self-connect-mode`, `rt.prio = 85`). Viene generata attivando l'opzione JACK in **Clock Quantum** e salvando (o durante il ripristino dal backup). |
| `~/.config/wireplumber/wireplumber.conf.d/99-aggro-virtual-sink.conf` | Regola `node.rules` di WirePlumber che imposta `priority.driver`, `priority.session`, `node.passive = false` e `session.suspend-timeout-seconds = 0` su `AGGRO.VirtualSink` quando il Virtual Sink è attivo. |
| `~/.config/pipewire/pipewire.conf.d/99-aggro-fortezza.conf.bak` | Copia di sicurezza della configurazione base, creata al primo avvio per il ripristino d'emergenza. |
| `~/.config/pipewire/pipewire.conf.d/10-virtual-sink.conf` | Definizione del nodo virtuale `AGGRO.VirtualSink` (`support.null-audio-sink`, ancorato a `audio.rate` e `session.suspend-timeout-seconds = 0`) quando attivo. |
| `~/.config/pipewire/pipewire.conf.d/10-virtual-sink.disable` | File del sink virtuale rinominato quando disattivato (ignorato da PipeWire). |

---

## 🖥️ Panoramica dell'Interfaccia

L'applicazione è organizzata in **7 schede principali** più un pannello inferiore fisso di documentazione tecnica e diagnostica:

1. **SPA, Resample & Channelmix:** Configurazione del resampler nativo SPA (`quality`, `window`, `cutoff`, `n-taps`, parametri `kaiser`) e opzioni di bypass bit-perfect (`resample.disable`, `channelmix.disable`, `channelmix.lock-volume`, `channelmix.upmix`).
2. **Preset Streaming (TX):** Selezione rapida dei **6 profili calibrati** da `96 kbps` a `320 kbps` suddivisi per **Famiglia 48.0 kHz** (`96 kbps`, `192 kbps`, `320 kbps`) e **Famiglia 44.1 kHz** (`96 kbps`, `192 kbps`, `320 kbps`).
3. **Clock & Famiglie Rate:** Abilitazione delle frequenze native per i quarzi a 44.1 kHz e 48.0 kHz (con allineamento automatico della frequenza principale per server, JACK e Virtual Sink).
4. **Clock Quantum:** Impostazione dei parametri di buffering (`quantum`, `min`, `max`, `limit`) e configurazione dei client **JACK** (`jack.conf.d`).
5. **Gestione Dither:** Selezione dell'algoritmo di dithering (`dither.method`) per flussi a 16-bit (`S16LE`), 24-bit (`S24LE`/`S24_32LE`) e 32-bit/Float (`S32LE`/`F32LE`/`F64LE`).
6. **⚓ AGGRO: Virtual Sink:** Attivazione/disattivazione del sink virtuale, visualizzazione di `audio.rate` e `suspend-timeout = 0` e scelta del Master Clock (`priority.driver` sincronizzato anche con WirePlumber).
7. **Salvataggio & Gestione:** Scrittura sincronizzata su disco dei 5 file dedicati, ripristino dal backup, rimozione completa dei file, riavvio dei motori audio (`systemctl --user restart pipewire pipewire-pulse wireplumber`) e **Verifica Grafo Live (`pw-top`)**.

---

## 🎧 Flusso Operativo Consigliato (Streaming)

### 1. Scelta del Preset TX
Apri la scheda **Preset Streaming (TX)** e scegli il profilo in base al codec/bitrate di trasmissione e alla famiglia di frequenza desiderata:
* **Trasmissioni a 96 kbps (`48 kHz` o `44.1 kHz`):** Seleziona **96 kbps TX** (`resample.quality = 2`, finestra `blackman`). Ideale per stream a basso bitrate (es. Opus → Vorbis 96k o MP3 96k), riduce al minimo il *ringing* sui transienti e mantiene il bit-perfect sui brani già alla stessa frequenza.
* **Trasmissioni Standard Broadcast 160–192 kbps (`48 kHz` o `44.1 kHz`):** Seleziona **192 kbps TX** (`resample.quality = 4`, finestra `exp`). Offre un equilibrio ottimale tra estensione in alta frequenza e pulizia impulsiva.
* **Trasmissioni Alta Fedeltà / Master Studio 256–320 kbps (`48 kHz` o `44.1 kHz`):** Seleziona **320 kbps TX** (`resample.quality = 8`, finestra `kaiser`). Massimizza la reiezione fuori banda fino a 20 kHz per flussi Vorbis Q9, AAC alto bitrate o MP3 320 CBR.

### 2. Sequenza di Avvio della Catena (`Strawberry → AGGRO.VirtualSink → BUTT`)
1. Seleziona il profilo desiderato nella scheda **Preset Streaming (TX)** (assicurati che la configurazione **JACK** sia spuntata nella scheda **Clock Quantum**).
2. Vai in **Salvataggio & Gestione**, clicca su **Salva & Sincronizza Tutto** e poi su **Riavvia PipeWire, Pulse & WirePlumber**.
3. Avvia **Strawberry** e imposta l'uscita audio su **`⚓ AGGRO: Virtual Sink`**.
4. Avvia **BUTT** (tramite `pw-jack butt` se non rileva automaticamente la porta JACK) e verifica che la casella della frequenza mostri subito `44100` o `48000` al primo avvio.
5. *(Opzionale)* Clicca **Verifica Grafo Live (`pw-top`)** per accertarti che `AGGRO.VirtualSink` e `butt` lavorino alla stessa frequenza con `ERR = 0`.

---

## ⚠️ Note Tecniche e Avvertenze

* **Priorità Real-Time (`rtkit`):** La configurazione imposta `rt.prio = 85` per i client JACK (allineata a `libpipewire-module-rt`). Assicurati che il tuo utente sia autorizzato a richiedere priorità real-time tramite `rtkit-daemon`.
* **Gestione del Ringing nel Downsampling (48 kHz → 44.1 kHz):** Quando riproduci file Opus (nativamente a 48 kHz) e trasmetti a 44.1 kHz su BUTT, usa uno dei profili **TX — 44.1 kHz** (es. **96 kbps TX** con `quality = 2` e `blackman`, oppure **192 kbps TX** con `quality = 4` ed `exp`): il Virtual Sink viene bloccato a `44100 Hz` e il downsampling viene eseguito una sola volta da PipeWire SPA, evitando che BUTT attivi il proprio resampler interno. Con `resample.quality = 14` e `cutoff` alto, invece, il filtro FIR lungo può introdurre *pre/post-ringing* sui transienti acuti.
* **Applicazione delle modifiche:** Dopo aver salvato la configurazione, clicca su **"Riavvia PipeWire, Pulse & WirePlumber"** per applicare le modifiche al server e alle regole WirePlumber. I client **JACK** già in esecuzione (come **BUTT**) devono essere chiusi e riaperti per rileggere `jack.conf.d`.
* **Riconoscimento della porta `AGGRO.VirtualSink` in BUTT:** Qualora **BUTT** non riconosca automaticamente la porta `AGGRO`, avvialo da shell tramite il wrapper `pw-jack`:
  ```bash
  pw-jack butt
  ```
  Per una piena integrazione e stabilità con il backend PipeWire/JACK è comunque **altamente consigliata la compilazione di BUTT dai sorgenti**.

---

## 📄 Licenza

Questo progetto è distribuito sotto licenza **MIT**. Sentiti libero di modificarlo, distribuirlo e adattarlo alle tue esigenze audio.
