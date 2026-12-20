"""Gera o vídeo explicativo do Core em GIF para o README (R1470).

Renderiza quadros determinísticos com PIL e codifica com ffmpeg (paleta
otimizada para GIF e H.264 para o MP4 intermediário). Não usa rede.

    .venv/bin/python -m integrations.core_intro_gif_r1470
    .venv/bin/python -m integrations.core_intro_gif_r1470 --no-mp4
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_GIF = ROOT / "docs/core-intro.gif"
OUT_MP4 = ROOT / "docs/core-intro.mp4"

WIDTH, HEIGHT = 960, 540
FPS = 12
DURATION = 12.0
TOTAL_FRAMES = int(FPS * DURATION)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

BG_TOP = (11, 16, 32)
BG_BOTTOM = (19, 26, 52)
TEXT = (229, 231, 235)
MUTED = (148, 163, 184)

STAGES = (
    ("Perceber", "memória metacognitiva", (34, 211, 238)),
    ("Especificar", "spec + critérios", (96, 165, 250)),
    ("Delegar", "Blackboard A2A", (139, 92, 246)),
    ("Executar", "TDD RED → GREEN", (244, 114, 182)),
    ("Verificar", "gates + hashes", (245, 158, 11)),
    ("Refletir", "lições no MetaBus", (34, 197, 94)),
)

_FONTS: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_BACKGROUND: Image.Image | None = None


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def _clip(value: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if value >= end else 0.0
    return min(1.0, max(0.0, (value - start) / (end - start)))


def _ease(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return 1 - (1 - value) ** 3


def _fade(t: float, in_start: float, in_end: float, out_start: float, out_end: float) -> float:
    return _ease(_clip(t, in_start, in_end)) * (1 - _ease(_clip(t, out_start, out_end)))


def background() -> Image.Image:
    global _BACKGROUND
    if _BACKGROUND is None:
        img = Image.new("RGB", (WIDTH, HEIGHT), BG_TOP)
        draw = ImageDraw.Draw(img)
        for y in range(HEIGHT):
            f = y / (HEIGHT - 1)
            color = tuple(int(a + (b - a) * f) for a, b in zip(BG_TOP, BG_BOTTOM))
            draw.line([(0, y), (WIDTH, y)], fill=color)
        for x in range(24, WIDTH, 48):
            for y in range(24, HEIGHT, 48):
                draw.point((x, y), fill=(32, 42, 72))
        _BACKGROUND = img
    return _BACKGROUND


def _alpha(color: tuple[int, int, int], factor: float) -> tuple[int, int, int, int]:
    return (*color, int(255 * max(0.0, min(1.0, factor))))


def _node_positions() -> list[tuple[int, int]]:
    margin, step = 130, 140
    return [(margin + i * step, 250) for i in range(len(STAGES))]


def render_frame(index: int) -> Image.Image:
    """Renderiza um quadro RGB determinístico para o índice informado."""
    t = index / FPS
    img = background().copy()
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    title = _fade(t, 0.2, 0.8, 2.6, 3.2)
    if title > 0:
        draw.text((WIDTH / 2, 218), "OpenCode Ecosystem Core",
                  font=font(FONT_BOLD, 46), fill=_alpha(TEXT, title), anchor="mm")
        draw.text((WIDTH / 2, 276), "Orquestração metacognitiva · evidência antes da narrativa",
                  font=font(FONT_REGULAR, 20), fill=_alpha(MUTED, title), anchor="mm")
        half = 110 * _ease(_clip(t, 0.2, 1.0))
        draw.rounded_rectangle((WIDTH / 2 - half, 310, WIDTH / 2 + half, 314),
                               radius=2, fill=_alpha((34, 211, 238), title))

    pipeline_out = 1 - _ease(_clip(t, 8.4, 9.0))
    positions = _node_positions()
    appeared: list[int] = []
    for i, (name, caption, color) in enumerate(STAGES):
        appear = 2.2 + i * 0.55
        progress = _ease(_clip(t, appear, appear + 0.45)) * pipeline_out
        if progress <= 0:
            continue
        appeared.append(i)
        cx, cy = positions[i]
        radius = int(16 + 18 * progress)
        if i:
            previous = positions[i - 1]
            draw.line([(previous[0] + 38, cy), (cx - 38, cy)],
                      fill=_alpha((71, 85, 105), progress), width=3)
        draw.ellipse((cx - radius - 6, cy - radius - 6, cx + radius + 6, cy + radius + 6),
                     outline=_alpha(color, progress), width=2)
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius),
                     fill=_alpha(tuple(int(c * 0.28) for c in color), progress))
        draw.text((cx, cy), str(i + 1), font=font(FONT_BOLD, 20),
                  fill=_alpha(color, progress), anchor="mm")
        draw.text((cx, cy + 52), name, font=font(FONT_BOLD, 16),
                  fill=_alpha(TEXT, progress), anchor="mm")

    if appeared:
        active = appeared[-1]
        name, caption, color = STAGES[active]
        appear = 2.2 + active * 0.55
        cap = _fade(t, appear + 0.15, appear + 0.45, 8.4, 8.9)
        if cap > 0:
            draw.text((WIDTH / 2, 380), caption, font=font(FONT_REGULAR, 22),
                      fill=_alpha(color, cap), anchor="mm")

    final = _fade(t, 8.9, 9.4, 11.4, 12.0)
    if final > 0:
        lines = (
            ("SDD", "spec com critérios executáveis", (96, 165, 250)),
            ("TDD", "RED → GREEN → REFATORAR", (244, 114, 182)),
            ("Evidência", "hashes, limites e revisão humana", (245, 158, 11)),
        )
        for n, (label, detail, color) in enumerate(lines):
            appear = 9.0 + n * 0.45
            factor = _ease(_clip(t, appear, appear + 0.4)) * final
            y = 205 + n * 72
            draw.rounded_rectangle((196, y - 24, 764, y + 24), radius=10,
                                   fill=_alpha((18, 26, 51), factor),
                                   outline=_alpha(color, factor), width=2)
            draw.text((232, y), label, font=font(FONT_BOLD, 20),
                      fill=_alpha(color, factor), anchor="lm")
            draw.text((372, y), detail, font=font(FONT_REGULAR, 19),
                      fill=_alpha(TEXT, factor), anchor="lm")
        footer = _ease(_clip(t, 10.3, 10.8)) * final
        draw.text((WIDTH / 2, 470), "marceloclaro · OpenCode Ecosystem Core",
                  font=font(FONT_REGULAR, 16), fill=_alpha(MUTED, footer), anchor="mm")

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def build_frames() -> list[Image.Image]:
    """Renderiza todos os quadros da animação."""
    return [render_frame(i) for i in range(TOTAL_FRAMES)]


def _run(command: list[str]) -> None:
    subprocess.run(command, check=True, capture_output=True, text=True)


def write_video(gif_path: Path = OUT_GIF, mp4_path: Path | None = OUT_MP4) -> dict[str, Path]:
    """Grava os quadros e codifica GIF (e MP4 opcional) com ffmpeg."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg não encontrado no PATH")
    gif_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="core-intro-") as tmp:
        frames_dir = Path(tmp)
        for i, frame in enumerate(build_frames()):
            frame.save(frames_dir / f"frame_{i:04d}.png")
        pattern = str(frames_dir / "frame_%04d.png")
        _run([
            "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", pattern,
            "-vf", "split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];"
                   "[s1][p]paletteuse=dither=bayer:bayer_scale=3",
            "-loop", "0", str(gif_path),
        ])
        outputs = {"gif": gif_path}
        if mp4_path is not None:
            _run([
                "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", pattern,
                "-c:v", "libopenh264", "-b:v", "2M", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(mp4_path),
            ])
            outputs["mp4"] = mp4_path
    return outputs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gif", type=Path, default=OUT_GIF)
    parser.add_argument("--mp4", type=Path, default=OUT_MP4)
    parser.add_argument("--no-mp4", action="store_true")
    args = parser.parse_args(argv)
    outputs = write_video(args.gif, None if args.no_mp4 else args.mp4)
    for kind, path in outputs.items():
        print(f"{kind}: {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
