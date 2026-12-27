"""What the Colab notebook runs. Kept here (not in the notebook) so it is tested.

Steps: check the GPU -> publish "starting" -> load and warm up the models ->
serve the API through a Gradio share link -> show the connection code and
heartbeat until stopped.
"""

from __future__ import annotations

import time
from pathlib import Path

from audiolab.engine.link import make_code
from audiolab.engine.status import (
    ERROR,
    NO_GPU,
    READY,
    STARTING,
    STOPPED,
    EngineStatus,
    new_secret,
    now_iso,
    read_status,
    write_status,
)

COLAB_DRIVE_ROOT = Path("/content/drive/MyDrive")
WORKDIR = Path("/content/audiolab_jobs")
NO_DRIVE_DIR = Path("/content/audiolab_engine")  # status file when Drive isn't connected

_code = ""  # this session's connection code, set by start()


def engine_dir(drive_root: Path = COLAB_DRIVE_ROOT) -> Path:
    if not drive_root.is_dir():
        return NO_DRIVE_DIR
    return drive_root / "AudioLab" / ".engine"


def check_gpu(edir: Path) -> tuple[str, float]:
    """Return (gpu name, VRAM GB), or publish ``no_gpu`` and stop with a clear message."""
    import torch

    if not torch.cuda.is_available():
        write_status(
            edir,
            EngineStatus(
                status=NO_GPU,
                heartbeat_at=now_iso(),
                message="Colab gave this session no GPU.",
            ),
        )
        raise SystemExit(
            "❌ Colab gave this session NO GPU, so the engine is not starting.\n"
            "Your laptop will make sounds instead (Audio Lab shows 'Colab gave no GPU').\n"
            "To try again: Runtime → Change runtime type → T4 GPU → Save, then Run all.\n"
            "If Colab says no GPUs are available, the free tier is busy: try later."
        )
    props = torch.cuda.get_device_properties(0)
    return props.name, props.total_memory / 1024**3


def start(edir: Path, workdir: Path = WORKDIR, share: bool = True, port: int | None = None):
    """Load models, warm up, serve. Returns (url, stop_event)."""
    global _code
    from audiolab.config import load_env
    from audiolab.core.gpu import pick_sfx_model
    from audiolab.core.sfx import SfxGenerator, SfxRequest
    from audiolab.engine.server import serve

    load_env()
    gpu_name, vram = check_gpu(edir)
    print(f"✅ GPU: {gpu_name} ({vram:.0f} GB)")
    write_status(edir, EngineStatus(status=STARTING, gpu_name=gpu_name, heartbeat_at=now_iso()))

    key = pick_sfx_model(vram)
    generator = SfxGenerator(key, "cuda", engine="colab", judge_device="cuda")
    print(f"⏳ Loading {generator.spec.label} and the CLAP judge (first run downloads ~6 GB)…")
    t = time.perf_counter()
    try:
        generator.generate(SfxRequest("short click", seconds=1, accuracy="fast", variations=1))
    except Exception as err:
        write_status(
            edir, EngineStatus(status=ERROR, message=str(err)[:300], heartbeat_at=now_iso())
        )
        raise
    print(f"✅ Models ready in {time.perf_counter() - t:.0f} s")

    secret = new_secret()
    _app, url, stop = serve(generator, edir, secret, gpu_name, workdir, share=share, port=port)
    if share and not url.startswith("https://"):
        stop.set()
        mark_stopped(edir)
        raise SystemExit(
            "❌ Colab could not open a link your laptop can reach. Run this cell again."
        )
    _code = make_code(
        EngineStatus(
            status=READY, url=url, secret=secret, gpu_name=gpu_name, model=generator.spec.repo
        )
    )
    print("✅ Audio Lab engine is running. Your connection code is in step 7, just below.")
    return url, stop


def code_html(code: str) -> str:
    """The code with a Copy button (execCommand: works inside Colab's output frame)."""
    return (
        "<div style='border:2px solid #2563eb;border-radius:12px;padding:12px;max-width:640px;"
        "font-family:sans-serif'><b>Your connection code</b><br>"
        f"<textarea id='al-code' readonly rows='4' onclick='this.select()' style='width:100%;"
        f"box-sizing:border-box;margin:8px 0;font-family:monospace'>{code}</textarea>"
        "<button style='background:#2563eb;color:#fff;border:0;border-radius:8px;"
        "padding:8px 18px;font-weight:600;cursor:pointer' onclick=\"document.getElementById("
        "'al-code').select();this.textContent=document.execCommand('copy')?'Copied ✓':"
        "'Press Ctrl+C to copy'\">Copy code</button></div>"
    )


def show_code(code: str) -> None:
    try:
        from IPython import get_ipython
        from IPython.display import HTML, display

        in_notebook = get_ipython() is not None
    except ImportError:
        in_notebook = False
    if in_notebook:
        display(HTML(code_html(code)))
    else:
        print(code)
    print("👉 On your laptop: Audio Lab → Connect to Colab → paste the code → Connect.")
    print("   Don't share the code. It works until you stop this cell.")
    print("   Keep this tab open while you edit. This cell keeps running: that's normal.")


def mark_stopped(edir: Path) -> None:
    status = read_status(edir) or EngineStatus(status=STOPPED)
    status.status, status.secret, status.heartbeat_at = STOPPED, "", now_iso()
    write_status(edir, status)


def keep_alive(edir: Path, stop, report_every: float = 600) -> None:
    """Block (so 'Run all' stays on this cell) until the Stop button is pressed."""
    if _code:
        show_code(_code)
    try:
        while not stop.is_set():
            stop.wait(report_every)
            print(f"{time.strftime('%H:%M')} engine still running")
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        mark_stopped(edir)
        print("⏹ Engine stopped. Your laptop will make sounds until you run this again.")
