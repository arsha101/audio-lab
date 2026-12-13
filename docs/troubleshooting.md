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
