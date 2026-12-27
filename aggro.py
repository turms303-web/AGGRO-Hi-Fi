import os
import re
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk

# Percorsi dei file di configurazione (Server, Client, Pulse, JACK, WirePlumber) e backup
BASE_PW_DIR = os.path.expanduser("~/.config/pipewire")
BASE_WP_DIR = os.path.expanduser("~/.config/wireplumber")
CONFIG_DIR = os.path.join(BASE_PW_DIR, "pipewire.conf.d")
CLIENT_DIR = os.path.join(BASE_PW_DIR, "client.conf.d")
PULSE_DIR = os.path.join(BASE_PW_DIR, "pipewire-pulse.conf.d")
JACK_DIR = os.path.join(BASE_PW_DIR, "jack.conf.d")
WP_CONF_DIR = os.path.join(BASE_WP_DIR, "wireplumber.conf.d")

CONFIG_FILENAME = "99-aggro-fortezza.conf"
CONFIG_PATH = os.path.join(CONFIG_DIR, CONFIG_FILENAME)
CLIENT_LINK_PATH = os.path.join(CLIENT_DIR, CONFIG_FILENAME)
PULSE_LINK_PATH = os.path.join(PULSE_DIR, CONFIG_FILENAME)
JACK_CONFIG_PATH = os.path.join(JACK_DIR, CONFIG_FILENAME)
WP_VIRTUAL_SINK_RULE_PATH = os.path.join(WP_CONF_DIR, "99-aggro-virtual-sink.conf")
BACKUP_PATH = os.path.join(CONFIG_DIR, "99-aggro-fortezza.conf.bak")
INIT_MARKER_PATH = os.path.join(BASE_PW_DIR, ".aggro-fortezza-initialized")

# Percorsi per ⚓ AGGRO: Virtual Sink
VIRTUAL_SINK_ACTIVE_PATH = os.path.join(CONFIG_DIR, "10-virtual-sink.conf")
VIRTUAL_SINK_DISABLED_PATH = os.path.join(CONFIG_DIR, "10-virtual-sink.disable")


def rimuovi_se_esiste(percorso):
    if os.path.lexists(percorso):
        os.remove(percorso)

def genera_contenuto_virtual_sink(priority_driver="2000", resample_disable="false", base_rate="48000"):
    return f"""context.objects = [
    {{
        factory = adapter
        args = {{
            factory.name           = support.null-audio-sink
            node.name              = "AGGRO.VirtualSink"
            node.description       = "⚓ AGGRO: Virtual Sink"
            media.class            = "Audio/Sink"
            audio.position         = [ FL FR ]
            audio.rate             = {base_rate}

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
                media.role                      = "Production"
                accessibility.can-mute          = true
                resample.disable                = {resample_disable}
                priority.driver                 = {priority_driver}
                priority.session                = {priority_driver}
                session.suspend-timeout-seconds = 0
            }}
        }}
    }}
]
"""


def genera_contenuto_wp_virtual_sink(priority_driver="2000"):
    return f"""# --- 🧬 ⚓ AGGRO DIGITAL: REGOLA WIREPLUMBER MASTER CLOCK ---
node.rules = [
    {{
        matches = [
            {{
                node.name = "AGGRO.VirtualSink"
            }}
        ]
        actions = {{
            update-props = {{
                priority.driver                 = {priority_driver}
                priority.session                = {priority_driver}
                node.passive                    = false
                session.suspend-timeout-seconds = 0
            }}
        }}
    }}
]
"""


def genera_contenuto_client(stream_props_block):
    return f"""# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE CLIENT NATIVI PIPEWIRE ---
{stream_props_block}
"""


def genera_contenuto_pulse(q_val="1024", min_q="1024", max_q="4096", stream_props_block="", base_rate="48000"):
    return f"""# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE PIPEWIRE-PULSE ---
pulse.properties = {{
    pulse.min.req     = {min_q}/{base_rate}
    pulse.default.req = {q_val}/{base_rate}
    pulse.min.quantum = {min_q}/{base_rate}
    pulse.max.quantum = {max_q}/{base_rate}
}}

{stream_props_block}
"""


def genera_contenuto_jack(q_val="1024", base_rate="48000", lock_quantum=True, self_connect="allow"):
    lock_str = "true" if lock_quantum else "false"
    return f"""# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE CLIENT JACK (es. BUTT / DAW) ---
jack.properties = {{
    rt.prio                = 85
    node.latency           = {q_val}/{base_rate}
    node.lock-quantum      = {lock_str}
    jack.show-monitor      = true
    jack.show-midi         = true
    jack.self-connect-mode = {self_connect}
}}
"""


# Dizionario dei dettagli tecnici reale (solo chiavi supportate da PipeWire SPA)

DETTAGLI_TECNICI = {
    "resample.quality": (
        "• Qualità del Ricampionamento SPA (resample.quality, da 0 a 14):\n"
        "Parametro operativo del motore DSP nativo di PipeWire (SPA audioconvert / resample-native). "
        "Regola la lunghezza dei banchi di filtri FIR polifase e la pendenza della banda di transizione.\n"
        "- Valori bassi (0 - 4, default 4): filtro corto, carico CPU minimo, banda di transizione più dolce.\n"
        "- Valori alti (10 - 14): filtro FIR ad altissima densità di taps, reiezione dell'aliasing superiore a 150 dB "
        "e risposta lineare fino a ridosso della frequenza di Nyquist. Nota: valori molto alti (es. 14) aumentano "
        "il ringing simmetrico (pre/post-echo) sui transienti acuti a causa della ripidezza del filtro sinc."
    ),
    "resample.window": (
        "• Funzione Finestra del Filtro FIR (resample.window):\n"
        "Definisce la curva di pesatura applicata ai coefficienti del filtro di ricampionamento nativo SPA:\n"
        "- exp (Default): finestra esponenziale bilanciata tra reiezione della banda di arresto e contenimento del ringing.\n"
        "- blackman: finestra a campana con lobi laterali estremamente attenuati, utile per ridurre artefatti spettrali.\n"
        "- kaiser: finestra parametrica ad alte prestazioni che consente di bilanciare con precisione banda passante "
        "e attenuazione fuori banda."
    ),
    "resample.kaiser": (
        "• Parametri Avanzati Finestra Kaiser (resample.param.kaiser.*):\n"
        "Attivi solo quando resample.window = \"kaiser\" (0 = valore automatico calcolato da PipeWire):\n"
        "- transition-bandwidth: larghezza della banda di transizione (valori più ampi ammorbidiscono la pendenza e riducono il ringing).\n"
        "- stopband-attenuation: attenuazione fuori banda in dB (valori più moderati accorciano la risposta all'impulso)."
    ),

    "resample.cutoff": (
        "• Frequenza di Taglio / Roll-off (resample.cutoff, da 0.0 a 1.0):\n"
        "Controlla il punto normalizzato di intervento del filtro passa-basso antialiasing rispetto alla frequenza di Nyquist.\n"
        "- 0.00 (Consigliato / Automatico): lascia a PipeWire il cutoff predefinito calcolato in base a resample.quality.\n"
        "- Valori vicini a 1.0 (es. 0.95 - 0.99): taglio ripido a ridosso di Nyquist (maggiore ringing temporale).\n"
        "- Valori bassi forzati (es. 0.50): tagliano anticipatamente le alte frequenze e introducono ringing attorno al punto di taglio."
    ),

    "resample.n-taps": (
        "• Lunghezza del Filtro / Numero di Taps (resample.n-taps):\n"
        "Imposta manualmente il numero di coefficienti (taps) del filtro FIR polifase del resampler SPA "
        "(0 = calcolo automatico in base a resample.quality).\n"
        "Un numero inferiore di taps accorcia fisicamente la durata temporale del pre-ringing e del post-ringing; "
        "un numero superiore aumenta la precisione del taglio in frequenza a fronte di una coda impulsiva più lunga."
    ),
    "resample.disable": (
        "• Bypass del Resampler (resample.disable):\n"
        "Disattiva completamente il motore di ricampionamento SPA quando possibile.\n"
        "Se il flusso sorgente coincide con una delle frequenze abilitate nel clock master (default.clock.allowed-rates), "
        "PipeWire bypassa l'allocazione dei filtri FIR e trasmette i campioni PCM in modo diretto senza alterazioni spettrali."
    ),
    "channelmix.disable": (
        "• Bypass del Mixer Canali (channelmix.disable):\n"
        "Disattiva integralmente la matrice di mixaggio dei canali nel plugin SPA.\n"
        "Impedisce qualsiasi somma ponderata, ridistribuzione spaziale o moltiplicazione matriciale in virgola mobile "
        "sui flussi stereo nativi, preservando la separazione dei canali e la geometria del fronte sonoro."
    ),
    "channelmix.upmix": (
        "• Upmixing Canali Stereo (channelmix.upmix):\n"
        "Espande automaticamente i flussi audio stereo su configurazioni multicanale tramite matrici di correlazione.\n"
        "Va mantenuto disattivato (false) nell'ascolto Hi-Fi stereofonico per evitare sfasamenti artificiali "
        "e alterazioni del soundstage originale."
    ),
    "channelmix.lock-volume": (
        "• Blocco Volume Channelmix & Monitor (channelmix.lock-volume & monitor.channel-volumes):\n"
        "Impedisce variazioni di guadagno per singolo canale all'interno della matrice channelmix e disattiva "
        "il controllo volume sui nodi monitor, mantenendo il livello digitale unitario."
    ),
    "default.clock.allowed-rates": (
        "• Frequenze di Campionamento e Clock (default.clock.allowed-rates):\n"
        "Definisce l'array delle frequenze di campionamento supportate dal server PipeWire:\n\n"
        "1. QUARZO / PLL 1 (Base 44.1 kHz - multipli di 22.5792 MHz):\n"
        "   44100 Hz (CD), 88200 Hz (x2), 176400 Hz (x4), 352800 Hz / DXD (x8).\n\n"
        "2. QUARZO / PLL 2 (Base 48.0 kHz - multipli di 24.576 MHz):\n"
        "   48000 Hz (Studio/Video), 96000 Hz (x2), 192000 Hz (x4), 384000 Hz (x8).\n\n"
        "Abilitando più frequenze, PipeWire commuta dinamicamente il clock del DAC senza ricampionare."
    ),
    "default.clock.quantum": (
        "• Gestione Buffer e Quantum (default.clock.quantum):\n"
        "Regola la dimensione dei blocchi in campioni elaborati per ciclo dal thread audio real-time.\n"
        "- Valori ridotti (es. 128 - 256): latenza minima, richiedono kernel e driver molto reattivi.\n"
        "- Valori ampi (es. 1024 - 4096): ampio margine di buffering che previene xruns e micro-interruzioni."
    ),
    "dither": (
        "• Gestione Dither (dither.method):\n"
        "Algoritmo di dithering applicato ai flussi audio durante la conversione della profondità di bit:\n"
        "- none: Nessun dither applicato (default di PipeWire, bit-stream puro).\n"
        "- rectangular: Dither rettangolare semplice.\n"
        "- triangular: Dither triangolare (TPDF), elimina la distorsione di quantizzazione.\n"
        "- triangular-hf: Dither triangolare passa-alto ad alta frequenza.\n"
        "- wannamaker3: Noise shaping psicoacustico di ordine superiore.\n"
        "- shaped5: Noise shaping ad alto ordine per massimizzare la dinamica percepita."
    ),
    "virtual-sink": (
        "• ⚓ AGGRO: Virtual Sink & Master Clock (10-virtual-sink.conf / 10-virtual-sink.disable):\n"
        "Crea un sink audio virtuale basato su adapter + support.null-audio-sink denominato AGGRO.VirtualSink.\n"
        "- audio.rate e session.suspend-timeout-seconds = 0: ancorano il sink alla frequenza attiva ed evitano la sospensione, "
        "così BUTT legge subito il samplerate già al primo avvio.\n"
        "- Attivo (.conf): il file è letto da PipeWire; con node.passive = false rimane attivo e stabile.\n"
        "- Disattivato (.disable): il file viene rinominato con estensione .disable così PipeWire lo ignora.\n"
        "- Selezione Master Clock (priority.driver):\n"
        "  • Virtual Sink (2000): forza AGGRO.VirtualSink come clock master attivo del grafo.\n"
        "  • Scheda Audio Interna (100): lascia che la scheda audio hardware funga da clock master."
    ),

    "jack": (
        "• Configurazione Client JACK (jack.conf.d / jack.properties):\n"
        "Applicata alle applicazioni che comunicano con PipeWire tramite pw-jack o le librerie pipewire-jack "
        "(es. BUTT streamer, DAW, sintetizzatori).\n"
        "- node.latency: imposta buffer/frequenza (es. 1024/48000 o 1024/44100) allineati a Quantum e Rate attivo.\n"
        "- node.lock-quantum: se true, blocca il quantum durante la sessione evitando scatti o xrun.\n"
        "- rt.prio: priorità real-time del thread JACK (85, allineata a libpipewire-module-rt).\n"
        "- jack.self-connect-mode: controlla l'autoconnessione delle porte (allow, fail-external, "
        "ignore-external, fail-all, ignore-all).\n"
        "Nota: i client JACK già avviati (come BUTT) vanno chiusi e riaperti per leggere le modifiche."
    ),
    "preset-tx-96-48k": (
        "• Preset 96 kbps Transmission — 48 kHz (Opus → Vorbis / AAC nativo):\n"
        "Profilo ottimizzato per trasmissioni a 96 kbps partendo da sorgenti Opus a 48 kHz:\n"
        "- Clock e Virtual Sink ancorati esclusivamente a 48000 Hz (audio.rate = 48000, suspend-timeout = 0): "
        "sui brani già a 48 kHz (come Opus) PipeWire trasmette in bit-perfect senza attivare il resampler.\n"
        "- Filtro SPA ultra-morbido anti-ringing (attivo solo su brani con rate diverso, es. 44.1 kHz): "
        "resample.disable = false, resample.quality = 2, resample.window = \"blackman\", cutoff = 0.00, n-taps = 0.\n"
        "- Percorso pulito: channelmix.disable = true, lock-volume attivo, upmix disattivo e dither = \"none\"."
    ),
    "preset-tx-96-44k": (
        "• Preset 96 kbps Transmission — 44.1 kHz (MP3 / Sorgenti CD-FLAC 44.1k):\n"
        "Profilo per trasmissioni a 96 kbps su codec MP3 o da sorgenti native a 44.1 kHz:\n"
        "- Clock e Virtual Sink ancorati esclusivamente a 44100 Hz (audio.rate = 44100, suspend-timeout = 0): "
        "evita che BUTT attivi il proprio resampler interno.\n"
        "- Filtro SPA allineato anti-ringing: resample.disable = false, resample.quality = 2, "
        "resample.window = \"blackman\", cutoff = 0.00, n-taps = 0.\n"
        "- Percorso pulito: channelmix.disable = true, lock-volume attivo, upmix disattivo e dither = \"none\"."
    ),
    "preset-tx-192-48k": (
        "• Preset 192 kbps Transmission — 48 kHz (Standard Broadcast Vorbis / AAC):\n"
        "Profilo bilanciato per streaming ad alta qualità a 160–192 kbps a 48 kHz:\n"
        "- Clock e Virtual Sink ancorati esclusivamente a 48000 Hz (audio.rate = 48000, suspend-timeout = 0).\n"
        "- Filtro SPA bilanciato: resample.disable = false, resample.quality = 4, "
        "resample.window = \"exp\", cutoff = 0.00, n-taps = 0 (buona estensione in alta frequenza senza coda impulsiva).\n"
        "- Percorso pulito: channelmix.disable = true, lock-volume attivo, upmix disattivo e dither = \"none\"."
    ),
    "preset-tx-192-44k": (
        "• Preset 192 kbps Transmission — 44.1 kHz (Standard Broadcast MP3 / FLAC):\n"
        "Profilo bilanciato per streaming a 160–192 kbps su MP3 o sorgenti FLAC/CD a 44.1 kHz:\n"
        "- Clock e Virtual Sink ancorati esclusivamente a 44100 Hz (audio.rate = 44100, suspend-timeout = 0).\n"
        "- Filtro SPA bilanciato: resample.disable = false, resample.quality = 4, "
        "resample.window = \"exp\", cutoff = 0.00, n-taps = 0.\n"
        "- Percorso pulito: channelmix.disable = true, lock-volume attivo, upmix disattivo e dither = \"none\"."
    ),
    "preset-tx-320-48k": (
        "• Preset 320 kbps Transmission — 48 kHz (Master Studio / Trasparenza Massima):\n"
        "Profilo per trasmissioni fino a 256–320 kbps (Vorbis Q9 / AAC alto bitrate) a 48 kHz:\n"
        "- Clock e Virtual Sink ancorati esclusivamente a 48000 Hz (audio.rate = 48000, suspend-timeout = 0).\n"
        "- Filtro SPA ad alta precisione: resample.disable = false, resample.quality = 8, "
        "resample.window = \"kaiser\", cutoff = 0.00, n-taps = 0 (massima reiezione fuori banda fino a 20 kHz).\n"
        "- Percorso pulito: channelmix.disable = true, lock-volume attivo, upmix disattivo e dither = \"none\"."
    ),
    "preset-tx-320-44k": (
        "• Preset 320 kbps Transmission — 44.1 kHz (MP3 320 CBR / Archivio CD):\n"
        "Profilo per trasmissioni MP3 320 kbps CBR o sorgenti lossless 44.1 kHz alla massima fedeltà:\n"
        "- Clock e Virtual Sink ancorati esclusivamente a 44100 Hz (audio.rate = 44100, suspend-timeout = 0).\n"
        "- Filtro SPA ad alta precisione: resample.disable = false, resample.quality = 8, "
        "resample.window = \"kaiser\", cutoff = 0.00, n-taps = 0.\n"
        "- Percorso pulito: channelmix.disable = true, lock-volume attivo, upmix disattivo e dither = \"none\"."
    ),
}

def costruisci_blocco_stream_properties(
    selected_quality="4",
    res_dis="false",
    selected_window="exp",
    selected_cutoff="0.0",
    selected_ntaps="0",
    kaiser_lines="",
    mix_dis="true",
    lock_vol_val="true",
    upmix_val="false",
    monitor_vol_val="false",
):
    return f"""stream.properties = {{
    # 2. RESAMPLER NATIVO SPA
    resample.quality             = {selected_quality}
    resample.disable             = {res_dis}
    resample.window              = "{selected_window}"
    resample.cutoff              = {selected_cutoff}
    resample.n-taps              = {selected_ntaps}{kaiser_lines}

    # 3. CHANNELMIX & VOLUME PURO
    channelmix.disable           = {mix_dis}
    channelmix.lock-volume       = {lock_vol_val}
    channelmix.normalize         = false
    channelmix.mix-lfe           = false
    channelmix.upmix             = {upmix_val}
    monitor.channel-volumes      = {monitor_vol_val}
    dither.method                = "none"
}}"""

def genera_contenuto_default():
    stream_block = costruisci_blocco_stream_properties()
    return f"""# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE SERVER PIPEWIRE (PULITA) ---
# Ottimizzato per: Kubuntu 26.04 LTS | Parametri reali PipeWire SPA

context.properties = {{
    # 1. TIMING E BUFFERING
    default.clock.rate           = 48000
    default.clock.allowed-rates  = [ 48000 ]
    default.clock.quantum        = 1024
    default.clock.min-quantum    = 1024
    default.clock.max-quantum    = 4096
    default.clock.quantum-limit  = 8192
    node.autoconnect             = true
}}

{stream_block}

# --- 🎯 REGOLE NODI SINK: DITHER PER PROFONDITÀ DI BIT IN USCITA ---
node.rules = [
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S16LE" }} ]
        actions = {{ update-props = {{ dither.method = "none" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S24LE" }} ]
        actions = {{ update-props = {{ dither.method = "none" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S24_32LE" }} ]
        actions = {{ update-props = {{ dither.method = "none" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S32LE" }} ]
        actions = {{ update-props = {{ dither.method = "none" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "F32LE" }} ]
        actions = {{ update-props = {{ dither.method = "none" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "F64LE" }} ]
        actions = {{ update-props = {{ dither.method = "none" }} }}
    }}
]
"""


def sincronizza_regola_wireplumber(attivo, priority_driver="2000"):
    if attivo:
        os.makedirs(WP_CONF_DIR, exist_ok=True)
        with open(WP_VIRTUAL_SINK_RULE_PATH, "w") as f:
            f.write(genera_contenuto_wp_virtual_sink(priority_driver))
    else:
        rimuovi_se_esiste(WP_VIRTUAL_SINK_RULE_PATH)


def inizializza_ambiente():
    try:
        os.makedirs(BASE_PW_DIR, exist_ok=True)
        os.makedirs(CONFIG_DIR, exist_ok=True)
        os.makedirs(CLIENT_DIR, exist_ok=True)
        os.makedirs(PULSE_DIR, exist_ok=True)
        os.makedirs(WP_CONF_DIR, exist_ok=True)

        contenuto_base = genera_contenuto_default()
        if not os.path.exists(BACKUP_PATH):
            if os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "r") as f_src:
                    contenuto_backup = f_src.read()
            else:
                contenuto_backup = contenuto_base
            with open(BACKUP_PATH, "w") as f:
                f.write(contenuto_backup)

        if not os.path.exists(INIT_MARKER_PATH):
            if not os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "w") as f:
                    f.write(contenuto_base)

            stream_block = costruisci_blocco_stream_properties()
            if not os.path.exists(CLIENT_LINK_PATH):
                with open(CLIENT_LINK_PATH, "w") as f:
                    f.write(genera_contenuto_client(stream_block))
            if not os.path.exists(PULSE_LINK_PATH):
                with open(PULSE_LINK_PATH, "w") as f:
                    f.write(genera_contenuto_pulse("1024", "1024", "4096", stream_block))
            if not os.path.exists(VIRTUAL_SINK_ACTIVE_PATH) and not os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
                with open(VIRTUAL_SINK_ACTIVE_PATH, "w") as f:
                    f.write(genera_contenuto_virtual_sink("2000", "false"))
                sincronizza_regola_wireplumber(True, "2000")
            with open(INIT_MARKER_PATH, "w") as f:
                f.write("initialized\n")
        else:
            sincronizza_regola_wireplumber(os.path.exists(VIRTUAL_SINK_ACTIVE_PATH), rileva_master_clock_valore())
    except Exception as e:
        messagebox.showerror("Errore Critico", f"Impossibile inizializzare file e directory:\n{e}")


def is_virtual_sink_active():
    return os.path.exists(VIRTUAL_SINK_ACTIVE_PATH)


def rileva_master_clock_valore():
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
                return "100"
        except Exception:
            pass
    return "2000"


def rileva_master_clock_iniziale():
    return "internal_card" if rileva_master_clock_valore() == "100" else "virtual_sink"


def get_priority_driver_value():
    return "2000" if master_clock_var.get() == "virtual_sink" else "100"


def get_resample_disable_value():
    if "var_res_bypass" in globals():
        return "true" if var_res_bypass.get() else "false"
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                m = re.search(r"resample\.disable\s*=\s*(true|false)", f.read())
            if m:
                return m.group(1)
        except Exception:
            pass
    return "false"


def get_active_base_rate():
    if "var_48000" in globals():
        rates = get_selected_rates()
        if len(rates) == 1:
            return rates[0]
        return "48000" if "48000" in rates else rates[0]
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                m = re.search(r"default\.clock\.rate\s*=\s*(\d+)", f.read())
            if m:
                return m.group(1)
        except Exception:
            pass
    return "48000"


def assicura_parametri_virtual_sink(contenuto, priority_driver, resample_disable="false", base_rate="48000"):
    if "AGGRO.VirtualSink" not in contenuto or "node.props" not in contenuto:
        return genera_contenuto_virtual_sink(priority_driver, resample_disable, base_rate)

    testo = contenuto.replace('object.role            = "output"', 'media.role             = "Production"')

    if re.search(r"audio\.rate\s*=\s*\d+", testo):
        testo = re.sub(r"audio\.rate\s*=\s*\d+", f"audio.rate             = {base_rate}", testo)
    else:
        testo = re.sub(r"(args\s*=\s*\{)", rf"\1\n            audio.rate             = {base_rate}", testo, count=1)

    if re.search(r"priority\.driver\s*=\s*\d+", testo):
        testo = re.sub(r"priority\.driver\s*=\s*\d+", f"priority.driver        = {priority_driver}", testo)
    else:
        testo = re.sub(r"(args\s*=\s*\{)", rf"\1\n            priority.driver        = {priority_driver}", testo, count=1)

    if re.search(r"node\.passive\s*=\s*(?:true|false)", testo):
        testo = re.sub(r"node\.passive\s*=\s*(?:true|false)", "node.passive           = false", testo)
    else:
        testo = re.sub(r"(args\s*=\s*\{)", r"\1\n            node.passive           = false", testo, count=1)

    if re.search(r"resample\.disable\s*=\s*(?:true|false)", testo):
        testo = re.sub(r"resample\.disable\s*=\s*(?:true|false)", f"resample.disable       = {resample_disable}", testo)
    else:
        testo = re.sub(r"(node\.props\s*=\s*\{)", rf"\1\n                resample.disable                = {resample_disable}", testo, count=1)

    if re.search(r"priority\.session\s*=\s*\d+", testo):
        testo = re.sub(r"priority\.session\s*=\s*\d+", f"priority.session       = {priority_driver}", testo)
    else:
        testo = re.sub(r"(node\.props\s*=\s*\{)", rf"\1\n                priority.session                = {priority_driver}", testo, count=1)

    if re.search(r"session\.suspend-timeout-seconds\s*=\s*\d+", testo):
        testo = re.sub(r"session\.suspend-timeout-seconds\s*=\s*\d+", "session.suspend-timeout-seconds = 0", testo)
    else:
        testo = re.sub(r"(node\.props\s*=\s*\{)", r"\1\n                session.suspend-timeout-seconds = 0", testo, count=1)

    return testo


def salva_file_virtual_sink(percorso_destinazione):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    prio_val = get_priority_driver_value()
    res_dis_val = get_resample_disable_value()
    rate_val = get_active_base_rate()
    if os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
        with open(VIRTUAL_SINK_ACTIVE_PATH, "r") as f:
            contenuto = f.read()
    elif os.path.exists(VIRTUAL_SINK_DISABLED_PATH):
        with open(VIRTUAL_SINK_DISABLED_PATH, "r") as f:
            contenuto = f.read()
    else:
        contenuto = genera_contenuto_virtual_sink(prio_val, res_dis_val, rate_val)

    contenuto = assicura_parametri_virtual_sink(contenuto, prio_val, res_dis_val, rate_val)
    with open(percorso_destinazione, "w") as f:
        f.write(contenuto)
    sincronizza_regola_wireplumber(percorso_destinazione == VIRTUAL_SINK_ACTIVE_PATH, prio_val)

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
            rimuovi_se_esiste(VIRTUAL_SINK_DISABLED_PATH)
            var_vs_active.set(True)
            aggiorna_stato_virtual_sink_ui()
            if mostra_avviso:
                messagebox.showinfo(
                    "Virtual Sink Attivo",
                    f"File attivato:\n{VIRTUAL_SINK_ACTIVE_PATH}\n\nRegola WirePlumber sincronizzata:\n{WP_VIRTUAL_SINK_RULE_PATH}",
                )
        else:
            if os.path.exists(VIRTUAL_SINK_ACTIVE_PATH):
                salva_file_virtual_sink(VIRTUAL_SINK_ACTIVE_PATH)
                rimuovi_se_esiste(VIRTUAL_SINK_DISABLED_PATH)
                os.rename(VIRTUAL_SINK_ACTIVE_PATH, VIRTUAL_SINK_DISABLED_PATH)
            else:
                salva_file_virtual_sink(VIRTUAL_SINK_DISABLED_PATH)
            sincronizza_regola_wireplumber(False)
            var_vs_active.set(False)
            aggiorna_stato_virtual_sink_ui()
            if mostra_avviso:
                messagebox.showinfo("Virtual Sink Disattivato", f"File disattivato:\n{VIRTUAL_SINK_DISABLED_PATH}")
    except Exception as e:
        messagebox.showerror("Errore Virtual Sink", f"Impossibile aggiornare lo stato del Virtual Sink:\n{e}")

def parse_int_clamped(raw_val, default_val, min_val, max_val):
    try:
        val = int(float(str(raw_val).strip()))
    except (ValueError, TypeError):
        val = default_val
    return max(min_val, min(max_val, val))


def parse_float_clamped(raw_val, default_val, min_val, max_val):
    try:
        val = float(str(raw_val).strip().replace(",", "."))
    except (ValueError, TypeError):
        val = default_val
    return max(min_val, min(max_val, val))


def ripristina_da_backup():
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        os.makedirs(CLIENT_DIR, exist_ok=True)
        os.makedirs(PULSE_DIR, exist_ok=True)
        backup_trovato = os.path.exists(BACKUP_PATH)
        if backup_trovato:
            with open(BACKUP_PATH, "r") as f:
                contenuto = f.read()
        else:
            contenuto = genera_contenuto_default()

        with open(CONFIG_PATH, "w") as f:
            f.write(contenuto)

        m_stream = re.search(r"stream\.properties\s*=\s*\{[^{}]*\}", contenuto, re.DOTALL)
        stream_block = m_stream.group(0) if m_stream else costruisci_blocco_stream_properties()

        with open(CLIENT_LINK_PATH, "w") as fc:
            fc.write(genera_contenuto_client(stream_block))

        m_q = re.search(r"default\.clock\.quantum\s*=\s*(\d+)", contenuto)
        m_min = re.search(r"default\.clock\.min-quantum\s*=\s*(\d+)", contenuto)
        m_max = re.search(r"default\.clock\.max-quantum\s*=\s*(\d+)", contenuto)
        m_r = re.search(r"default\.clock\.rate\s*=\s*(\d+)", contenuto)

        q_ripr = m_q.group(1) if m_q else "1024"
        min_ripr = m_min.group(1) if m_min else "1024"
        max_ripr = m_max.group(1) if m_max else "4096"
        r_ripr = m_r.group(1) if m_r else "48000"

        with open(PULSE_LINK_PATH, "w") as fp:
            fp.write(genera_contenuto_pulse(q_ripr, min_ripr, max_ripr, stream_block, base_rate=r_ripr))

        if var_jack_active.get():
            os.makedirs(JACK_DIR, exist_ok=True)
            with open(JACK_CONFIG_PATH, "w") as fj:
                fj.write(
                    genera_contenuto_jack(
                        q_val=q_ripr,
                        base_rate=r_ripr,
                        lock_quantum=var_jack_lock_quantum.get(),
                        self_connect=jack_self_connect_var.get() or "allow",
                    )
                )
        else:
            rimuovi_se_esiste(JACK_CONFIG_PATH)

        carica_configurazione_esistente()
        applica_master_clock_virtual_sink()
        aggiorna_led_stato()
        if backup_trovato:
            messagebox.showinfo("Ripristino", "Configurazioni ripristinate dal backup e sincronizzate!")
        else:
            messagebox.showwarning("Avviso", "Backup non trovato. Rigenerati file puliti di default.")
    except Exception as e:
        messagebox.showerror("Errore", f"Impossibile ripristinare il file:\n{e}")

def rimuovi_configurazione():
    if not messagebox.askyesno(
        "Conferma Rimozione",
        "Vuoi eliminare 99-aggro-fortezza.conf da Server, Client, Pulse, JACK e la regola WirePlumber?",
    ):
        return
    try:
        rimossi = []
        for percorso in (CONFIG_PATH, CLIENT_LINK_PATH, PULSE_LINK_PATH, JACK_CONFIG_PATH, WP_VIRTUAL_SINK_RULE_PATH):
            if os.path.lexists(percorso):
                os.remove(percorso)
                rimossi.append(percorso)

        aggiorna_stato_files_ui()
        if rimossi:
            messagebox.showinfo("Rimozione Completata", "Rimossi:\n" + "\n".join(rimossi))
        else:
            messagebox.showinfo("Nessun File", "Nessun file attivo da rimuovere.")
    except Exception as e:
        messagebox.showerror("Errore Rimozione", f"Impossibile rimuovere i file:\n{e}")


def scrivi_configurazione():
    try:
        q_int = parse_int_clamped(quality_spin.get(), 4, 0, 14)
        quality_spin.set(q_int)
        selected_quality = str(q_int)

        selected_window = resample_window_var.get() if resample_window_var.get() in resample_window_choices else "exp"
        cutoff_float = parse_float_clamped(resample_cutoff_spin.get(), 0.0, 0.0, 1.0)
        selected_cutoff = f"{cutoff_float:.2f}"
        resample_cutoff_spin.set(selected_cutoff)

        ntaps_int = parse_int_clamped(resample_ntaps_spin.get(), 0, 0, 2048)
        resample_ntaps_spin.set(str(ntaps_int))
        selected_ntaps = str(ntaps_int)

        kaiser_lines = ""
        if selected_window == "kaiser":
            ktb_float = parse_float_clamped(kaiser_tb_spin.get(), 0.0, 0.0, 0.50)
            ksa_float = parse_float_clamped(kaiser_sa_spin.get(), 0.0, 0.0, 200.0)
            kaiser_tb_spin.set(f"{ktb_float:.2f}")
            kaiser_sa_spin.set(str(int(ksa_float)))
            if ktb_float > 0:
                kaiser_lines += f"\n    resample.param.kaiser.transition-bandwidth = {ktb_float:.2f}"
            if ksa_float > 0:
                kaiser_lines += f"\n    resample.param.kaiser.stopband-attenuation = {int(ksa_float)}"

        rates = get_selected_rates()
        rates_str = ", ".join(rates)
        base_rate = get_active_base_rate()

        min_q_int = parse_int_clamped(ent_min_quantum.get(), 1024, 32, 8192)
        q_int_val = parse_int_clamped(ent_quantum.get(), 1024, min_q_int, 8192)
        max_q_int = parse_int_clamped(ent_max_quantum.get(), 4096, q_int_val, 16384)
        limit_q_int = parse_int_clamped(ent_limit_quantum.get(), 8192, max_q_int, 32768)

        for entry_w, val_w in (
            (ent_min_quantum, str(min_q_int)),
            (ent_quantum, str(q_int_val)),
            (ent_max_quantum, str(max_q_int)),
            (ent_limit_quantum, str(limit_q_int)),
        ):
            entry_w.delete(0, tk.END)
            entry_w.insert(0, val_w)

        q_val = str(q_int_val)
        min_q = str(min_q_int)
        max_q = str(max_q_int)
        limit_q = str(limit_q_int)

        res_dis = "true" if var_res_bypass.get() else "false"
        mix_dis = "true" if var_mix_bypass.get() else "false"
        upmix_val = "true" if (not var_mix_bypass.get() and var_upmix_active.get()) else "false"
        lock_vol_val = "true" if (not var_mix_bypass.get() and var_lock_vol_active.get()) else "false"
        monitor_vol_val = "false" if lock_vol_val == "true" else "true"

        d16 = dither_16_var.get()
        d24 = dither_24_var.get()
        d32 = dither_32_var.get()

        stream_props_block = costruisci_blocco_stream_properties(
            selected_quality=selected_quality,
            res_dis=res_dis,
            selected_window=selected_window,
            selected_cutoff=selected_cutoff,
            selected_ntaps=selected_ntaps,
            kaiser_lines=kaiser_lines,
            mix_dis=mix_dis,
            lock_vol_val=lock_vol_val,
            upmix_val=upmix_val,
            monitor_vol_val=monitor_vol_val,
        )

        config_content = f"""# --- 🧬 ⚓ AGGRO DIGITAL: CONFIGURAZIONE SERVER PIPEWIRE (PULITA) ---
# Ottimizzato per: Kubuntu 26.04 LTS | Parametri reali PipeWire SPA

context.properties = {{
    # 1. TIMING E BUFFERING
    default.clock.rate           = {base_rate}
    default.clock.allowed-rates  = [ {rates_str} ]
    default.clock.quantum        = {q_val}
    default.clock.min-quantum    = {min_q}
    default.clock.max-quantum    = {max_q}
    default.clock.quantum-limit  = {limit_q}
    node.autoconnect             = true
}}

{stream_props_block}

# --- 🎯 REGOLE NODI SINK: DITHER PER PROFONDITÀ DI BIT IN USCITA ---
node.rules = [
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S16LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d16}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S24LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d24}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S24_32LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d24}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "S32LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d32}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "F32LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d32}" }} }}
    }},
    {{
        matches = [ {{ media.class = "Audio/Sink" audio.format = "F64LE" }} ]
        actions = {{ update-props = {{ dither.method = "{d32}" }} }}
    }}
]
"""
        os.makedirs(CONFIG_DIR, exist_ok=True)
        os.makedirs(CLIENT_DIR, exist_ok=True)
        os.makedirs(PULSE_DIR, exist_ok=True)

        rimuovi_se_esiste(CLIENT_LINK_PATH)
        rimuovi_se_esiste(PULSE_LINK_PATH)

        with open(CONFIG_PATH, "w") as f:
            f.write(config_content)
        with open(CLIENT_LINK_PATH, "w") as fc:
            fc.write(genera_contenuto_client(stream_props_block))
        with open(PULSE_LINK_PATH, "w") as fp:
            fp.write(genera_contenuto_pulse(q_val, min_q, max_q, stream_props_block, base_rate=base_rate))

        applica_master_clock_virtual_sink()

        if var_jack_active.get():
            os.makedirs(JACK_DIR, exist_ok=True)
            jack_content = genera_contenuto_jack(
                q_val=q_val,
                base_rate=base_rate,
                lock_quantum=var_jack_lock_quantum.get(),
                self_connect=jack_self_connect_var.get() or "allow",
            )
            with open(JACK_CONFIG_PATH, "w") as f:
                f.write(jack_content)
            stato_jack_msg = f"4. {JACK_CONFIG_PATH}"
        else:
            rimuovi_se_esiste(JACK_CONFIG_PATH)
            stato_jack_msg = "4. JACK (disattivato / rimosso)"

        aggiorna_stato_files_ui()
        messagebox.showinfo(
            "Successo",
            f"Configurazione pulita salvata su:\n"
            f"1. Server: {CONFIG_PATH}\n"
            f"2. Client: {CLIENT_LINK_PATH}\n"
            f"3. Pulse:  {PULSE_LINK_PATH}\n"
            f"{stato_jack_msg}",
        )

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
    aggiorna_led_stato()


def get_selected_rates():
    mapping = (
        (var_44100, "44100"),
        (var_88200, "88200"),
        (var_176400, "176400"),
        (var_352800, "352800"),
        (var_48000, "48000"),
        (var_96000, "96000"),
        (var_192000, "192000"),
        (var_384000, "384000"),
    )
    attivi = [r_val for var_r, r_val in mapping if var_r.get()]
    return attivi if attivi else ["48000"]


def applica_preset_tx(rate_hz, quality_val, window_val, chiave_tech, etichetta_stato):
    var_res_bypass.set(False)
    quality_spin.set(quality_val)
    resample_window_var.set(window_val)
    resample_cutoff_spin.set("0.00")
    resample_ntaps_spin.set("0")
    kaiser_tb_spin.set("0.00")
    kaiser_sa_spin.set("0")

    is_48k = str(rate_hz) == "48000"
    var_44100.set(not is_48k)
    var_88200.set(False)
    var_176400.set(False)
    var_352800.set(False)
    var_48000.set(is_48k)
    var_96000.set(False)
    var_192000.set(False)
    var_384000.set(False)

    var_mix_bypass.set(True)
    var_lock_vol_active.set(True)
    var_upmix_active.set(False)

    dither_16_var.set("none")
    dither_24_var.set("none")
    dither_32_var.set("none")

    if "lbl_tx_active_preset" in globals():
        lbl_tx_active_preset.config(
            text=f"Ultimo preset caricato: {etichetta_stato} (ricorda di cliccare 'Salva & Sincronizza Tutto')",
            fg="#007700",
        )

    aggiorna_led_stato()
    aggiorna_testo_spiegazione(chiave_tech)

def aggiorna_testo_spiegazione(chiave):
    txt_exp.config(state="normal")
    txt_exp.delete("1.0", tk.END)
    txt_exp.insert("1.0", DETTAGLI_TECNICI.get(chiave, "Seleziona un'opzione per visualizzare i dettagli tecnici."))
    txt_exp.config(state="disabled")


def verifica_grafo_pw_top():
    try:
        res = subprocess.run(
            ["pw-top", "-b", "-n", "2"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        righe = [r for r in res.stdout.splitlines() if r.strip()]
        output = "\n".join(righe[-25:]) if righe else "Nessun dato restituito da pw-top."
    except Exception as e:
        output = f"Impossibile eseguire pw-top: {e}"

    txt_exp.config(state="normal")
    txt_exp.delete("1.0", tk.END)
    txt_exp.insert("1.0", "• Snapshot live del grafo PipeWire (pw-top -b -n 2):\n" + output)
    txt_exp.config(state="disabled")

def aggiorna_stato_files_ui():
    s_srv = "ATTIVO" if os.path.exists(CONFIG_PATH) else "ASSENTE"
    s_cli = "FILE OK" if os.path.exists(CLIENT_LINK_PATH) else "ASSENTE"
    s_pul = "FILE OK" if os.path.exists(PULSE_LINK_PATH) else "ASSENTE"
    s_jck = "ATTIVO" if os.path.exists(JACK_CONFIG_PATH) else "ASSENTE"
    s_wp = "ATTIVA" if os.path.exists(WP_VIRTUAL_SINK_RULE_PATH) else "ASSENTE"
    lbl_info.config(
        text=(
            f"Stato sincronizzazione file dedicati:\n"
            f"• Server ({s_srv}): {CONFIG_PATH}\n"
            f"• Client ({s_cli}): {CLIENT_LINK_PATH}\n"
            f"• Pulse  ({s_pul}): {PULSE_LINK_PATH}\n"
            f"• JACK   ({s_jck}): {JACK_CONFIG_PATH}\n"
            f"• WirePlumber ({s_wp}): {WP_VIRTUAL_SINK_RULE_PATH}"
        )
    )


def aggiorna_led_stato():
    res_bypass = var_res_bypass.get()
    res_engine_on = not res_bypass
    state_res = "normal" if res_engine_on else "disabled"
    state_cb = "readonly" if res_engine_on else "disabled"
    quality_spin.config(state=state_res)
    resample_window_cb.config(state=state_cb)
    resample_cutoff_spin.config(state=state_res)
    resample_ntaps_spin.config(state=state_res)
    state_kaiser = "normal" if (res_engine_on and resample_window_var.get() == "kaiser") else "disabled"
    kaiser_tb_spin.config(state=state_kaiser)
    kaiser_sa_spin.config(state=state_kaiser)

    mix_bypass = var_mix_bypass.get()
    mix_engine_on = not mix_bypass
    state_mix_sub = "normal" if mix_engine_on else "disabled"
    chk_lock_vol.config(state=state_mix_sub)
    chk_upmix.config(state=state_mix_sub)

    canvas_res.itemconfig(led_res, fill="#00FF00" if res_bypass else "#555555")
    canvas_mix.itemconfig(led_mix, fill="#00FF00" if mix_bypass else "#555555")
    canvas_lock_vol.itemconfig(led_lock_vol, fill="#00FF00" if (mix_engine_on and var_lock_vol_active.get()) else "#555555")
    canvas_up.itemconfig(led_up, fill="#00FF00" if (mix_engine_on and var_upmix_active.get()) else "#555555")

    canvas_44100.itemconfig(led_44100, fill="#00FF00" if var_44100.get() else "#555555")
    canvas_88200.itemconfig(led_88200, fill="#00FF00" if var_88200.get() else "#555555")
    canvas_176400.itemconfig(led_176400, fill="#00FF00" if var_176400.get() else "#555555")
    canvas_352800.itemconfig(led_352800, fill="#00FF00" if var_352800.get() else "#555555")

    canvas_48000.itemconfig(led_48000, fill="#00FF00" if var_48000.get() else "#555555")
    canvas_96000.itemconfig(led_96000, fill="#00FF00" if var_96000.get() else "#555555")
    canvas_192000.itemconfig(led_192000, fill="#00FF00" if var_192000.get() else "#555555")
    canvas_384000.itemconfig(led_384000, fill="#00FF00" if var_384000.get() else "#555555")

    jack_on = var_jack_active.get()
    canvas_jack.itemconfig(led_jack, fill="#00FF00" if jack_on else "#555555")
    canvas_jack_lock.itemconfig(
        led_jack_lock,
        fill="#00FF00" if (jack_on and var_jack_lock_quantum.get()) else "#555555",
    )
    jack_self_connect_cb.config(state="readonly" if jack_on else "disabled")

    q_preview = ent_quantum.get().strip() or "1024"
    rate_preview = get_active_base_rate()
    lbl_jack_preview.config(text=f"Anteprima: node.latency = {q_preview}/{rate_preview}   |   rt.prio = 85")

    if "lbl_active_clock_rate" in globals():
        rates_attivi = get_selected_rates()
        nota_multi = " (priorità predefinita su selezione multipla)" if len(rates_attivi) > 1 else " (frequenza singola ancorata)"
        lbl_active_clock_rate.config(
            text=f"Frequenza Master attiva (default.clock.rate): {rate_preview} Hz{nota_multi}"
        )

    aggiorna_stato_virtual_sink_ui()
    aggiorna_stato_files_ui()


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
    return cv, led, chk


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
    rate_val = get_active_base_rate()
    lbl_vs_params.config(
        text=(
            f'node.description = "⚓ AGGRO: Virtual Sink"   |   audio.rate = {rate_val}   |   '
            f'priority.driver = {prio_val}   |   suspend-timeout = 0'
        )
    )

# Inizializzazione automatica all'avvio
inizializza_ambiente()

# Configurazione GUI principale
root = tk.Tk()
root.title("Aggro Fortezza - Audio Control Center (SPA Reale)")
root.geometry("1280x760")
root.resizable(False, False)

style = ttk.Style()
style.theme_use("clam")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=10, pady=10)

# --- TAB 1: SPA, RESAMPLE & CHANNELMIX ---
tab_spa = ttk.Frame(notebook)
notebook.add(tab_spa, text="SPA, Resample & Channelmix")

lbl_spa_desc = tk.Label(
    tab_spa,
    text="Gestione del resampler nativo SPA di PipeWire, controllo del filtro FIR e opzioni bit-perfect",
    font=("Arial", 10, "bold"),
)
lbl_spa_desc.pack(anchor="w", padx=10, pady=5)

frame_engine = ttk.LabelFrame(tab_spa, text="Motore Nativo SPA: Qualità & Parametri Filtro FIR (Controllo Ringing)")
frame_engine.pack(fill="x", padx=10, pady=5)

f_q_row = ttk.Frame(frame_engine)
f_q_row.pack(fill="x", padx=10, pady=4)
ttk.Label(f_q_row, text="Livello Qualità (resample.quality, da 0 a 14 — default 4):", width=52).pack(side="left", padx=5)
quality_spin = ttk.Spinbox(
    f_q_row,
    from_=0,
    to=14,
    width=6,
    command=lambda: aggiorna_testo_spiegazione("resample.quality"),
)
quality_spin.set(4)
quality_spin.pack(side="left", padx=5)
quality_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.quality"))

f_win_row = ttk.Frame(frame_engine)
f_win_row.pack(fill="x", padx=10, pady=4)
ttk.Label(f_win_row, text="Funzione Finestra Filtro FIR (resample.window):", width=52).pack(side="left", padx=5)
resample_window_choices = ["exp", "blackman", "kaiser"]
resample_window_var = tk.StringVar(value="exp")
resample_window_cb = ttk.Combobox(
    f_win_row,
    textvariable=resample_window_var,
    values=resample_window_choices,
    state="readonly",
    width=12,
)
resample_window_cb.pack(side="left", padx=5)
resample_window_cb.bind("<<ComboboxSelected>>", lambda e: [aggiorna_led_stato(), aggiorna_testo_spiegazione("resample.window")])
resample_window_cb.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.window"))

f_cut_row = ttk.Frame(frame_engine)
f_cut_row.pack(fill="x", padx=10, pady=4)
ttk.Label(f_cut_row, text="Frequenza di Taglio / Roll-off (resample.cutoff, 0.00 = auto, fino a 1.00):", width=52).pack(side="left", padx=5)
resample_cutoff_spin = ttk.Spinbox(
    f_cut_row,
    from_=0.00,
    to=1.00,
    increment=0.01,
    format="%.2f",
    width=6,
    command=lambda: aggiorna_testo_spiegazione("resample.cutoff"),
)
resample_cutoff_spin.set("0.00")
resample_cutoff_spin.pack(side="left", padx=5)
resample_cutoff_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.cutoff"))

f_taps_row = ttk.Frame(frame_engine)
f_taps_row.pack(fill="x", padx=10, pady=4)
ttk.Label(f_taps_row, text="Lunghezza Filtro / Taps (resample.n-taps, 0 = automatico):", width=52).pack(side="left", padx=5)
resample_ntaps_spin = ttk.Spinbox(
    f_taps_row,
    from_=0,
    to=2048,
    increment=16,
    width=6,
    command=lambda: aggiorna_testo_spiegazione("resample.n-taps"),
)
resample_ntaps_spin.set("0")
resample_ntaps_spin.pack(side="left", padx=5)
resample_ntaps_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.n-taps"))

f_kaiser_row = ttk.Frame(frame_engine)
f_kaiser_row.pack(fill="x", padx=10, pady=4)
ttk.Label(f_kaiser_row, text="Kaiser transition-bandwidth (0.00 = auto):", width=38).pack(side="left", padx=5)
kaiser_tb_spin = ttk.Spinbox(
    f_kaiser_row,
    from_=0.00,
    to=0.50,
    increment=0.01,
    format="%.2f",
    width=6,
    command=lambda: aggiorna_testo_spiegazione("resample.kaiser"),
)
kaiser_tb_spin.set("0.00")
kaiser_tb_spin.pack(side="left", padx=5)
kaiser_tb_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.kaiser"))

ttk.Label(f_kaiser_row, text="stopband-attenuation dB (0 = auto):", width=30).pack(side="left", padx=(15, 5))
kaiser_sa_spin = ttk.Spinbox(
    f_kaiser_row,
    from_=0,
    to=200,
    increment=5,
    width=6,
    command=lambda: aggiorna_testo_spiegazione("resample.kaiser"),
)
kaiser_sa_spin.set("0")
kaiser_sa_spin.pack(side="left", padx=5)
kaiser_sa_spin.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("resample.kaiser"))

frame_min_int = ttk.LabelFrame(tab_spa, text="Controllo Percorso Segnale & Minimo Intervento (Bypass / Bit-Perfect)")
frame_min_int.pack(fill="x", padx=10, pady=5)

var_res_bypass = tk.BooleanVar(value=False)
var_mix_bypass = tk.BooleanVar(value=True)
var_lock_vol_active = tk.BooleanVar(value=True)
var_upmix_active = tk.BooleanVar(value=False)

canvas_res, led_res, _ = crea_riga_con_led(
    frame_min_int,
    "Bypass Resampler SPA (resample.disable = true — bit-perfect se il rate coincide)",
    var_res_bypass,
    None,
    "resample.disable",
)
canvas_mix, led_mix, _ = crea_riga_con_led(
    frame_min_int,
    "Bypass Mixer Canali / Bit-Perfect (channelmix.disable = true — stereo puro)",
    var_mix_bypass,
    None,
    "channelmix.disable",
)
canvas_lock_vol, led_lock_vol, chk_lock_vol = crea_riga_con_led(
    frame_min_int,
    "Blocco Volume Channelmix & Monitor (attivo solo se il Bypass Mixer è spento)",
    var_lock_vol_active,
    None,
    "channelmix.lock-volume",
)
canvas_up, led_up, chk_upmix = crea_riga_con_led(
    frame_min_int,
    "Upmixing Stereo Multicanale (attivo solo se il Bypass Mixer è spento)",
    var_upmix_active,
    None,
    "channelmix.upmix",
)

# --- TAB 1B: PRESET STREAMING (TX 96 -> 320 KBPS) ---
tab_tx = ttk.Frame(notebook)
notebook.add(tab_tx, text="Preset Streaming (TX)")

lbl_tx_desc = tk.Label(
    tab_tx,
    text="Profili di trasmissione calibrati da 96 kbps a 320 kbps per famiglie 48.0 kHz e 44.1 kHz",
    font=("Arial", 10, "bold"),
)
lbl_tx_desc.pack(anchor="w", padx=10, pady=5)

frame_tx_cols = ttk.Frame(tab_tx)
frame_tx_cols.pack(fill="x", padx=10, pady=5)

f_tx_48 = ttk.LabelFrame(frame_tx_cols, text="Famiglia 48.0 kHz (Opus / Vorbis / AAC)")
f_tx_48.pack(side="left", fill="both", expand=True, padx=5)

ttk.Button(
    f_tx_48,
    text="96 kbps TX — 48 kHz (Opus → Vorbis / Quality 2, Blackman)",
    command=lambda: applica_preset_tx(
        "48000", 2, "blackman", "preset-tx-96-48k", "96 kbps TX — 48 kHz (Quality 2, Blackman)"
    ),
).pack(fill="x", padx=10, pady=5)

ttk.Button(
    f_tx_48,
    text="192 kbps TX — 48 kHz (Standard Broadcast / Quality 4, Exp)",
    command=lambda: applica_preset_tx(
        "48000", 4, "exp", "preset-tx-192-48k", "192 kbps TX — 48 kHz (Quality 4, Exp)"
    ),
).pack(fill="x", padx=10, pady=5)

ttk.Button(
    f_tx_48,
    text="320 kbps TX — 48 kHz (Master Studio / Quality 8, Kaiser)",
    command=lambda: applica_preset_tx(
        "48000", 8, "kaiser", "preset-tx-320-48k", "320 kbps TX — 48 kHz (Quality 8, Kaiser)"
    ),
).pack(fill="x", padx=10, pady=5)

f_tx_44 = ttk.LabelFrame(frame_tx_cols, text="Famiglia 44.1 kHz (MP3 / CD-FLAC / AAC)")
f_tx_44.pack(side="right", fill="both", expand=True, padx=5)

ttk.Button(
    f_tx_44,
    text="96 kbps TX — 44.1 kHz (MP3 / CD-FLAC / Quality 2, Blackman)",
    command=lambda: applica_preset_tx(
        "44100", 2, "blackman", "preset-tx-96-44k", "96 kbps TX — 44.1 kHz (Quality 2, Blackman)"
    ),
).pack(fill="x", padx=10, pady=5)

ttk.Button(
    f_tx_44,
    text="192 kbps TX — 44.1 kHz (Standard Broadcast / Quality 4, Exp)",
    command=lambda: applica_preset_tx(
        "44100", 4, "exp", "preset-tx-192-44k", "192 kbps TX — 44.1 kHz (Quality 4, Exp)"
    ),
).pack(fill="x", padx=10, pady=5)

ttk.Button(
    f_tx_44,
    text="320 kbps TX — 44.1 kHz (MP3 320 CBR / Quality 8, Kaiser)",
    command=lambda: applica_preset_tx(
        "44100", 8, "kaiser", "preset-tx-320-44k", "320 kbps TX — 44.1 kHz (Quality 8, Kaiser)"
    ),
).pack(fill="x", padx=10, pady=5)

lbl_tx_active_preset = tk.Label(
    tab_tx,
    text="Seleziona un profilo per configurare automaticamente SPA, Clock, Dither e Virtual Sink.",
    font=("Arial", 9, "italic"),
    fg="#444444",
)
lbl_tx_active_preset.pack(anchor="w", padx=15, pady=(8, 4))

# --- TAB 2: CLOCK & FAMIGLIE RATES ---
tab_clock = ttk.Frame(notebook)
notebook.add(tab_clock, text="Clock & Famiglie Rate")

lbl_clock_desc = tk.Label(
    tab_clock,
    text="Selezione delle frequenze di campionamento PCM collegate ai quarzi PLL del DAC",
    font=("Arial", 10, "bold"),
)
lbl_clock_desc.pack(anchor="w", padx=10, pady=5)

frame_families = ttk.Frame(tab_clock)
frame_families.pack(fill="x", padx=10, pady=5)

f_44 = ttk.LabelFrame(frame_families, text="Quarzo PLL 1: Famiglia 44.1 kHz (CD, HD & DXD)")
f_44.pack(side="left", fill="both", expand=True, padx=5)

var_44100 = tk.BooleanVar(value=False)
var_88200 = tk.BooleanVar(value=False)
var_176400 = tk.BooleanVar(value=False)
var_352800 = tk.BooleanVar(value=False)

canvas_44100, led_44100, _ = crea_riga_con_led(f_44, "44100 Hz (Nativo CD)", var_44100, None, "default.clock.allowed-rates")
canvas_88200, led_88200, _ = crea_riga_con_led(f_44, "88200 Hz (x2)", var_88200, None, "default.clock.allowed-rates")
canvas_176400, led_176400, _ = crea_riga_con_led(f_44, "176400 Hz (x4)", var_176400, None, "default.clock.allowed-rates")
canvas_352800, led_352800, _ = crea_riga_con_led(f_44, "352800 Hz / DXD (x8)", var_352800, None, "default.clock.allowed-rates")

f_48 = ttk.LabelFrame(frame_families, text="Quarzo PLL 2: Famiglia 48.0 kHz (Video, Studio & Pro)")
f_48.pack(side="right", fill="both", expand=True, padx=5)

var_48000 = tk.BooleanVar(value=True)
var_96000 = tk.BooleanVar(value=False)
var_192000 = tk.BooleanVar(value=False)
var_384000 = tk.BooleanVar(value=False)

canvas_48000, led_48000, _ = crea_riga_con_led(f_48, "48000 Hz (Nativo Video/Studio)", var_48000, None, "default.clock.allowed-rates")
canvas_96000, led_96000, _ = crea_riga_con_led(f_48, "96000 Hz (x2)", var_96000, None, "default.clock.allowed-rates")
canvas_192000, led_192000, _ = crea_riga_con_led(f_48, "192000 Hz (x4)", var_192000, None, "default.clock.allowed-rates")
canvas_384000, led_384000, _ = crea_riga_con_led(f_48, "384000 Hz (x8)", var_384000, None, "default.clock.allowed-rates")

lbl_active_clock_rate = tk.Label(
    tab_clock,
    text="Frequenza Master attiva (default.clock.rate): 48000 Hz",
    font=("Arial", 9, "bold"),
    fg="#007700",
)
lbl_active_clock_rate.pack(anchor="w", padx=15, pady=(8, 4))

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

ent_quantum.bind("<KeyRelease>", lambda e: aggiorna_led_stato())

frame_jack = ttk.LabelFrame(tab_quantum, text="Client JACK (jack.conf.d — es. BUTT / DAW)")
frame_jack.pack(fill="x", padx=10, pady=5)

var_jack_active = tk.BooleanVar(value=os.path.exists(JACK_CONFIG_PATH))
var_jack_lock_quantum = tk.BooleanVar(value=True)

canvas_jack, led_jack, _ = crea_riga_con_led(
    frame_jack,
    "Genera configurazione JACK (jack.conf.d/99-aggro-fortezza.conf)",
    var_jack_active,
    None,
    "jack",
)
canvas_jack_lock, led_jack_lock, _ = crea_riga_con_led(
    frame_jack,
    "Blocca quantum sui client JACK (node.lock-quantum = true)",
    var_jack_lock_quantum,
    None,
    "jack",
)

f_jack_mode = ttk.Frame(frame_jack)
f_jack_mode.pack(fill="x", padx=10, pady=4)
ttk.Label(f_jack_mode, text="Modalità autoconnessione (jack.self-connect-mode):", width=46).pack(side="left")
jack_self_connect_choices = ["allow", "fail-external", "ignore-external", "fail-all", "ignore-all"]
jack_self_connect_var = tk.StringVar(value="allow")
jack_self_connect_cb = ttk.Combobox(
    f_jack_mode,
    textvariable=jack_self_connect_var,
    values=jack_self_connect_choices,
    state="readonly",
    width=18,
)
jack_self_connect_cb.pack(side="left", padx=5)
jack_self_connect_cb.bind("<<ComboboxSelected>>", lambda e: aggiorna_testo_spiegazione("jack"))
jack_self_connect_cb.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("jack"))

lbl_jack_preview = tk.Label(
    frame_jack,
    text="Anteprima: node.latency = 1024/48000   |   rt.prio = 85",
    font=("Arial", 9, "italic"),
    fg="#444444",
)
lbl_jack_preview.pack(anchor="w", padx=10, pady=(2, 6))

# --- TAB 4: GESTIONE DITHER ---

tab_dither = ttk.Frame(notebook)
notebook.add(tab_dither, text="Gestione Dither")

lbl_dither_desc = tk.Label(
    tab_dither,
    text="Configurazione dei metodi di dithering PipeWire per modalità bit (dither.method)",
    font=("Arial", 10, "bold"),
)
lbl_dither_desc.pack(anchor="w", padx=10, pady=5)

frame_dither_opts = ttk.LabelFrame(tab_dither, text="Selezioni Metodo Dither per Profondità di Bit")
frame_dither_opts.pack(fill="x", padx=10, pady=5)

dither_choices = ["none", "rectangular", "triangular", "triangular-hf", "wannamaker3", "shaped5"]


def create_dither_selector(parent, label_text, default_val):
    f = ttk.Frame(parent)
    f.pack(fill="x", padx=5, pady=5)
    lbl = ttk.Label(f, text=label_text, width=35)
    lbl.pack(side="left", padx=5)
    var = tk.StringVar(value=default_val)
    cb = ttk.Combobox(f, textvariable=var, values=dither_choices, state="readonly", width=20)
    cb.pack(side="left", padx=5)
    cb.bind("<<ComboboxSelected>>", lambda e: aggiorna_testo_spiegazione("dither"))
    cb.bind("<FocusIn>", lambda e: aggiorna_testo_spiegazione("dither"))
    return var


dither_16_var = create_dither_selector(frame_dither_opts, "Formati 16-bit (S16LE):", "none")
dither_24_var = create_dither_selector(frame_dither_opts, "Formati 24-bit (S24LE / S24_32LE):", "none")
dither_32_var = create_dither_selector(frame_dither_opts, "Formati 32-bit / Float (S32LE / F32LE / F64LE):", "none")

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
    text='node.description = "⚓ AGGRO: Virtual Sink"   |   audio.rate = 48000   |   priority.driver = 2000   |   suspend-timeout = 0',
    font=("Arial", 9),
    anchor="w",
)
lbl_vs_params.pack(fill="x", padx=10, pady=6)

# --- TAB 6: SALVATAGGIO, RIPRISTINO E RIMOZIONE ---
tab_control = ttk.Frame(notebook)
notebook.add(tab_control, text="Salvataggio & Gestione")

lbl_ctrl_desc = tk.Label(
    tab_control,
    text="Salvataggio sincronizzato (Server + Client + Pulse + JACK), backup, rimozione e riavvio servizi",
    font=("Arial", 10, "bold"),
)
lbl_ctrl_desc.pack(anchor="center", pady=10)

frame_ctrl_btns = ttk.Frame(tab_control)
frame_ctrl_btns.pack(anchor="center", pady=5)

btn_save = ttk.Button(frame_ctrl_btns, text="Salva & Sincronizza Tutto", command=scrivi_configurazione)
btn_save.pack(side="left", padx=6)

btn_restore = ttk.Button(frame_ctrl_btns, text="Ripristina da Backup", command=ripristina_da_backup)
btn_restore.pack(side="left", padx=6)

btn_remove = ttk.Button(frame_ctrl_btns, text="Rimuovi Tutte le Configurazioni", command=rimuovi_configurazione)
btn_remove.pack(side="left", padx=6)

btn_restart = ttk.Button(tab_control, text="Riavvia PipeWire, Pulse & WirePlumber", command=riavvia_motori_audio)
btn_restart.pack(anchor="center", pady=(12, 2))

btn_pw_top = ttk.Button(tab_control, text="Verifica Grafo Live (pw-top)", command=verifica_grafo_pw_top)
btn_pw_top.pack(anchor="center", pady=(4, 4))

lbl_jack_restart_note = tk.Label(
    tab_control,
    text="Nota: i client JACK già aperti (es. BUTT) vanno chiusi e riaperti per leggere jack.conf.d.",
    font=("Arial", 8, "italic"),
    fg="#666666",
)
lbl_jack_restart_note.pack(anchor="center", pady=(0, 8))

lbl_info = tk.Label(tab_control, text="", font=("Arial", 9, "italic"), fg="#444444", justify="left")
lbl_info.pack(anchor="center", pady=5)

# --- RIQUADRO FISSO CONDIVISO PER LE SPIEGAZIONI DINAMICHE ---
frame_global_exp = ttk.LabelFrame(root, text="Dettaglio Tecnico ed Esaustivo dell'Opzione Selezionata")
frame_global_exp.pack(fill="both", expand=True, padx=10, pady=5)

txt_exp = tk.Text(frame_global_exp, wrap="word", height=5, bg="#f4f4f4", font=("Arial", 9))
txt_exp.pack(fill="both", expand=True, padx=5, pady=5)

txt_exp.insert(
    "1.0",
    "Benvenuto in Aggro Fortezza - Audio Control Center (SPA Reale).\n"
    "Seleziona o clicca una qualsiasi opzione tra i comandi e le schede per visualizzare in questo riquadro "
    "la spiegazione tecnica dettagliata dei parametri effettivamente supportati da PipeWire.",
)
txt_exp.config(state="disabled")


def carica_configurazione_esistente():
    if not os.path.exists(CONFIG_PATH):
        return
    try:
        with open(CONFIG_PATH, "r") as f:
            testo = f.read()

        m_qual = re.search(r"resample\.quality\s*=\s*(\d+)", testo)
        if m_qual:
            quality_spin.set(m_qual.group(1))

        m_win = re.search(r'resample\.window\s*=\s*"([^"]+)"', testo)
        if m_win and m_win.group(1) in resample_window_choices:
            resample_window_var.set(m_win.group(1))

        m_cut = re.search(r"resample\.cutoff\s*=\s*([0-9]+(?:\.[0-9]+)?)", testo)
        if m_cut:
            val_cut = m_cut.group(1)
            if "." not in val_cut:
                val_cut = f"{val_cut}.0"
            resample_cutoff_spin.set(val_cut)

        m_taps = re.search(r"resample\.n-taps\s*=\s*(\d+)", testo)
        if m_taps:
            resample_ntaps_spin.set(m_taps.group(1))

        m_ktb = re.search(
            r"resample\.param\.kaiser\.transition-bandwidth\s*=\s*([0-9]+(?:\.[0-9]+)?)",
            testo,
        )
        if m_ktb:
            val_ktb = m_ktb.group(1)
            if "." not in val_ktb:
                val_ktb = f"{val_ktb}.0"
            kaiser_tb_spin.set(val_ktb)
        else:
            kaiser_tb_spin.set("0.00")

        m_ksa = re.search(
            r"resample\.param\.kaiser\.stopband-attenuation\s*=\s*([0-9]+(?:\.[0-9]+)?)",
            testo,
        )
        if m_ksa:
            kaiser_sa_spin.set(m_ksa.group(1))
        else:
            kaiser_sa_spin.set("0")

        m_rates = re.search(r"default\.clock\.allowed-rates\s*=\s*\[([^\]]+)\]", testo)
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
            (r"default\.clock\.quantum\s*=\s*(\d+)", ent_quantum),
            (r"default\.clock\.min-quantum\s*=\s*(\d+)", ent_min_quantum),
            (r"default\.clock\.max-quantum\s*=\s*(\d+)", ent_max_quantum),
            (r"default\.clock\.quantum-limit\s*=\s*(\d+)", ent_limit_quantum),
        ]:
            m_q = re.search(key, testo)
            if m_q:
                entry.delete(0, tk.END)
                entry.insert(0, m_q.group(1))

        m_res = re.search(r"resample\.disable\s*=\s*(true|false)", testo)
        if m_res:
            var_res_bypass.set(m_res.group(1) == "true")

        m_lock = re.search(r"channelmix\.lock-volume\s*=\s*(true|false)", testo)
        if m_lock:
            var_lock_vol_active.set(m_lock.group(1) == "true")

        m_mix = re.search(r"channelmix\.disable\s*=\s*(true|false)", testo)
        if m_mix:
            var_mix_bypass.set(m_mix.group(1) == "true")

        m_up = re.search(r"channelmix\.upmix\s*=\s*(true|false)", testo)
        if m_up:
            var_upmix_active.set(m_up.group(1) == "true")

        def estrai_dither_formato(formato):
            pattern = (
                rf'matches\s*=\s*\[\s*\{{[^{{}}]*audio\.format\s*=\s*"{formato}"[^{{}}]*\}}\s*\]\s*'
                rf'actions\s*=\s*\{{\s*update-props\s*=\s*\{{[^{{}}]*dither\.method\s*=\s*"([^"]+)"'
            )
            m = re.search(pattern, testo)
            return m.group(1) if m else None

        val_d16 = estrai_dither_formato("S16LE")
        if val_d16 in dither_choices:
            dither_16_var.set(val_d16)

        val_d24 = estrai_dither_formato("S24LE")
        if val_d24 in dither_choices:
            dither_24_var.set(val_d24)

        val_d32 = estrai_dither_formato("S32LE")
        if val_d32 in dither_choices:
            dither_32_var.set(val_d32)

        if os.path.exists(JACK_CONFIG_PATH):
            var_jack_active.set(True)
            with open(JACK_CONFIG_PATH, "r") as fj:
                testo_jack = fj.read()

            m_jlock = re.search(
                r"node\.lock-quantum\s*=\s*(true|false)", testo_jack
            )
            if m_jlock:
                var_jack_lock_quantum.set(m_jlock.group(1) == "true")

            m_jmode = re.search(
                r"jack\.self-connect-mode\s*=\s*([a-z-]+)", testo_jack
            )
            if m_jmode and m_jmode.group(1) in jack_self_connect_choices:
                jack_self_connect_var.set(m_jmode.group(1))
        else:
            var_jack_active.set(False)

    except Exception as e:
        print(f"Avviso lettura config esistente: {e}")

carica_configurazione_esistente()
aggiorna_led_stato()

root.mainloop()
