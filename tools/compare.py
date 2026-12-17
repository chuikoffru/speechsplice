"""Optional baselines. Run at repository root with silero-vad, torch and ffmpeg."""

import subprocess

import soundfile as sf
import torch
from silero_vad import get_speech_timestamps, load_silero_vad

model = load_silero_vad(onnx=True)
for name in ("filler", "stretch"):
    path = f"examples/{name}-before.wav"
    x, sr = sf.read(path, dtype="float32")
    print(
        name,
        "speech",
        get_speech_timestamps(
            torch.from_numpy(x),
            model,
            sampling_rate=sr,
            return_seconds=True,
            time_resolution=3,
            threshold=0.5,
        ),
    )
    log = subprocess.run(
        [
            "ffmpeg",
            "-i",
            path,
            "-af",
            "silencedetect=n=-40dB:d=0.32",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    print(
        name,
        "silence",
        [l.split("]")[-1] for l in log.stderr.splitlines() if "silence_" in l],
    )
