"""The engine API that runs inside Colab (or any GPU box).

It is a small Gradio app with two hidden API endpoints, ``/health`` and
``/sfx``. Every call must carry the session secret from engine.json; anything
else is rejected, so the public share link is useless to anyone without
access to the owner's Google Drive.
"""

from __future__ import annotations

import hmac
import json
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path

import soundfile as sf

from audiolab.core.postfx import TARGET_SR
from audiolab.core.sfx import SfxGenerator, SfxRequest
from audiolab.engine.status import READY, EngineStatus, now_iso, write_status

HEARTBEAT_SECONDS = 60


def check_secret(given: str, expected: str) -> bool:
    return bool(expected) and hmac.compare_digest(str(given or ""), expected)


def results_to_files(results, out_dir: Path) -> tuple[list[str], list[dict]]:
    """Write each result as a lossless 32-bit float WAV plus its metadata."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths, metas = [], []
    for i, r in enumerate(results):
        path = out_dir / f"{i}.wav"
        sf.write(path, r.audio, TARGET_SR, subtype="FLOAT")
        paths.append(str(path))
        metas.append({**r.meta, "noise_score": r.verdict.noise_score})
    return paths, metas


def build_engine_app(generator: SfxGenerator, secret: str, gpu_name: str, workdir: Path):
    import gradio as gr

    def guard(key: str) -> None:
        if not check_secret(key, secret):
            time.sleep(1)  # slow down guessing
            raise gr.Error("Not authorized.")

    def health(key: str) -> str:
        guard(key)
        return json.dumps({"ok": True, "gpu": gpu_name, "model": generator.spec.repo})

    def sfx(key, prompt, negative, seconds, accuracy, seed, variations):
        guard(key)
        req = SfxRequest(
            prompt=prompt,
            negative_prompt=negative or "",
            seconds=float(seconds),
            accuracy=accuracy,
            seed=int(seed) if seed else None,
            variations=int(variations),
        )
        try:
            results = generator.generate(req)
        except ValueError as err:
            raise gr.Error(str(err)) from err
        paths, metas = results_to_files(results, workdir / uuid.uuid4().hex[:12])
        return paths, json.dumps(metas)

    with gr.Blocks(title="Audio Lab Engine") as app:
        gr.Markdown("Audio Lab engine is running. Use it from the Audio Lab app on your laptop.")
        key = gr.Textbox(visible=False)
        prompt = gr.Textbox(visible=False)
        negative = gr.Textbox(visible=False)
        seconds = gr.Number(visible=False)
        accuracy = gr.Textbox(visible=False)
        seed = gr.Number(visible=False)
        variations = gr.Number(visible=False)
        health_out = gr.Textbox(visible=False)
        files_out = gr.File(file_count="multiple", visible=False)
        meta_out = gr.Textbox(visible=False)
        health_btn = gr.Button(visible=False)
        sfx_btn = gr.Button(visible=False)
        health_btn.click(
            health, [key], health_out, api_name="health", api_visibility="undocumented"
        )
        sfx_btn.click(
            sfx,
            [key, prompt, negative, seconds, accuracy, seed, variations],
            [files_out, meta_out],
            api_name="sfx",
            api_visibility="undocumented",
            concurrency_limit=1,  # one GPU: run jobs one at a time
        )
    return app


def start_heartbeat(
    engine_dir: Path,
    status: EngineStatus,
    stop: threading.Event,
    interval: float = HEARTBEAT_SECONDS,
) -> threading.Thread:
    """Rewrite engine.json every ``interval`` seconds so the laptop knows we're alive."""

    def write_once() -> None:
        status.heartbeat_at = now_iso()
        try:
            write_status(engine_dir, status)
        except OSError:
            pass  # Drive hiccup: try again next beat

    def beat() -> None:
        while not stop.wait(interval):
            write_once()

    write_once()  # publish before returning, so engine.json exists as soon as we're up

    thread = threading.Thread(target=beat, name="audiolab-heartbeat", daemon=True)
    thread.start()
    return thread


def serve(
    generator: SfxGenerator,
    engine_dir: Path,
    secret: str,
    gpu_name: str,
    workdir: Path,
    share: bool = True,
    port: int | None = None,
    on_ready: Callable[[str], None] | None = None,
):
    """Launch the API, publish engine.json, keep the heartbeat going. Returns (app, url, stop)."""
    app = build_engine_app(generator, secret, gpu_name, workdir)
    app.queue()
    _, local_url, share_url = app.launch(
        share=share,
        server_port=port,
        prevent_thread_lock=True,
        quiet=True,
        allowed_paths=[str(workdir)],
    )
    url = share_url or local_url
    status = EngineStatus(
        status=READY,
        url=url,
        secret=secret,
        gpu_name=gpu_name,
        model=generator.spec.repo,
        started_at=now_iso(),
    )
    stop = threading.Event()
    start_heartbeat(engine_dir, status, stop)
    if on_ready:
        on_ready(url)
    return app, url, stop
