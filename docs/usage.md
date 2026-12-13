# Using Audio Lab

## Make a sound effect
1. Open **Audio Lab** (Desktop shortcut). Stay on the **SFX** tab.
2. Describe the sound: *what* it is, *how fast/big*, and *texture*.
   Good: `fast cinematic whoosh, airy, short tail`. Weak: `cool sound`.
3. Pick a length (up to 11 s on the laptop) and an accuracy level:
   - **Fast**: 4 tries, quickest.
   - **Balanced** (default): 8 tries, best 4 shown.
   - **Best**: 12 tries, best 4 shown.
4. Click **Generate**. Each result shows the AI judge's verdict:
   🔵 great match · 🩵 good match · 🟠 weak match · 🔴 sounds like noise.
5. Pick a folder (auto-guessed from your prompt), then click **Save #n**.
6. **Open library folder** and drag the WAV into Premiere Pro.

The same **seed** with the same prompt gives the same sound again.
**Regenerate similar** keeps your prompt and tries new seeds.

## In Premiere Pro
Files are WAV, 48 kHz, 24-bit, so they match a standard 48 kHz sequence with no
conforming. The `.json` next to each WAV remembers the prompt and seed.
