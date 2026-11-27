"""Motor de síntese sonora royalty-free + medidor de pico para alinhamento cirúrgico de SFX.

Todos os efeitos retornam `(stereo_f32, pico_s)` onde `pico_s` é o tempo exato até o pico de energia,
permitindo que o `tarkov.py` posicione whooshes e risers em `t_evento - pico_s` .
Usa FFT pura em NumPy (zero dependência de scipy).
"""
import math
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100


def lowpass(x: np.ndarray, cutoff_hz: float, sr: int = SR) -> np.ndarray:
    n = len(x)
    if n == 0:
        return x
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    gain = 1.0 / np.sqrt(1.0 + (freqs / max(1.0, cutoff_hz)) ** 8)
    return np.fft.irfft(spec * gain, n=n)


def bandpass(x: np.ndarray, f_lo: float, f_hi: float, sr: int = SR) -> np.ndarray:
    n = len(x)
    if n == 0:
        return x
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    lp = 1.0 / np.sqrt(1.0 + (freqs / max(1.0, f_hi)) ** 8)
    hp = 1.0 / np.sqrt(1.0 + (max(1.0, f_lo) / np.maximum(freqs, 1e-3)) ** 8)
    return np.fft.irfft(spec * lp * hp, n=n)


def write_wav(path: Path, stereo_f32: np.ndarray, sr: int = SR) -> None:
    clipped = np.clip(stereo_f32, -0.99, 0.99)
    pcm16 = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())


def load_external_sfx(path: Path, gain: float = 1.0, sr: int = SR) -> tuple[np.ndarray, float]:
    """Lê qualquer arquivo de som (.wav/.mp3/.ogg), remove silêncio inicial (< -45 dBFS) e mede o pico."""
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True, check=True,
    )
    arr = np.frombuffer(r.stdout, dtype=np.float32).copy()
    if len(arr) % 2:
        arr = arr[:-1]
    st = arr.reshape(-1, 2) * float(gain)
    if len(st) == 0:
        return np.zeros((1, 2), dtype=np.float32), 0.0
    mono = np.abs(st).mean(axis=1)
    thresh = 10 ** (-45.0 / 20.0)
    idx_active = np.where(mono > thresh)[0]
    if len(idx_active) > 0:
        st = st[idx_active[0]:]
        mono = mono[idx_active[0]:]
    win = max(1, int(0.015 * sr))
    env = np.convolve(mono, np.ones(win, dtype=np.float32) / win, mode="same")
    pico_s = float(np.argmax(env)) / sr
    return st.astype(np.float32), pico_s


# ================================================================ BIBLIOTECA DE SFX SINTÉTICOS
def sfx_sub_drop(dur: float = 1.50, f0: float = 112.0, f1: float = 33.0, gain: float = 0.48, seed: int = 42):
    """Impacto sub-grave cinematográfico para gancho slow-mo ou abertura de loop."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    k = math.log(f1 / f0) / dur
    ph = 2.0 * math.pi * f0 * (np.exp(k * t) - 1.0) / k
    sub = np.sin(ph) + 0.28 * np.sin(2.0 * ph) * np.exp(-t * 5.8)
    rng = np.random.default_rng(seed)
    rumble = lowpass(rng.standard_normal(n), 220.0) * 0.35 * np.exp(-t * 3.0)
    env = (1.0 - np.exp(-t / 0.014)) * np.exp(-t * 2.05)
    sig = np.tanh((sub + rumble) * 1.48) * env * gain
    return np.column_stack([sig, sig]).astype(np.float32), 0.02


def sfx_bass_hit(dur: float = 0.88, f0: float = 98.0, f1: float = 36.0, gain: float = 0.44, seed: int = 19):
    """Boom seco de impacto para retorno pós-silêncio dramático ou revelação."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    k = math.log(f1 / f0) / dur
    ph = 2.0 * math.pi * f0 * (np.exp(k * t) - 1.0) / k
    sub = np.sin(ph) + 0.35 * np.sin(2.0 * ph) * np.exp(-t * 9.0)
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t * 3.8)
    sig = np.tanh(sub * 1.6) * env * gain
    return np.column_stack([sig, sig]).astype(np.float32), 0.015


def sfx_whoosh(dur: float = 0.30, gain: float = 0.22, seed: int = 11, dark: bool = False):
    """Whoosh estéreo filtrado; pico cravado em 50% da duração para alinhar exatamente no corte."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(seed)
    bp = bandpass(rng.standard_normal(n), 160.0 if dark else 220.0, 1100.0 if dark else 1450.0)
    env = np.sin(math.pi * (t / dur)) ** 1.85
    bp = bp / (np.sqrt(np.mean(bp ** 2)) + 1e-6) * env * gain * 0.25
    pan = np.linspace(0.32, 0.68, n)
    st = np.column_stack([bp * (1.0 - pan) * 1.4, bp * pan * 1.4]).astype(np.float32)
    return st, dur * 0.50


def sfx_shutter(gain: float = 0.35, seed: int = 77):
    """Clique duplo de obturador fotográfico para Polaroids e documentos de arquivo."""
    dur = 0.22
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(seed)
    n1 = bandpass(rng.standard_normal(n), 900.0, 5500.0) * np.exp(-t * 65.0)
    n2 = bandpass(rng.standard_normal(n), 700.0, 4200.0) * np.exp(-np.maximum(0.0, t - 0.055) * 55.0) * (t >= 0.055)
    sig = np.tanh((n1 + 0.8 * n2) * 2.2) * gain
    return np.column_stack([sig, sig]).astype(np.float32), 0.01


def sfx_ping(gain: float = 0.20, freq: float = 1320.0):
    """Ping agudo limpo para mira térmica, radar ou destaque tecnológico."""
    dur = 0.45
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    sig = np.sin(2.0 * math.pi * freq * t) * (1.0 - np.exp(-t / 0.005)) * np.exp(-t * 9.5) * gain
    return np.column_stack([sig * 0.9, sig * 1.1]).astype(np.float32), 0.01


def sfx_pop(gain: float = 0.26):
    """Pop suave orgânico para entrada de pílulas, cards, checklists e legendas interativas."""
    dur = 0.14
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f_glide = 190.0 + 360.0 * (1.0 - np.exp(-t * 48.0))
    ph = 2.0 * math.pi * np.cumsum(f_glide) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t * 28.0)
    sig = np.tanh(np.sin(ph) * 1.3) * env * gain
    return np.column_stack([sig, sig]).astype(np.float32), 0.008


def sfx_click(gain: float = 0.24, seed: int = 51):
    """Clique mecânico curto de interface/teclado para botões e digitação."""
    dur = 0.08
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    rng = np.random.default_rng(seed)
    bp = bandpass(rng.standard_normal(n), 1400.0, 6800.0)
    sig = np.tanh(bp * np.exp(-t * 95.0) * 2.5) * gain
    return np.column_stack([sig, sig]).astype(np.float32), 0.004


def sfx_riser(dur: float = 1.65, gain: float = 0.36, seed: int = 33):
    """Riser de tensão que cresce até o corte seco final (ideal para costura de loop infinito!)."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    u = t / dur
    f_inst = 95.0 + 380.0 * (u ** 2.2)
    ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
    rng = np.random.default_rng(seed)
    air = bandpass(rng.standard_normal(n), 250.0, 2400.0)
    air = air / (np.sqrt(np.mean(air ** 2)) + 1e-6) * 0.28
    env = (u ** 2.1) * (1.0 - np.exp(-(dur - t) / 0.015))
    sig = (0.55 * np.sin(ph) + air) * env * gain
    return np.column_stack([sig * 0.95, sig * 1.05]).astype(np.float32), dur - 0.02


def build_sfx_item(item: dict) -> tuple[np.ndarray, float, str]:
    """Constrói um SFX pelo tipo do catálogo ou carrega arquivo `.wav/.mp3` externo."""
    tipo = item.get("tipo", "whoosh")
    gain = float(item.get("gain", 0.30))
    dur = float(item.get("dur", 0.0))
    seed = int(item.get("seed", 11))
    if item.get("arquivo"):
        st, pico = load_external_sfx(Path(item["arquivo"]), gain=gain)
        return st, pico, item.get("alinhar", "pico" if "whoosh" in tipo else "inicio")
    if tipo in ("sub_drop", "horror_drop"):
        st, pico = sfx_sub_drop(dur=dur or 1.50, gain=gain, seed=seed)
        return st, pico, item.get("alinhar", "inicio")
    if tipo == "bass_hit":
        st, pico = sfx_bass_hit(dur=dur or 0.88, gain=gain, seed=seed)
        return st, pico, item.get("alinhar", "inicio")
    if tipo in ("whoosh", "dark_whoosh"):
        st, pico = sfx_whoosh(dur=dur or 0.30, gain=gain, seed=seed, dark=(tipo == "dark_whoosh"))
        return st, pico, item.get("alinhar", "pico")
    if tipo in ("shutter", "camera_shutter"):
        st, pico = sfx_shutter(gain=gain, seed=seed)
        return st, pico, item.get("alinhar", "inicio")
    if tipo in ("ping", "thermal_ping"):
        st, pico = sfx_ping(gain=gain, freq=float(item.get("freq", 1320.0)))
        return st, pico, item.get("alinhar", "inicio")
    if tipo == "pop":
        st, pico = sfx_pop(gain=gain)
        return st, pico, item.get("alinhar", "inicio")
    if tipo in ("click", "clique"):
        st, pico = sfx_click(gain=gain, seed=seed)
        return st, pico, item.get("alinhar", "inicio")
    if tipo in ("riser", "loop_riser"):
        st, pico = sfx_riser(dur=dur or 1.65, gain=gain, seed=seed)
        return st, pico, item.get("alinhar", "pico")
    raise ValueError(f"Tipo de SFX desconhecido: {tipo}")


# ================================================================ TRILHAS DE FUNDO ROYALTY-FREE
def synth_action_music(total_dur: float, bpm: float = 118.0, target_dbfs: float = -16.5) -> np.ndarray:
    """Trilha eletrônica/synthwave pulsante em Fá menor para cortes dinâmicos de gameplay."""
    n = int(round(total_dur * SR))
    t = np.linspace(0, total_dur, n, endpoint=False)
    beat_dur = 60.0 / bpm
    sixteenth = beat_dur / 4.0
    bar_freqs = [43.65, 43.65, 34.65, 38.89]
    bar_dur = beat_dur * 4.0

    bass = np.zeros(n, dtype=np.float64)
    kick = np.zeros(n, dtype=np.float64)
    hat = np.zeros(n, dtype=np.float64)

    for s in range(int(total_dur / sixteenth) + 1):
        t0 = s * sixteenth
        i0 = int(t0 * SR)
        if i0 >= n:
            break
        ln = min(int(sixteenth * 0.92 * SR), n - i0)
        tt = np.linspace(0, ln / SR, ln, endpoint=False)
        f = bar_freqs[int(t0 / bar_dur) % len(bar_freqs)]
        accent = 1.0 if (s % 4 == 0) else (0.78 if (s % 2 == 0) else 0.52)
        env = (1.0 - np.exp(-tt / (0.025 if s % 4 == 0 else 0.008))) * np.exp(-tt * (7.0 if s % 4 == 0 else 10.5))
        w = np.sin(2 * math.pi * f * tt) + 0.42 * np.sin(4 * math.pi * f * tt) + 0.16 * np.sin(6 * math.pi * f * tt)
        bass[i0:i0 + ln] += np.tanh(w * 1.2) * env * accent

    rng = np.random.default_rng(123)
    for b in range(int(total_dur / beat_dur) + 1):
        i0 = int(b * beat_dur * SR)
        if i0 < n:
            ln = min(int(0.24 * SR), n - i0)
            tt = np.linspace(0, ln / SR, ln, endpoint=False)
            ph = 2 * math.pi * np.cumsum(46.0 + 95.0 * np.exp(-tt * 34.0)) / SR
            kick[i0:i0 + ln] += np.tanh(np.sin(ph) * 1.35) * (1.0 - np.exp(-tt / 0.003)) * np.exp(-tt * 15.0)
        ih = int((b + 0.5) * beat_dur * SR)
        if ih < n:
            ln = min(int(0.045 * SR), n - ih)
            tt = np.linspace(0, ln / SR, ln, endpoint=False)
            h = bandpass(rng.standard_normal(ln), 4500.0, 12000.0)
            hat[ih:ih + ln] += h * np.exp(-tt * 75.0) * 0.06

    pad = (
        0.45 * np.sin(2 * math.pi * 87.31 * t)
        + 0.30 * np.sin(2 * math.pi * 130.81 * t + 0.4)
        + 0.18 * np.sin(2 * math.pi * 207.65 * t + 1.1)
    ) * (0.85 + 0.15 * np.sin(2 * math.pi * 0.25 * t))

    mix_l = 0.55 * bass + 0.62 * kick + 0.14 * pad + 0.9 * hat
    mix_r = 0.55 * bass + 0.62 * kick + 0.14 * np.roll(pad, 240) + 1.1 * hat
    st = np.column_stack([mix_l, mix_r]).astype(np.float32)
    rms = np.sqrt(np.mean(st ** 2)) + 1e-9
    st *= (10 ** (target_dbfs / 20.0)) / rms
    return st


def synth_horror_score(total_dur: float, target_dbfs: float = -16.0) -> np.ndarray:
    """Trilha dark/mistério em Ré menor + trítono com crossfade de 80ms na borda para loop infinito."""
    n = int(round(total_dur * SR))
    t = np.linspace(0, total_dur, n, endpoint=False)
    lfo1 = 0.65 + 0.35 * np.sin(2 * math.pi * (2.0 / max(1.0, total_dur)) * t)
    lfo2 = 0.50 + 0.50 * np.sin(2 * math.pi * (3.0 / max(1.0, total_dur)) * t + 1.2)

    drone_l = (
        0.58 * np.sin(2 * math.pi * 36.71 * t)
        + 0.30 * np.sin(2 * math.pi * 55.00 * t) * lfo1
        + 0.22 * np.sin(2 * math.pi * 73.42 * t + 0.3 * np.sin(2 * math.pi * 0.18 * t))
        + 0.16 * np.sin(2 * math.pi * 103.83 * t) * lfo2
    )
    drone_r = (
        0.58 * np.sin(2 * math.pi * 36.71 * t)
        + 0.30 * np.sin(2 * math.pi * 55.08 * t) * lfo1
        + 0.22 * np.sin(2 * math.pi * 73.35 * t + 0.3 * np.cos(2 * math.pi * 0.18 * t))
        + 0.16 * np.sin(2 * math.pi * 103.95 * t) * lfo2
    )
    vib = 0.004 * np.sin(2 * math.pi * 5.2 * t)
    eerie_l = (
        0.12 * np.sin(2 * math.pi * 311.13 * (1 + vib) * t)
        + 0.10 * np.sin(2 * math.pi * 415.30 * (1 - vib) * t)
    ) * (0.45 + 0.55 * np.sin(2 * math.pi * (4.0 / max(1.0, total_dur)) * t) ** 2)
    eerie_r = (
        0.12 * np.sin(2 * math.pi * 311.60 * (1 - vib) * t)
        + 0.10 * np.sin(2 * math.pi * 414.80 * (1 + vib) * t)
    ) * (0.45 + 0.55 * np.cos(2 * math.pi * (4.0 / max(1.0, total_dur)) * t) ** 2)

    hb = np.zeros(n, dtype=np.float64)
    beats = max(8, int(round(total_dur / 0.94)))
    beat_p = total_dur / beats
    for b in range(beats):
        t0 = b * beat_p
        for dt_off, amp in [(0.0, 0.48), (0.23, 0.32)]:
            i0 = int((t0 + dt_off) * SR)
            if i0 >= n:
                break
            ln = min(int(0.20 * SR), n - i0)
            tt = np.linspace(0, ln / SR, ln, endpoint=False)
            ph = 2 * math.pi * np.cumsum(42.0 + 38.0 * np.exp(-tt * 28.0)) / SR
            env = (1.0 - np.exp(-tt / 0.006)) * np.exp(-tt * 16.0)
            hb[i0:i0 + ln] += np.sin(ph) * env * amp * (1.25 if t0 >= total_dur * 0.6 else 1.0)

    bells_l = np.zeros(n, dtype=np.float64)
    bells_r = np.zeros(n, dtype=np.float64)
    pitches = [293.66, 311.13, 233.08, 220.00, 207.65, 146.83, 155.56]
    nt = 2.45
    k_note = 0
    while nt < total_dur - 1.5:
        nf = pitches[k_note % len(pitches)]
        i0 = int(nt * SR)
        ln = min(int(2.6 * SR), n - i0)
        tt = np.linspace(0, ln / SR, ln, endpoint=False)
        tone = (
            0.65 * np.sin(2 * math.pi * nf * tt)
            + 0.25 * np.sin(2 * math.pi * nf * 2.003 * tt) * np.exp(-tt * 2.2)
            + 0.12 * np.sin(2 * math.pi * nf * 2.995 * tt) * np.exp(-tt * 3.5)
        )
        env = (1.0 - np.exp(-tt / 0.012)) * np.exp(-tt * 1.35)
        bells_l[i0:i0 + ln] += tone * env * 0.17
        bells_r[i0:i0 + ln] += np.roll(tone, min(350, max(1, ln - 1))) * env * 0.17
        nt += 3.6
        k_note += 1

    mix_l = lowpass(drone_l, 260.0) + lowpass(eerie_l, 1600.0) + hb + bells_l
    mix_r = lowpass(drone_r, 260.0) + lowpass(eerie_r, 1600.0) + hb + bells_r
    st = np.column_stack([mix_l, mix_r]).astype(np.float32)

    cf = min(int(0.08 * SR), n // 4)
    if cf > 0:
        ramp = np.linspace(0.0, 1.0, cf, dtype=np.float32)[:, None]
        st[:cf] = st[:cf] * ramp + st[-cf:] * (1.0 - ramp)

    rms = np.sqrt(np.mean(st ** 2)) + 1e-9
    st *= (10 ** (target_dbfs / 20.0)) / rms
    return st
