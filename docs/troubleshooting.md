# Troubleshooting

## Generating takes minutes instead of seconds
Another program is using the GPU: another AI tool (e.g. a Demucs/stem-split job),
a game, a render, or browser tabs with video. Audio Lab shows a ⚠️ note when it
sees this. Close or finish the other job and generate again. On a free RTX 3050 (4 GB)
8 tries take about 12 seconds.

## "Hugging Face would not let Audio Lab download ..."
Open https://huggingface.co/stabilityai/stable-audio-open-small, accept the license,
create a **Read** token at https://huggingface.co/settings/tokens and put it in `.env`
as `HF_TOKEN=hf_...`. Restart Audio Lab.

## A model download stops part-way
Audio Lab resumes downloads automatically. Just click Generate again. Downloads use
plain HTTP because Hugging Face's newer "Xet" transfer stalled on unstable connections.

## The badge says "GPU PyTorch not installed yet"
Run `setup.bat` again. It installs the CUDA build of PyTorch.

## Settings shows "AUDIOLAB_DRIVE_PATH holds a web link"
That line in `.env` must be a folder such as `G:\My Drive`, not a link. Fix it and restart.

## The badge says "Colab not running" while the notebook is open
- Is Google Drive for desktop running, and is `AUDIOLAB_DRIVE_PATH` in `.env` set to your
  "My Drive" folder (e.g. `G:\My Drive`)? The laptop finds Colab through that folder.
- Are Colab and Google Drive for desktop signed in to the **same** Google account?
- Drive can take up to a minute to sync the status file; the badge refreshes every 30 s.

## Colab says "NO GPU"
Runtime → Change runtime type → **T4 GPU** → Save → Run all. If Colab has no GPUs free,
the laptop keeps working; try Colab again later.

## Colab stops after a while
Free Colab ends idle sessions (~90 min) and long sessions (a few hours). The laptop takes
over automatically; run the notebook again when you want Colab back.
