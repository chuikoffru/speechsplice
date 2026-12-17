"""Transparent offline speech edits. All edit positions are original sample offsets."""

import argparse
import json
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import binary_closing, gaussian_filter1d
from scipy.signal import correlate, resample_poly


def spans(mask):
    return np.flatnonzero(np.diff(np.r_[0, mask, 0])).reshape(-1, 2)


def features(x):
    win = np.lib.stride_tricks.sliding_window_view(np.pad(x, 400), 800)[::160]
    for i in range(0, len(win), 1000):
        a = win[i : i + 1000]
        rms = 10 * np.log10(np.mean(a * a, axis=1) + 1e-11)
        sp = abs(np.fft.rfft(a * np.hanning(800), 1600))
        ac = np.fft.irfft(sp**2)
        h = np.arange(58, 244)
        z = ac[:, h] / (ac[:, 0:1] + 1e-10) * np.exp((h / 318) ** 2)
        amp = gaussian_filter1d(sp[:, :400], 13, axis=1)[:, ::8]
        f = np.log(amp + amp.max(axis=1, keepdims=True) * 0.02 + 1e-7)
        yield np.c_[rms, z.max(1), 16000 / h[z.argmax(1)], f - f.mean(1, keepdims=True)]


def candidates(x, pauses):
    data = np.vstack(list(features(x)))
    rms, v, p = data[:, :3].T
    f = data[:, 3:]
    if pauses:
        for i, j in spans(rms < -40):
            if j - i >= 32:
                yield "pause", i / 100 + 0.076, j / 100 - 0.076

    def stable(i, j):
        u = f[i:j]
        d = np.mean((u - u.mean(0)) ** 2, 1)
        return (
            d.mean() < 0.17**2
            and d.max() < 0.34**2
            and np.std(rms[i:j]) < 4
            and np.percentile(p[i:j], 85) / np.percentile(p[i:j], 15) < 1.45
        )

    for b, e in spans(binary_closing((v > 0.56) & (rms > -39), np.ones(3))):
        i = b
        while i + 21 <= e:
            j = i + 21
            if not stable(i, j):
                i += 1
                continue
            while j < e and j - i < 300 and stable(i, j + 1):
                j += 1
            isolated = (
                28 <= j - i <= 150
                and min(rms[max(i - 12, 0) : i + 3]) < -36
                and min(rms[j - 3 : j + 14]) < -35
            )
            yield "filler" if isolated else "stretch", i / 100, j / 100
            i = j


def align(x, s, e, target, rate):
    """Maximize waveform correlation with small energy and offset penalties."""
    h = round(0.015 * rate)
    radius = round(700 * rate / 48000)
    best = (-np.inf, None)
    for offset in np.arange(-0.026, 0.027, 0.003):
        i = round((s + target / 2 + offset) * rate)
        j = round((e - target / 2 + offset) * rate)
        if i < h or j < h + radius or j + h + radius > len(x):
            continue
        l = x[i - h : i + h].astype(float)
        r = x[j - h - radius : j + h + radius].astype(float)
        l -= l.mean()
        power = np.maximum(correlate(r * r, np.ones(len(l)), mode="valid"), 1e-14)
        energy = l @ l + 1e-14
        corr = correlate(r, l, mode="valid") / np.sqrt(power * energy)
        k = np.argmax(corr)
        score = corr[k] - 0.055 * abs(np.log(power[k] / energy)) - abs(offset) * 0.65
        if score > best[0]:
            best = score, (i - h, j + k - radius - h, 2 * h, float(corr[k]))
    return best[1]


def detect(audio, rate, pauses=False, target=0.108, keep_fillers=False):
    mono = audio.mean(axis=1)
    g = gcd(rate, 16000)
    a = resample_poly(mono, 16000 // g, rate // g)
    edits = []
    for kind, s, e in sorted(candidates(a, pauses), key=lambda c: c[1]):
        if kind == "stretch":
            if e - s < target + 0.055:
                continue
            pair = align(mono, s, e, target, rate)
            if not pair or pair[3] < 0.29:
                continue
            i, j, n, _ = pair
        else:
            if kind == "filler" and keep_fillers:
                continue
            n = round(rate * 0.010)
            i, j = round(rate * s) - n, round(rate * e) - n
        if (
            i < 0
            or j <= i
            or j + n > len(audio)
            or (edits and i < edits[-1]["end"] + edits[-1]["fade"])
        ):
            continue
        edits.append(
            {
                "kind": kind,
                "start": int(i),
                "end": int(j),
                "fade": n,
                "seconds": [round(i / rate, 5), round(j / rate, 5)],
            }
        )
    return edits


def render(audio, edits):
    parts = []
    pos = 0
    for edit in edits:
        i, j, n = (edit[k] for k in ("start", "end", "fade"))
        if not (0 <= pos <= i < j and n > 0 and j + n <= len(audio)):
            raise ValueError("Invalid edit")
        w = np.linspace(0, 1, n, dtype="float32")[:, None]
        if edit["kind"] == "stretch":
            w = 0.5 - 0.5 * np.cos(np.pi * w)
        parts.extend([audio[pos:i], audio[i : i + n] * (1 - w) + audio[j : j + n] * w])
        pos = j + n
    parts.append(audio[pos:])
    return np.concatenate(parts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument(
        "-o", "--output", type=Path, help="New WAV file. Omit for analysis only."
    )
    p.add_argument("--pauses", action="store_true", help="Also shorten quiet gaps")
    p.add_argument("--keep-fillers", action="store_true")
    p.add_argument("--target-ms", type=int, default=108)
    p.add_argument(
        "--protect",
        type=Path,
        help="JSON array of [start, end] regions in original seconds to preserve",
    )
    args = p.parse_args()
    if not 80 <= args.target_ms <= 500:
        p.error("target must be 80–500 ms")
    if args.output and (args.output.suffix.lower() != ".wav" or args.output.exists()):
        p.error("Specify a new .wav path")
    try:
        x, r = sf.read(args.input, always_2d=True, dtype="float32")
        if not len(x) or r < 8000 or not np.isfinite(x).all():
            raise ValueError("Need finite audio at >= 8 kHz")
        edits = detect(x, r, args.pauses, args.target_ms / 1000, args.keep_fillers)
        if args.protect:
            zones = json.loads(args.protect.read_text(encoding="utf-8"))
            if not isinstance(zones, list) or not all(
                isinstance(z, list)
                and len(z) == 2
                and all(type(v) in (float, int) and np.isfinite(v) for v in z)
                and 0 <= z[0] < z[1]
                for z in zones
            ):
                raise ValueError("Expected [[start_seconds, end_seconds], ...]")
            edits = [
                e
                for e in edits
                if not any(
                    e["start"] < b * r and e["end"] + e["fade"] > a * r
                    for a, b in zones
                )
            ]
        if args.output:
            with args.output.open("xb") as out:
                sf.write(out, render(x, edits), r, format="WAV", subtype="PCM_24")
        print(
            json.dumps(
                {
                    "rate": r,
                    "frames": len(x),
                    "removed": sum(e["end"] - e["start"] for e in edits),
                    "edits": edits,
                },
                indent=2,
            )
        )
    except (OSError, RuntimeError, ValueError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
