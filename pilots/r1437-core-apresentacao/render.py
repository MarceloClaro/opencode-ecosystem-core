"""Renderizador local das cenas do vídeo R1437 (Pillow, sem rede, sem Remotion).

Cada cena vira uma sequência de camadas RGBA pré-renderizadas. O movimento é
derivado do frame (fade + subida curta com ease-out cúbico), nunca de um relógio
de execução. O resultado é RGB bruto para o FFmpeg. Nada aqui prova qualidade
estética: a revisão humana é obrigatória.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = 30
C = {
    "bg": "#0B1020", "panel": "#141B33", "line": "#26304F", "text": "#F2F4FA",
    "muted": "#A9B1CC", "amber": "#F59E0B", "blue": "#38BDF8", "green": "#34D399",
    "red": "#F87171", "violet": "#A78BFA",
}
DEJAVU = Path("/usr/share/fonts/truetype/dejavu")
UBUNTU = Path("/usr/share/fonts/truetype/ubuntu")


def font(size: int, *, bold: bool = False, mono: bool = False, display: bool = False):
    if mono:
        return ImageFont.truetype(str(DEJAVU / "DejaVuSansMono.ttf"), size)
    if display:
        path = UBUNTU / "Ubuntu[wdth,wght].ttf"
        if path.is_file():
            f = ImageFont.truetype(str(path), size)
            try:
                f.set_variation_by_axes([100, 700 if bold else 400])
            except Exception:
                pass
            return f
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(DEJAVU / name), size)


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, maxw: int) -> list[str]:
    linhas, atual = [], ""
    for palavra in text.split():
        teste = f"{atual} {palavra}".strip()
        if atual and draw.textlength(teste, font=fnt) > maxw:
            linhas.append(atual)
            atual = palavra
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    return linhas


def text_image(text: str, *, size=38, color=None, bold=False, mono=False,
               display=False, maxw=1500, spacing=1.42, align="left", kicker=False) -> Image.Image:
    fnt = font(size, bold=bold, mono=mono, display=display)
    medidor = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    linhas: list[str] = []
    for parte in text.split("\n"):
        linhas += wrap(medidor, parte, fnt, maxw) or [""]
    if kicker:
        linhas = [l.upper() for l in linhas]
    passo = int(size * spacing)
    altura = max(passo, passo * len(linhas))
    largura = int(max((medidor.textlength(l, font=fnt) for l in linhas), default=1)) + 4
    img = Image.new("RGBA", (max(1, largura), altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, linha in enumerate(linhas):
        x = 0
        if align == "center":
            x = (img.width - d.textlength(linha, font=fnt)) / 2
        elif align == "right":
            x = img.width - d.textlength(linha, font=fnt)
        d.text((x, i * passo), linha, font=fnt, fill=color or C["text"])
    return img


@dataclass
class Layer:
    img: Image.Image
    x: int
    y: int
    delay: float = 0.0
    fade: float = 0.45
    rise: int = 26


def painel(w: int, h: int, *, fill=None, borda=None, raio=26, espessura=2) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=raio,
                        fill=fill or C["panel"], outline=borda or C["line"], width=espessura)
    return img


def pilha(layers: list[Layer]) -> list[Layer]:
    return layers


def _fundo() -> Image.Image:
    base = Image.new("RGBA", (W, H), C["bg"])
    brilho = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(brilho)
    d.ellipse((-420, -460, 760, 520), fill=(56, 189, 248, 42))
    d.ellipse((W - 560, H - 420, W + 420, H + 420), fill=(245, 158, 11, 34))
    brilho = brilho.filter(ImageFilter.GaussianBlur(230))
    return Image.alpha_composite(base, brilho)


FUNDO = _fundo()


def moldura(cena: dict, indice: int, total: int) -> list[Layer]:
    """Sobrancelha, título e rodapé fixos de todas as cenas."""
    camadas: list[Layer] = []
    kicker = text_image(cena["kicker"], size=26, color=C["muted"], bold=True, kicker=True, maxw=1500)
    chip = text_image(f"{indice:02d}/{total:02d}", size=24, color=C["blue"], mono=True)
    camadas.append(Layer(kicker, 130, 74, 0.0))
    camadas.append(Layer(chip, W - 130 - chip.width, 78, 0.0))
    titulo = text_image(cena["titulo"], size=62, bold=True, display=True, maxw=W - 300, spacing=1.16)
    camadas.append(Layer(titulo, 130, 130, 0.06))
    return camadas


def rodape(cena: dict) -> list[Layer]:
    nota = (cena.get("dados") or {}).get("nota") or (cena.get("dados") or {}).get("rodape")
    if not nota:
        return []
    img = text_image(nota, size=27, color=C["muted"], maxw=W - 300, spacing=1.4)
    return [Layer(img, 130, H - 118 - img.height, 0.55)]


def _cartao(rotulo: str, titulo: str, texto: str, w: int, h: int, cor: str) -> Image.Image:
    x = 34
    blocos: list[tuple[Image.Image, int]] = []
    if rotulo:
        blocos.append((text_image(rotulo, size=30, color=cor, bold=True, mono=True), 16))
    blocos.append((text_image(titulo, size=38, bold=True, maxw=w - 2 * x, spacing=1.2), 14))
    if texto:
        blocos.append((text_image(texto, size=31, color=C["muted"], maxw=w - 2 * x, spacing=1.35), 0))
    altura = 28 + sum(img.height + espaco for img, espaco in blocos) + 26
    h = max(h, altura)
    img = painel(w, h, borda=C["line"])
    ImageDraw.Draw(img).rounded_rectangle((0, 0, 8, h), radius=4, fill=cor)
    y = 28
    for bloco, espaco in blocos:
        img.alpha_composite(bloco, (x, y))
        y += bloco.height + espaco
    return img


def l_cards(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    cartoes = dados["cartoes"]
    cols = dados.get("colunas", 3)
    linhas = (len(cartoes) + cols - 1) // cols
    gap = 26
    area_w = W - 260
    topo = 300 if linhas <= 2 else 286
    disponivel = H - topo - 250
    altura = min(250, (disponivel - gap * (linhas - 1)) // linhas)
    largura = (area_w - gap * (cols - 1)) // cols
    cores = [C["blue"], C["amber"], C["green"], C["violet"]]
    out: list[Layer] = []
    imagens = [_cartao(c.get("n", ""), c["titulo"], c.get("texto", ""), largura, altura, cores[i % len(cores)])
               for i, c in enumerate(cartoes)]
    # alturas reais por linha: o conteúdo nunca fica cortado
    alturas = [max(imagens[i].height for i in range(r * cols, min((r + 1) * cols, len(imagens))))
               for r in range(linhas)]
    acumulado = 0
    for i, img in enumerate(imagens):
        linha, col = divmod(i, cols)
        y = topo + sum(alturas[:linha]) + gap * linha
        out.append(Layer(img, 130 + col * (largura + gap), y, 0.10 + i * 0.07))
    return out


def l_hook(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    pergunta = text_image(dados["pergunta"], size=44, color=C["blue"], maxw=W - 320, spacing=1.35)
    out.append(Layer(pergunta, 130, 330, 0.16))
    itens = dados.get("itens", [])
    gap = 26
    largura = (W - 260 - gap * (len(itens) - 1)) // max(1, len(itens))
    for i, item in enumerate(itens):
        img = painel(largura, 132)
        txt = text_image(item, size=31, color=C["text"], maxw=largura - 56, spacing=1.3)
        img.alpha_composite(txt, (28, (132 - txt.height) // 2))
        out.append(Layer(img, 130 + i * (largura + gap), 690, 0.30 + i * 0.10))
    return out


def l_autor(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    foto = Image.open(Path(__file__).parent / dados["foto"]).convert("RGBA").resize((470, 470), Image.LANCZOS)
    mascara = Image.new("L", foto.size, 0)
    ImageDraw.Draw(mascara).ellipse((0, 0, 470, 470), fill=255)
    foto.putalpha(mascara)
    aro = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
    ImageDraw.Draw(aro).ellipse((0, 0, 499, 499), outline=C["blue"], width=9)
    aro.alpha_composite(foto, (15, 15))
    out.append(Layer(aro, 150, 330, 0.10))
    x = 730
    handle = text_image(dados["handle"], size=40, color=C["blue"], bold=True)
    out.append(Layer(handle, x, 350, 0.22))
    local = text_image(dados["local"], size=32, color=C["muted"])
    out.append(Layer(local, x, 424, 0.28))
    selos = dados["selos"]
    y = 520
    for i, selo in enumerate(selos):
        txt = text_image(selo, size=32, maxw=940)
        caixa = painel(txt.width + 56, txt.height + 34, fill=C["panel"], borda=C["line"], raio=999)
        caixa.alpha_composite(txt, (28, 17))
        out.append(Layer(caixa, x, y, 0.34 + i * 0.09))
        y += caixa.height + 20
    return out


def l_stats(cena: dict) -> list[Layer]:
    numeros = cena["dados"]["numeros"]
    gap = 30
    largura = (W - 260 - gap * 3) // 4
    out: list[Layer] = []
    for i, item in enumerate(numeros):
        img = painel(largura, 300, borda=C["line"])
        v = text_image(item["valor"], size=112, bold=True, display=True, color=C["blue"])
        img.alpha_composite(v, ((largura - v.width) // 2, 42))
        r = text_image(item["rotulo"], size=31, color=C["muted"], maxw=largura - 60, spacing=1.3, align="center")
        img.alpha_composite(r, ((largura - r.width) // 2, 210))
        out.append(Layer(img, 130 + i * (largura + gap), 340, 0.12 + i * 0.10))
    return out


def l_quote(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    barra = painel(12, 300, fill=C["amber"], borda=C["amber"], raio=6, espessura=0)
    out.append(Layer(barra, 140, 360, 0.12))
    cit = text_image(dados["citacao"], size=54, display=True, maxw=W - 400, spacing=1.35)
    out.append(Layer(cit, 200, 350, 0.20))
    rod = text_image(dados["rodape"], size=30, color=C["muted"], maxw=W - 400)
    out.append(Layer(rod, 200, 350 + cit.height + 70, 0.42))
    return out


def l_flow(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    etapas = dados["etapas"]
    cols = dados.get("colunas", 3)
    gap = 30
    largura = (W - 260 - gap * (cols - 1)) // cols
    altura = 218
    linhas = (len(etapas) + cols - 1) // cols
    out: list[Layer] = []
    for i, etapa in enumerate(etapas):
        linha, col = divmod(i, cols)
        img = painel(largura, altura, borda=C["line"])
        d = ImageDraw.Draw(img)
        d.ellipse((30, 34, 86, 90), fill=C["blue"])
        n = text_image(str(i + 1), size=34, bold=True, color=C["bg"])
        img.alpha_composite(n, (30 + (56 - n.width) // 2, 42))
        t = text_image(etapa["titulo"], size=40, bold=True, maxw=largura - 130)
        img.alpha_composite(t, (104, 42))
        txt = text_image(etapa["texto"], size=30, color=C["muted"], maxw=largura - 70, spacing=1.3)
        img.alpha_composite(txt, (34, 124))
        x = 130 + col * (largura + gap)
        y = 316 + linha * (altura + gap)
        out.append(Layer(img, x, y, 0.10 + i * 0.09))
        if i + 1 < len(etapas) and (i + 1) % cols:
            seta = text_image("→", size=44, color=C["amber"], bold=True)
            out.append(Layer(seta, x + largura + 2, y + 86, 0.16 + i * 0.09, rise=0))
    return out


def l_layers(cena: dict) -> list[Layer]:
    out: list[Layer] = []
    y = 300
    for i, camada in enumerate(cena["dados"]["camadas"]):
        img = painel(W - 300, 116, borda=C["line"])
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, 12, 116), radius=6, fill=[C["blue"], C["violet"], C["green"], C["amber"], C["red"]][i % 5])
        t = text_image(camada["titulo"], size=36, bold=True, maxw=380)
        img.alpha_composite(t, (44, (116 - t.height) // 2))
        txt = text_image(camada["texto"], size=31, color=C["muted"], maxw=W - 300 - 520, spacing=1.25)
        img.alpha_composite(txt, (470, (116 - txt.height) // 2))
        out.append(Layer(img, 150, y, 0.10 + i * 0.11))
        y += 138
    return out


def l_hub(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    centro = dados["centro"]
    cx, cy = W // 2, 620
    lig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lig)
    posicoes = [(300, 330), (W - 640, 330), (300, 800), (W - 640, 800)]
    for x, y in posicoes:
        d.line((cx, cy, x + 170, y + 70), fill=C["line"], width=4)
    out.append(Layer(lig, 0, 0, 0.08, rise=0))
    nucleo = painel(520, 168, borda=C["blue"], espessura=3)
    t = text_image(centro["titulo"], size=46, bold=True, color=C["blue"])
    nucleo.alpha_composite(t, ((520 - t.width) // 2, 26))
    txt = text_image(centro["texto"], size=30, color=C["muted"], maxw=460, align="center")
    nucleo.alpha_composite(txt, ((520 - txt.width) // 2, 100))
    out.append(Layer(nucleo, cx - 260, cy - 84, 0.16))
    for i, sat in enumerate(dados["satelites"]):
        img = _cartao("", sat["titulo"], sat["texto"], 340, 150, C["green"] if i != 2 else C["red"])
        x, y = posicoes[i]
        out.append(Layer(img, x, y, 0.26 + i * 0.09))
    return out


def l_router(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    etapas = dados["etapas"]
    gap = 22
    largura = (W - 260 - gap * (len(etapas) - 1)) // len(etapas)
    for i, etapa in enumerate(etapas):
        img = painel(largura, 168, borda=C["line"])
        txt = text_image(etapa, size=29, maxw=largura - 48, spacing=1.3)
        img.alpha_composite(txt, (24, (168 - txt.height) // 2))
        out.append(Layer(img, 130 + i * (largura + gap), 300, 0.10 + i * 0.09))
    y = 560
    for i, cabeca in enumerate(dados["cabecas"]):
        nome = text_image(cabeca["nome"], size=32, bold=True, maxw=300)
        out.append(Layer(nome, 150, y + 14, 0.22 + i * 0.08))
        trilha = painel(1100, 44, fill=C["panel"], borda=C["line"], raio=22)
        out.append(Layer(trilha, 520, y, 0.24 + i * 0.08, rise=0))
        barra = painel(int(1100 * cabeca["peso"] / 0.35), 44, fill=C["blue"], borda=C["blue"], raio=22, espessura=0)
        out.append(Layer(barra, 520, y, 0.28 + i * 0.08, rise=0))
        valor = text_image(f"{cabeca['peso']:.2f}".replace(".", ","), size=30, color=C["text"], mono=True)
        out.append(Layer(valor, 1660, y + 12, 0.30 + i * 0.08))
        y += 84
    return out


def l_duas_colunas(cena: dict) -> list[Layer]:
    colunas = cena["dados"]["colunas"]
    gap = 40
    largura = (W - 260 - gap) // 2
    out: list[Layer] = []
    for i, coluna in enumerate(colunas):
        altura = 470
        img = painel(largura, altura, borda=C["line"])
        t = text_image(coluna["titulo"], size=44, bold=True, color=C["blue"] if i == 0 else C["amber"], maxw=largura - 80)
        img.alpha_composite(t, (44, 40))
        y = 140
        for item in coluna["itens"]:
            marc = text_image("•", size=34, color=C["green"])
            img.alpha_composite(marc, (44, y))
            txt = text_image(item, size=31, maxw=largura - 130, spacing=1.3)
            img.alpha_composite(txt, (84, y))
            y += txt.height + 34
        out.append(Layer(img, 130 + i * (largura + gap), 330, 0.14 + i * 0.14))
    return out


def l_gate(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    gap = 40
    largura = (W - 260 - gap) // 2
    out: list[Layer] = []
    for i, chave in enumerate(("esquerda", "direita")):
        bloco = dados[chave]
        cor = C["green"] if i == 0 else C["red"]
        img = painel(largura, 400, borda=cor, espessura=3)
        t = text_image(bloco["titulo"], size=40, bold=True, color=cor, maxw=largura - 80)
        img.alpha_composite(t, (44, 36))
        y = 136
        for item in bloco["itens"]:
            txt = text_image(item, size=32, maxw=largura - 100, spacing=1.3)
            img.alpha_composite(txt, (44, y))
            y += txt.height + 32
        out.append(Layer(img, 130 + i * (largura + gap), 350, 0.16 + i * 0.18))
    return out


def l_pipeline(cena: dict) -> list[Layer]:
    etapas = cena["dados"]["etapas"]
    out: list[Layer] = []
    cols = 3
    gap = 24
    largura = (W - 260 - gap * (cols - 1)) // cols
    for i, etapa in enumerate(etapas):
        linha, col = divmod(i, cols)
        img = painel(largura, 128, borda=C["line"])
        n = text_image(f"{i + 1:02d}", size=30, color=C["amber"], bold=True, mono=True)
        img.alpha_composite(n, (30, 26))
        txt = text_image(etapa, size=31, maxw=largura - 110, spacing=1.2)
        img.alpha_composite(txt, (30, 70))
        out.append(Layer(img, 130 + col * (largura + gap), 320 + linha * (128 + gap), 0.10 + i * 0.06))
    return out


def l_tabela(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    larguras = [380, 700, 640]
    x0 = 130
    out: list[Layer] = []
    cab = painel(sum(larguras), 74, fill=C["panel"], borda=C["line"])
    x = 0
    for i, titulo in enumerate(dados["colunas"]):
        img = text_image(titulo, size=28, bold=True, color=C["blue"], maxw=larguras[i] - 44, spacing=1.2)
        cab.alpha_composite(img, (x + 22, (74 - img.height) // 2))
        x += larguras[i]
    out.append(Layer(cab, x0, 300, 0.08))
    y = 384
    for r, linha in enumerate(dados["linhas"]):
        altura = 128
        bloco = painel(sum(larguras), altura, fill=C["panel"] if r % 2 == 0 else "#10182C", borda=C["line"])
        x = 0
        for i, celula in enumerate(linha):
            img = text_image(celula, size=28, bold=(i == 0), maxw=larguras[i] - 44, spacing=1.28)
            bloco.alpha_composite(img, (x + 22, (altura - img.height) // 2))
            x += larguras[i]
        out.append(Layer(bloco, x0, y, 0.14 + r * 0.10))
        y += altura + 12
    return out


def l_atividade(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    y = 306
    for i, etapa in enumerate(dados["etapas"]):
        img = painel(940, 116, borda=C["line"])
        n = text_image(str(i + 1), size=34, bold=True, color=C["blue"])
        img.alpha_composite(n, (32, 36))
        txt = text_image(etapa, size=31, maxw=830, spacing=1.25)
        img.alpha_composite(txt, (92, 40))
        out.append(Layer(img, 130, y, 0.10 + i * 0.10))
        y += 136
    y = 330
    for i, item in enumerate(dados["rubrica"]):
        nome = text_image(f"{item['nome']} · {item['pontos']} pts", size=31, maxw=660)
        out.append(Layer(nome, 1120, y, 0.20 + i * 0.10))
        barra = painel(int(620 * item["pontos"] / 30), 30, fill=C["green"], borda=C["green"], raio=15, espessura=0)
        out.append(Layer(barra, 1120, y + 52, 0.26 + i * 0.10, rise=0))
        y += 150
    return out


def l_barras(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    out: list[Layer] = []
    rot = text_image(dados["rotulo"], size=30, color=C["muted"], maxw=W - 320, spacing=1.35)
    out.append(Layer(rot, 140, 320, 0.12))
    trilha = painel(1300, 96, fill=C["panel"], borda=C["line"], raio=26)
    out.append(Layer(trilha, 140, 430, 0.20, rise=0))
    faixa = painel(1300, 96, fill=C["amber"], borda=C["amber"], raio=26, espessura=0)
    out.append(Layer(faixa, 140, 430, 0.26, rise=0))
    rotulo = text_image(f"+{dados['min']}%  a  +{dados['max']}%", size=54, bold=True, display=True, color=C["bg"])
    out.append(Layer(rotulo, 190, 448, 0.32))
    alav = cena["dados"]["alavancas"]
    gap = 26
    largura = (W - 300 - gap * 2) // 3
    for i, item in enumerate(alav):
        img = painel(largura, 140, borda=C["green"])
        txt = text_image(item, size=31, maxw=largura - 60, spacing=1.3)
        img.alpha_composite(txt, (30, (140 - txt.height) // 2))
        out.append(Layer(img, 140 + i * (largura + gap), 640, 0.40 + i * 0.10))
    return out


def l_terminal(cena: dict) -> list[Layer]:
    dados = cena["dados"]
    linhas = []
    for cmd in dados["comandos"]:
        partes = wrap(ImageDraw.Draw(Image.new("RGBA", (8, 8))), cmd, font(30, mono=True), 1400)
        linhas += [("$ " + partes[0])] + ["   " + p for p in partes[1:]]
    altura = 120 + len(linhas) * 52
    img = painel(W - 300, altura, fill="#080D1A", borda=C["line"])
    d = ImageDraw.Draw(img)
    for i, cor in enumerate((C["red"], C["amber"], C["green"])):
        d.ellipse((34 + i * 40, 32, 54 + i * 40, 52), fill=cor)
    y = 92
    for linha in linhas:
        txt = text_image(linha, size=30, color=C["green"], mono=True, maxw=W - 380)
        img.alpha_composite(txt, (40, y))
        y += 52
    return [Layer(img, 150, 350, 0.16)]


def l_referencias(cena: dict) -> list[Layer]:
    grupos = cena["dados"]["grupos"]
    out: list[Layer] = []
    y = 286
    for i, grupo in enumerate(grupos):
        t = text_image(grupo["titulo"], size=32, bold=True, color=C["amber"])
        out.append(Layer(t, 140, y, 0.10 + i * 0.12))
        y += t.height + 14
        for item in grupo["itens"]:
            txt = text_image(item, size=26, color=C["muted"], maxw=W - 340, spacing=1.3)
            out.append(Layer(txt, 170, y, 0.14 + i * 0.12))
            y += txt.height + 8
        y += 26
    return out


LAYOUTS: dict[str, Callable[[dict], list[Layer]]] = {
    "hook": l_hook, "autor": l_autor, "cards": l_cards, "stats": l_stats,
    "quote": l_quote, "flow": l_flow, "layers": l_layers, "hub": l_hub,
    "router": l_router, "duas_colunas": l_duas_colunas, "gate": l_gate,
    "pipeline": l_pipeline, "tabela": l_tabela, "atividade": l_atividade,
    "barras": l_barras, "terminal": l_terminal, "referencias": l_referencias,
}


def camadas(cena: dict, indice: int, total: int) -> list[Layer]:
    corpo = LAYOUTS[cena["layout"]](cena)
    return moldura(cena, indice, total) + corpo + rodape(cena)


def frame(camadas_: list[Layer], t: float, progresso: float) -> Image.Image:
    img = FUNDO.copy()
    for camada in camadas_:
        p = ease_out((t - camada.delay) / camada.fade)
        if p <= 0:
            continue
        sprite = camada.img
        if p < 1.0:
            sprite = sprite.copy()
            sprite.putalpha(sprite.getchannel("A").point(lambda v: int(v * p)))
        img.alpha_composite(sprite, (int(camada.x), int(camada.y + (1 - p) * camada.rise)))
    d = ImageDraw.Draw(img)
    d.rectangle((0, H - 8, int(W * max(0.0, min(1.0, progresso))), H), fill=C["blue"])
    d.rectangle((0, H - 8, W, H - 5), fill=C["line"])
    return img.convert("RGB")
