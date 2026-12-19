<img width="374" height="374" alt="Logo1" src="https://github.com/user-attachments/assets/d0dab200-6290-45b7-96e9-67e05a4c3a42" />


# ⚓ Aggro Fortezza - Audio Control Center (SPA Reale)

**Aggro Fortezza** è un pannello di controllo grafico avanzato (GUI) sviluppato in Python/Tkinter per la gestione granulare e bit-perfect del server audio **PipeWire** su sistemi Linux (ottimizzato per **Kubuntu 26.04 LTS**).

Il progetto utilizza esclusivamente **parametri reali e nativi supportati dal motore SPA (Simple Plugin API) di PipeWire**, offrendo un'interfaccia intuitiva per configurare il filtro FIR di ricampionamento, i clock hardware, il buffering, i client JACK, il dithering e i sink virtuali, mantenendo sincronizzati automaticamente i file di configurazione per server, client, PulseAudio e JACK.

---

## ✨ Caratteristiche Principali

* **Motore Nativo SPA & Controllo Filtro FIR (Controllo Ringing):**
  * Regolazione dinamica del livello di qualità del resampler nativo SPA (`resample.quality` da `0` a `14`, default `4`).
  * **Funzione Finestra (`resample.window`):** Scelta tra `exp` (esponenziale bilanciata), `blackman` (lobi laterali attenuati) e `kaiser` (parametrica ad alte prestazioni).
  * **Parametri Avanzati Finestra Kaiser (`resample.param.kaiser.*`):** Attivabili quando è selezionata la finestra `kaiser` (`0` = calcolo automatico di PipeWire), con controllo diretto di `transition-bandwidth` (da `0.00` a `0.50`) e `stopband-attenuation` in dB (da `0` a `200`).
  * **Frequenza di Taglio / Roll-off (`resample.cutoff`):** Controllo fine da `0.00` (automatico consigliato) a `1.00` rispetto alla frequenza di Nyquist per bilanciare estensione spettrale e riduzione del *pre/post-ringing* sui transienti.
  * **Lunghezza Filtro / Taps (`resample.n-taps`):** Impostazione manuale del numero di coefficienti del filtro FIR polifase (`0` = calcolo automatico in base alla qualità, fino a `2048`).
  * **Preset Streaming 48 kHz (Zero Ringing):** Pulsante rapido per configurare in un clic la catena `Strawberry → AGGRO.VirtualSink → BUTT` a `48000 Hz` (`resample.quality = 4`, `resample.window = "exp"`, `resample.cutoff = 0.00`, `resample.n-taps = 0`, parametri Kaiser a `0`, `channelmix.disable = true`, blocco volume attivo, upmix disattivo e `dither.method = "none"`).
* **Controllo Percorso Segnale & Minimo Intervento (Bit-Perfect):**
  * Bypass totale del resampler (`resample.disable`) quando la frequenza del flusso coincide con una di quelle abilitate nel clock master, sincronizzato automaticamente anche su `node.props.resample.disable` del Virtual Sink.
  * Bypass integrale della matrice di mixaggio canali (`channelmix.disable`) e blocco dell'upmixing stereo (`channelmix.upmix`).
  * Blocco del volume unitario su channelmix e nodi monitor (`channelmix.lock-volume` e `monitor.channel-volumes`).
* **Gestione Quarzi PLL & Frequenze di Campionamento:**
  * Selezione granulare delle frequenze supportate (`default.clock.allowed-rates`) suddivise per famiglia di oscillatore (default iniziale: `48000` Hz):
    * **Quarzo PLL 1 (Famiglia 44.1 kHz):** `44100`, `88200`, `176400`, `352800` Hz (DXD).
    * **Quarzo PLL 2 (Famiglia 48.0 kHz):** `48000`, `96000`, `192000`, `384000` Hz.
* **Controllo Dinamico Quantum, Buffer & Client JACK:**
  * Personalizzazione completa di `default.clock.quantum`, `min-quantum`, `max-quantum` e `quantum-limit` con pulsante di ripristino rapido dei valori base.
  * **Integrazione Client JACK (`jack.conf.d`):** Generazione dedicata per applicazioni JACK/pw-jack (es. **BUTT**, DAW, sintetizzatori) con allineamento automatico di `node.latency` (`quantum/rate`), priorità real-time (`rt.prio = 85`), blocco del quantum (`node.lock-quantum`), gestione autoconnessione (`jack.self-connect-mode`: `allow`, `fail-external`, `ignore-external`, `fail-all`, `ignore-all`) e anteprima in tempo reale.
* **Configurazione Avanzata del Dithering:**
  * Regole `stream.rules` dedicate per applicare algoritmi di dithering (`none`, `rectangular`, `triangular`, `triangular-hf`, `wannamaker3`, `shaped5`) in base alla profondità di bit del flusso: **16-bit** (`S16LE`), **24-bit** (`S24LE` / `S24_32LE`) e **32-bit / Float** (`S32LE` / `F32LE`).
* **⚓ AGGRO: Virtual Sink & Master Clock:**
  * Creazione, attivazione (`10-virtual-sink.conf`) e disattivazione (`10-virtual-sink.disable`) con un clic di un sink audio virtuale stereo sempre attivo (`AGGRO.VirtualSink` con `node.passive = false` e `mode = dsp`).
  * Selezione della priorità del driver (`priority.driver`, replicata anche su `priority.session`) per decidere se usare il Virtual Sink (`2000`) o la scheda audio interna (`100`) come **Master Clock** del grafo audio.
* **Diagnostica Live & Enciclopedia Tecnica Integrata:**
  * Pulsante **Verifica Grafo Live (`pw-top`)** nella scheda di gestione per acquisire uno snapshot in tempo reale (`pw-top -b -n 2`) direttamente nel riquadro inferiore.
  * Riquadro informativo dinamico condiviso che illustra nel dettaglio il funzionamento dei parametri reali di PipeWire SPA per ogni singola opzione selezionata.
* **Sincronizzazione 4 Percorsi, Backup & Rimozione Pulita:**
  * Sincronizzazione automatica tramite link simbolici per **Server**, **Client** e **PulseAudio**, più file dedicato per **JACK**.
  * Backup automatico (`.bak`), ripristino completo, rimozione pulita di tutti i file/link generati e riavvio diretto dei servizi utente (`pipewire`, `pipewire-pulse`, `wireplumber`).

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

## 🚀 Installazione e Avvio

1. **Clona il repository:**
   ```bash
   git clone https://github.com/tuo-utente/aggro-fortezza.git
   cd aggro-fortezza
   ```

2. **Avvia l'applicazione:**
   ```bash
   python3 aggro.py
   ```
   *(Non sono richiesti privilegi di `root`: il programma opera esclusivamente nelle directory utente sotto `~/.config/pipewire/`).*

---

## 📂 Struttura dei File Gestiti

Al primo avvio, **Aggro Fortezza** inizializza automaticamente la configurazione principale, il backup, i link simbolici e il Virtual Sink sotto `~/.config/pipewire/`. Il file per **JACK**, invece, non viene creato all'apertura ma viene generato su richiesta abilitando l'apposita opzione nella scheda **Clock Quantum** e salvando (oppure tramite ripristino da backup):

| Percorso | Descrizione |
| :--- | :--- |
| `pipewire.conf.d/99-aggro-fortezza.conf` | File di configurazione principale del server (`context.properties`, `stream.properties`, moduli RT e `stream.rules`), creato automaticamente al primo avvio. |
| `client.conf.d/99-aggro-fortezza.conf` | Link simbolico sincronizzato automaticamente per i client nativi PipeWire. |
| `pipewire-pulse.conf.d/99-aggro-fortezza.conf` | Link simbolico sincronizzato automaticamente per il layer di compatibilità PulseAudio. |
| `jack.conf.d/99-aggro-fortezza.conf` | Configurazione dedicata ai client JACK (`jack.properties`, `node.latency`, `node.lock-quantum`, `jack.self-connect-mode`). Viene generata solo attivando l'opzione JACK in **Clock Quantum** e salvando (o durante il ripristino dal backup). |
| `pipewire.conf.d/99-aggro-fortezza.conf.bak` | Copia di sicurezza della configurazione base, creata al primo avvio per il ripristino d'emergenza. |
| `pipewire.conf.d/10-virtual-sink.conf` | Definizione del nodo virtuale `AGGRO.VirtualSink` (`support.null-audio-sink`) quando attivo (inizializzato al primo avvio se assente). |
| `pipewire.conf.d/10-virtual-sink.disable` | File del sink virtuale rinominato quando disattivato (ignorato da PipeWire). |

---

## 🖥️ Panoramica dell'Interfaccia

L'applicazione è organizzata in **6 schede principali** più un pannello inferiore fisso di documentazione tecnica e diagnostica:

1. **SPA, Resample & Channelmix:** Configurazione del resampler nativo SPA (`quality`, `window`, `cutoff`, `n-taps`, parametri `kaiser`), opzioni di bypass bit-perfect (`resample.disable`, `channelmix.disable`, `channelmix.lock-volume`, `channelmix.upmix`) e pulsante **Applica Preset Streaming 48 kHz (Zero Ringing)**.
2. **Clock & Famiglie Rate:** Abilitazione delle frequenze native per i quarzi a 44.1 kHz e 48.0 kHz.
3. **Clock Quantum:** Impostazione dei parametri di buffering (`quantum`, `min`, `max`, `limit`) e configurazione dei client **JACK** (`jack.conf.d`).
4. **Gestione Dither:** Selezione dell'algoritmo di dithering (`dither.method`) per flussi a 16-bit (`S16LE`), 24-bit (`S24LE`/`S24_32LE`) e 32-bit/Float (`S32LE`/`F32LE`).
5. **⚓ AGGRO: Virtual Sink:** Attivazione/disattivazione del sink virtuale e scelta del Master Clock (`priority.driver`).
6. **Salvataggio & Gestione:** Scrittura sincronizzata su disco (3 link + JACK), ripristino dal backup, rimozione completa dei file, riavvio dei motori audio (`systemctl --user restart pipewire pipewire-pulse wireplumber`) e **Verifica Grafo Live (`pw-top`)**.

---

## ⚠️ Note Tecniche e Avvertenze

* **Priorità Real-Time (`rtkit`):** La configurazione imposta `nice.level = -15` e `rt.prio = 85` per il modulo `libpipewire-module-rt` e per i client JACK. Assicurati che il tuo utente sia autorizzato a richiedere priorità real-time tramite `rtkit-daemon`.
* **Parametri FIR Spinti (`quality = 14` & `cutoff` vicino a `1.0`):** L'uso di `resample.quality = 14` combinata con `resample.cutoff` elevato genera filtri FIR molto lunghi. Oltre a richiedere più risorse CPU, un taglio molto ripido a ridosso di Nyquist può aumentare il *pre/post-ringing* simmetrico sui transienti acuti; lascia `resample.cutoff = 0.00` (automatico) o riduci `resample.n-taps` / usa il preset **Streaming 48 kHz (Zero Ringing)** se preferisci una risposta all'impulso più corta.
* **Applicazione delle modifiche:** Dopo aver salvato la configurazione, clicca su **"Riavvia PipeWire, Pulse & WirePlumber"** per applicare le modifiche al server. I client **JACK** già in esecuzione (come **BUTT**) devono essere chiusi e riaperti per rileggere `jack.conf.d`.
* **Riconoscimento della porta `AGGRO.VirtualSink` in BUTT:** Qualora **BUTT** non riconosca automaticamente la porta `AGGRO`, avvialo da shell tramite il wrapper `pw-jack`:
  ```bash
  pw-jack butt
  ```
  Per una piena integrazione e stabilità con il backend PipeWire/JACK è comunque **altamente consigliata la compilazione di BUTT dai sorgenti**.

---

## 📄 Licenza

Questo progetto è distribuito sotto licenza **MIT**. Sentiti libero di modificarlo, distribuirlo e adattarlo alle tue esigenze audio.

