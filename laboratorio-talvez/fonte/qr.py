"""QR code de cada episodio: imagem solta, cartao 16:9 e cartao 9:16."""
import io
from pathlib import Path

import segno
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager

URL = ("https://colab.research.google.com/github/MarceloClaro/"
       "opencode-ecosystem-core/blob/main/laboratorio-talvez/ep{:02d}.ipynb")
ROXO, LARANJA = "#3B2A6B", "#FFB27A"
NEGRITO = font_manager.findfont("DejaVu Sans:bold")
NORMAL = font_manager.findfont("DejaVu Sans")


def qr(n, lado):
    b = io.BytesIO()
    q = segno.make(URL.format(n), error="m", micro=False)
    q.save(b, kind="png", scale=20, border=4, dark="#000000", light="#FFFFFF")
    return Image.open(b).convert("RGB").resize((lado, lado), Image.NEAREST)


def quebra(d, texto, fonte, larg):
    linhas = [""]
    for p in texto.split():
        t = (linhas[-1] + " " + p).strip()
        if d.textlength(t, font=fonte) <= larg: linhas[-1] = t
        else: linhas.append(p)
    return "\n".join(linhas)


def cartao(n, titulo, tam):
    em_pe = tam[1] > tam[0]
    im = Image.new("RGB", tam, ROXO); d = ImageDraw.Draw(im)
    f = lambda s, neg=True: ImageFont.truetype(NEGRITO if neg else NORMAL, s)
    lado = 820
    x, larg = (90, 900) if em_pe else (110, 800)
    im.paste(qr(n, lado), (130, 800) if em_pe else (980, 130))
    y = 190 if em_pe else 200
    d.text((x, y), f"Laboratório Talvez, episódio {n}", font=f(36, False), fill="white")
    h = quebra(d, "Aponte a câmera e faça junto", f(76), larg)
    d.multiline_text((x, y + 75), h, font=f(76), fill="white", spacing=14)
    y2 = y + 110 + 95*len(h.split("\n"))
    d.multiline_text((x, y2), quebra(d, titulo, f(42), larg), font=f(42), fill=LARANJA, spacing=10)
    fim = "É de graça. Pede uma conta Google.\nVendo no celular? O link está na descrição."
    d.multiline_text((x, 1690 if em_pe else 790), fim if em_pe else quebra(d, fim.replace("\n", " "), f(34, False), larg),
                     font=f(34, False), fill="white", spacing=14)
    return im


def grava(pasta, titulos):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    for n, t in titulos.items():
        qr(n, 1000).convert("1").save(pasta/f"ep{n:02d}-qr.png", optimize=True)
        cartao(n, t, (1920, 1080)).save(pasta/f"ep{n:02d}-cartao-16x9.png", optimize=True)
        cartao(n, t, (1080, 1920)).save(pasta/f"ep{n:02d}-cartao-9x16.png", optimize=True)
