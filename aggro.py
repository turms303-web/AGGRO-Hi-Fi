import os
import re
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk

# Percorsi dei file di configurazione e backup
CONFIG_DIR = os.path.expanduser("~/.config/pipewire/pipewire.conf.d/")
CONFIG_PATH = os.path.join(CONFIG_DIR, "99-aggro-fortezza.conf")
BACKUP_PATH = os.path.join(CONFIG_DIR, "99-aggro-fortezza.conf.bak")

# Percorsi per ⚓ AGGRO: Virtual Sink
VIRTUAL_SINK_ACTIVE_PATH = os.path.join(CONFIG_DIR, "10-virtual-sink.conf")
VIRTUAL_SINK_DISABLED_PATH = os.path.join(CONFIG_DIR, "10-virtual-sink.disable")


def genera_contenuto_virtual_sink(priority_driver="2000"):
    return f"""context.objects = [
    {{
        factory = adapter
        args = {{
            factory.name           = support.null-audio-sink
            node.name              = "AGGRO.VirtualSink"
            node.description       = "⚓ AGGRO: Virtual Sink"
            media.class            = "Audio/Sink"
            audio.position         = [ FL FR ]

            # 1. SENZA SCHEDA AUDIO: il Virtual Sink DEVE essere il clock master attivo
            priority.driver        = {priority_driver}
            node.passive           = false

            # 2. Mantiene il DSP attivo e stabile anche in assenza di hardware
            adapter.auto-port-config = {{
                mode     = dsp
                monitor  = true
                control  = false
                position = preserve
            }}

            node.props = {{
                object.role            = "output"
                accessibility.can-mute = true
                resample.disable       = false
                priority.session       = {priority_driver}
            }}
        }}
    }}
]
"""


# Dizionario dei dettagli tecnici integrale con descrizioni esaustive originali
DETTAGLI_TECNICI = {
    "soxr": (
        "• Motore SoX Resampler (soxr):\n"
        "Implementazione software di riferimento assoluto basata sul motore libsoxr, progettata per gestire la conversione "
        "delle frequenze di campionamento PCM con un rigore matematico e spettrale di grado professionale. "
        "Capacità di calcolo: opera nativamente con elaborazione in virgola mobile a 32-bit (float) o 64-bit (double precision), "
        "sfruttando le estensioni vettoriali dell'instruction set della CPU (come SSE, AVX o Neon) per massimizzare il parallelismo "
        "aritmetico durante la convoluzione dei campioni. "
        "Filtri di aliasing e Taps: utilizza banchi di filtri FIR (Finite Impulse Response) polifase ad altissima densità, "
        "configurabili dinamicamente con decine di migliaia di taps (coefficienti di filtro, tipicamente scalati in base al "
        "fattore di conversione e al livello di qualità SPA 14). Questo garantisce una pendenza di transizione abrupt e "
        "una reiezione della banda di arresto (stopband attenuation) superiore a 150-180 dB, azzerando totalmente sia "
        "l'aliasing foldover sia la distorsione di intermodulazione (IMD). "
        "Dove, quando e perché: interviene attivamente nel server audio PipeWire ogni qualvolta un flusso multimediale "
        "possiede una frequenza di campionamento (es. 44.1 kHz da file CD o streaming) non coincidente con il clock "
        "master impostato sul server o sulla periferica hardware (es. 48 kHz o multipli), oppure quando il motore di "
        "auto-rate non può effettuare il bypass diretto. Il perché risiede nella necessità di preservare la risposta "
        "in frequenza lineare e la coerenza di fase intercanale, prevenendo il transient smearing tipico dei resampler "
        "di qualità inferiore e garantendo una trasparenza timbrica assoluta anche sotto carichi di calcolo gravosi."
    ),
    "speex": (
        "• Motore Base SPA (speex):\n"
        "Implementazione di ricampionamento nativa e leggera integrata nel framework SPA (Simple Plugin API) di PipeWire, "
        "originariamente derivata dalle librerie di elaborazione audio Speex e ottimizzata per la massima efficienza computazionale. "
        "Capacità di calcolo: progettata con un footprint di calcolo estremamente ridotto, richiede un numero di cicli di clock della CPU "
        "notevolmente inferiore rispetto a SoX Resampler. Esegue calcoli in virgola mobile o fissa a 32-bit leggeri, evitando vettorizzazioni "
        "complesse e riducendo al minimo l'impatto sul thread audio in tempo reale. "
        "Filtri di aliasing e Taps: utilizza banchi di filtri a basso numero di taps (coefficienti ridotti) e algoritmi di interpolazione "
        "semplificati. Questo comporta una reiezione della banda di arresto (stopband attenuation) limitata (generalmente nell'ordine dei 60-80 dB) "
        "e una pendenza di transizione meno ripida, introducendo potenzialmente lievi residui di aliasing spettrale, un limitato roll-off "
        "alle altissime frequenze e una minore precisione di fase rispetto a soluzioni di grado audiophile. "
        "Dove, quando e perché: interviene come opzione di default o quando viene esplicitamente selezionato nel file di configurazione per "
        "garantire massima compatibilità. Viene impiegato tipicamente su hardware datato, sistemi embedded o macchine con forti limitazioni "
        "di risorse di calcolo (CPU throttling), dove la priorità assoluta è la stabilità del sistema operativo, la prevenzione dei dropouts "
        "e il mantenimento di una latenza ridotta a scapito della trasparenza spettrale assoluta."
    ),
    "soft-mixer": (
        "• Disabilitazione Soft Mixer ALSA (api.alsa.soft-mixer & spa.api.alsa.soft-mixer):\n"
        "Parametro strutturale per la disattivazione totale del mixer software integrato nel plugin ALSA e nella Simple Plugin API di PipeWire. "
        "Capacità di calcolo e meccanismo: inibisce l'applicazione di attenuazioni o guadagni aritmetici intermedi gestiti via software "
        "sul dispositivo audio, forzando l'interfacciamento diretto (hardware direct mapping) con i driver del kernel Linux. "
        "Integrità del segnale: evitando l'intervento del soft-mixer, si impedisce il troncamento dei bit e la degradazione della gamma "
        "dinamica, garantendo il transito bit-perfect puro verso il convertitore digitale-analogico (DAC)."
    ),
    "spa.resample.disable": (
        "• Bypass del Resampler (spa.resample.disable):\n"
        "Parametro di controllo strutturale per la disattivazione totale del motore di ricampionamento all'interno della "
        "Simple Plugin API (SPA) di PipeWire. "
        "Capacità di calcolo e meccanismo: agisce monitorando in tempo reale la corrispondenza matematica tra la frequenza "
        "di campionamento del flusso sorgente (es. un file audio o un client) e il clock master configurato sulla periferica "
        "hardware o sul server. Se le frequenze coincidono, il server bypassa interamente l'allocazione e l'esecuzione "
        "dei buffer di conversione e dei cicli di convoluzione del DSP, azzerando completamente il carico computazionale "
        "associato al resampling e riducendo al minimo la latenza di attraversamento. "
        "Filtri, aliasing e integrità del segnale: escludendo l'intero stadio di interpolazione, evita l'impiego dei filtri FIR "
        "o IIR e previene qualsiasi forma di manipolazione spettrale, introducendo un errore di filtraggio pari a zero, "
        "assenza totale di distorsione armonica (THD) e conservazione millimetrica della risposta impulsiva originale. "
        "Dove, quando e perché: viene impostato nelle catene di riproduzione audio orientate alla massima fedeltà "
        "ogni volta che la sorgente sonora viene riprodotta alla sua frequenza nativa (es. 44.1 kHz su sink a 44.1 kHz o tramite "
        "la commutazione dinamica dell'auto-rate). Il perché risiede nella necessità fondamentale di garantire il transito "
        "bit-perfect puro, impedendo qualsiasi intervento software superfluo sul flusso PCM quando non è richiesta alcuna "
        "conversione di frequenza."
    ),
    "spa.channelmix.disable": (
        "• Bypass del Mixer Canali (spa.channelmix.disable):\n"
        "Parametro strutturale per la disattivazione integrale della matrice di mixaggio dei canali all'interno della "
        "Simple Plugin API (SPA) di PipeWire. "
        "Capacità di calcolo e meccanismo: interviene bloccando l'allocazione e l'esecuzione del motore di channel mixing, "
        "un sottosistema aritmetico che normalmente elabora matrici di guadagno, sommatorie e routing multicanale (es. downmix "
        "da 5.1 a stereo o upmix stereofonico). Escludendo questo modulo, il server evita qualsiasi moltiplicazione matriciale e "
        "somma ponderata dei canali in virgola mobile, riducendo i cicli di CPU e azzerando gli errori di arrotondamento numerico. "
        "Integrità del segnale e posizionamento: impedisce qualsiasi alterazione o ridistribuzione spaziale dei flussi audio, "
        "forzando un instradamento diretto, simmetrico e inalterato (es. da stereo nativo a stereo diretto). "
        "Dove, quando e perché: viene impiegato nelle configurazioni di ascolto critiche e Hi-Fi per impedire che tracce "
        "stereofoniche pure subiscano manipolazioni di canale, panning o normalizzazioni indesiderate, garantendo "
        "che la separazione dei canali (channel separation) e la geometria del soundstage rimangano rigorosamente fedeli "
        "all'incisione originale."
    ),
    "spa.channelmix.upmix": (
        "• Upmixing Canali Stereo (spa.channelmix.upmix):\n"
        "Parametro di controllo strutturale per l'espansione automatica dei flussi audio stereo su configurazioni "
        "multicanale all'interno della Simple Plugin API (SPA) di PipeWire. "
        "Capacità di calcolo e meccanismo: attiva algoritmi di decodifica matriciale e correlazione di fase "
        "in virgola mobile a 32/64-bit per estrarre e ridistribuire i componenti sonori (come il canale centrale "
        "o i surround) a partire da una sorgente stereo bidimensionale. Questo processo richiede calcoli matriciali "
        "dinamici e l'impiego di filtri di ritardo, sfasamento e cross-feed per la decorrelazione dei canali. "
        "Filtri e integrità spettrale: l'elaborazione introduce reti di filtri allpass e matrici di guadagno che, "
        "sebbene progettate per preservare il bilanciamento energetico complessivo, modificano artificialmente la "
        "correlazione di fase intercanale, introducendo potenziali fenomeni di comb filtering e alterando la focalizzazione "
        "geometrica del fronte sonoro. "
        "Dove, quando e perché: viene disattivato rigorosamente nelle catene di ascolto Hi-Fi e ad alta fedeltà "
        "per impedire l'estensione artificiale o la spazializzazione spuria su canali non previsti dall'incisione nativa, "
        "garantendo che la riproduzione stereofonica rimanga rigorosamente ancorata alla direzionalità e al soundstage "
        "originali voluti dal fonico in fase di mixaggio."
    ),
    "default.clock.allowed-rates": (
        "• Frequenze di Campionamento e Clock (default.clock.allowed-rates):\n"
        "Parametro strutturale per la definizione dell'array delle frequenze di campionamento gestite da PipeWire.\n\n"
        "1. QUARZO / PLL 1 (Base 44.1 kHz):\n"
        "   Sincronizzato sui multipli dell'oscillatore dedicato a 22.5792 MHz (o 45.1584 MHz):\n"
        "   - 44100 Hz (CD Audio)\n"
        "   - 88200 Hz (Hi-Res x2)\n"
        "   - 176400 Hz (Hi-Res x4)\n"
        "   - 352800 Hz / DXD (Hi-Res x8)\n\n"
        "2. QUARZO / PLL 2 (Base 48 kHz):\n"
        "   Sincronizzato sui multipli dell'oscillatore dedicato a 24.576 MHz (o 49.152 MHz):\n"
        "   - 48000 Hz (Video / Studio)\n"
        "   - 96000 Hz (Hi-Res x2)\n"
        "   - 192000 Hz (Hi-Res x4)\n"
        "   - 384000 Hz (Hi-Res x8)\n\n"
        "Il server adatta il clock nativo del DAC all'oscillatore di riferimento corretto "
        "in base alla traccia, evitando conversioni software intermedie e riducendo il jitter temporale."
    ),
    "default.clock.quantum": (
        "• Gestione Buffer e Quantum (default.clock.quantum):\n"
        "Parametro strutturale per il controllo della dimensione dei buffer e della granularità temporale all'interno del server audio PipeWire. "
        "Capacità di calcolo e meccanismo: regola direttamente la dimensione dei blocchi in campioni elaborati per ciclo dal thread audio in tempo reale (RT scheduling) e dai client applicativi. Definisce il period size del flusso PCM: valori ridotti (es. 64, 128 o 256 campioni) comprimono la latenza di attraversamento (round-trip latency) a pochi millisecondi, ma richiedono un'efficienza di calcolo estrema e una stabilità assoluta del kernel e dei driver per evitare interruzioni; valori ampi (es. 1024, 2048 o 8192 campioni) espandono la finestra temporale di elaborazione, offrendo un margine di sicurezza elevatissimo. "
        "Buffering, ring buffer e stabilità temporale: gestisce la capienza dei ring buffer di interconnessione tra i client, il server e i driver hardware sottostanti (es. ALSA). Un dimensionamento adeguato previene categoricamente i fenomeni di buffer underrun e overrun (xruns), stabilizzando la trasmissione dei pacchetti di dati nel dominio temporale e azzerando le micro-interruzioni del flusso sotto carichi di calcolo gravosi o in presenza di elaborazioni concorrenti. "
        "Dove, quando e perché: viene configurato nelle proprietà di timing del server per bilanciare dinamicamente la reattività del sistema e la robustezza della riproduzione. Il perché risiede nella necessità fondamentale di governare con precisione chirurgica la latenza e l'affidabilità del motore audio, adattando la finestra di buffering alle specifiche esigenze operative della catena di ascolto o di lavoro."
    ),
    "resample.quality": (
        "• Qualità del Ricampionamento (resample.quality):\n"
        "Parametro di controllo operativo per la definizione del livello di precisione e della complessità algoritmica "
        "del motore di ricampionamento (soxr o speex) all'interno di PipeWire. "
        "Capacità di calcolo e meccanismo: regola dinamicamente l'intensità di calcolo, il fattore di sovracampionamento (oversampling) "
        "e l'impiego delle risorse della CPU. Impostazioni elevate (es. valore 14 per libsoxr) attivano banchi di filtri complessi "
        "basati su calcoli in virgola mobile a doppia precisione (64-bit double), impegnando intensamente i thread di elaborazione "
        "per la convoluzione vettoriale dei campioni. "
        "Filtri, aliasing e pendenza: determina direttamente il numero di taps (coefficienti) del filtro FIR polifase, garantendo "
        "un'attenuazione della banda di arresto (stopband attenuation) superiore a 150 dB e una transizione estremamente ripida. "
        "Questo elimina completamente l'aliasing spettrale, previene il roll-off sulle alte frequenze e mantiene inalterata la coerenza di fase. "
        "Dove, quando e perché: viene configurato al massimo livello consentito nelle catene di riproduzione audio Hi-Fi ogni volta "
        "che il bypass totale del resampler non è applicabile (es. flussi con frequenze non gestite nativamente dall'hardware). "
        "Il perché risiede nella necessità di minimizzare drasticamente ogni artefatto di conversione, assicurando che il ricampionamento "
        "forzato avvenga con la massima trasparenza spettrale e matematica possibile."
    ),
    "stream.dont-remix": (
        "• Prevenzione del Rimappaggio dei Flussi (stream.dont-remix):\n"
        "Parametro strutturale booleano per l'inibizione delle regole automatiche di rimappaggio e mixaggio dei canali applicate dai gestori di sessione (session manager) sui singoli flussi in PipeWire. "
        "Capacità di calcolo e meccanismo: agisce imponendo al client o al flusso audio di mantenere rigorosamente la propria configurazione di canali nativa (es. stereo 2.0 o multicanale discreto), impedendo al gestore di sessione di applicare matrici di upmixing o downmixing per adattare il flusso al layout predefinito del dispositivo di output. "
        "Integrità del segnale e coerenza spaziale: preserva l'integrità del formato originale evitando conversioni di canale indesiderate e garantendo che i dati audio raggiungano il sink di destinazione esattamente nella forma in cui sono stati emessi dall'applicazione sorgente. "
        "Dove, quando e perché: viene configurato nelle proprietà dei flussi o dei client multimediali orientati alla massima fedeltà per impedire alterazioni spaziali e forzare il rispetto della topologia dei canali d'origine."
    ),
    "dither": (
        "• Gestione Dither (dither.method):\n"
        "Algoritmo di dithering applicato ai flussi audio per prevenire la distorsione di quantizzazione e la correlazione del rumore "
        "durante la riduzione o la manipolazione della profondità di bit. Le opzioni disponibili includono:\n"
        "- none: Nessun dither applicato (trasparenza bit-stream pura).\n"
        "- rectangular: Dither a distribuzione rettangolare, semplice ma con energia di rumore uniforme.\n"
        "- triangular: Dither triangolare (TPDF), elimina la distorsione armonica di quantizzazione rendendo il rumore di fondo completamente acorrelato.\n"
        "- triangular-hf: Dither triangolare con shape passa-alto ad alta frequenza, sposta l'energia del rumore fuori dalla banda udibile.\n"
        "- wannamaker3: Dither shaping psicoacustico di ordine superiore ottimizzato per la percezione uditiva umana.\n"
        "- shaped5: Dither ad alto ordine con shaping aggressivo per massimizzare la gamma dinamica percepita entro i limiti della risoluzione."
    ),
    "virtual-sink": (
        "• ⚓ AGGRO: Virtual Sink & Master Clock (10-virtual-sink.conf / 10-virtual-sink.disable):\n"
        "Crea un sink audio virtuale basato su adapter + support.null-audio-sink denominato AGGRO.VirtualSink.\n"
        "- Attivo (.conf): il file è leggibile da PipeWire; con node.passive = false rimane attivo e stabile.\n"
        "- Disattivato (.disable): il file viene rinominato con estensione .disable così PipeWire lo ignora.\n"
        "- Selezione Master Clock (priority.driver):\n"
        "  • Virtual Sink (priority.driver = 2000): forza AGGRO.VirtualSink come clock master attivo del grafo.\n"
        "  • Scheda Audio Interna (priority.driver = 100): abbassa la priorità del Virtual Sink lasciando che la scheda audio interna funga da clock master."
    ),
    "soxr.phase-response": (
        "• Risposta di Fase SoXr (resample.soxr.phase-response):\n"
        "Parametro continuo (da 0.0 a 100.0) che controlla la simmetria temporale dei filtri FIR del ricampionatore libsoxr, "
        "bilanciando il rapporto tra pre-ringing (eco prima del transiente) e post-ringing (coda dopo il transiente).\n"
        "- 0.0 — Fase Minima (es. Meridian Apodizing / Ayre Listen / AKM 'Short Delay'):\n"
        "  Azzera completamente il pre-ringing (innaturale in acustica, dove un suono non può precedere l'impatto). "
        "Tutta l'energia viene spostata nel post-ringing, restituendo attacchi percussivi e transienti più naturali e scolpiti, "
        "al prezzo di una lieve rotazione di fase alle altissime frequenze.\n"
        "- 25.0 — Fase Intermedia (es. Chord WTA / Filtri Ibridi):\n"
        "  Compromesso psicoacustico che riduce al minimo il pre-ringing preservando un'elevata coerenza di fase nella banda udibile.\n"
        "- 50.0 — Fase Lineare (es. ESS Sabre 'Linear Phase' / Standard Studio):\n"
        "  Simmetria temporale perfetta (pre-ringing e post-ringing identici) e zero rotazione di fase su tutto lo spettro. "
        "Massimizza la precisione dell'immagine stereo e la fedeltà timbrica strumentale, ma può ammorbidire leggermente i transienti rapidi."
    ),
    "soxr.rolloff": (
        "• Pendenza del Filtro / Rolloff SoXr (resample.soxr.rolloff):\n"
        "Definisce la ripidezza della banda di transizione del filtro antialiasing in prossimità della frequenza di Nyquist "
        "(es. 22.05 kHz per tracce CD) e l'ampiezza dell'ondulazione (ripple) in banda passante:\n"
        "- small — Pendenza Standard / Sharp (< 0.01 dB ripple):\n"
        "  Analogo ai filtri 'Sharp Roll-off' dei DAC ESS Sabre e Burr-Brown. Mantiene la risposta piatta fino a ridosso "
        "della soglia di Nyquist tagliando bruscamente subito dopo; massimizza la reiezione dell'aliasing.\n"
        "- medium — Pendenza Morbida / Slow (< 0.1 dB ripple):\n"
        "  Analogo ai filtri 'Slow Roll-off' o 'Natural' di AKM (Velvet Sound) e Sony. Inizia un'attenuazione dolce già verso i 18-20 kHz "
        "per accorciare la risposta all'impulso (minor ringing temporale), offrendo una resa percepita come più analogica e rilassata.\n"
        "- none — Banda Piatta Estesa (Brickwall Estremo):\n"
        "  Analogo agli oversampler digitali di riferimento (HQPlayer sinc / Weiss). Spinge la linearità fino all'ultimo Hertz utile "
        "prima di Nyquist impiegando filtri FIR lunghissimi per evitare qualsiasi perdita sulle armoniche superiori."
    ),
}

def genera_contenuto_default():
    return """# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE INTEGRALE (SENZA LOOPBACK) ---
# Ottimizzato per: Kubuntu 26.04 LTS | Focus: PCM Puro & SPA 14 + SoXr

context.properties = {
    # 1. TIMING E BUFFERING
    default.allowed-formats      = [ "S16LE", "S32LE", "S24LE", "F32LE", "F64LE" ]
    default.clock.rate           = 48000
    default.clock.allowed-rates  = [ 48000 ]
    default.clock.auto-rate      = false
    default.clock.quantum        = 1024
    default.clock.min-quantum    = 1024
    default.clock.max-quantum    = 4096
    default.clock.quantum-limit  = 8192
    settings.check-quantum       = true
    settings.check-rate          = true

    # 2. [LUCCHETTO SPA] QUALITÀ GLOBALE
    node.autoconnect             = true

    # --- 🏗️ SEZIONE DEDICATA: DEFAULT SYSTEM PROPERTIES ---
    spa.resample.method          = "soxr"
    spa.resample.quality         = 14
    spa.channelmix.quality       = 10
    spa.channelmix.lock-volumes  = true
    spa.channelmix.normalize     = false
    spa.channelmix.mix-lfe       = false
    spa.channelmix.stereo-widen  = false
    spa.channelmix.lfe-cutoff    = false
    spa.channelmix.fc-cutoff     = false
    spa.monitor.channel-volumes  = false
    spa.resample.disable         = false
    spa.channelmix.disable       = true
    spa.channelmix.upmix         = false
    spa.stream.dont-remix        = true
    spa.api.alsa.soft-mixer      = false
    spa.device.profile-set       = "analog-stereo"

    spa.resample.soxr.phase-response = 0.0
    spa.resample.soxr.rolloff        = "small"
}

stream.properties = {
    resample.method              = "soxr"
    resample.quality             = 14
    channelmix.quality           = 10
    channelmix.lock-volumes      = true
    channelmix.normalize         = false
    channelmix.mix-lfe           = false
    channelmix.stereo-widen      = false
    channelmix.lfe-cutoff        = false
    channelmix.fc-cutoff         = false
    monitor.channel-volumes      = false
    resample.disable             = false
    channelmix.disable           = true
    channelmix.upmix             = false
    stream.dont-remix            = true
    api.alsa.soft-mixer          = false
    device.profile-set           = "analog-stereo"

    resample.soxr.phase-response = 0.0
    resample.soxr.rolloff        = "small"
}

context.modules = [
    { name = libpipewire-module-rt args = { nice.level = -15 rt.prio = 85 } }
]

# --- 🎯 REGOLE DI STREAM: DITHER OTTIMIZZATO PER FLUSSI PROCESSATI ---
stream.rules = [
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "S16LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "F16LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "S24LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "S24_32LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "F24LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "S32LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "F32LE" } ]
        actions = { update-props = { dither.method = "none" } }
    },
    {
        matches = [ { media.class = "Audio/Stream" audio.format = "F64LE" } ]
        actions = { update-props = { dither.method = "none" } }
    }
]

"""


def inizializza_ambiente():
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        contenuto_base = genera_contenuto_default()
        if not os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "w") as f:
                f.write(contenuto_base)
        if not os.path.exists(BACKUP_PATH):
            with open(BACKUP_PATH, "w") as f:
                f.write(contenuto_base)
        if not os.path.exists(VIRTUAL_SINK_ACTIVE_PATH) and not os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
            with open(VIRTUAL_SINK_ACTIVE_PATH, "w") as f:
                f.write(genera_contenuto_virtual_sink("2000"))
    except Exception as e:
        messagebox.showerror("Errore Critico", f"Impossibile inizializzare file e directory:\n{e}")


def is_virtual_sink_active():
    return os.path.exists(VIRTUAL_SINK_ACTIVE_PATH)


def rileva_master_clock_iniziale():
    percorso = None
    if os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
        percorso = VIRTUAL_SINK_ACTIVE_PATH
    elif os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
        percorso = VIRTUAL_SINK_DISABLED_PATH

    if percorso:
        try:
            with open(percorso, "r") as f:
                contenuto = f.read()
            match = re.search(r"priority\.driver\s*=\s*(\d+)", contenuto)
            if match and int(match.group(1)) < 1000:
                return "internal_card"
        except Exception:
            pass
    return "virtual_sink"


def get_priority_driver_value():
    return "2000" if master_clock_var.get() == "virtual_sink" else "100"


def assicura_parametri_virtual_sink(contenuto, priority_driver):
    testo = contenuto
    if re.search(r"priority\.driver\s*=\s*\d+", testo):
        testo = re.sub(
            r"priority\.driver\s*=\s*\d+",
            f"priority.driver        = {priority_driver}",
            testo,
        )
    else:
        testo = testo.replace(
            "audio.position         = [ FL FR ]",
            f"audio.position         = [ FL FR ]\n\n            # 1. SENZA SCHEDA AUDIO: il Virtual Sink DEVE essere il clock master attivo\n            priority.driver        = {priority_driver}\n            node.passive           = false",
        )

    if re.search(r"priority\.session\s*=\s*\d+", testo):
        testo = re.sub(
            r"priority\.session\s*=\s*\d+",
            f"priority.session       = {priority_driver}",
            testo,
        )
    else:
        testo = testo.replace(
            "resample.disable       = false",
            f"resample.disable       = false\n                priority.session       = {priority_driver}",
        )

    if re.search(r"node\.passive\s*=\s*(true|false)", testo):

        testo = re.sub(
            r"node\.passive\s*=\s*(true|false)",
            "node.passive           = false",
            testo,
        )
    else:
        testo = re.sub(
            r"(priority\.driver\s*=\s*\d+)",
            r"\1\n            node.passive           = false",
            testo,
        )
    return testo


def salva_file_virtual_sink(percorso_destinazione):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    prio_val = get_priority_driver_value()
    if os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
        with open(VIRTUAL_SINK_ACTIVE_PATH, "r") as f:
            contenuto = f.read()
    elif os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
        with open(VIRTUAL_SINK_DISABLED_PATH, "r") as f:
            contenuto = f.read()
    else:
        contenuto = genera_contenuto_virtual_sink(prio_val)

    contenuto = assicura_parametri_virtual_sink(contenuto, prio_val)
    with open(percorso_destinazione, "w") as f:
        f.write(contenuto)


def applica_master_clock_virtual_sink():
    try:
        if is_virtual_sink_active():
            salva_file_virtual_sink(VIRTUAL_SINK_ACTIVE_PATH)
        else:
            salva_file_virtual_sink(VIRTUAL_SINK_DISABLED_PATH)
        aggiorna_stato_virtual_sink_ui()
    except Exception as e:
        messagebox.showerror("Errore Master Clock", f"Impossibile aggiornare il Master Clock:\n{e}")


def imposta_stato_virtual_sink(attivo, mostra_avviso=True):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if attivo:
            if os.path.exists(VIRTUAL_SINK_DISABLED_PATH) and not os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
                os.rename(VIRTUAL_SINK_DISABLED_PATH, VIRTUAL_SINK_ACTIVE_PATH)
            salva_file_virtual_sink(VIRTUAL_SINK_ACTIVE_PATH)
            if os.path.exists(VIRTUAL_SINK_DISABLED_PATH) and os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
                os.remove(VIRTUAL_SINK_DISABLED_PATH)
            var_vs_active.set(True)
            aggiorna_stato_virtual_sink_ui()
            if mostra_avviso:
                messagebox.showinfo("Virtual Sink Attivo", f"File attivato:\n{VIRTUAL_SINK_ACTIVE_PATH}")
        else:
            if os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
                salva_file_virtual_sink(VIRTUAL_SINK_ACTIVE_PATH)
                if os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
                    os.remove(VIRTUAL_SINK_DISABLED_PATH)
                os.rename(VIRTUAL_SINK_ACTIVE_PATH, VIRTUAL_SINK_DISABLED_PATH)
            elif os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
                salva_file_virtual_sink(VIRTUAL_SINK_DISABLED_PATH)
            else:
                salva_file_virtual_sink(VIRTUAL_SINK_DISABLED_PATH)
            var_vs_active.set(False)
            aggiorna_stato_virtual_sink_ui()
            if mostra_avviso:
                messagebox.showinfo("Virtual Sink Disattivato", f"File disattivato:\n{VIRTUAL_SINK_DISABLED_PATH}")
    except Exception as e:
        messagebox.showerror("Errore Virtual Sink", f"Impossibile aggiornare lo stato del Virtual Sink:\n{e}")


def ripristina_da_backup():
    try:
        if os.path.exists(BACKUP_PATH):
            with open(BACKUP_PATH, "r") as f:
                contenuto_backup = f.read()
            with open(CONFIG_PATH, "w") as f:
                f.write(contenuto_backup)
            messagebox.showinfo("Ripristino", "File reinstallato correttamente dal backup di sicurezza!")
        else:
            contenuto_base = genera_contenuto_default()
            with open(CONFIG_PATH, "w") as f:
                f.write(contenuto_base)
            messagebox.showwarning("Avviso", "Backup non trovato. Rigenerato il file di base.")
    except Exception as e:
        messagebox.showerror("Errore", f"Impossibile ripristinare il file:\n{e}")


def scrivi_configurazione():
    try:
        selected_resample = resample_var.get()
        selected_quality = quality_spin.get() or "14"
        channelmix_quality = min(int(selected_quality), 10)

        rates = []
        if var_44100.get():
            rates.append("44100")
        if var_88200.get():
            rates.append("88200")
        if var_176400.get():
            rates.append("176400")
        if var_352800.get():
            rates.append("352800")
        if var_48000.get():
            rates.append("48000")
        if var_96000.get():
            rates.append("96000")
        if var_192000.get():
            rates.append("192000")
        if var_384000.get():
            rates.append("384000")

        if not rates:
            rates = ["48000"]

        rates_str = ", ".join(rates)
        auto_rate_val = "true" if len(rates) > 1 else "false"
        base_rate = rates[0]

        q_val = ent_quantum.get() or "1024"
        min_q = ent_min_quantum.get() or "1024"
        max_q = ent_max_quantum.get() or "4096"
        limit_q = ent_limit_quantum.get() or "8192"

        res_dis = "false" if var_res_active.get() else "true"
        mix_dis = "false" if var_mix_active.get() else "true"
        upmix_val = "true" if var_upmix_active.get() else "false"
        dont_remix_val = "true" if var_dont_remix_active.get() else "false"
        soft_mixer_val = "true" if var_sys_vol_active.get() else "false"
        monitor_vol_val = "true" if var_sys_vol_active.get() else "false"

        # Valori dither per bit mode
        d16 = dither_16_var.get()
        d24 = dither_24_var.get()
        d32 = dither_32_var.get()

        # Parametri avanzati SoXr
        soxr_phase = soxr_phase_spin.get().strip() or "0.0"
        if "." not in soxr_phase:
            soxr_phase = f"{soxr_phase}.0"
        soxr_rolloff = soxr_rolloff_var.get() or "small"

        config_content = f"""# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE INTEGRALE (SENZA LOOPBACK) ---
# Ottimizzato per: Kubuntu 26.04 LTS | Focus: PCM Puro & SPA 14 + SoXr

context.properties = {{
    # 1. TIMING E BUFFERING
    default.allowed-formats      = [ "S16LE", "S32LE", "S24LE", "F32LE", "F64LE" ]
    default.clock.rate           = {base_rate}
    default.clock.allowed-rates  = [ {rates_str} ]
    default.clock.auto-rate      = {auto_rate_val}
    default.clock.quantum        = {q_val}
    default.clock.min-quantum    = {min_q}
    default.clock.max-quantum    = {max_q}
    default.clock.quantum-limit  = {limit_q}
    settings.check-quantum       = true
    settings.check-rate          = true

    # 2. [LUCCHETTO SPA] QUALITÀ GLOBALE
    node.autoconnect             = true

    # --- 🏗️ SEZIONE DEDICATA: DEFAULT SYSTEM PROPERTIES ---
    spa.resample.method          = "{selected_resample}"
    spa.resample.quality         = {selected_quality}
    spa.channelmix.quality       = {channelmix_quality}
    spa.channelmix.lock-volumes  = true
    spa.channelmix.normalize     = false
    spa.channelmix.mix-lfe       = false
    spa.channelmix.stereo-widen  = false
    spa.channelmix.lfe-cutoff    = false
    spa.channelmix.fc-cutoff     = false
    spa.monitor.channel-volumes  = {monitor_vol_val}
    spa.resample.disable         = {res_dis}
    spa.channelmix.disable       = {mix_dis}
    spa.channelmix.upmix         = {upmix_val}
    spa.stream.dont-remix        = {dont_remix_val}
    spa.api.alsa.soft-mixer      = {soft_mixer_val}
    spa.device.profile-set       = "analog-stereo"

    spa.resample.soxr.phase-response = {soxr_phase}
    spa.resample.soxr.rolloff        = "{soxr_rolloff}"
}}

stream.properties = {{
    resample.method              = "{selected_resample}"
    resample.quality             = {selected_quality}
    channelmix.quality           = {channelmix_quality}
    channelmix.lock-volumes      = true
    channelmix.normalize         = false
    channelmix.mix-lfe           = false
    channelmix.stereo-widen      = false
    channelmix.lfe-cutoff        = false
    channelmix.fc-cutoff         = false
    monitor.channel-volumes      = {monitor_vol_val}
    resample.disable             = {res_dis}
    channelmix.disable           = {mix_dis}
    channelmix.upmix             = {upmix_val}
    stream.dont-remix            = {dont_remix_val}
    api.alsa.soft-mixer          = {soft_mixer_val}
    device.profile-set           = "analog-stereo"

    resample.soxr.phase-response = {soxr_phase}
    resample.soxr.rolloff        = "{soxr_rolloff}"
}}

context.modules = [
    {{ name = libpipewire-module-rt args = {{ nice.level = -15 rt.prio = 85 }} }}
]

# --- 🎯 REGOLE DI STREAM: DITHER OTTIMIZZATO PER FLUSSI PROCESSATI ---
stream.rules = [
    # --- FORMATI A 16-BIT ---
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "S16LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d16}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "F16LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d16}" }} }}
    }},

    # --- FORMATI A 24-BIT ---
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "S24LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d24}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "S24_32LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d24}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "F24LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d24}" }} }}
    }},

    # --- FORMATI A 32-BIT E 64-BIT ---
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "S32LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d32}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "F32LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d32}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Stream" audio.format = "F64LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d32}" }} }}
    }}
]

"""
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w") as f:
            f.write(config_content)
        messagebox.showinfo("Successo", f"File salvato correttamente in:\n{CONFIG_PATH}")
    except Exception as e:
        messagebox.showerror("Errore", f"Impossibile scrivere il file:\n{e}")


def riavvia_motori_audio():
    try:
        subprocess.run(
            ["systemctl", "--user", "restart", "pipewire", "pipewire-pulse", "wireplumber"],
            check=True,
        )
        messagebox.showinfo("Successo", "Motori audio riavviati con successo!")
    except subprocess.CalledProcessError as e:
        messagebox.showerror("Errore", f"Impossibile riavviare i servizi audio:\n{e}")


def reset_quantum():
    ent_quantum.delete(0, tk.END)
    ent_quantum.insert(0, "1024")
    ent_min_quantum.delete(0, tk.END)
    ent_min_quantum.insert(0, "1024")
    ent_max_quantum.delete(0, tk.END)
    ent_max_quantum.insert(0, "4096")
    ent_limit_quantum.delete(0, tk.END)
    ent_limit_quantum.insert(0, "8192")


def aggiorna_testo_spiegazione(chiave):
    txt_exp.config(state="normal")
    txt_exp.delete("1.0", tk.END)
    txt_exp.insert("1.0", DETTAGLI_TECNICI.get(chiave, "Seleziona un'opzione per visualizzare i dettagli tecnici."))
    txt_exp.config(state="disabled")


def aggiorna_stato_virtual_sink_ui():
    attivo = is_virtual_sink_active()
    var_vs_active.set(attivo)
    canvas_vs.itemconfig(led_vs, fill="#00FF00" if attivo else "#555555")
    if attivo:
        lbl_vs_path.config(text=f"File attivo: {VIRTUAL_SINK_ACTIVE_PATH}", fg="#007700")
    else:
        lbl_vs_path.config(text=f"File disattivato: {VIRTUAL_SINK_DISABLED_PATH}", fg="#666666")

    if master_clock_var.get() == "virtual_sink":
        canvas_mc_vs.itemconfig(led_mc_vs, fill="#00FF00")
        canvas_mc_hw.itemconfig(led_mc_hw, fill="#555555")
    else:
        canvas_mc_vs.itemconfig(led_mc_vs, fill="#555555")
        canvas_mc_hw.itemconfig(led_mc_hw, fill="#00FF00")

    prio_val = get_priority_driver_value()
    lbl_vs_params.config(
        text=f'node.description = "⚓ AGGRO: Virtual Sink"   |   priority.driver = {prio_val}   |   node.passive = false'
    )


def aggiorna_led_stato():
    if resample_var.get() == "soxr":
        canvas_soxr.itemconfig(led_soxr, fill="#00FF00")
        canvas_speex.itemconfig(led_speex, fill="#555555")
        soxr_phase_spin.config(state="normal")
        soxr_rolloff_cb.config(state="readonly")
    else:
        canvas_soxr.itemconfig(led_soxr, fill="#555555")
        canvas_speex.itemconfig(led_speex, fill="#00FF00")
        soxr_phase_spin.config(state="disabled")
        soxr_rolloff_cb.config(state="disabled")

    canvas_vol.itemconfig(led_vol, fill="#00FF00" if var_sys_vol_active.get() else "#555555")
    canvas_res.itemconfig(led_res, fill="#00FF00" if var_res_active.get() else "#555555")
    canvas_mix.itemconfig(led_mix, fill="#00FF00" if var_mix_active.get() else "#555555")
    canvas_up.itemconfig(led_up, fill="#00FF00" if var_upmix_active.get() else "#555555")
    canvas_dont_remix.itemconfig(led_dont_remix, fill="#00FF00" if var_dont_remix_active.get() else "#555555")

    canvas_44100.itemconfig(led_44100, fill="#00FF00" if var_44100.get() else "#555555")
    canvas_88200.itemconfig(led_88200, fill="#00FF00" if var_88200.get() else "#555555")
    canvas_176400.itemconfig(led_176400, fill="#00FF00" if var_176400.get() else "#555555")
    canvas_352800.itemconfig(led_352800, fill="#00FF00" if var_352800.get() else "#555555")

    canvas_48000.itemconfig(led_48000, fill="#00FF00" if var_48000.get() else "#555555")
    canvas_96000.itemconfig(led_96000, fill="#00FF00" if var_96000.get() else "#555555")
    canvas_192000.itemconfig(led_192000, fill="#00FF00" if var_192000.get() else "#555555")
    canvas_384000.itemconfig(led_384000, fill="#00FF00" if var_384000.get() else "#555555")

    aggiorna_stato_virtual_sink_ui()


def crea_riga_con_led(parent, text, var, command_callback, chiave_tech):
    f = ttk.Frame(parent)
    f.pack(anchor="w", padx=10, pady=2)

    cv = tk.Canvas(f, width=14, height=14, highlightthickness=0)
    cv.pack(side="left", padx=(0, 5))
    led = cv.create_oval(2, 2, 12, 12, fill="#555555", outline="#333333")

    def on_click():
        aggiorna_led_stato()
        if chiave_tech:
            aggiorna_testo_spiegazione(chiave_tech)
        if command_callback:
            command_callback()

    chk = ttk.Checkbutton(f, text=text, variable=var, command=on_click)
    chk.pack(side="left")
    return cv, led


# Inizializzazione automatica all'avvio
inizializza_ambiente()

# Configurazione GUI principale
root = tk.Tk()
root.title("Aggro Fortezza - Audio Control Center Avanzato")
root.geometry("1280x760")
root.resizable(False, False)

style = ttk.Style()
style.theme_use("clam")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=10, pady=10)

# --- TAB 1: SPA, RESAMPLE & VOLUME ---
tab_spa = ttk.Frame(notebook)
notebook.add(tab_spa, text="SPA, Resample & Volume")

lbl_spa_desc = tk.Label(tab_spa, text="Gestione motori di ricampionamento, opzioni di minimo intervento e volume digitale", font=("Arial", 10, "bold"))
lbl_spa_desc.pack(anchor="w", padx=10, pady=5)

frame_engine = ttk.LabelFrame(tab_spa, text="Motore di Ricampionamento & Qualità (resample.method & resample.quality)")
frame_engine.pack(fill="x", padx=10, pady=5)

resample_var = tk.StringVar(value="soxr")

f_soxr = ttk.Frame(frame_engine)
f_soxr.pack(anchor="w", padx=10, pady=2)
canvas_soxr = tk.Canvas(f_soxr, width=14, height=14, highlightthickness=0)
canvas_soxr.pack(side="left", padx=(0, 5))
led_soxr = canvas_soxr.create_oval(2, 2, 12, 12, fill="#00FF00", outline="#333333")
rb_soxr = ttk.Radiobutton(f_soxr, text="SoX Resampler (soxr) - Massima qualità e trasparenza", variable=resample_var, value="soxr", command=lambda: [aggiorna_led_stato(), aggiorna_testo_spiegazione("soxr")])
rb_soxr.pack(side="left")

f_speex = ttk.Frame(frame_engine)
f_speex.pack(anchor="w", padx=10, pady=2)
canvas_speex = tk.Canvas(f_speex, width=14, height=14, highlightthickness=0)
canvas_speex.pack(side="left", padx=(0, 5))
led_speex = canvas_speex.create_oval(2, 2, 12, 12, fill="#555555", outline="#333333")
rb_speex = ttk.Radiobutton(f_speex, text="Base SPA (speex) - Motore nativo leggero", variable=resample_var, value="speex", command=lambda: [aggiorna_led_stato(), aggiorna_testo_spiegazione("speex")])
rb_speex.pack(side="left")

frame_quality_sub = ttk.Frame(frame_engine)
frame_quality_sub.pack(fill="x", padx=10, pady=5)
lbl_quality = ttk.Label(frame_quality_sub, text="Livello Qualità (resample.quality, da 5 a 14):")
lbl_quality.pack(side="left", padx=5)

quality_spin = ttk.Spinbox(frame_quality_sub, from_=5, to=14, width=5)
quality_spin.set(14)
quality_spin.pack(side="left", padx=5)
quality_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.quality"))

frame_soxr_adv = ttk.LabelFrame(tab_spa, text="Parametri Avanzati SoXr (phase-response & rolloff)")
frame_soxr_adv.pack(fill="x", padx=10, pady=5)

f_soxr_phase = ttk.Frame(frame_soxr_adv)
f_soxr_phase.pack(fill="x", padx=10, pady=3)
lbl_soxr_phase = ttk.Label(f_soxr_phase, text="Risposta di Fase (0.0 = Minima | 25.0 = Intermedia | 50.0 = Lineare):")
lbl_soxr_phase.pack(side="left", padx=5)

soxr_phase_spin = ttk.Spinbox(
    f_soxr_phase,
    from_=0.0,
    to=100.0,
    increment=5.0,
    format="%.1f",
    width=6,
    command=lambda: aggiorna_testo_spiegazione("soxr.phase-response"),
)
soxr_phase_spin.set("0.0")
soxr_phase_spin.pack(side="left", padx=5)
soxr_phase_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("soxr.phase-response"))

f_soxr_rolloff = ttk.Frame(frame_soxr_adv)
f_soxr_rolloff.pack(fill="x", padx=10, pady=3)
lbl_soxr_rolloff = ttk.Label(f_soxr_rolloff, text="Pendenza Filtro / Rolloff (small = Sharp | medium = Slow | none = Brickwall):")
lbl_soxr_rolloff.pack(side="left", padx=5)

soxr_rolloff_choices = ["small", "medium", "none"]
soxr_rolloff_var = tk.StringVar(value="small")
soxr_rolloff_cb = ttk.Combobox(
    f_soxr_rolloff,
    textvariable=soxr_rolloff_var,
    values=soxr_rolloff_choices,
    state="readonly",
    width=12,
)
soxr_rolloff_cb.pack(side="left", padx=5)
soxr_rolloff_cb.bind("<<ComboboxSelected>>", lambda e: aggiorna_testo_spiegazione("soxr.rolloff"))
soxr_rolloff_cb.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("soxr.rolloff"))

frame_vol = ttk.LabelFrame(tab_spa, text="Controllo Soft Mixer e Volume di Sistema")
frame_vol.pack(fill="x", padx=10, pady=5)

var_sys_vol_active = tk.BooleanVar(value=False)  # False per default (disabilitato)
canvas_vol, led_vol = crea_riga_con_led(frame_vol, "Abilita Soft Mixer ALSA e Volume (spa.api.alsa.soft-mixer & api.alsa.soft-mixer = true)", var_sys_vol_active, None, "soft-mixer")

frame_min_int = ttk.LabelFrame(tab_spa, text="Opzioni per Minimo Intervento (Bypass / Bit-Perfect)")
frame_min_int.pack(fill="x", padx=10, pady=5)

var_res_active = tk.BooleanVar(value=True)
var_mix_active = tk.BooleanVar(value=False)
var_upmix_active = tk.BooleanVar(value=False)
var_dont_remix_active = tk.BooleanVar(value=True)

canvas_res, led_res = crea_riga_con_led(frame_min_int, "Resampler attivo (Esegue conversione se i clock differiscono)", var_res_active, None, "spa.resample.disable")
canvas_mix, led_mix = crea_riga_con_led(frame_min_int, "Mixer Canali attivo (Abilita elaborazione matrice canali)", var_mix_active, None, "spa.channelmix.disable")
canvas_up, led_up = crea_riga_con_led(frame_min_int, "Upmixing Stereo attivo (Espande l'audio su più canali)", var_upmix_active, None, "spa.channelmix.upmix")
canvas_dont_remix, led_dont_remix = crea_riga_con_led(frame_min_int, "Prevenzione Rimappaggio Flussi attiva (Forza canali nativi)", var_dont_remix_active, None, "stream.dont-remix")

# --- TAB 2: CLOCK & FAMIGLIE RATES ---
tab_clock = ttk.Frame(notebook)
notebook.add(tab_clock, text="Clock & Famiglie Rate")

lbl_clock_desc = tk.Label(tab_clock, text="Selezione delle frequenze di campionamento PCM collegate ai quarzi PLL del DAC", font=("Arial", 10, "bold"))
lbl_clock_desc.pack(anchor="w", padx=10, pady=5)

frame_families = ttk.Frame(tab_clock)
frame_families.pack(fill="x", padx=10, pady=5)

f_44 = ttk.LabelFrame(frame_families, text="Quarzo PLL 1: Famiglia 44.1 kHz (CD, HD & DXD)")
f_44.pack(side="left", fill="both", expand=True, padx=5)

var_44100 = tk.BooleanVar(value=False)
var_88200 = tk.BooleanVar(value=False)
var_176400 = tk.BooleanVar(value=False)
var_352800 = tk.BooleanVar(value=False)

canvas_44100, led_44100 = crea_riga_con_led(f_44, "44100 Hz (Nativo CD)", var_44100, None, "default.clock.allowed-rates")
canvas_88200, led_88200 = crea_riga_con_led(f_44, "88200 Hz (x2)", var_88200, None, "default.clock.allowed-rates")
canvas_176400, led_176400 = crea_riga_con_led(f_44, "176400 Hz (x4)", var_176400, None, "default.clock.allowed-rates")
canvas_352800, led_352800 = crea_riga_con_led(f_44, "352800 Hz / DXD (x8)", var_352800, None, "default.clock.allowed-rates")

f_48 = ttk.LabelFrame(frame_families, text="Quarzo PLL 2: Famiglia 48.0 kHz (Video, Studio & Pro)")
f_48.pack(side="right", fill="both", expand=True, padx=5)

var_48000 = tk.BooleanVar(value=True)
var_96000 = tk.BooleanVar(value=False)
var_192000 = tk.BooleanVar(value=False)
var_384000 = tk.BooleanVar(value=False)

canvas_48000, led_48000 = crea_riga_con_led(f_48, "48000 Hz (Nativo Video/Studio)", var_48000, None, "default.clock.allowed-rates")
canvas_96000, led_96000 = crea_riga_con_led(f_48, "96000 Hz (x2)", var_96000, None, "default.clock.allowed-rates")
canvas_192000, led_192000 = crea_riga_con_led(f_48, "192000 Hz (x4)", var_192000, None, "default.clock.allowed-rates")
canvas_384000, led_384000 = crea_riga_con_led(f_48, "384000 Hz (x8)", var_384000, None, "default.clock.allowed-rates")

# --- TAB 3: QUANTUM & BUFFER ---
tab_quantum = ttk.Frame(notebook)
notebook.add(tab_quantum, text="Clock Quantum")

lbl_q_desc = tk.Label(tab_quantum, text="Gestione dinamica dei buffer e latenza personalizzabile", font=("Arial", 10, "bold"))
lbl_q_desc.pack(anchor="w", padx=10, pady=5)

frame_q_inputs = ttk.LabelFrame(tab_quantum, text="Parametri Quantum personalizzabili")
frame_q_inputs.pack(fill="x", padx=10, pady=5)


def create_row(parent, label_text, default_val):
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=5, pady=3)
    lbl = ttk.Label(f, text=label_text, width=30)
    lbl.pack(side="left", padx=5)
    ent = ttk.Entry(f, width=15)
    ent.insert(0, default_val)
    ent.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("default.clock.quantum"))
    ent.pack(side="left", padx=5)
    return ent


ent_quantum = create_row(frame_q_inputs, "default.clock.quantum:", "1024")
ent_min_quantum = create_row(frame_q_inputs, "default.clock.min-quantum:", "1024")
ent_max_quantum = create_row(frame_q_inputs, "default.clock.max-quantum:", "4096")
ent_limit_quantum = create_row(frame_q_inputs, "default.clock.quantum-limit:", "8192")

btn_reset_q = ttk.Button(frame_q_inputs, text="Ripristina Valori Base Quantum", command=reset_quantum)
btn_reset_q.pack(anchor="e", padx=10, pady=5)

# --- TAB 4: GESTIONE DITHER ---
tab_dither = ttk.Frame(notebook)
notebook.add(tab_dither, text="Gestione Dither")

lbl_dither_desc = tk.Label(tab_dither, text="Configurazione dei metodi di dithering PipeWire per modalità bit (dither.method)", font=("Arial", 10, "bold"))
lbl_dither_desc.pack(anchor="w", padx=10, pady=5)

frame_dither_opts = ttk.LabelFrame(tab_dither, text="Selezioni Metodo Dither per Profondità di Bit")
frame_dither_opts.pack(fill="x", padx=10, pady=5)

dither_choices = ["none", "rectangular", "triangular", "triangular-hf", "wannamaker3", "shaped5"]


def create_dither_selector(parent, label_text, default_val):
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=5, pady=5)
    lbl = ttk.Label(f, text=label_text, width=30)
    lbl.pack(side="left", padx=5)
    var = tk.StringVar(value=default_val)
    cb = ttk.Combobox(f, textvariable=var, values=dither_choices, state="readonly", width=20)
    cb.pack(side="left", padx=5)
    cb.bind("<<ComboboxSelected>>", lambda e: aggiorna_testo_spiegazione("dither"))
    cb.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("dither"))
    return var


dither_16_var = create_dither_selector(frame_dither_opts, "Formati 16-bit (S16LE / F16LE):", "none")
dither_24_var = create_dither_selector(frame_dither_opts, "Formati 24-bit (S24LE / S24_32LE / F24LE):", "none")
dither_32_var = create_dither_selector(frame_dither_opts, "Formati 32/64-bit (S32LE / F32LE / F64LE):", "none")

# --- TAB 5: ⚓ AGGRO: VIRTUAL SINK ---
tab_vs = ttk.Frame(notebook)
notebook.add(tab_vs, text="⚓ AGGRO: Virtual Sink")

lbl_vs_desc = tk.Label(
    tab_vs,
    text="Gestione attivazione/disattivazione del sink virtuale (attivo: .conf | disattivato: .disable)",
    font=("Arial", 10, "bold"),
)
lbl_vs_desc.pack(anchor="w", padx=10, pady=5)

frame_vs_ctrl = ttk.LabelFrame(tab_vs, text="Stato e Controllo File 10-virtual-sink")
frame_vs_ctrl.pack(fill="x", padx=10, pady=5)

var_vs_active = tk.BooleanVar(value=is_virtual_sink_active())

f_vs_led = ttk.Frame(frame_vs_ctrl)
f_vs_led.pack(anchor="w", padx=10, pady=5)
canvas_vs = tk.Canvas(f_vs_led, width=14, height=14, highlightthickness=0)
canvas_vs.pack(side="left", padx=(0, 6))
led_vs = canvas_vs.create_oval(2, 2, 12, 12, fill="#555555", outline="#333333")

chk_vs = ttk.Checkbutton(
    f_vs_led,
    text="⚓ AGGRO: Virtual Sink attivo (10-virtual-sink.conf)",
    variable=var_vs_active,
    command=lambda: [imposta_stato_virtual_sink(var_vs_active.get(), mostra_avviso=True), aggiorna_testo_spiegazione("virtual-sink")],
)
chk_vs.pack(side="left")

f_vs_btns = ttk.Frame(frame_vs_ctrl)
f_vs_btns.pack(anchor="w", padx=10, pady=5)

btn_vs_enable = ttk.Button(
    f_vs_btns,
    text="Attiva Virtual Sink (.conf)",
    command=lambda: [imposta_stato_virtual_sink(True, mostra_avviso=True), aggiorna_testo_spiegazione("virtual-sink")],
)
btn_vs_enable.pack(side="left", padx=(0, 8))

btn_vs_disable = ttk.Button(
    f_vs_btns,
    text="Disattiva Virtual Sink (.disable)",
    command=lambda: [imposta_stato_virtual_sink(False, mostra_avviso=True), aggiorna_testo_spiegazione("virtual-sink")],
)
btn_vs_disable.pack(side="left", padx=(0, 8))

btn_vs_info = ttk.Button(
    f_vs_btns,
    text="Mostra Dettaglio Tecnico",
    command=lambda: aggiorna_testo_spiegazione("virtual-sink"),
)
btn_vs_info.pack(side="left")

lbl_vs_path = tk.Label(frame_vs_ctrl, text="", font=("Arial", 9, "italic"))
lbl_vs_path.pack(anchor="w", padx=10, pady=(2, 8))

frame_vs_mc = ttk.LabelFrame(tab_vs, text="Selezione Master Clock (priority.driver)")
frame_vs_mc.pack(fill="x", padx=10, pady=5)

master_clock_var = tk.StringVar(value=rileva_master_clock_iniziale())

f_mc_vs = ttk.Frame(frame_vs_mc)
f_mc_vs.pack(anchor="w", padx=10, pady=3)
canvas_mc_vs = tk.Canvas(f_mc_vs, width=14, height=14, highlightthickness=0)
canvas_mc_vs.pack(side="left", padx=(0, 6))
led_mc_vs = canvas_mc_vs.create_oval(2, 2, 12, 12, fill="#00FF00", outline="#333333")
rb_mc_vs = ttk.Radiobutton(
    f_mc_vs,
    text="⚓ AGGRO: Virtual Sink come Master Clock (priority.driver = 2000)",
    variable=master_clock_var,
    value="virtual_sink",
    command=lambda: [applica_master_clock_virtual_sink(), aggiorna_testo_spiegazione("virtual-sink")],
)
rb_mc_vs.pack(side="left")

f_mc_hw = ttk.Frame(frame_vs_mc)
f_mc_hw.pack(anchor="w", padx=10, pady=3)
canvas_mc_hw = tk.Canvas(f_mc_hw, width=14, height=14, highlightthickness=0)
canvas_mc_hw.pack(side="left", padx=(0, 6))
led_mc_hw = canvas_mc_hw.create_oval(2, 2, 12, 12, fill="#555555", outline="#333333")
rb_mc_hw = ttk.Radiobutton(
    f_mc_hw,
    text="Scheda Audio Interna come Master Clock (priority.driver = 100 sul Virtual Sink)",
    variable=master_clock_var,
    value="internal_card",
    command=lambda: [applica_master_clock_virtual_sink(), aggiorna_testo_spiegazione("virtual-sink")],
)
rb_mc_hw.pack(side="left")

frame_vs_params = ttk.LabelFrame(tab_vs, text="Parametri Chiave Applicati nel Virtual Sink")
frame_vs_params.pack(fill="x", padx=10, pady=5)
lbl_vs_params = tk.Label(
    frame_vs_params,
    text='node.description = "⚓ AGGRO: Virtual Sink"   |   priority.driver = 2000   |   node.passive = false',
    font=("Arial", 9),
    anchor="w",
)
lbl_vs_params.pack(fill="x", padx=10, pady=6)

# --- TAB 6: SALVATAGGIO, RIPRISTINO E GESTIONE MOTORI ---
tab_control = ttk.Frame(notebook)
notebook.add(tab_control, text="Salvataggio & Gestione")

lbl_ctrl_desc = tk.Label(tab_control, text="Gestione file di configurazione, backup e riavvio dei servizi audio", font=("Arial", 10, "bold"))
lbl_ctrl_desc.pack(anchor="center", pady=10)

btn_save = ttk.Button(tab_control, text="Salva Configurazione su File", command=scrivi_configurazione)
btn_save.pack(anchor="center", pady=5)

btn_restore = ttk.Button(tab_control, text="Reinstalla File di Base (da Backup)", command=ripristina_da_backup)
btn_restore.pack(anchor="center", pady=5)

btn_restart = ttk.Button(tab_control, text="Riavvia PipeWire, Pulse & WirePlumber", command=riavvia_motori_audio)
btn_restart.pack(anchor="center", pady=10)

lbl_info = tk.Label(tab_control, text=f"File attivo gestito in:\n{CONFIG_PATH}", font=("Arial", 9, "italic"), fg="gray")
lbl_info.pack(anchor="center", pady=5)

# --- RIQUADRO FISSO CONDIVISO PER LE SPIEGAZIONI DINAMICHE ---
frame_global_exp = ttk.LabelFrame(root, text="Dettaglio Tecnico ed Esaustivo dell'Opzione Selezionata")
frame_global_exp.pack(fill="both", expand=True, padx=10, pady=5)

txt_exp = tk.Text(frame_global_exp, wrap="word", height=5, bg="#f4f4f4", font=("Arial", 9))
txt_exp.pack(fill="both", expand=True, padx=5, pady=5)

txt_exp.insert(
    "1.0",
    "Benvenuto in Aggro Fortezza - Audio Control Center.\n"
    "Seleziona o clicca una qualsiasi opzione tra i comandi e le schede per visualizzare in questo riquadro "
    "la spiegazione tecnica dettagliata ed esaustiva di cosa l'opzione sta compiendo sul motore audio di sistema.",
)
txt_exp.config(state="disabled")

def carica_configurazione_esistente():
    if not os.path.exists(CONFIG_PATH):
        return
    try:
        with open(CONFIG_PATH, "r") as f:
            testo = f.read()

        m_method = re.search(r'resample\.method\s*=\s*"([^"]+)"', testo)
        if m_method and m_method.group(1) in ("soxr", "speex"):
            resample_var.set(m_method.group(1))

        m_qual = re.search(r'resample\.quality\s*=\s*(\d+)', testo)
        if m_qual:
            quality_spin.set(m_qual.group(1))

        m_phase = re.search(r'resample\.soxr\.phase-response\s*=\s*([0-9]+(?:\.[0-9]+)?)', testo)
        if m_phase:
            val_phase = m_phase.group(1)
            if "." not in val_phase:
                val_phase = f"{val_phase}.0"
            soxr_phase_spin.set(val_phase)

        m_rolloff = re.search(r'resample\.soxr\.rolloff\s*=\s*"([^"]+)"', testo)
        if m_rolloff and m_rolloff.group(1) in soxr_rolloff_choices:
            soxr_rolloff_var.set(m_rolloff.group(1))

        m_rates = re.search(r'default\.clock\.allowed-rates\s*=\s*\[([^\]]+)\]', testo)

        if m_rates:
            attivi = [r.strip() for r in m_rates.group(1).split(",")]
            var_44100.set("44100" in attivi)
            var_88200.set("88200" in attivi)
            var_176400.set("176400" in attivi)
            var_352800.set("352800" in attivi)
            var_48000.set("48000" in attivi)
            var_96000.set("96000" in attivi)
            var_192000.set("192000" in attivi)
            var_384000.set("384000" in attivi)

        for key, entry in [
            (r'default\.clock\.quantum\s*=\s*(\d+)', ent_quantum),
            (r'default\.clock\.min-quantum\s*=\s*(\d+)', ent_min_quantum),
            (r'default\.clock\.max-quantum\s*=\s*(\d+)', ent_max_quantum),
            (r'default\.clock\.quantum-limit\s*=\s*(\d+)', ent_limit_quantum),
        ]:
            m_q = re.search(key, testo)
            if m_q:
                entry.delete(0, tk.END)
                entry.insert(0, m_q.group(1))

        m_soft = re.search(r'api\.alsa\.soft-mixer\s*=\s*(true|false)', testo)
        if m_soft:
            var_sys_vol_active.set(m_soft.group(1) == "true")

        m_res = re.search(r'resample\.disable\s*=\s*(true|false)', testo)
        if m_res:
            var_res_active.set(m_res.group(1) == "false")

        m_mix = re.search(r'channelmix\.disable\s*=\s*(true|false)', testo)
        if m_mix:
            var_mix_active.set(m_mix.group(1) == "false")

        m_up = re.search(r'channelmix\.upmix\s*=\s*(true|false)', testo)
        if m_up:
            var_upmix_active.set(m_up.group(1) == "true")

        m_remix = re.search(r'stream\.dont-remix\s*=\s*(true|false)', testo)
        if m_remix:
            var_dont_remix_active.set(m_remix.group(1) == "true")

        m_d16 = re.search(r'audio\.format\s*=\s*"S16LE".*?dither\.method\s*=\s*"([^"]+)"', testo, re.DOTALL)
        if m_d16 and m_d16.group(1) in dither_choices:
            dither_16_var.set(m_d16.group(1))

        m_d24 = re.search(r'audio\.format\s*=\s*"S24LE".*?dither\.method\s*=\s*"([^"]+)"', testo, re.DOTALL)
        if m_d24 and m_d24.group(1) in dither_choices:
            dither_24_var.set(m_d24.group(1))

        m_d32 = re.search(r'audio\.format\s*=\s*"S32LE".*?dither\.method\s*=\s*"([^"]+)"', testo, re.DOTALL)
        if m_d32 and m_d32.group(1) in dither_choices:
            dither_32_var.set(m_d32.group(1))

    except Exception as e:
        print(f"Avviso lettura config esistente: {e}")

carica_configurazione_esistente()
aggiorna_led_stato()

root.mainloop()

