# SpeechSplice

[Русская документация](README.ru.md) · [Listen to the examples](#listen) · [Reproduce the comparison](BENCHMARK.md)

Shorten a drawn-out vowel without deleting the word. SpeechSplice looks for stable voiced sounds, distinguishes an isolated “uh” from a vowel inside continuous speech, then aligns the waveform before splicing. It runs offline on CPU with NumPy, SciPy and SoundFile. No model download or account.

## Listen

**Turn on sound in the player** — GitHub may start muted.

Two excerpts from real Russian programming lessons. Each video plays the original first, then the edited audio at the same speed. Orange marks removed audio. These are selected SpeechSplice edits, reviewed against the transcript.

### Hesitations · 13.22 s → 11.81 s

Three isolated fillers removed and one sustained sound shortened. The edited version starts at **0:15**.

https://github.com/user-attachments/assets/d2613c45-13d3-44df-b1df-1856e7c2e9d1

### Sustained vowels · 14.91 s → 13.94 s

Eight vowel edits in a spoken SQLite instruction. The edited version starts at **0:16**.

https://github.com/user-attachments/assets/413bc74b-9b68-43e9-9105-cda3c31c19fa

### Synthetic test clips

![Two waveform comparisons on a common time scale. Rust marks cuts, turquoise shows the result.](examples/edits.svg)

| Synthetic Russian audio | Original WAV | Edited WAV | What changed |
|---|---|---|---|
| «Сейчас… э… откроем проект. Готово.» | [3.77 s](examples/filler-before.wav) | [2.40 s](examples/filler-after.wav) | [600 ms filler and 768 ms of quiet](examples/filler.json) |
| A held «а» between speech segments | [2.23 s](examples/stretch-before.wav) | [1.73 s](examples/stretch-after.wav) | [493 ms removed from a 600 ms hold](examples/stretch.json) |

The clips use eSpeak NG and deliberately repeated waveform cycles. These are engineered examples, not speech-quality or accuracy estimates. [How they were made](tools/demo.py).

## Try it

Python 3.10+ in a fresh virtual environment. From a checkout:

~~~sh
git clone https://github.com/chuikoffru/speechsplice.git
cd speechsplice
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
speechsplice examples/filler-before.wav --pauses
speechsplice examples/stretch-before.wav -o shortened.wav > edits.json
~~~

Without `-o` the command only prints JSON. Output is a new 24-bit WAV at the input rate and channel count. Existing audio files are refused. Use a fresh path for shell redirection too. WAV and FLAC work with standard libsndfile builds. For video, extract audio separately. Editing only its audio will break sync with the original video.

| Option | Effect |
|---|---|
| `--pauses` | Also shorten quiet spans ≥320 ms, leaving approximately 76 ms per side |
| `--keep-fillers` | Skip removal of isolated filler candidates |
| `--target-ms 150` | Aim for a longer remaining vowel. Default 108, range 80–500 |
| `--protect words.json` | Skip edits touching listed intervals, including the crossfade. Example file contents: `[[0.7,1.4],[5.1,6.0]]` in original seconds |

The JSON report uses original sample frames per channel. Each splice blends `[start,start+fade)` into `[end,end+fade)` and removes exactly `end-start` frames. Subtract the cumulative removed frames to locate subsequent cuts in the output. The `seconds` field is rounded for inspection.

## How it works

1. Average channels and resample a detection copy to 16 kHz. Measure RMS, autocorrelation pitch and a smoothed log spectrum every 10 ms over 50 ms Hann windows.
2. Require periodicity above 0.56 and RMS above −39 dBFS. Extend stable runs from 210 ms while pitch, spectrum and level stay consistent. Pitch percentile ratio P85/P15 must stay below 1.45 and level deviation below 4 dB.
3. Classify a 280–1500 ms stable run flanked by low energy as a possible filler. Other runs are shortening candidates. Optional pauses use a separate −40 dBFS threshold.
4. Search for matching phases around both sides of a vowel, penalizing energy jumps and large offsets. Reject correlations below 0.29. Blend the original channels with a 30 ms cosine transition for vowels or a 10 ms linear fade for removals.

## How does it compare?

On the two WAVs above, FFmpeg detected the quiet gap. Silero VAD marked the isolated sound as speech. Uhm returned a filler interval on both examples. SpeechSplice removed the isolated sound and kept a shortened vowel in the second clip. See [timestamps, versions and commands](BENCHMARK.md). Each tool answers a different question.

## Limits and contributing

This is the acoustic part of a Russian lecture editing workflow. It does not include that workflow’s ASR rollback, cough classifier, neural filler detector or video renderer. Review edits before distributing a recording. An isolated word, intentional emphasis, music or a steady instrument can trigger false positives. Changing pitch, very high or low voices, noise and overlapping speakers can hide fillers. The pitch search spans roughly 66–276 Hz. Full input and output arrays live in memory. Start with a short excerpt.

Run `python -m unittest discover -s tests -v`. Contributions with redistributable fixtures, speaker diversity, labeled mistakes and reproducible timing reports are welcome. Keep private recordings out of issues and commits.

[MIT](LICENSE) · Optional baseline tools and the eSpeak NG generator retain their own licenses.
