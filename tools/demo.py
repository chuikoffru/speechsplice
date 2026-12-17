"""Generate public fixtures without recording anyone. Requires espeakng-loader==0.2.4."""

import ctypes as c
from pathlib import Path

import espeakng_loader as loader
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

lib = c.CDLL(str(loader.get_library_path()))
rate = lib.espeak_Initialize(2, 0, str(Path(loader.get_data_path()).parent).encode(), 0)
if rate <= 0 or lib.espeak_SetVoiceByName(b"ru"):
    raise RuntimeError("Russian voice unavailable")
parts = []


@c.CFUNCTYPE(c.c_int, c.POINTER(c.c_short), c.c_int, c.c_void_p)
def capture(samples, count, events):
    if samples and count:
        parts.append(np.ctypeslib.as_array(samples, shape=(count,)).copy())
    return 0


lib.espeak_SetSynthCallback(capture)


def say(text):
    parts.clear()
    s = text.encode()
    if lib.espeak_Synth(s, c.c_size_t(len(s) + 1), 0, 1, 0, 1, None, None):
        raise RuntimeError(text)
    a = resample_poly(np.concatenate(parts).astype(float) / 32768, 16000, rate)
    z = np.flatnonzero(abs(a) > 0.005)
    return a[z[0] : z[-1] + 1]


def gap(t):
    return np.zeros(round(t * 16000))


def hold(text):
    a = say(text)
    i = np.argmax(np.convolve(a * a, np.ones(400), "same"))
    b = a[i - 400 : i + 400]
    if len(b) != 800:
        raise ValueError(i)
    # Repeat whole pitch cycles at a positive zero crossing.
    z = np.flatnonzero((b[:-1] < 0) & (b[1:] >= 0))
    start = z[0]
    end = max(
        z[z > start + 250],
        key=lambda j: np.dot(b[start : start + 80], b[j : j + 80]) if j < 720 else -1,
    )
    y = np.resize(b[start:end], 9600)
    y[:320] *= np.linspace(0, 1, 320)
    y[-320:] *= np.linspace(1, 0, 320)
    return y


for name, seq in [
    (
        "filler",
        [
            say("Сейчас"),
            gap(0.19),
            hold("э"),
            gap(0.18),
            say("откроем проект."),
            gap(0.82),
            say("Готово."),
        ],
    ),
    ("stretch", [say("Нажмите н"), hold("а"), say("кнопку справа.")]),
]:
    t = 0.12
    for a in seq:
        print(name, round(t, 3), round(t + len(a) / 16000, 3))
        t += len(a) / 16000
    sf.write(
        f"examples/{name}-before.wav",
        np.concatenate([gap(0.12), *seq, gap(0.14)]),
        16000,
    )
