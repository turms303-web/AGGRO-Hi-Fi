<img width="150" height="150" alt="AGGRO-HI-FI" src="https://github.com/user-attachments/assets/a55c8258-7f20-4ce9-b246-b1afa2bb2f59" />


# ⚓ Aggro Fortezza - Audio Control Center

**Aggro Fortezza** è un pannello di controllo grafico avanzato (GUI) sviluppato in Python/Tkinter per la gestione granulare e bit-perfect del server audio **PipeWire** su sistemi Linux (ottimizzato per **Kubuntu 26.04 LTS**).

Il progetto nasce con l'obiettivo di offrire un'interfaccia intuitiva per configurare parametri complessi di ricampionamento, gestione dei clock hardware, buffering, dithering e sink virtuali senza dover modificare manualmente i file di configurazione `.conf`.

---

## ✨ Caratteristiche Principali

* **Gestione Motore di Ricampionamento (SPA & Stream):**
  * Scelta diretta tra **SoX Resampler (`soxr`)** ad altissima precisione (64-bit float, filtri FIR polifase ad altissima densità) e **Speex (`speex`)**.
  * Regolazione dinamica del livello di qualità (`resample.quality`) da `5` a `14`.
  * **Parametri Avanzati SoXr (`phase-response` & `rolloff`):**
    * **Risposta di Fase (`resample.soxr.phase-response`):** Regolazione fine da `0.0` (Fase Minima / Zero Pre-ringing, stile *Meridian / Ayre / AKM Short Delay*) a `25.0` (Fase Intermedia, stile *Chord WTA*) fino a `50.0` (Fase Lineare, stile *ESS Sabre Linear Phase*).
    * **Pendenza del Filtro (`resample.soxr.rolloff`):** Scelta tra `small` (pendenza standard *Sharp*, stile *ESS Sabre / Burr-Brown*), `medium` (transizione dolce *Slow*, stile *AKM Velvet Sound / Sony*) e `none` (banda passante piatta estesa fino a Nyquist, stile *HQPlayer sinc / Weiss*).
* **Opzioni Bit-Perfect e Minimo Intervento:**
  * Controllo rapido per abilitare/disabilitare il soft mixer ALSA (`api.alsa.soft-mixer`), il resampler, il channel mixer, l'upmixing stereo e il rimappaggio automatico dei flussi (`stream.dont-remix`).
* **Gestione Quarzi PLL & Frequenze di Campionamento:**
  * Selezione granulare delle frequenze supportate (`default.clock.allowed-rates`) suddivise per famiglia di oscillatore:
    * **Famiglia 44.1 kHz:** `44100`, `88200`, `176400`, `352800` Hz (DXD).
    * **Famiglia 48.0 kHz:** `48000`, `96000`, `192000`, `384000` Hz.
* **Controllo Dinamico Quantum & Buffer:**
  * Personalizzazione completa di `default.clock.quantum`, `min-quantum`, `max-quantum` e `quantum-limit` per bilanciare latenza e stabilità contro gli *xruns*.
* **Configurazione Avanzata del Dithering:**
  * Regole `stream.rules` dedicate per applicare algoritmi di dithering (`none`, `rectangular`, `triangular`, `triangular-hf`, `wannamaker3`, `shaped5`) in base alla profondità di bit del flusso (`16-bit`, `24-bit`, `32/64-bit`).
* **⚓ AGGRO: Virtual Sink & Master Clock:**
  * Creazione, attivazione (`10-virtual-sink.conf`) e disattivazione (`10-virtual-sink.disable`) con un clic di un sink audio virtuale stereo (`AGGRO.VirtualSink`).
  * Selezione della priorità del driver (`priority.driver`) per decidere se usare il Virtual Sink (`2000`) o la scheda audio interna (`100`) come **Master Clock** del grafo audio.
* **Enciclopedia Tecnica Integrata:**
  * Riquadro informativo dinamico che spiega nel dettaglio il funzionamento matematico e architettonico di ogni singola opzione selezionata, includendo confronti con le topologie dei principali marchi Hi-Fi.
* **Backup & Riavvio Rapido dei Servizi:**
  * Generazione automatica di file di backup (`.bak`), ripristino istantaneo e riavvio diretto dei demoni utente (`pipewire`, `pipewire-pulse`, `wireplumber`) tramite `systemd`.

---

## 🛠️ Requisiti di Sistema

* **Sistema Operativo:** Linux con **PipeWire** e **WirePlumber** (testato su Kubuntu 26.04 LTS).
* **Python:** Python 3.8 o superiore.
* **Librerie Python:** `tkinter` (solitamente inclusa nell'installazione standard o installabile tramite gestore pacchetti).
* **Librerie Audio:** `libsoxr` (per il supporto al ricampionamento SoX in PipeWire) e `rtkit` (per lo scheduling real-time).

### Installazione dipendenze su Ubuntu / Kubuntu / Debian
```bash
sudo apt update
sudo apt install python3 python3-tk pipewire wireplumber libsoxr0 rtkit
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
   python3 nome_del_tuo_script.py
   ```
   *(Non sono richiesti privilegi di `root`: il programma opera esclusivamente nella directory utente `~/.config/pipewire/pipewire.conf.d/`).*

---

## 📂 Struttura dei File Gestiti

Al primo avvio, **Aggro Fortezza** verifica e inizializza automaticamente i seguenti file nella cartella `~/.config/pipewire/pipewire.conf.d/`:

| File | Descrizione |
| :--- | :--- |
| `99-aggro-fortezza.conf` | File di configurazione principale generato dall'interfaccia (proprietà `context.properties`, `stream.properties`, moduli RT e `stream.rules`). |
| `99-aggro-fortezza.conf.bak` | Copia di sicurezza della configurazione base, utilizzabile per il ripristino d'emergenza. |
| `10-virtual-sink.conf` | Definizione del nodo virtuale `AGGRO.VirtualSink` (`support.null-audio-sink`) quando attivo. |
| `10-virtual-sink.disable` | File del sink virtuale rinominato quando disattivato (ignorato da PipeWire). |

---

## 🖥️ Panoramica dell'Interfaccia

L'applicazione è organizzata in **6 schede principali** più un pannello inferiore fisso di documentazione:

1. **SPA, Resample & Volume:** Configurazione del motore (`soxr`/`speex`), qualità (`5-14`), parametri avanzati SoXr (`phase-response` e `rolloff`), controllo soft-mixer ALSA e bypass DSP.
2. **Clock & Famiglie Rate:** Abilitazione delle frequenze native per i quarzi a 44.1 kHz e 48 kHz.
3. **Clock Quantum:** Impostazione dei valori di buffering (`quantum`, `min`, `max`, `limit`).
4. **Gestione Dither:** Selezione dell'algoritmo di dithering per flussi a 16, 24 e 32/64 bit.
5. **⚓ AGGRO: Virtual Sink:** Attivazione del sink virtuale e scelta del Master Clock (`priority.driver`).
6. **Salvataggio & Gestione:** Scrittura su disco, ripristino dal backup e riavvio dei servizi audio (`systemctl --user restart pipewire pipewire-pulse wireplumber`).

---

## ⚠️ Note Tecniche e Avvertenze

* **Priorità Real-Time (`rtkit`):** La configurazione imposta `nice.level = -15` e `rt.prio = 85` per il modulo `libpipewire-module-rt`. Assicurati che il tuo utente sia autorizzato a richiedere priorità real-time tramite `rtkit-daemon`.
* **Qualità SoXr a 14 & Rolloff `none`:** L'impostazione `resample.quality = 14` combinata con `rolloff = "none"` utilizza calcoli in virgola mobile a doppia precisione (64-bit) con filtri FIR estremamente lunghi. Su CPU datate potrebbe aumentare sensibilmente il carico durante la riproduzione di flussi ricampionati.
* **Applicazione delle modifiche:** Dopo aver cliccato su **"Salva Configurazione su File"**, è sempre necessario cliccare su **"Riavvia PipeWire, Pulse & WirePlumber"** affinché le nuove direttive vengano caricate dal server audio.

---

## 📄 Licenza

Questo progetto è distribuito sotto licenza **MIT**. Sentiti libero di modificarlo, distribuirlo e adattarlo alle tue esigenze audio.
