"""Audio Lab browser app (Gradio)."""

from __future__ import annotations

import argparse
import inspect
import json
import logging
import logging.handlers
import socket
import urllib.request
import webbrowser

from audiolab import __version__
from audiolab.config import engine_mode, get_settings, load_env, repo_root, save_user_setting
from audiolab.core.gpu import detect_gpu, pick_sfx_model
from audiolab.engine.dispatch import SfxDispatcher
from audiolab.engine.local import get_local_generator, local_badge
from audiolab.engine.selector import Choice
from audiolab.ui.tabs.sfx import build_sfx_tab

TITLE = "Audio Lab"
COLAB_NOTEBOOK = "https://colab.research.google.com/github/arsha101/audio-lab/blob/main/colab/AudioLab_Engine.ipynb"
ENGINE_MODES = [
    ("Auto: Colab first, laptop as backup (recommended)", "auto"),
    ("Colab only", "colab"),
    ("Laptop only", "laptop"),
]
DEFAULT_PORT = 7870  # stemsplit uses 7860, so both can run side by side

CSS = """
#al-header {background: linear-gradient(90deg, #1e3a8a, #2563eb 60%, #38bdf8);
  color: #fff; border-radius: 14px; padding: 18px 22px; margin-bottom: 6px;}
#al-header h1 {color: #fff; margin: 0; font-size: 1.6rem;}
#al-header p {color: #dbeafe; margin: 4px 0 0;}
.al-badge {display: inline-block; background: #dbeafe; color: #1e3a8a;
  border: 1px solid #93c5fd; border-radius: 999px; padding: 4px 12px; font-weight: 600;}
.al-soon {border-left: 4px solid #2563eb; background: #eff6ff; color: #1e3a8a;
  padding: 10px 14px; border-radius: 8px; text-align: left;}
.al-soon * {color: #1e3a8a !important;}
.al-card {border: 1px solid #93c5fd; border-radius: 12px; padding: 8px;}
.al-card-head {font-size: 0.95rem;}
.al-pill {display: inline-block; border: 1px solid; border-radius: 999px;
  padding: 1px 9px; font-weight: 600; font-size: 0.85rem;}
.al-seed {opacity: 0.6; font-size: 0.8rem;}
"""


def _accepts(func, name: str) -> bool:
    try:
        return name in inspect.signature(func).parameters
    except (TypeError, ValueError):
        return False


def _soon(text: str) -> str:
    return f"<div class='al-soon'>{text}</div>"


def engine_badge_html(choice: Choice, gpu) -> str:
    if choice.engine == "colab":
        text = choice.badge
    else:
        text = local_badge(gpu) + (f" · {choice.reason}" if choice.reason else "")
    return f"<span class='al-badge'>{text}</span>"


def build_app():
    import gradio as gr

    load_env()
    settings = get_settings()
    gpu = detect_gpu()
    dispatcher = SfxDispatcher(settings, local=lambda: get_local_generator(gpu), mode=engine_mode)
    theme = gr.themes.Soft(primary_hue="blue", secondary_hue="sky", neutral_hue="slate")

    blocks_options = {"title": TITLE}
    if _accepts(gr.Blocks.__init__, "theme"):  # Gradio < 6 takes theme/css here
        blocks_options.update(theme=theme, css=CSS)

    with gr.Blocks(**blocks_options) as app:
        gr.HTML(
            f"<div id='al-header'><h1>🎧 {TITLE}</h1>"
            "<p>AI sound effects · stem splitter · voice &amp; music separator</p></div>"
        )

        def badge_for(choice: Choice) -> str:
            return engine_badge_html(choice, gpu)

        badge = gr.HTML(badge_for(dispatcher.peek()))
        # Re-read Colab's status file every 30 s so the badge follows it starting/stopping.
        gr.Timer(30).tick(lambda: badge_for(dispatcher.peek()), None, badge)

        with gr.Tabs():
            with gr.Tab("SFX"):
                build_sfx_tab(gr, settings, gpu, dispatcher, badge, badge_for)
            with gr.Tab("Stems"):
                gr.HTML(_soon("<b>Coming in Phase 4.</b> Song → vocals / drums / bass / other."))
            with gr.Tab("Separate"):
                gr.HTML(_soon("<b>Coming in Phase 5.</b> Clip or video → clean voice + music."))
            with gr.Tab("Library"):
                gr.Markdown(f"Saved sounds go to:\n\n`{settings.library_root}`")
            with gr.Tab("Settings"):
                drive = (
                    "using Google Drive"
                    if settings.using_drive
                    else "local folder (set `AUDIOLAB_DRIVE_PATH` in `.env` to use Drive)"
                )
                suggested = settings.suggested_drive or "not found (is Google Drive running?)"
                if settings.drive_problem:
                    gr.HTML(_soon(f"⚠️ {settings.drive_problem}"))
                gr.Markdown("### Where sounds are made")
                mode = gr.Radio(ENGINE_MODES, value=engine_mode(), label="Engine")
                mode_note = gr.Markdown()

                def set_mode(value: str):
                    save_user_setting("engine_mode", value)
                    return "Saved.", badge_for(dispatcher.peek())

                mode.change(set_mode, mode, [mode_note, badge])
                gr.Markdown(
                    f"**Colab engine:** open [the Audio Lab notebook]({COLAB_NOTEBOOK}) in your "
                    "browser (signed in to the same Google account as Google Drive for desktop) "
                    "and click **Runtime → Run all**. The badge at the top turns ☁️ within a "
                    "minute. Colab needs the library on Google Drive (`AUDIOLAB_DRIVE_PATH`)."
                )
                gr.Markdown("### Details")
                gr.Markdown(
                    f"| | |\n|---|---|\n"
                    f"| Library | `{settings.library_root}` — {drive} |\n"
                    f"| Google Drive detected | `{suggested}` |\n"
                    f"| GPU | {gpu.name or 'none'} · {gpu.vram_gb:.1f} GB |\n"
                    f"| PyTorch can use GPU | {'yes' if gpu.torch_cuda else 'not yet'} |\n"
                    f"| SFX model for this GPU | `{pick_sfx_model(gpu.vram_gb)}` |\n"
                    f"| Hugging Face token | {'set' if settings.hf_token_set else 'not set'} |\n"
                    f"| Version | {__version__} |"
                )

    app.audiolab_theme = theme
    return app


def setup_logging() -> None:
    """Full details go to logs/audiolab.log; the UI only shows friendly messages."""
    folder = repo_root() / "logs"
    folder.mkdir(exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        folder / "audiolab.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="audiolab", description="Start the Audio Lab page.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true", help="don't open the browser")
    return parser


def url_for(host: str, port: int) -> str:
    shown = "127.0.0.1" if host in ("0.0.0.0", "") else host
    return f"http://{shown}:{port}/"


def is_running(host: str, port: int) -> bool:
    """True if an Audio Lab page is already served at host:port."""
    try:
        with urllib.request.urlopen(url_for(host, port) + "config", timeout=2) as resp:
            return json.loads(resp.read().decode("utf-8", "replace")).get("title") == TITLE
    except (OSError, ValueError):
        return False


def port_is_free(host: str, port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind((host, port))
        except OSError:
            return False
    return True


def free_port(host: str) -> int:
    with socket.socket() as s:
        s.bind((host, 0))
        return s.getsockname()[1]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    port = args.port
    if is_running(args.host, port):
        print(f"Audio Lab is already running at {url_for(args.host, port)} - opening it.")
        if not args.no_browser:
            webbrowser.open(url_for(args.host, port))
        return 0
    if not port_is_free(args.host, port):
        port = free_port(args.host)
        print(f"Port {args.port} is busy; using {port} instead.")

    setup_logging()
    app = build_app()
    print(
        f"Audio Lab is running at {url_for(args.host, port)}\n"
        "Keep this window open (minimized is fine). Close it to stop Audio Lab."
    )
    options = {}
    if _accepts(app.launch, "theme"):  # Gradio 6+ takes theme/css here
        options.update(theme=app.audiolab_theme, css=CSS)
    app.launch(server_name=args.host, server_port=port, inbrowser=not args.no_browser, **options)
    return 0
