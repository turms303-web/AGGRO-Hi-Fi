<img width="374" height="374" alt="Logo1" src="https://github.com/user-attachments/assets/1755fb6c-cad1-4007-a321-dfb7a89bafee" />

🧬 ⚓ AGGRO DIGITAL: Fortezza Audio Control Center
================================================================================

Aggro Fortezza è un pannello di controllo grafico (GUI) sviluppato in Python/Tkinter e progettato per configurare, blindare e ottimizzare il sottosistema audio PipeWire su sistemi Linux (ottimizzato per Kubuntu 26.04 LTS) con un focus assoluto sulla riproduzione PCM Bit-Perfect e sul ricampionamento ad altissima precisione.

L'applicazione gestisce in modo automatizzato e sicuro i file di configurazione granulari in ~/.config/pipewire/pipewire.conf.d/, offrendo al contempo una guida tecnica integrata per ogni singolo parametro del motore SPA (Simple Plugin API).


✨ FUNZIONALITÀ PRINCIPALI
--------------------------------------------------------------------------------

1. 🎛️ Motore di Ricampionamento & Minimo Intervento (SPA)
   - Scelta del Resampler: Selezione immediata tra SoX Resampler (soxr) a doppia precisione (64-bit float) per la massima trasparenza spettrale, oppure Speex (speex) per sistemi a basse risorse.
   - Livello Qualità SPA: Regolazione granulare da 5 a 14 (resample.quality e channelmix.quality) per massimizzare i taps dei filtri FIR polifase e l'attenuazione della banda di arresto (>150 dB).
   - Bypass e Integrità Bit-Perfect: Controllo diretto con indicatori LED su:
     * Disabilitazione del Soft Mixer ALSA (api.alsa.soft-mixer = false) per l'accesso diretto all'hardware (DAC).
     * Bypass del resampler (resample.disable), del mixer canali (channelmix.disable) e dell'upmixing stereo (channelmix.upmix).
     * Blocco del rimappaggio automatico dei flussi (stream.dont-remix = true) per preservare la topologia nativa dei canali.

2. ⏱️ Clock & Famiglie di Frequenze (Quarzi PLL)
   - Gestione indipendente delle frequenze di campionamento (default.clock.allowed-rates) suddivise per oscillatore di riferimento:
     * Quarzo PLL 1 (Base 44.1 kHz): 44100, 88200, 176400, 352800 Hz (DXD).
     * Quarzo PLL 2 (Base 48.0 kHz): 48000, 96000, 192000, 384000 Hz.
   - Abilitazione del cambio automatico della frequenza (default.clock.auto-rate = true) per evitare conversioni intermedie.

3. 📦 Gestione Buffer, Latenza & Real-Time
   - Configurazione personalizzabile dei parametri quantum, min-quantum, max-quantum e quantum-limit per bilanciare latenza e prevenzione degli xruns.
   - Integrazione nativa del modulo Real-Time (libpipewire-module-rt / rtkit con nice.level = -15 e rt.prio = 85).

4. 🎯 Regole Dinamiche di Dithering
   - Assegnazione granulare dell'algoritmo dither.method (none, rectangular, triangular, triangular-hf, wannamaker3, shaped5) tramite stream.rules suddivise per profondità di bit:
     * 16-bit: S16LE, F16LE
     * 24-bit: S24LE, S24_32LE, F24LE
     * 32/64-bit: S32LE, F32LE, F64LE

5. ⚓ AGGRO: Virtual Sink & Master Clock
   - Gestione dedicata del nodo virtuale AGGRO.VirtualSink (support.null-audio-sink in modalità DSP con node.passive = false).
   - Attivazione/Disattivazione istantanea: Rinomina automatica tra 10-virtual-sink.conf (attivo) e 10-virtual-sink.disable (ignorato da PipeWire).
   - Selezione Master Clock (priority.driver): Possibilità di forzare il Virtual Sink come clock master del grafo audio (priority.driver = 2000) per sistemi headless/senza scheda audio attiva, oppure cedere la priorità alla scheda audio interna (priority.driver = 100).

6. 📖 Enciclopedia Tecnica Integrata & Sicurezza
   - Pannello Spiegazioni Dinamiche: Cliccando su qualsiasi opzione o scheda, un riquadro dedicato mostra una scheda tecnica approfondita sul funzionamento matematico e spettrale del parametro.
   - Backup & Ripristino: Creazione automatica di un file di sicurezza (99-aggro-fortezza.conf.bak) all'avvio e pulsante per il ripristino immediato.
   - Riavvio Servizi: Pulsante integrato per riavviare in un clic pipewire, pipewire-pulse e wireplumber tramite systemctl --user.


🛠️ REQUISITI E INSTALLAZIONE
--------------------------------------------------------------------------------

Prerequisiti:
- Sistema operativo Linux con PipeWire e WirePlumber (testato su Kubuntu 26.04 LTS).
- Python 3 con libreria grafica tkinter installata:
  sudo apt update && sudo apt install python3-tk

Avvio:
1. Clona il repository:
   git clone https://github.com/tuo-utente/aggro-fortezza.git
   cd aggro-fortezza

2. Avvia il pannello di controllo:
   python3 aggro_fortezza.py


📂 STRUTTURA DEI FILE GENERATI
--------------------------------------------------------------------------------

L'applicazione opera esclusivamente a livello utente (senza richiedere privilegi di root) nella directory ~/.config/pipewire/pipewire.conf.d/:

- 99-aggro-fortezza.conf : File principale contenente le proprietà di contesto (context.properties), di flusso (stream.properties), i moduli RT e le stream.rules.
- 99-aggro-fortezza.conf.bak : Copia di sicurezza generata automaticamente alla prima esecuzione.
- 10-virtual-sink.conf / .disable : Configurazione dell'adapter AGGRO.VirtualSink e della priorità del driver di clock.


⚠️ NOTE SULL'UTILIZZO
--------------------------------------------------------------------------------

Dopo aver salvato le modifiche tramite "Salva Configurazione su File" o aver modificato lo stato del Virtual Sink, utilizza il pulsante "Riavvia PipeWire, Pulse & WirePlumber" nella scheda Salvataggio & Gestione per rendere operative le nuove impostazioni.

___________________________________________________________________________________________________________________


<img width="1280" height="800" alt="Schermata_20261202_005619" src="https://github.com/user-attachments/assets/69df8d20-848b-4464-b1fd-d1f7ace71977" />

<img width="1280" height="800" alt="Schermata_20261202_005651" src="https://github.com/user-attachments/assets/ecd08c9f-0f1d-4b20-9023-4f41026accc2" />

<img width="1280" height="800" alt="Schermata_20261202_005716" src="https://github.com/user-attachments/assets/719a38b7-2560-4e9c-9036-a03349db291e" />

<img width="1280" height="800" alt="Schermata_20261202_005739" src="https://github.com/user-attachments/assets/97d19411-9645-4b22-bbbc-90d0a1469621" />

<img width="1280" height="800" alt="Schermata_20261202_005813" src="https://github.com/user-attachments/assets/9ef88a5d-9d9a-4632-bc9f-75c954a037b1" />

<img width="1280" height="800" alt="Schermata_20261202_005827" src="https://github.com/user-attachments/assets/c7758112-d759-4878-9142-afcbfa8c6849" />
