# Phonon 31M Voice Adapter (`phonon-31m`)

Free local CPU TTS using Gradium Phonon 31M (`pip install ptts`, Apache 2.0, ~65 MB cached weights, no PyTorch or `espeak-ng`). Runs ~4× real-time on a 2-vCPU GitHub Actions runner (~3 minutes for a full 14-minute episode).

## Curated Voice Samples

All samples are 24 kHz mono rendered with the default `broadcast` mastering chain (`core/render.py`):

| Voice | Accent / Style | Sample |
|---|---|---|
| **Juniper** *(default)* | US Female — warm, resonant, personable | [samples/juniper.mp3](samples/juniper.mp3) |
| **Miles** | US Male — resonant, decisive, dynamic | [samples/miles.mp3](samples/miles.mp3) |
| **Bryony** | UK Female — rich mid-range, close-mic, relaxed | [samples/bryony.mp3](samples/bryony.mp3) |
| **Edwin** | UK Male — firm, tidy news articulation | [samples/edwin.mp3](samples/edwin.mp3) |

Phonon 31M includes 37 English voices in total (`python3 -c "import ptts; print([v['name'] for v in ptts.catalog_voices() if v['language']=='en'])"`).

https://github.com/user-attachments/assets/8b8c6b83-1223-4d41-8251-25402b41e590
