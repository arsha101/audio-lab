# Manual test checklist (model features)

Automated tests (`pytest`) never download models. Check these by hand after changes:

- [ ] `run.bat` / Desktop shortcut opens the page; clicking again reopens the same page.
- [ ] Badge shows the GPU without "GPU PyTorch not installed yet".
- [ ] SFX: "fast cinematic whoosh" gives 4 players, mostly great/good match.
- [ ] A Balanced run on the RTX 3050 finishes in under ~1 minute after the first load.
- [ ] Save writes `<library>/library/sfx/<folder>/<name>_<id>.wav` + `.json`;
      Windows file properties show 48 kHz, 24-bit.
- [ ] The WAV imports into a 48 kHz Premiere sequence and plays without clicks.
- [ ] Empty `HF_TOKEN` gives a clear message about the token, not a traceback.
