# Two controlled probes

The same mono 16 kHz WAVs were passed to each tool locally. Times in seconds on the original timeline. The first file contains an inserted steady “э” at 0.747–1.347 and a quiet gap at 2.451–3.271. The second has a steady “а” at 0.742–1.342 next to speech. [Generator](tools/demo.py) repeats a small section of an eSpeak NG vowel.

| Tool and setting | filler-before.wav | stretch-before.wav |
|---|---|---|
| [FFmpeg 9.0.2 silencedetect](https://ffmpeg.org/ffmpeg-filters.html#silencedetect), −40 dB, 320 ms | Silence 2.451–3.273 | No silence detected |
| [Silero VAD 6.3](https://github.com/snakers4/silero-vad), ONNX, threshold 0.5 | Speech 0.162–0.606, 0.706–1.374, 1.698–2.494, 3.234–3.772 | Speech 0.066–2.226 |
| [Uhm JS 7.0.0](https://desertant.com/models/uhm/), model v1.2.1, one pass at 16 kHz, minConfidence 0.35, minDurationSec 0.10 | Filler 0.740–1.420, score 0.896 | Filler 0.680–1.360, score 0.899 |
| SpeechSplice 0.1.0, --pauses | Filler splice 0.750–1.350, pause splice 2.416–3.184 | Vowel splice 0.790–1.283 |

The last row shows splice anchors, including the offset for blending. FFmpeg reports quiet intervals, Silero speech regions, and Uhm proposed fillers. We did not automatically delete their detections. The single Uhm run is independent of the multi-speed experiment that inspired this project.

Two constructed positives cannot measure precision, recall, naturalness or language coverage. Repeated cycles favor a stability detector. In particular, the first pause edit begins about 35 ms before the deliberately inserted gap. Listen for quiet word endings. A broader test needs human annotations including negative examples, independent speakers and blinded listening.

## Reproduce

From a checkout after installing SpeechSplice, run:

~~~sh
speechsplice examples/filler-before.wav --pauses -o new-filler.wav
speechsplice examples/stretch-before.wav --pauses -o new-stretch.wav
~~~

Optional comparisons require FFmpeg on PATH. Use separate environments. The tested Python baseline used Python 3.11, NumPy 1.26.4, torch 2.5.1, onnxruntime 1.17.3, silero-vad 6.3 and soundfile 0.14.0. Install those packages and run `python tools/compare.py`. For Uhm, check [its terms](https://license.desertant.com) first. With Node 24.21 and `@desert-ant-labs/uhm@7.0.0` installed locally, run `node tools/compare.mjs`. The optional detector may download weights. No Uhm code or weights are bundled.

To regenerate the input WAVs in a scratch checkout, install espeakng-loader 0.2.4 and run `python tools/demo.py`. This overwrites the two input fixtures. For exact comparisons use the committed WAVs. Voice builds and floating-point libraries can vary. Run `python tools/plot.py` to redraw the diagram from the checked-in WAVs and JSON.
