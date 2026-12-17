"""Draw compact, equal-scale waveform comparisons from the checked-in WAVs."""
import json
from pathlib import Path

import soundfile as sf

svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="396" viewBox="0 0 960 396">',
    '<rect width="960" height="396" fill="#101e2b" rx="14"/>',
]


def label(x, y, s, color="#e6f3f9", size=16):
    svg.append(
        f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" fill="{color}">{s}</text>'
    )


for k, name in enumerate(["filler", "stretch"]):
    top = k * 190
    label(
        24,
        top + 36,
        ["01   Isolated filler + pause", "02   Sustained vowel"][k],
        size=21,
    )
    report = json.loads(Path(f"examples/{name}.json").read_text())
    for pos, key in enumerate(["before", "after"]):
        x, r = sf.read(f"examples/{name}-{key}.wav")
        y = top + 84 + 68 * pos
        label(24, y + 5, key.title())
        label(878, y + 5, f"{len(x) / r:.2f} s")
        color = ["#9fb9d3", "#61ead0"][pos]
        step = 80
        if not pos:
            for e in report["edits"]:
                svg.append(
                    f'<rect x="{100 + e["start"] / step}" y="{y - 31}" width="{(e["end"] - e["start"]) / step}" height="62" fill="#934630"/>'
                )
        path = []
        for i in range(0, len(x), step):
            a = min(29, max(0.5, abs(x[i : i + step]).max() * 65))
            path.append(f"M{100 + i // step} {y - a:.1f}v{2 * a:.1f}")
        svg.append(f'<path stroke="{color}" d="{"".join(path)}"/>')
Path("examples/edits.svg").write_text("".join(svg) + "</svg>")
