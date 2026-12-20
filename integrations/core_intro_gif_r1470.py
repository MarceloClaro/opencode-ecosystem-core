"""Gera o vídeo explicativo do Core em GIF para o README.

Animação determinística de ~46 s em 8 cenas: identidade, o que é o Core,
ciclo operacional, coordenação (Blackboard/MetaBus/Trust), disciplina de
entrega (SDD/TDD/gates/evidência), aplicações, limites honestos e fecho.
Inclui câmera (zoom, pan e parallax), partículas, traços animados, pulsos,
typewriter e varredura de luz. Renderiza com PIL e codifica com ffmpeg.

    .venv/bin/python -m integrations.core_intro_gif_r1470
    .venv/bin/python -m integrations.core_intro_gif_r1470 --no-mp4
"""

from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_GIF = ROOT / "docs/core-intro.gif"
OUT_MP4 = ROOT / "docs/core-intro.mp4"

WIDTH, HEIGHT = 960, 540
VW, VH = 1200, 675
FPS = 12
DURATION = 46.0
TOTAL_FRAMES = int(FPS * DURATION)
GIF_WIDTH, GIF_HEIGHT, GIF_FPS = 800, 450, 8

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

BG_TOP = (11, 16, 32)
BG_BOTTOM = (19, 26, 52)
TEXT = (229, 231, 235)
MUTED = (148, 163, 184)
TEAL = (34, 211, 238)
BLUE = (96, 165, 250)
VIOLET = (139, 92, 246)
PINK = (244, 114, 182)
AMBER = (245, 158, 11)
GREEN = (34, 197, 94)

STAGES = (
    ("Perceber", "memória metacognitiva", TEAL),
    ("Especificar", "spec + critérios", BLUE),
    ("Delegar", "Blackboard A2A", VIOLET),
    ("Executar", "TDD RED → GREEN", PINK),
    ("Verificar", "gates + hashes", AMBER),
    ("Refletir", "lições no MetaBus", GREEN),
)

SCENES = (
    (0.0, 4.0, "title"),
    (4.0, 9.0, "overview"),
    (9.0, 16.0, "cycle"),
    (16.0, 23.0, "coordination"),
    (23.0, 29.0, "delivery"),
    (29.0, 36.0, "applications"),
    (36.0, 42.0, "limits"),
    (42.0, 46.0, "closing"),
)

CAMERA = {
    "title": ((600, 337, 1.00), (600, 337, 1.10)),
    "overview": ((560, 330, 1.12), (660, 345, 1.16)),
    "cycle": ((420, 330, 1.20), (800, 340, 1.20)),
    "coordination": ((600, 330, 1.12), (640, 360, 1.20)),
    "delivery": ((600, 340, 1.10), (600, 365, 1.18)),
    "applications": ((480, 330, 1.14), (740, 350, 1.14)),
    "limits": ((600, 337, 1.12), (600, 337, 1.06)),
    "closing": ((600, 337, 1.02), (600, 337, 1.08)),
}

PARTICLES = tuple(
    ((i * 137) % VW, (i * 211) % VH, 1 + i % 3, (i % 7) * 0.9) for i in range(70)
)

_FONTS: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_BACKGROUND: Image.Image | None = None
_VIGNETTE: Image.Image | None = None


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


def _clip(value: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if value >= end else 0.0
    return min(1.0, max(0.0, (value - start) / (end - start)))


def _smooth(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return value * value * (3 - 2 * value)


def _lerp(a: float, b: float, p: float) -> float:
    return a + (b - a) * p


def _alpha(color: tuple[int, int, int], factor: float) -> tuple[int, int, int, int]:
    return (*color, int(255 * max(0.0, min(1.0, factor))))


def background() -> Image.Image:
    global _BACKGROUND
    if _BACKGROUND is None:
        img = Image.new("RGB", (VW, VH), BG_TOP)
        draw = ImageDraw.Draw(img)
        for y in range(VH):
            f = y / (VH - 1)
            color = tuple(int(a + (b - a) * f) for a, b in zip(BG_TOP, BG_BOTTOM))
            draw.line([(0, y), (VW, y)], fill=color)
        for x in range(24, VW, 48):
            for y in range(24, VH, 48):
                draw.point((x, y), fill=(32, 42, 72))
        _BACKGROUND = img
    return _BACKGROUND


def vignette() -> Image.Image:
    global _VIGNETTE
    if _VIGNETTE is None:
        small = Image.new("L", (96, 54))
        pixels = small.load()
        for yy in range(54):
            for xx in range(96):
                dx = (xx / 95 - 0.5) * 2
                dy = (yy / 53 - 0.5) * 2
                radius = min(1.0, math.hypot(dx, dy) / 1.15)
                pixels[xx, yy] = int(255 * (0.60 + 0.40 * (1 - radius * radius)))
        gray = small.resize((WIDTH, HEIGHT), Image.BICUBIC)
        _VIGNETTE = Image.merge("RGB", (gray, gray, gray))
    return _VIGNETTE


def _scene_at(t: float) -> tuple[float, float, str]:
    for start, end, name in SCENES:
        if t < end or (start, end, name) == SCENES[-1]:
            return start, end, name
    return SCENES[-1]


def camera(t: float) -> tuple[float, float, float]:
    start, end, name = _scene_at(t)
    p = _smooth((t - start) / (end - start))
    (x0, y0, z0), (x1, y1, z1) = CAMERA[name]
    shake = 0.0
    for boundary in (start, end):
        distance = abs(t - boundary)
        if distance < 0.35:
            shake += (1 - distance / 0.35) * math.sin(t * 47.0) * 2.5
    return _lerp(x0, x1, p) + shake, _lerp(y0, y1, p) - shake, _lerp(z0, z1, p)


def _camera_rect(cx: float, cy: float, zoom: float) -> tuple[int, int, int, int]:
    w = VW / zoom
    h = VH / zoom
    x = min(max(cx - w / 2, 0), VW - w)
    y = min(max(cy - h / 2, 0), VH - h)
    return int(x), int(y), int(w), int(h)


def _glow(d: ImageDraw.ImageDraw, center: tuple[float, float], radius: float,
          color: tuple[int, int, int], alpha: float) -> None:
    cx, cy = center
    for k in range(4, 0, -1):
        r = radius + k * 7
        d.ellipse((cx - r, cy - r, cx + r, cy + r),
                  outline=_alpha(color, alpha * 0.12 * (5 - k) / 4), width=2)


def _particles(d: ImageDraw.ImageDraw, t: float) -> None:
    for x, y, r, phase in PARTICLES:
        px = (x + t * (5 + phase)) % VW
        py = (y - t * 2.5) % VH
        twinkle = 0.30 + 0.30 * (0.5 + 0.5 * math.sin(t * 1.6 + phase))
        d.ellipse((px - r, py - r, px + r, py + r), fill=_alpha(MUTED, twinkle))


def _dashed(d: ImageDraw.ImageDraw, a: tuple[float, float], b: tuple[float, float],
            color: tuple[int, int, int], alpha: float, t: float, width: int = 2,
            dash: int = 10, gap: int = 8) -> None:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    offset = (t * 26) % (dash + gap)
    position = -offset
    while position < length:
        start = max(0.0, position)
        end = min(length, position + dash)
        if end > start:
            d.line([(a[0] + ux * start, a[1] + uy * start),
                    (a[0] + ux * end, a[1] + uy * end)],
                   fill=_alpha(color, alpha), width=width)
        position += dash + gap


def _typed(text: str, local: float, start: float, cps: float = 42) -> str:
    count = int(max(0.0, local - start) * cps)
    return text[: max(0, min(len(text), count))]


def _heading(d: ImageDraw.ImageDraw, label: str, alpha: float) -> None:
    d.text((110, 84), label, font=font(FONT_BOLD, 40), fill=_alpha(TEXT, alpha))
    d.rounded_rectangle((110, 142, 110 + 130, 147), radius=2, fill=_alpha(TEAL, alpha))


def _scene_title(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    appear = _smooth(_clip(local, 0.2, 0.9)) * alpha
    _glow(d, (600, 300), 150, TEAL, appear * 0.8)
    d.text((600, 286), "OpenCode Ecosystem Core", font=font(FONT_BOLD, 64),
           fill=_alpha(TEXT, appear), anchor="mm")
    d.text((600, 362), "Orquestração metacognitiva em português",
           font=font(FONT_REGULAR, 28), fill=_alpha(MUTED, appear), anchor="mm")
    half = 170 * _smooth(_clip(local, 0.2, 1.1))
    d.rounded_rectangle((600 - half, 404, 600 + half, 409), radius=2,
                        fill=_alpha(TEAL, appear))
    sweep = _clip(local, 0.8, 2.4)
    if 0 < sweep < 1:
        x = _lerp(-220, 1420, _smooth(sweep))
        d.polygon([(x, 210), (x + 70, 210), (x + 20, 430), (x - 50, 430)],
                  fill=(255, 255, 255, int(26 * math.sin(math.pi * sweep))))


def _scene_overview(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    _heading(d, "O que é o Core", alpha)
    lines = (
        ("Monorepo de orquestração, pesquisa e produção de artefatos.", TEAL),
        ("A evidência vem antes da narrativa.", BLUE),
        ("Cada entrega: spec, teste, hash e limite declarado.", VIOLET),
    )
    for i, (text, color) in enumerate(lines):
        start = 0.5 + i * 0.8
        p = _smooth(_clip(local, start, start + 0.5)) * alpha
        if p <= 0:
            continue
        y = 240 + i * 78
        d.ellipse((118, y + 6, 132, y + 20), fill=_alpha(color, p))
        typed = _typed(text, local, start + 0.1)
        d.text((154, y), typed, font=font(FONT_BOLD, 28), fill=_alpha(TEXT, p))
    note = _smooth(_clip(local, 3.0, 3.5)) * alpha
    d.text((110, 560), "Uma pergunta guia o projeto: o que foi executado, com qual fonte, hash e limite?",
           font=font(FONT_REGULAR, 22), fill=_alpha(MUTED, note))


def _scene_cycle(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    _heading(d, "Ciclo operacional", alpha)
    y = 340
    xs = [150 + i * 180 for i in range(len(STAGES))]
    appeared: list[int] = []
    for i, (name, caption, color) in enumerate(STAGES):
        start = 0.3 + i * 0.9
        p = _smooth(_clip(local, start, start + 0.5)) * alpha
        if p <= 0:
            continue
        appeared.append(i)
        cx = xs[i]
        if i:
            _dashed(d, (xs[i - 1] + 50, y), (cx - 50, y), color, p * 0.8, t)
        radius = 34 + 4 * math.sin(local * 5 + i) if i == appeared[-1] else 34
        _glow(d, (cx, y), radius, color, p * (0.9 if i == appeared[-1] else 0.35))
        d.ellipse((cx - radius, y - radius, cx + radius, y + radius),
                  fill=_alpha(tuple(int(c * 0.26) for c in color), p),
                  outline=_alpha(color, p), width=2)
        d.text((cx, y), str(i + 1), font=font(FONT_BOLD, 24),
               fill=_alpha(color, p), anchor="mm")
        d.text((cx, y + 58), name, font=font(FONT_BOLD, 20),
               fill=_alpha(TEXT, p), anchor="mm")
    if appeared:
        active = appeared[-1]
        _, caption, color = STAGES[active]
        start = 0.3 + active * 0.9
        cap = _smooth(_clip(local, start + 0.2, start + 0.5)) * alpha
        d.text((600, 470), caption, font=font(FONT_REGULAR, 26),
               fill=_alpha(color, cap), anchor="mm")


def _scene_coordination(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    _heading(d, "Quem coordena", alpha)
    center = _smooth(_clip(local, 0.3, 0.7)) * alpha
    _rounded_box(d, (600, 220), 360, 86, VIOLET, center)
    d.text((600, 205), "marceloclaro", font=font(FONT_BOLD, 30),
           fill=_alpha(TEXT, center), anchor="mm")
    d.text((600, 242), "orquestrador primário", font=font(FONT_REGULAR, 19),
           fill=_alpha(MUTED, center), anchor="mm")
    targets = (
        (280, "Blackboard A2A", "tarefas e voluntários", TEAL),
        (600, "MetaBus", "memória metacognitiva", BLUE),
        (920, "Trust Engine", "confiança e slashing", AMBER),
    )
    for i, (x, title, caption, color) in enumerate(targets):
        start = 0.8 + i * 0.5
        p = _smooth(_clip(local, start, start + 0.5)) * alpha
        if p <= 0:
            continue
        _dashed(d, (600, 266), (x, 400), color, p * 0.9, t)
        _rounded_box(d, (x, 448), 300, 82, color, p)
        d.text((x, 432), title, font=font(FONT_BOLD, 23),
               fill=_alpha(TEXT, p), anchor="mm")
        d.text((x, 466), caption, font=font(FONT_REGULAR, 18),
               fill=_alpha(MUTED, p), anchor="mm")
    note = _smooth(_clip(local, 3.0, 3.5)) * alpha
    d.text((600, 580), "Registro ≠ execução · atribuição ≠ inferência concluída",
           font=font(FONT_REGULAR, 21), fill=_alpha(MUTED, note), anchor="mm")


def _rounded_box(d: ImageDraw.ImageDraw, center: tuple[float, float], w: float, h: float,
                 color: tuple[int, int, int], alpha: float) -> None:
    cx, cy = center
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=12,
                        fill=_alpha((18, 26, 51), alpha),
                        outline=_alpha(color, alpha), width=2)


def _scene_delivery(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    _heading(d, "Disciplina de entrega", alpha)
    cards = (
        ("SDD", "spec + critérios executáveis", BLUE),
        ("TDD", "RED → GREEN → REFACTOR", PINK),
        ("Gates", "SpecVerifier · BehavioralGate", AMBER),
        ("Evidência", "SHA-256 · manifesto · limite", GREEN),
    )
    for i, (label, detail, color) in enumerate(cards):
        start = 0.4 + i * 0.55
        p = _smooth(_clip(local, start, start + 0.45)) * alpha
        if p <= 0:
            continue
        y = 196 + i * 106
        x = 200 + int(70 * (1 - p))
        d.rounded_rectangle((x, y, x + 800, y + 86), radius=12,
                            fill=_alpha((18, 26, 51), p),
                            outline=_alpha(color, p * 0.7), width=1)
        d.rounded_rectangle((x, y, x + 8, y + 86), radius=4, fill=_alpha(color, p))
        d.text((x + 34, y + 43), label, font=font(FONT_BOLD, 26),
               fill=_alpha(color, p), anchor="lm")
        d.text((x + 190, y + 43), detail, font=font(FONT_REGULAR, 23),
               fill=_alpha(TEXT, p), anchor="lm")
    note = _smooth(_clip(local, 3.2, 3.7)) * alpha
    d.text((600, 590), "Critério textual ≠ verdade científica",
           font=font(FONT_REGULAR, 21), fill=_alpha(MUTED, note), anchor="mm")


def _scene_applications(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    _heading(d, "Aplicações", alpha)
    apps = (
        ("Pesquisa científica", "busca · texto integral · GRADE", TEAL),
        ("REA", "engenharia reversa · recibos", VIOLET),
        ("Vídeo e dublagem", "editor · TTS · ASR · QC", PINK),
        ("Ciência local e geo", "GeoTIFF · FITS · DEM/NDVI", AMBER),
        ("Book Studio", "KDP · EPUB · LaTeX · capas", BLUE),
        ("Skills criativas", "YouTube (11) · drama (9)", GREEN),
    )
    for i, (title, detail, color) in enumerate(apps):
        start = 0.4 + i * 0.35
        p = _smooth(_clip(local, start, start + 0.45)) * alpha
        if p <= 0:
            continue
        row, col = divmod(i, 3)
        x = 120 + col * 330
        y = 200 + row * 180 + int(24 * (1 - p))
        d.rounded_rectangle((x, y, x + 300, y + 140), radius=14,
                            fill=_alpha((18, 26, 51), p),
                            outline=_alpha(color, p * 0.75), width=2)
        d.ellipse((x + 24, y + 22, x + 56, y + 54), outline=_alpha(color, p), width=2)
        d.line([(x + 31, y + 40), (x + 49, y + 40)], fill=_alpha(color, p), width=2)
        d.line([(x + 40, y + 31), (x + 40, y + 49)], fill=_alpha(color, p), width=2)
        d.text((x + 24, y + 76), title, font=font(FONT_BOLD, 22),
               fill=_alpha(TEXT, p))
        d.text((x + 24, y + 108), detail, font=font(FONT_REGULAR, 17),
               fill=_alpha(MUTED, p))


def _scene_limits(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    _heading(d, "Limites honestos", alpha)
    limits = (
        "Score próprio não promove claim a verdade.",
        "Configuração ≠ disponibilidade; instalação ≠ inferência.",
        "Humano no loop: aceite, publicação e decisão científica.",
        "Falha vira blocked ou lacuna, nunca simulação.",
    )
    for i, text in enumerate(limits):
        start = 0.4 + i * 0.6
        p = _smooth(_clip(local, start, start + 0.45)) * alpha
        if p <= 0:
            continue
        y = 230 + i * 92
        x = 130 + int(40 * (1 - p))
        d.ellipse((x, y - 14, x + 28, y + 14), outline=_alpha(AMBER, p), width=2)
        d.line([(x + 8, y), (x + 12, y + 5), (x + 20, y - 6)], fill=_alpha(AMBER, p), width=3)
        d.text((x + 50, y), text, font=font(FONT_BOLD, 25),
               fill=_alpha(TEXT, p), anchor="lm")


def _scene_closing(d: ImageDraw.ImageDraw, t: float, local: float, alpha: float) -> None:
    fade = alpha * (1 - _smooth(_clip(local, 3.1, 3.9)))
    _glow(d, (600, 320), 130, TEAL, fade * 0.7)
    d.text((600, 300), "marceloclaro", font=font(FONT_BOLD, 64),
           fill=_alpha(TEXT, fade), anchor="mm")
    d.text((600, 372), "OpenCode Ecosystem Core", font=font(FONT_BOLD, 30),
           fill=_alpha(TEAL, fade), anchor="mm")
    d.text((600, 428), "github.com/MarceloClaro/opencode-ecosystem-core",
           font=font(FONT_REGULAR, 21), fill=_alpha(MUTED, fade), anchor="mm")


DRAWERS = {
    "title": _scene_title,
    "overview": _scene_overview,
    "cycle": _scene_cycle,
    "coordination": _scene_coordination,
    "delivery": _scene_delivery,
    "applications": _scene_applications,
    "limits": _scene_limits,
    "closing": _scene_closing,
}


def render_frame(index: int) -> Image.Image:
    """Renderiza um quadro RGB determinístico para o índice informado."""
    t = index / FPS
    start, end, name = _scene_at(t)
    local = t - start
    canvas = background().copy()
    overlay = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    _particles(draw, t)
    alpha = min(1.0, _clip(local, 0.0, 0.25), _clip(end - t, 0.0, 0.25))
    DRAWERS[name](draw, t, local, alpha)
    draw.rectangle((0, VH - 4, VW * t / DURATION, VH), fill=_alpha(TEAL, 0.55))
    frame = Image.alpha_composite(canvas.convert("RGBA"), overlay)
    cx, cy, zoom = camera(t)
    x, y, w, h = _camera_rect(cx, cy, zoom)
    frame = frame.crop((x, y, x + w, y + h)).resize((WIDTH, HEIGHT), Image.LANCZOS)
    return ImageChops.multiply(frame.convert("RGB"), vignette())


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
            "-vf", f"fps={GIF_FPS},scale={GIF_WIDTH}:{GIF_HEIGHT}:flags=lanczos,"
                   "split[s0][s1];[s0]palettegen=max_colors=48:stats_mode=diff[p];"
                   "[s1][p]paletteuse=dither=none",
            "-loop", "0", str(gif_path),
        ])
        outputs = {"gif": gif_path}
        if mp4_path is not None:
            _run([
                "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", pattern,
                "-c:v", "libopenh264", "-b:v", "2M", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(mp4_path),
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
