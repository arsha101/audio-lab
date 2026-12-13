"""SFX tab: describe a sound -> 4 AI-checked variations -> save for Premiere."""

from __future__ import annotations

import logging
import os

from audiolab.config import Settings, ensure_library
from audiolab.core.gpu import (
    GpuInfo,
    busy_gpu_warning,
    free_vram_gb,
    gpu_busy_percent,
    low_vram_warning,
    pick_sfx_model,
)
from audiolab.core.models import SFX_MODELS, ModelAccessError, is_sfx_loaded
from audiolab.core.postfx import TARGET_SR
from audiolab.core.sfx import SfxRequest
from audiolab.engine.dispatch import SfxDispatcher
from audiolab.engine.local import get_local_generator
from audiolab.engine.selector import ColabUnavailable
from audiolab.library.store import CATEGORIES, guess_category, save_sound

log = logging.getLogger(__name__)

SLOTS = 4
ACCURACY_CHOICES = [
    ("Fast · 4 tries", "fast"),
    ("Balanced · 8 tries, best 4 kept", "balanced"),
    ("Best · 12 tries, best 4 kept", "best"),
]
EXAMPLES = [
    "fast cinematic whoosh, airy, short tail",
    "deep bass impact hit with a short boom",
    "cute bubbly pop for a caption",
    "glitchy digital transition swipe",
    "tense riser building up for 4 seconds",
]
_LABEL_COLORS = {
    "great match": ("#1d4ed8", "#dbeafe"),
    "good match": ("#0369a1", "#e0f2fe"),
    "weak match": ("#b45309", "#fef3c7"),
    "sounds like noise": ("#b91c1c", "#fee2e2"),
}


def verdict_html(rank: int, result) -> str:
    v = result.verdict
    fg, bg = _LABEL_COLORS[v.label]
    return (
        f"<div class='al-card-head'><b>#{rank}</b> "
        f"<span class='al-pill' style='color:{fg};background:{bg};border-color:{fg}'>"
        f"{v.label} · {v.score:.2f}</span> <span class='al-seed'>seed {result.seed}</span></div>"
    )


def build_sfx_tab(
    gr, settings: Settings, gpu: GpuInfo, dispatcher: SfxDispatcher, badge, badge_html
):
    spec = SFX_MODELS[pick_sfx_model(gpu.vram_gb)]
    laptop_where = "your GPU" if gpu.torch_cuda else "the CPU (slow, GPU PyTorch not found)"

    gr.Markdown(
        "Describe a sound. **Colab** (Stable Audio Open 1.0, up to 30 s) makes it when the "
        f"notebook is running; otherwise **{spec.label}** makes it on {laptop_where} "
        f"(up to {spec.max_seconds:.0f} s). An AI judge (CLAP) listens to every try and keeps "
        "the ones that best match your words."
    )
    with gr.Row():
        prompt = gr.Textbox(
            label="What should it sound like?",
            placeholder="e.g. fast cinematic whoosh, airy, short tail",
            scale=5,
            lines=1,
        )
        generate = gr.Button("✨ Generate", variant="primary", scale=1, size="lg")
    gr.Examples(EXAMPLES, inputs=prompt, label="Try one")
    with gr.Row():
        seconds = gr.Slider(0.5, 30, value=2.0, step=0.5, label="Length (seconds)")
        accuracy = gr.Radio(ACCURACY_CHOICES, value="balanced", label="Accuracy")
    with gr.Accordion("More options", open=False):
        negative = gr.Textbox(
            label="Avoid (negative prompt)",
            value="music, voices, speech",
            info="Used when Colab makes the sound. The laptop model ignores it.",
        )
        seed = gr.Number(label="Seed (leave 0 for random)", value=0, precision=0)

    status = gr.Markdown()
    results_state = gr.State([])

    heads, players, saves = [], [], []
    with gr.Row(equal_height=True):
        for i in range(SLOTS):
            with gr.Column(min_width=220, elem_classes="al-card"):
                heads.append(gr.HTML())
                players.append(gr.Audio(type="numpy", interactive=False, show_label=False))
                saves.append(gr.Button(f"💾 Save #{i + 1}", variant="secondary", size="sm"))

    with gr.Row():
        category = gr.Dropdown(CATEGORIES, value="other", label="Save into folder", scale=1)
        name = gr.Textbox(
            label="File name (optional)", placeholder="defaults to your prompt", scale=2
        )
        again = gr.Button("🔁 Regenerate similar (new seeds)", scale=1)
        open_dir = gr.Button("📂 Open library folder", scale=1)
    saved = gr.Markdown()

    def run(text, length, acc, neg, seed_value, progress=gr.Progress()):  # noqa: B008 - Gradio pattern
        req = SfxRequest(
            prompt=text or "",
            negative_prompt=neg or "",
            seconds=float(length),
            accuracy=acc,
            seed=int(seed_value) if seed_value else None,
        )
        warn = None
        if dispatcher.peek().engine == "laptop" and gpu.torch_cuda:
            local = get_local_generator(gpu)
            warn = busy_gpu_warning(gpu_busy_percent()) or low_vram_warning(
                free_vram_gb(), is_sfx_loaded(local.spec.key, "cuda")
            )
            if warn:
                gr.Warning(warn)
        try:
            results, choice, note = dispatcher.generate(req, lambda f, m: progress(f, desc=m))
        except ColabUnavailable as err:
            raise gr.Error(str(err), duration=None) from err
        except ValueError as err:
            raise gr.Error(str(err)) from err
        except ModelAccessError as err:
            raise gr.Error(str(err), duration=None) from err
        except Exception as err:
            if type(err).__name__ == "OutOfMemoryError":
                raise gr.Error(
                    "The GPU ran out of memory. Close GPU-heavy apps (other AI tools, "
                    "browser tabs with video) or shorten the sound, then try again."
                ) from err
            log.exception("SFX generation failed")
            raise gr.Error("Something went wrong. Details are in logs/audiolab.log.") from err

        first = results[0].meta if results else {}
        where = "on Colab" if choice.engine == "colab" else "on your laptop"
        lines = [
            f"Made {first.get('candidates', '?')} tries {where} in "
            f"{first.get('generate_seconds', 0):.0f} s; showing the best {len(results)}."
        ]
        if first and first.get("seconds", req.seconds) < req.seconds:
            lines.append(
                f"ℹ️ The laptop model makes up to {first['seconds']:.0f} s, so these are "
                f"{first['seconds']:.0f} s long. Start Colab for longer sounds."
            )
        if sum(r.verdict.ok for r in results) == 0:
            lines.append(
                "⚠️ None matched well. Try more detail (what, how fast, how big) or **Best**."
            )
        lines += [x for x in (note and f"ℹ️ {note}", warn) if x]
        updates = [results, "\n\n".join(lines), guess_category(req.prompt), badge_html(choice)]
        for i in range(SLOTS):
            if i < len(results):
                r = results[i]
                updates += [verdict_html(i + 1, r), (TARGET_SR, r.audio)]
            else:
                updates += ["", None]
        return updates

    outputs = [results_state, status, category, badge]
    for h, p in zip(heads, players, strict=True):
        outputs += [h, p]
    inputs = [prompt, seconds, accuracy, negative, seed]
    generate.click(run, inputs, outputs)
    prompt.submit(run, inputs, outputs)

    def rerun(text, length, acc, neg, progress=gr.Progress()):  # noqa: B008 - Gradio pattern
        return run(text, length, acc, neg, 0, progress)

    again.click(rerun, [prompt, seconds, accuracy, negative], outputs)

    def make_saver(index: int):
        def save(results, cat, file_name):
            if index >= len(results):
                raise gr.Error("Generate some sounds first.")
            r = results[index]
            ensure_library(settings)
            meta = {**r.meta, "category": cat, "tags": [cat], "favourite": False}
            path = save_sound(r.audio, settings.sfx_dir / cat, file_name or r.meta["prompt"], meta)
            return (
                f"✅ Saved **{path.name}** (48 kHz · 24-bit WAV)\n\n"
                f"`{path}` — drag it into Premiere."
            )

        return save

    for i, button in enumerate(saves):
        button.click(make_saver(i), [results_state, category, name], saved)

    def open_library():
        ensure_library(settings)
        os.startfile(settings.sfx_dir)  # noqa: S606 - Windows "open folder"
        return f"Opened `{settings.sfx_dir}`"

    open_dir.click(open_library, None, saved)
