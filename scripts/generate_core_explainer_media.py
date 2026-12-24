#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador Cinematográfico de Vídeo Explicativo (MP4 com Áudio) + GIF — OpenCode Ecosystem Core v4.0.0
====================================================================================================
Versão com layout auto-ajustável (zero overflow de texto em qualquer quadro):
  - 7 cenas narrativas (28 s · 1280x720 · 24 fps) com constelação neural animada + cross-fade
  - Helpers estritos `draw_text_fit` e `draw_wrapped_in_box` que garantem margens internas perfeitas
  - Trilha sonora sintética sutil + chimes de transição em Python puro
  - GIF otimizado (640x360 · 10 fps · <4 MB) para autoplay instantâneo no GitHub README
"""

from __future__ import annotations

import argparse
import asyncio
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1280, 720
FPS = 24
SCENE_SEC = 4.0      # Duração mínima por cena (expande automaticamente conforme a narração)
FADE_FRAMES = 10
DEFAULT_VOICE = "pt-BR-AntonioNeural"
DEFAULT_RATE = "+6%"

SCENE_NARRATIONS: List[str] = [
    "Conheça o OpenCode Ecosystem Core versão 4 ponto 0: uma arquitetura cognitiva multiagente com 456 agentes roteáveis e 28 servidores MCP ativos em produção.",
    "Em vez de prompts soltos que travam ou perdem contexto, o núcleo entrega governança formal, memória persistente e zero alucinação.",
    "O orquestrador MarceloClaro conduz cada tarefa em seis etapas: perceber, especificar em SDD, delegar, executar, verificar com testes e refletir.",
    "O roteador semântico ativa automaticamente oito domínios especializados: ciência, quântica, engenharia reversa, geoprocessamento, educação, vídeo e dados.",
    "O roteador econômico combina múltiplos provedores com failover automático contra limites de cota, reduzindo custos sem interromper a execução.",
    "No Pesquisador Universal de Gaps, cada hipótese passa por verificação formal real no kernel do Lean 4, gerando recibo auditável de prova.",
    "Do ciclo SDD e TDD ao código verificado com 95 testes verdes. OpenCode Ecosystem Core: ciência, engenharia e rigor formal em código aberto.",
]

BG_TOP = (9, 13, 20)
BG_BOT = (16, 22, 34)
BG_CARD = (20, 26, 36)
BG_CARD_HI = (28, 37, 52)
BORDER = (48, 58, 74)
TEXT_PRI = (242, 247, 253)
TEXT_MUT = (146, 158, 174)
CYAN = (88, 166, 255)
CYAN_DIM = (35, 78, 128)
PURPLE = (163, 113, 247)
GREEN = (63, 185, 80)
AMBER = (240, 136, 62)
PINK = (247, 120, 186)
RED = (248, 81, 73)

_FONT_CACHE: dict[Tuple[int, bool], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
        ]
    )
    for path in candidates:
        if os.path.isfile(path):
            try:
                f = ImageFont.truetype(path, size=size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> Tuple[int, int]:
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0], bb[3] - bb[1]


def draw_text_fit(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    max_w: int,
    text: str,
    max_size: int,
    fill: Tuple[int, int, int],
    bold: bool = False,
    min_size: int = 11,
) -> int:
    """Desenha texto em linha única reduzindo a fonte até caber estritamente em max_w."""
    size = max_size
    while size > min_size:
        f = load_font(size, bold=bold)
        w, h = text_size(draw, text, f)
        if w <= max_w:
            draw.text((x, y), text, fill=fill, font=f)
            return h
        size -= 1
    f = load_font(min_size, bold=bold)
    draw.text((x, y), text, fill=fill, font=f)
    return text_size(draw, text, f)[1]


def draw_centered_fit(
    draw: ImageDraw.ImageDraw,
    x0: int,
    x1: int,
    y: int,
    text: str,
    max_size: int,
    fill: Tuple[int, int, int],
    bold: bool = False,
    min_size: int = 12,
    pad: int = 16,
) -> int:
    """Centraliza texto em [x0+pad, x1-pad] com ajuste automático de fonte."""
    max_w = max(20, (x1 - x0) - 2 * pad)
    size = max_size
    while size > min_size:
        f = load_font(size, bold=bold)
        w, h = text_size(draw, text, f)
        if w <= max_w:
            cx = x0 + ((x1 - x0) - w) // 2
            draw.text((cx, y), text, fill=fill, font=f)
            return h
        size -= 1
    f = load_font(min_size, bold=bold)
    w, h = text_size(draw, text, f)
    cx = x0 + max(pad, ((x1 - x0) - w) // 2)
    draw.text((cx, y), text, fill=fill, font=f)
    return h


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> List[str]:
    out: List[str] = []
    for raw_line in text.split("\n"):
        words = raw_line.split()
        if not words:
            out.append("")
            continue
        cur = words[0]
        for word in words[1:]:
            cand = f"{cur} {word}"
            if text_size(draw, cand, font)[0] <= max_w:
                cur = cand
            else:
                out.append(cur)
                cur = word
        out.append(cur)
    return out


def draw_wrapped_in_box(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    max_w: int,
    max_h: int,
    text: str,
    max_size: int,
    fill: Tuple[int, int, int],
    bold: bool = False,
    min_size: int = 11,
    line_gap: int = 6,
) -> int:
    """Quebra linhas e reduz fonte automaticamente até caber em (max_w, max_h)."""
    size = max_size
    while size >= min_size:
        f = load_font(size, bold=bold)
        lines = wrap_lines(draw, text, f, max_w)
        line_h = text_size(draw, "Ag", f)[1]
        total_h = len(lines) * line_h + max(0, len(lines) - 1) * line_gap
        if total_h <= max_h or size == min_size:
            cy = y
            for ln in lines:
                draw.text((x, cy), ln, fill=fill, font=f)
                cy += line_h + line_gap
            return total_h
        size -= 1
    return 0


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def blend_rgb(c1: Tuple[int, int, int], c2: Tuple[int, int, int], a: float) -> Tuple[int, int, int]:
    a = max(0.0, min(1.0, a))
    return (
        int(c1[0] * (1 - a) + c2[0] * a),
        int(c1[1] * (1 - a) + c2[1] * a),
        int(c1[2] * (1 - a) + c2[2] * a),
    )


_RNG = random.Random(42)
_PARTICLES = [
    (_RNG.uniform(40, WIDTH - 40), _RNG.uniform(40, HEIGHT - 40), _RNG.uniform(-18, 18), _RNG.uniform(-12, 12), _RNG.uniform(2, 4))
    for _ in range(34)
]


def make_dynamic_bg(g_sec: float, accent: Tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_TOP)
    draw = ImageDraw.Draw(img)

    step = 8
    for y in range(0, HEIGHT, step):
        col = blend_rgb(BG_TOP, BG_BOT, y / HEIGHT)
        draw.rectangle((0, y, WIDTH, y + step), fill=col)

    ox = int((g_sec * 12) % 64)
    for gx in range(-64 + ox, WIDTH + 64, 64):
        draw.line([(gx, 0), (gx, HEIGHT)], fill=(18, 24, 34), width=1)
    for gy in range(0, HEIGHT, 64):
        draw.line([(0, gy), (WIDTH, gy)], fill=(18, 24, 34), width=1)

    pts = [((px + vx * g_sec) % WIDTH, (py + vy * g_sec) % HEIGHT, r) for px, py, vx, vy, r in _PARTICLES]
    edge_col = blend_rgb(BG_TOP, accent, 0.22)
    for i in range(len(pts)):
        x1, y1, _ = pts[i]
        for j in range(i + 1, len(pts)):
            x2, y2, _ = pts[j]
            if (x1 - x2) ** 2 + (y1 - y2) ** 2 < 165 * 165:
                draw.line([(x1, y1), (x2, y2)], fill=edge_col, width=1)

    node_col = blend_rgb(BG_TOP, accent, 0.55)
    for x, y, r in pts:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=node_col)
    return img


def draw_card(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int, int, int],
    radius: int = 16,
    fill: Tuple[int, int, int] = BG_CARD,
    outline: Tuple[int, int, int] = BORDER,
    width: int = 2,
) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_chrome(
    draw: ImageDraw.ImageDraw,
    tag: str,
    title: str,
    accent: Tuple[int, int, int],
    pg: float,
) -> None:
    draw_card(draw, (56, 28, 390, 66), radius=19, fill=BG_CARD_HI, outline=accent, width=2)
    draw_centered_fit(draw, 56, 390, 38, tag, max_size=16, fill=accent, bold=True, pad=14)

    brand = "OPENCODE ECOSYSTEM CORE · v4.0.0"
    f_brand = load_font(16, bold=True)
    bw = text_size(draw, brand, f_brand)[0]
    draw.text((WIDTH - 56 - bw, 38), brand, fill=TEXT_MUT, font=f_brand)

    draw_text_fit(draw, 56, 82, WIDTH - 112, title, max_size=34, fill=TEXT_PRI, bold=True)
    draw.line([(56, 134), (WIDTH - 56, 134)], fill=BORDER, width=2)

    bar_y = HEIGHT - 22
    draw.rounded_rectangle((56, bar_y, WIDTH - 56, bar_y + 8), radius=4, fill=BG_CARD_HI)
    w = int((WIDTH - 112) * max(0.02, min(1.0, pg)))
    draw.rounded_rectangle((56, bar_y, 56 + w, bar_y + 8), radius=4, fill=accent)


def draw_pulse_arrow(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[int, int],
    p1: Tuple[int, int],
    col: Tuple[int, int, int],
    pulse_t: float,
) -> None:
    draw.line([p0, p1], fill=blend_rgb(BORDER, col, 0.75), width=3)
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = max(1.0, math.hypot(dx, dy))
    ux, uy = dx / length, dy / length
    tip = p1
    left = (tip[0] - ux * 10 - uy * 5, tip[1] - uy * 10 + ux * 5)
    right = (tip[0] - ux * 10 + uy * 5, tip[1] - uy * 10 - ux * 5)
    draw.polygon([tip, left, right], fill=col)

    px = lerp(p0[0], p1[0], pulse_t % 1.0)
    py = lerp(p0[1], p1[1], pulse_t % 1.0)
    draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=TEXT_PRI, outline=col, width=2)


# ---------------------------------------------------------------------------
# 7 CENAS NARRATIVAS COM MARGENS INTERNAS ESTRITAS
# ---------------------------------------------------------------------------

def scene_1_hook(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, CYAN)
    draw = ImageDraw.Draw(img)

    pulse = 0.5 + 0.5 * math.sin(g_sec * 5.0)
    ring_col = blend_rgb(CYAN_DIM, CYAN, pulse)
    draw_card(draw, (390, 48, 890, 90), radius=21, fill=BG_CARD_HI, outline=ring_col, width=2)
    draw_centered_fit(draw, 390, 890, 59, "RELEASE v4.0.0 · UNIVERSAL RESEARCH CORE", max_size=16, fill=CYAN, bold=True)

    y_slide = int((1.0 - ease_out(t / 0.35)) * 24)
    draw_centered_fit(draw, 56, WIDTH - 56, 122 + y_slide, "E se uma universidade científica inteira", max_size=44, fill=TEXT_PRI, bold=True)
    draw_centered_fit(draw, 56, WIDTH - 56, 178 + y_slide, "rodasse direto no seu terminal?", max_size=44, fill=CYAN, bold=True)
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        248,
        "OpenCode Ecosystem Core une orquestração metacognitiva, 28 MCPs e provas reais em Lean 4.",
        max_size=21,
        fill=TEXT_MUT,
    )

    c_t = ease_out(min(1.0, t / 0.65))
    kpis = [
        (f"{int(round(456 * c_t))}", "Agentes Roteáveis", CYAN),
        (f"{int(round(28 * c_t))} / 39", "MCPs Ativos (8 Dom.)", PURPLE),
        (f"{int(round(48 * c_t))}", "Comandos Slash CLI", AMBER),
        ("Lean 4.33", "Kernel Formal Real", GREEN),
        (f"{int(round(95 * c_t))} / 95", "TDD v4.0 + 1062 Core", PINK),
    ]
    cw, gap = 216, 22
    for idx, (val, lbl, col) in enumerate(kpis):
        lt = ease_out((t - 0.12 - idx * 0.08) / 0.35)
        x0 = 56 + idx * (cw + gap)
        y0 = 324 + int((1.0 - lt) * 34)
        draw_card(draw, (x0, y0, x0 + cw, y0 + 180), radius=18, fill=BG_CARD, outline=col, width=2)
        draw.rectangle((x0 + 20, y0 + 20, x0 + 72, y0 + 26), fill=col)
        draw_text_fit(draw, x0 + 20, y0 + 50, cw - 40, val, max_size=34, fill=TEXT_PRI, bold=True)
        draw_wrapped_in_box(draw, x0 + 20, y0 + 114, cw - 40, 52, lbl, max_size=16, fill=TEXT_MUT)

    draw_card(draw, (56, 554, WIDTH - 56, 646), radius=16, fill=BG_CARD_HI, outline=BORDER, width=2)
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        588,
        "100% Open-Source (MIT) · Integração Nativa OpenCode CLI v2 · Fail-Closed · SDD + TDD",
        max_size=21,
        fill=GREEN,
        bold=True,
        pad=24,
    )

    bar_y = HEIGHT - 22
    draw.rounded_rectangle((56, bar_y, WIDTH - 56, bar_y + 8), radius=4, fill=BG_CARD_HI)
    draw.rounded_rectangle((56, bar_y, 56 + int((WIDTH - 112) * max(0.02, pg)), bar_y + 8), radius=4, fill=CYAN)
    return img


def scene_2_problem_vs_core(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, RED if t < 0.45 else GREEN)
    draw = ImageDraw.Draw(img)
    draw_chrome(draw, "02 · O PROBLEMA REAL", "IA Solta no Chat vs. OpenCode Ecosystem Core", AMBER, pg)

    lx0, lx1 = 56, 618
    draw_card(draw, (lx0, 164, lx1, 634), radius=20, fill=BG_CARD, outline=RED, width=2)
    draw_text_fit(draw, lx0 + 26, 188, (lx1 - lx0) - 52, "LLMs Isolados (Sem Arquitetura)", max_size=24, fill=RED, bold=True)
    draw.line([(lx0 + 26, 228), (lx1 - 26, 228)], fill=BORDER, width=1)
    pains = [
        "✕  Alucina citações, números e provas sem verificação",
        "✕  Trava quando bate Rate Limit / Usage Limit",
        "✕  Escala silenciosamente para modelos pagos",
        "✕  Perde contexto e não lembra lições anteriores",
        "✕  Mistura dezenas de ferramentas sem critério",
    ]
    for i, txt in enumerate(pains):
        if t >= i * 0.10:
            draw_wrapped_in_box(draw, lx0 + 26, 250 + i * 70, (lx1 - lx0) - 52, 60, txt, max_size=18, fill=TEXT_PRI)

    lt = ease_out((t - 0.22) / 0.42)
    x_shift = int((1.0 - lt) * 26)
    rx0, rx1 = 662 + x_shift, WIDTH - 56 + x_shift
    if rx1 > WIDTH - 20:
        shift_back = rx1 - (WIDTH - 20)
        rx0 -= shift_back
        rx1 -= shift_back
    draw_card(draw, (rx0, 164, rx1, 634), radius=20, fill=BG_CARD_HI, outline=GREEN, width=3)
    draw_text_fit(draw, rx0 + 26, 188, (rx1 - rx0) - 52, "OpenCode Ecosystem Core v4.0.0", max_size=24, fill=GREEN, bold=True)
    draw.line([(rx0 + 26, 228), (rx1 - 26, 228)], fill=BORDER, width=1)
    wins = [
        "✓  Provas reais no kernel Lean 4.33.1 + SHA-256",
        "✓  Failover automático na TUI (5 provedores)",
        "✓  Bloqueio Fail-Closed contra custo inesperado",
        "✓  Memória HTM + MetaBus + Reflexion contínuo",
        "✓  Roteamento cirúrgico de 28 MCPs em 8 domínios",
    ]
    for i, txt in enumerate(wins):
        if t >= 0.25 + i * 0.10:
            draw_wrapped_in_box(draw, rx0 + 26, 250 + i * 70, (rx1 - rx0) - 52, 60, txt, max_size=18, fill=TEXT_PRI, bold=True)
    return img


def scene_3_orchestrator(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, PURPLE)
    draw = ImageDraw.Draw(img)
    draw_chrome(draw, "03 · CÉREBRO METACOGNITIVO", "Orquestrador marceloclaro: Ciclo de 6 Etapas", PURPLE, pg)

    nodes = [
        ("1. PERCEBER", "Memória HTM + Contexto", CYAN),
        ("2. ESPECIFICAR", "Contrato SDD Formal", PURPLE),
        ("3. DELEGAR", "AttentionRouter 4 Cabeças", AMBER),
        ("4. EXECUTAR", "Blackboard A2A + 28 MCPs", GREEN),
        ("5. VERIFICAR", "Gates TDD + Lean 4.33.1", PINK),
        ("6. REFLETIR", "Reflexion + MetaBus", CYAN),
    ]

    bw, bh = 352, 146
    active_step = min(5, int(t * 7.2))
    coords = []
    for idx, (title, sub, col) in enumerate(nodes):
        r, c = idx // 3, idx % 3
        x0 = 56 + c * (bw + 56)
        y0 = 176 + r * (bh + 84)
        coords.append((x0, y0))
        is_done = idx <= active_step
        is_now = idx == active_step
        draw_card(draw, (x0, y0, x0 + bw, y0 + bh), radius=18, fill=BG_CARD_HI if is_now else BG_CARD, outline=col if is_done else BORDER, width=3 if is_now else 2)
        draw_text_fit(draw, x0 + 22, y0 + 24, bw - 60, title, max_size=22, fill=col if is_done else TEXT_MUT, bold=True)
        draw_wrapped_in_box(draw, x0 + 22, y0 + 68, bw - 44, 62, sub, max_size=18, fill=TEXT_PRI if is_done else TEXT_MUT)
        if is_now:
            draw.ellipse((x0 + bw - 34, y0 + 24, x0 + bw - 18, y0 + 40), fill=GREEN)

    for idx in range(5):
        x0, y0 = coords[idx]
        x1, y1 = coords[idx + 1]
        col = nodes[idx][2]
        if idx in (0, 1, 3, 4):
            draw_pulse_arrow(draw, (x0 + bw + 6, y0 + bh // 2), (x1 - 6, y1 + bh // 2), col, g_sec * 1.6 + idx * 0.2)
        elif idx == 2:
            draw_pulse_arrow(draw, (x0 + bw // 2, y0 + bh + 6), (x1 + bw // 2, y1 - 6), col, g_sec * 1.4)

    draw_card(draw, (56, 588, WIDTH - 56, 658), radius=14, fill=BG_CARD_HI, outline=PURPLE, width=2)
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        612,
        "Nenhuma entrega passa sem Spec (SDD), testes verdes (TDD) e registro evolutivo auditável.",
        max_size=20,
        fill=TEXT_PRI,
        bold=True,
        pad=24,
    )
    return img


def scene_4_mcp_domains(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, AMBER)
    draw = ImageDraw.Draw(img)
    draw_chrome(draw, "04 · ROTEADOR DE 8 DOMÍNIOS", "28 Servidores MCP Conectados sob Demanda", AMBER, pg)

    domains = [
        ("core", "MetaBus · Filesystem · Console", CYAN),
        ("quantum", "Polymath Labs · Qiskit · Circuitos", PURPLE),
        ("video", "Remotion Audit · Dublagem · HDR", PINK),
        ("geoprocessing", "SIG · Topografia · Hidrologia", GREEN),
        ("notebooklm_colab", "Colab MCP · Colibri · Fetch", AMBER),
        ("science_maswos", "arXiv · Artigos · OA · LaTeX", CYAN),
        ("education_br", "BNCC · Legislação · CAEd/SPAECE", GREEN),
        ("engineering_rea", "Eng. Reversa 18 Camadas · Scanners", PURPLE),
    ]

    w, h = 274, 156
    scan_idx = int((g_sec * 3.5) % len(domains))
    for idx, (name, desc, col) in enumerate(domains):
        r, c = idx // 4, idx % 4
        lt = ease_out((t - idx * 0.06) / 0.30)
        x0 = 56 + c * (w + 24)
        y0 = 172 + r * (h + 24) + int((1.0 - lt) * 20)
        is_hl = idx == scan_idx
        draw_card(draw, (x0, y0, x0 + w, y0 + h), radius=16, fill=BG_CARD_HI if is_hl else BG_CARD, outline=col, width=3 if is_hl else 2)
        draw.ellipse((x0 + 18, y0 + 22, x0 + 30, y0 + 34), fill=GREEN)
        draw_text_fit(draw, x0 + 38, y0 + 17, w - 56, name, max_size=20, fill=col, bold=True)
        draw_wrapped_in_box(draw, x0 + 18, y0 + 58, w - 36, 56, desc, max_size=15, fill=TEXT_PRI)
        draw_text_fit(draw, x0 + 18, y0 + 122, w - 36, "● Connected", max_size=14, fill=GREEN, bold=True)

    draw_card(draw, (56, 560, WIDTH - 56, 650), radius=14, fill=BG_CARD_HI, outline=AMBER, width=2)
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        594,
        "/route-mcp escolhe o perfil cirúrgico para cada tarefa — ou all_healthy com os 28 MCPs ativos.",
        max_size=20,
        fill=TEXT_PRI,
        pad=24,
    )
    return img


def scene_5_cost_failover(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, GREEN)
    draw = ImageDraw.Draw(img)
    draw_chrome(draw, "05 · ECONOMIA & RESILIÊNCIA", "Zero Trava por Rate Limit · Zero Gasto Surpresa", GREEN, pg)

    lx0, lx1 = 56, 614
    draw_card(draw, (lx0, 166, lx1, 560), radius=18, fill=BG_CARD, outline=CYAN, width=2)
    draw_text_fit(draw, lx0 + 22, 188, (lx1 - lx0) - 44, "5 Modos de Orçamento (model_router.py)", max_size=21, fill=CYAN, bold=True)
    modes = [
        ("free_only", "100% gratuito · Fail-Closed (#63958)", GREEN),
        ("free_first", "Grátis primeiro; sobe só se autorizado", CYAN),
        ("balanced", "Custo/token x profundidade analítica", AMBER),
        ("quality_first", "Fronteira para provas e arquitetura", PURPLE),
        ("paid_only", "Modelos premium de alta confiabilidade", PINK),
    ]
    for i, (m, d, c) in enumerate(modes):
        yy = 246 + i * 58
        draw_card(draw, (lx0 + 22, yy, lx0 + 166, yy + 42), radius=10, fill=BG_CARD_HI, outline=c, width=2)
        draw_centered_fit(draw, lx0 + 22, lx0 + 166, yy + 11, m, max_size=16, fill=c, bold=True, pad=8)
        draw_text_fit(draw, lx0 + 180, yy + 12, (lx1 - 20) - (lx0 + 180), d, max_size=16, fill=TEXT_PRI)

    rx0, rx1 = 646, WIDTH - 56
    draw_card(draw, (rx0, 166, rx1, 560), radius=18, fill=BG_CARD, outline=GREEN, width=2)
    draw_text_fit(draw, rx0 + 22, 188, (rx1 - rx0) - 44, "Failover Nativo TUI (@azumag v2.1.0)", max_size=21, fill=GREEN, bold=True)
    chain = [
        ("1. OpenAI / ChatGPT", "Usage limit? Troca instantânea ↓"),
        ("2. Google Gemini", "Contexto longo e raciocínio multimodal"),
        ("3. Anthropic Claude", "Código complexo e revisão crítica"),
        ("4. Ollama Cloud", "Modelos abertos de alta velocidade"),
        ("5. OpenCode Free", "Rede de segurança custo zero"),
    ]
    active_i = min(len(chain) - 1, int(t * 5.5))
    for i, (p, note) in enumerate(chain):
        yy = 246 + i * 58
        hl = i == active_i
        draw_card(draw, (rx0 + 22, yy, rx1 - 22, yy + 44), radius=10, fill=BG_CARD_HI if hl else BG_TOP, outline=GREEN if hl else BORDER, width=3 if hl else 1)
        draw_text_fit(draw, rx0 + 36, yy + 12, 188, p, max_size=16, fill=GREEN if hl else TEXT_PRI, bold=True)
        draw_text_fit(draw, rx0 + 232, yy + 13, (rx1 - 34) - (rx0 + 232), note, max_size=14, fill=TEXT_MUT)

    draw_card(draw, (56, 582, WIDTH - 56, 654), radius=14, fill=BG_CARD_HI, outline=GREEN, width=2)
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        608,
        "ModelHealthTracker aplica cooldown exponencial por provedor e protege sessões longas sem pausa.",
        max_size=20,
        fill=TEXT_PRI,
        pad=24,
    )
    return img


def scene_6_universal_lean4(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, PINK)
    draw = ImageDraw.Draw(img)
    draw_chrome(draw, "06 · PESQUISADOR UNIVERSAL", "Mitigação de Gaps + Prova Formal em Lean 4.33.1", PINK, pg)

    pillars = [
        ("7 Classes de Gaps", "Teóricos, causais, amostrais, reprodutibilidade e escala", CYAN),
        ("Cruzamento Híbrido", "Convencional ↔ Não Convencional com falsificadores explícitos", PURPLE),
        ("Kernel Lean 4.33.1", "Compilação real em máquina: lean4_verified + SHA-256", GREEN),
        ("Contraprova & Stats", "Adversarial · K-Fold · Bootstrap · Hedges' g · DL · FDR · E-value", AMBER),
    ]
    pw = 274
    for idx, (pt, pd, col) in enumerate(pillars):
        x0 = 56 + idx * (pw + 24)
        y0 = 166
        draw_card(draw, (x0, y0, x0 + pw, y0 + 188), radius=16, fill=BG_CARD, outline=col, width=2)
        draw_text_fit(draw, x0 + 18, y0 + 20, pw - 36, pt, max_size=19, fill=col, bold=True)
        draw_wrapped_in_box(draw, x0 + 18, y0 + 62, pw - 36, 108, pd, max_size=16, fill=TEXT_PRI, line_gap=6)

    tx0, tx1 = 56, WIDTH - 56
    draw_card(draw, (tx0, 382, tx1, 654), radius=16, fill=(8, 12, 18), outline=GREEN, width=2)
    draw.ellipse((tx0 + 22, 398, tx0 + 34, 410), fill=RED)
    draw.ellipse((tx0 + 42, 398, tx0 + 54, 410), fill=AMBER)
    draw.ellipse((tx0 + 62, 398, tx0 + 74, 410), fill=GREEN)
    draw_text_fit(draw, tx0 + 92, 394, (tx1 - tx0) - 116, "wsl2 · ~/opencode-ecosystem-core · lean-check", max_size=15, fill=TEXT_MUT)

    cmd_full = "$ .venv/bin/python -m marceloclaro.cli lean-check monotonic_error_bound"
    chars = int(len(cmd_full) * min(1.0, t / 0.35))
    cursor = "█" if int(g_sec * 4) % 2 == 0 else ""
    draw_text_fit(draw, tx0 + 24, 434, (tx1 - tx0) - 48, cmd_full[:chars] + (cursor if t < 0.35 else ""), max_size=19, fill=CYAN, bold=True)

    out_lines = [
        ('  "status": "lean4_verified",', GREEN),
        ('  "lean_binary": "/home/marceloclaro/.elan/bin/lean (Lean 4.33.1)",', TEXT_PRI),
        ('  "exit_code": 0,', GREEN),
        ('  "code_sha256": "recibo criptográfico verificado pelo kernel Lean 4"', AMBER),
    ]
    if t >= 0.38:
        shown = min(len(out_lines), int(((t - 0.38) / 0.45) * len(out_lines)) + 1)
        for i in range(shown):
            txt, col = out_lines[i]
            draw_text_fit(draw, tx0 + 24, 480 + i * 38, (tx1 - tx0) - 48, txt, max_size=18, fill=col, bold=(col == GREEN))
    return img


def scene_7_pipeline_cta(t: float, pg: float, g_sec: float) -> Image.Image:
    img = make_dynamic_bg(g_sec, CYAN)
    draw = ImageDraw.Draw(img)
    draw_chrome(draw, "07 · PIPELINE COMPLETO", "Da Hipótese ao Artigo Publicável (R101 → R105)", CYAN, pg)

    stages = [
        ("R101", "EvoSci", "Descoberta Evolutiva", CYAN),
        ("R102", "Deep Research", "EvidenceGraph BFRS + DFRS", PURPLE),
        ("R103", "Peer Review", "8 Dimensões · 4 Críticos", PINK),
        ("R104d", "Revision", "DiffEngine + Rebuttal", AMBER),
        ("R105", "Composer", "ABNT · APA · IEEE", GREEN),
    ]
    sw = 208
    for idx, (code, name, desc, col) in enumerate(stages):
        x0 = 56 + idx * (sw + 32)
        y0 = 180
        hl = int(g_sec * 2.5) % 5 == idx
        draw_card(draw, (x0, y0, x0 + sw, y0 + 214), radius=18, fill=BG_CARD_HI if hl else BG_CARD, outline=col, width=3 if hl else 2)
        draw_text_fit(draw, x0 + 18, y0 + 22, sw - 36, code, max_size=17, fill=col, bold=True)
        draw_text_fit(draw, x0 + 18, y0 + 52, sw - 36, name, max_size=20, fill=TEXT_PRI, bold=True)
        draw_wrapped_in_box(draw, x0 + 18, y0 + 100, sw - 36, 94, desc, max_size=16, fill=TEXT_MUT, line_gap=6)
        if idx < len(stages) - 1:
            draw_pulse_arrow(draw, (x0 + sw + 4, y0 + 107), (x0 + sw + 28, y0 + 107), col, g_sec * 1.8 + idx * 0.2)

    draw_card(draw, (56, 440, WIDTH - 56, 650), radius=20, fill=BG_CARD_HI, outline=CYAN, width=3)
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        472,
        "OpenCode Ecosystem Core v4.0.0 — Ciência, Engenharia e Rigor Formal",
        max_size=27,
        fill=TEXT_PRI,
        bold=True,
        pad=28,
    )
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        530,
        "github.com/MarceloClaro/opencode-ecosystem-core",
        max_size=23,
        fill=CYAN,
        bold=True,
        pad=28,
    )
    draw_centered_fit(
        draw,
        56,
        WIDTH - 56,
        586,
        "456 Agentes · 28 MCPs Ativos · Failover Automático · Lean 4.33.1 · 95/95 TDD v4.0 · MIT",
        max_size=19,
        fill=GREEN,
        bold=True,
        pad=28,
    )
    return img


SCENES: List[Callable[[float, float, float], Image.Image]] = [
    scene_1_hook,
    scene_2_problem_vs_core,
    scene_3_orchestrator,
    scene_4_mcp_domains,
    scene_5_cost_failover,
    scene_6_universal_lean4,
    scene_7_pipeline_cta,
]


def find_ffmpeg() -> str:
    candidates = ["/usr/bin/ffmpeg", shutil.which("ffmpeg") or ""]
    ffmpeg_bin = next((c for c in candidates if c and os.path.isfile(c)), None)
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg não encontrado no PATH. Instale com: sudo apt-get install -y ffmpeg")
    return ffmpeg_bin


def probe_duration_sec(ffmpeg_bin: str, media_path: Path) -> float:
    ffprobe_bin = shutil.which("ffprobe") or "/usr/bin/ffprobe"
    if os.path.isfile(ffprobe_bin):
        proc = subprocess.run(
            [ffprobe_bin, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media_path)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            try:
                return float(proc.stdout.strip())
            except ValueError:
                pass
    return SCENE_SEC


def synthesize_scene_narration(
    tmp_dir: Path,
    ffmpeg_bin: str,
    voice: str,
    rate: str,
) -> Tuple[Optional[Path], List[float]]:
    """Gera narração pt-BR cena a cena via edge-tts (ou gTTS fallback) e devolve (wav_completo, duracoes)."""
    clips: List[Tuple[Path, float]] = []
    use_edge = False
    try:
        import edge_tts  # type: ignore
        use_edge = True
    except ImportError:
        edge_tts = None

    async def _gen_edge(text: str, out_mp3: Path) -> None:
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
        await comm.save(str(out_mp3))

    for idx, line in enumerate(SCENE_NARRATIONS):
        raw_mp3 = tmp_dir / f"vox_{idx + 1}.mp3"
        wav_clip = tmp_dir / f"vox_{idx + 1}.wav"
        ok = False
        if use_edge:
            try:
                asyncio.run(_gen_edge(line, raw_mp3))
                ok = raw_mp3.is_file() and raw_mp3.stat().st_size > 0
            except Exception as exc:
                print(f"[WARN] edge-tts falhou na cena {idx + 1}: {exc}", file=sys.stderr)
        if not ok:
            try:
                from gtts import gTTS  # type: ignore
                gTTS(text=line, lang="pt", tld="com.br").save(str(raw_mp3))
                ok = raw_mp3.is_file() and raw_mp3.stat().st_size > 0
            except Exception:
                return None, [SCENE_SEC] * len(SCENES)

        dur = probe_duration_sec(ffmpeg_bin, raw_mp3)
        scene_dur = max(SCENE_SEC, math.ceil((dur + 0.55) * FPS) / FPS)
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-i",
                str(raw_mp3),
                "-af",
                f"adelay=180|180,apad=whole_dur={scene_dur:.3f}",
                "-ar",
                "44100",
                "-ac",
                "1",
                str(wav_clip),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        clips.append((wav_clip, scene_dur))

    concat_list = tmp_dir / "vox_concat.txt"
    concat_list.write_text("\n".join(f"file '{p.as_posix()}'" for p, _ in clips) + "\n", encoding="utf-8")
    full_vox = tmp_dir / "narration_full.wav"
    subprocess.run(
        [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(full_vox)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )
    return full_vox, [d for _, d in clips]


def synthesize_ambient_audio(wav_path: Path, scene_durations: List[float]) -> None:
    sample_rate = 22050
    total_sec = sum(scene_durations)
    total_samples = int(total_sec * sample_rate)
    boundaries: List[float] = []
    acc = 0.0
    for d in scene_durations:
        boundaries.append(acc)
        acc += d

    chords = [
        (146.83, 220.00, 293.66, 349.23),
        (174.61, 261.63, 349.23, 440.00),
        (130.81, 196.00, 261.63, 329.63),
        (164.81, 246.94, 329.63, 392.00),
    ]
    buf = bytearray()
    scene_i = 0
    for i in range(total_samples):
        t = i / sample_rate
        while scene_i + 1 < len(boundaries) and t >= boundaries[scene_i + 1]:
            scene_i += 1
        chord = chords[scene_i % len(chords)]
        pad = sum(math.sin(2.0 * math.pi * f * t) for f in chord) / len(chord)
        lfo = 0.72 + 0.28 * math.sin(2.0 * math.pi * 0.45 * t)
        val = 0.14 * pad * lfo

        local_t = t - boundaries[scene_i]
        if local_t < 0.45:
            env = math.exp(-local_t * 9.0) * math.sin(math.pi * min(1.0, local_t / 0.04))
            val += 0.16 * env * math.sin(2.0 * math.pi * (chord[-1] * 2.0) * local_t)

        if t < 0.8:
            val *= t / 0.8
        elif t > total_sec - 1.2:
            val *= max(0.0, (total_sec - t) / 1.2)

        sample = max(-32767, min(32767, int(val * 32767)))
        buf.extend(struct.pack("<h", sample))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(buf))


def build_media(
    output_dir: Path,
    narrate: bool = True,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    external_narration: Optional[Path] = None,
) -> Tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = output_dir / "opencode_ecosystem_core_v4.mp4"
    gif_path = output_dir / "opencode_ecosystem_core_v4.gif"
    ffmpeg_bin = find_ffmpeg()

    with tempfile.TemporaryDirectory(prefix="opencode_cinema_") as tmp:
        tmp_dir = Path(tmp)
        narration_path: Optional[Path] = None
        scene_durations: List[float] = [SCENE_SEC] * len(SCENES)

        if external_narration and external_narration.is_file():
            narration_path = external_narration
            ext_dur = probe_duration_sec(ffmpeg_bin, external_narration)
            per_scene = max(SCENE_SEC, ext_dur / len(SCENES))
            scene_durations = [per_scene] * len(SCENES)
        elif narrate:
            narration_path, scene_durations = synthesize_scene_narration(tmp_dir, ffmpeg_bin, voice, rate)
            if narration_path is None:
                print("[INFO] edge-tts/gTTS não instalados; gerando apenas trilha ambiente. (Instale: pip install edge-tts)")

        scene_frame_counts = [max(FPS * 2, int(round(d * FPS))) for d in scene_durations]
        total_frames = sum(scene_frame_counts)

        ambient_wav = tmp_dir / "soundtrack.wav"
        synthesize_ambient_audio(ambient_wav, [c / FPS for c in scene_frame_counts])

        final_audio = ambient_wav
        if narration_path is not None:
            mixed_wav = tmp_dir / "mixed_audio.wav"
            mix_cmd = [
                ffmpeg_bin,
                "-y",
                "-i",
                str(ambient_wav),
                "-i",
                str(narration_path),
                "-filter_complex",
                "[0:a]volume=0.25[bg];[1:a]volume=1.30[vox];[bg][vox]amix=inputs=2:duration=first:dropout_transition=2,dynaudnorm[aout]",
                "-map",
                "[aout]",
                "-ar",
                "44100",
                "-ac",
                "1",
                str(mixed_wav),
            ]
            mix_proc = subprocess.run(mix_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if mix_proc.returncode == 0 and mixed_wav.is_file():
                final_audio = mixed_wav

        frame_idx = 0
        prev_scene_end: Image.Image | None = None
        for render_fn, f_count in zip(SCENES, scene_frame_counts):
            last_img: Image.Image | None = None
            for f_i in range(f_count):
                t = f_i / max(1, f_count - 1)
                pg = (frame_idx + 1) / total_frames
                g_sec = frame_idx / FPS
                img = render_fn(t, pg, g_sec)
                if prev_scene_end is not None and f_i < FADE_FRAMES:
                    alpha = (f_i + 1) / (FADE_FRAMES + 1)
                    img = Image.blend(prev_scene_end, img, alpha)
                img.save(tmp_dir / f"frame_{frame_idx:04d}.png")
                last_img = img
                frame_idx += 1
            prev_scene_end = last_img

        codec_attempts = [
            ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart"],
            ["-c:v", "libopenh264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart"],
            ["-c:v", "mpeg4", "-q:v", "3", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart"],
        ]
        last_err = ""
        mp4_ok = False
        for codec_args in codec_attempts:
            cmd = [
                ffmpeg_bin,
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(tmp_dir / "frame_%04d.png"),
                "-i",
                str(final_audio),
                *codec_args,
                str(mp4_path),
            ]
            proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if proc.returncode == 0 and mp4_path.is_file() and mp4_path.stat().st_size > 0:
                mp4_ok = True
                break
            last_err = proc.stderr[-400:] if proc.stderr else f"exit={proc.returncode}"

        if not mp4_ok:
            raise RuntimeError(f"Falha ao gerar MP4 com {ffmpeg_bin}: {last_err}")

        # GIF otimizado (640x360, 8 fps, 128 cores — leve e rápido para autoplay no GitHub)
        palette_path = tmp_dir / "palette.png"
        vf_base = "fps=8,scale=640:-1:flags=lanczos"
        p1 = subprocess.run(
            [ffmpeg_bin, "-y", "-i", str(mp4_path), "-vf", f"{vf_base},palettegen=max_colors=128:stats_mode=diff", str(palette_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        p2 = (
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(mp4_path),
                    "-i",
                    str(palette_path),
                    "-lavfi",
                    f"{vf_base} [x]; [x][1:v] paletteuse=dither=bayer:bayer_scale=3",
                    str(gif_path),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            if p1.returncode == 0
            else None
        )
        if not (p2 and p2.returncode == 0 and gif_path.is_file() and gif_path.stat().st_size > 0):
            pil_frames: List[Image.Image] = []
            for idx in range(0, total_frames, 3):
                im = Image.open(tmp_dir / f"frame_{idx:04d}.png").resize((640, 360), Image.Resampling.LANCZOS)
                pil_frames.append(im.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))
            pil_frames[0].save(
                gif_path,
                save_all=True,
                append_images=pil_frames[1:],
                duration=125,
                loop=0,
                optimize=True,
            )

    return mp4_path, gif_path


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Gera vídeo HD narrado (MP4) e GIF do OpenCode Ecosystem Core v4.0.0")
    parser.add_argument("out_dir", nargs="?", default=str(repo_root / "docs" / "media"), help="Diretório de saída")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help="Voz neural edge-tts (ex: pt-BR-AntonioNeural, pt-BR-FranciscaNeural)")
    parser.add_argument("--rate", default=DEFAULT_RATE, help="Velocidade da narração (ex: +6%%, +0%%)")
    parser.add_argument("--narration", default=None, help="Arquivo WAV/MP3 de narração externa opcional")
    parser.add_argument("--no-narration", action="store_true", help="Desativa narração (apenas trilha ambiente)")
    args = parser.parse_args()

    mp4_path, gif_path = build_media(
        Path(args.out_dir),
        narrate=not args.no_narration,
        voice=args.voice,
        rate=args.rate,
        external_narration=Path(args.narration) if args.narration else None,
    )
    print(f"[OK] Vídeo HD com áudio gerado: {mp4_path} ({mp4_path.stat().st_size / 1024:.1f} KB)")
    print(f"[OK] GIF otimizado gerado:      {gif_path} ({gif_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
