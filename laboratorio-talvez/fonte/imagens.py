"""Desenhos didaticos dos cadernos. Cada funcao devolve (descricao, png)."""
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle

ROXO, LARANJA, VERDE, CINZA, CLARO, TINTA = "#3B2A6B", "#D9571E", "#0F7B6C", "#8A8799", "#F1EEF8", "#211A36"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 15, "text.color": TINTA,
                     "axes.edgecolor": CINZA, "xtick.color": TINTA, "ytick.color": TINTA})


def quadro(titulo, alt=5.0, larg=12):
    f = plt.figure(figsize=(larg, alt))
    a = f.add_axes([0, 0, 1, 1])
    a.set_xlim(0, larg); a.set_ylim(0, alt); a.axis("off")
    a.text(0.4, alt - 0.55, titulo, fontsize=21, weight="bold", color=ROXO, va="center")
    return f, a


def png(f):
    b = io.BytesIO()
    f.savefig(b, dpi=100, facecolor="white"); plt.close(f)
    return b.getvalue()


def caixa(a, x, y, l, h, texto="", cor=ROXO, fundo="white", tam=16, ct=None):
    a.add_patch(FancyBboxPatch((x, y), l, h, boxstyle="round,pad=0,rounding_size=0.14", fc=fundo, ec=cor, lw=2.2))
    a.text(x + l/2, y + h/2, texto, ha="center", va="center", fontsize=tam, color=ct or cor, weight="bold", linespacing=1.35)


def seta(a, p, q, cor=CINZA, larg=2.4, curva=0.0):
    a.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=20, color=cor, lw=larg,
                                connectionstyle=f"arc3,rad={curva}"))


def lampada(a, x, y, acesa, r=0.42):
    if acesa:
        for t in np.delete(np.linspace(0, 2*np.pi, 12, endpoint=False), 9):
            a.plot([x + 1.25*r*np.cos(t), x + 1.6*r*np.cos(t)], [y + 1.25*r*np.sin(t), y + 1.6*r*np.sin(t)], color=LARANJA, lw=2.4)
    a.add_patch(Circle((x, y), r, fc="#FFD48A" if acesa else "#E4E2EA", ec=TINTA, lw=2))
    a.add_patch(Rectangle((x - 0.17, y - r - 0.24), 0.34, 0.27, fc=CINZA, ec=TINTA, lw=1.5))


def medidor(a, x, y, l=1.3, h=1.1):
    caixa(a, x, y, l, h, "", TINTA, "#FFF6EE")
    t = np.linspace(0.15*np.pi, 0.85*np.pi, 40)
    a.plot(x + l/2 + 0.42*np.cos(t), y + 0.28 + 0.42*np.sin(t), color=TINTA, lw=2.4)
    a.plot([x + l/2, x + l/2 + 0.3], [y + 0.3, y + 0.82], color=LARANJA, lw=3)


def passos_do_colab():
    f, a = quadro("Como usar este caderno", 4.6)
    for i, (t, d) in enumerate([("1. Ache o botão", "Cada bloco de código\ntem um ▶ do lado esquerdo."),
                                ("2. Clique e espere", "Enquanto gira, está rodando.\nFaça um bloco de cada vez."),
                                ("3. Leia embaixo", "O resultado aparece\nlogo abaixo do bloco.")]):
        x = 0.4 + 3.85*i
        caixa(a, x, 1.55, 3.5, 1.85, "", CINZA, "#FBFAFD")
        a.add_patch(Circle((x + 0.5, 2.85), 0.28, fc=[VERDE, CINZA, CINZA][i], ec="none"))
        if i == 1:
            a.add_patch(Circle((x + 0.5, 2.85), 0.15, fc="none", ec="white", lw=3, ls=(0, (3, 1.5))))
        else:
            a.fill([x + .42, x + .42, x + .64], [2.72, 2.98, 2.85], color="white")
        a.text(x + 1.0, 2.85, "moeda.h(0)", family="DejaVu Sans Mono", fontsize=16, va="center")
        a.text(x + 1.0, 2.0, "OK  deu certo" if i == 2 else "", family="DejaVu Sans Mono", fontsize=15, va="center", color=VERDE, weight="bold")
        a.text(x, 1.15, t, fontsize=16, weight="bold", color=ROXO, va="center")
        a.text(x, 0.55, d, fontsize=13.5, va="center", linespacing=1.3)
    return ("Três passos: clicar no botão de rodar à esquerda do bloco, esperar terminar e ler o resultado logo abaixo.", png(f))


def circuito(titulo, fios, passos, descricao):
    """passos: lista de (simbolo ou lista por fio, codigo, explicacao)."""
    alt = 2.75 + 1.25*fios
    f, a = quadro(titulo, alt)
    n = len(passos); passo = 10.6/n
    ys = [alt - 1.75 - 1.25*i for i in range(fios)]
    for i, y in enumerate(ys):
        a.plot([1.0, 11.4], [y, y], color=CINZA, lw=2.5, zorder=0)
        a.text(0.45, y, "0", fontsize=22, weight="bold", color=ROXO, va="center", ha="center")
    for k, (s, cod, exp) in enumerate(passos):
        x = 1.1 + passo*k + passo/2
        for y in ys:
            if s == "medir":
                medidor(a, x - 0.65, y - 0.5, h=1.0)
            elif s:
                caixa(a, x - 0.5, y - 0.48, 1.0, 0.96, s, ROXO, CLARO, 25)
        a.text(x, 1.15, cod, family="DejaVu Sans Mono", fontsize=13.5, ha="center", va="center", color=ROXO, weight="bold")
        a.text(x, 0.52, exp, fontsize=13, ha="center", va="center", linespacing=1.25)
    return (descricao, png(f))


def bit_e_qubit():
    f, a = quadro("O bit escolhe um lado. O qubit pode ficar no talvez", 5.2)
    a.text(2.8, 4.0, "Bit do celular", fontsize=17, weight="bold", ha="center")
    lampada(a, 1.9, 2.65, False); lampada(a, 3.8, 2.65, True)
    a.text(1.9, 1.5, "0", fontsize=24, ha="center", weight="bold"); a.text(3.8, 1.5, "1", fontsize=24, ha="center", weight="bold")
    a.text(2.85, 0.75, "Está apagado ou aceso.", ha="center", fontsize=14)
    a.plot([5.7, 5.7], [0.4, 4.3], color="#DDD9E8", lw=2)
    a.text(8.8, 4.0, "Qubit", fontsize=17, weight="bold", ha="center")
    for w, al in ((0.75, .18), (0.5, .3), (0.22, .55)):
        t = np.linspace(0, 2*np.pi, 80)
        a.fill(7.1 + w*np.cos(t), 2.65 + 0.75*np.sin(t), color=ROXO, alpha=al)
    a.text(7.1, 1.5, "talvez", fontsize=17, ha="center", weight="bold", color=ROXO)
    a.text(9.1, 3.3, "medir", ha="center", fontsize=14)
    seta(a, (8.1, 2.8), (10.2, 3.25), LARANJA); seta(a, (8.1, 2.5), (10.2, 2.05), LARANJA)
    for y, s in ((3.3, "0"), (2.0, "1")):
        a.add_patch(Circle((10.7, y), 0.42, fc=CLARO, ec=ROXO, lw=2.4)); a.text(10.7, y, s, fontsize=21, weight="bold", ha="center", va="center")
    a.text(8.8, 0.75, "Quando medimos, sai um resultado só.", ha="center", fontsize=14)
    return ("À esquerda, um bit como lâmpada apagada, 0, ou acesa, 1. À direita, um qubit no talvez que, ao ser medido, responde 0 ou 1.", png(f))


def uma_ou_mil(zeros, uns):
    f, a = quadro("Uma medida não conta a história. Mil contam", 5.6)
    a.add_patch(Circle((1.9, 2.9), 0.45, fc=LARANJA)); a.text(1.9, 2.9, "1", color="white", fontsize=24, weight="bold", ha="center", va="center")
    a.text(1.9, 1.5, "1 medida\nA chance é 50%?\nNão dá para saber.", ha="center", va="center", fontsize=14, linespacing=1.4)
    k = np.arange(zeros + uns); x, y = 4.3 + 0.148*(k % 50), 4.35 - 0.148*(k//50)
    a.scatter(x[:zeros], y[:zeros], s=42, color=ROXO); a.scatter(x[zeros:], y[zeros:], s=42, color=LARANJA)
    a.text(4.3, 0.95, f"{zeros} zeros", color=ROXO, fontsize=17, weight="bold"); a.text(7.0, 0.95, f"{uns} uns", color=LARANJA, fontsize=17, weight="bold")
    a.text(4.3, 0.45, "1.000 medidas: perto de metade para cada lado.", fontsize=14)
    return (f"Uma bolinha sozinha ao lado de mil bolinhas. Nas mil, {zeros} são zeros e {uns} são uns, perto de metade.", png(f))


def apertos():
    f, a = quadro("Cada aperto na porta X troca o lado", 4.8)
    for i in range(5):
        x = 1.3 + 2.35*i
        lampada(a, x, 3.0, i % 2 == 1)
        a.text(x, 1.85, str(i % 2), fontsize=24, weight="bold", ha="center")
        a.text(x, 1.25, ["nenhum aperto", "1 aperto", "2 apertos", "3 apertos", "4 apertos"][i], ha="center", fontsize=14)
        if i < 4:
            seta(a, (x + 0.72, 3.0), (x + 1.65, 3.0), ROXO); a.text(x + 1.18, 3.3, "X", fontsize=17, weight="bold", color=ROXO, ha="center")
    a.text(0.5, 0.5, "Número par de apertos: volta ao 0. Número ímpar: fica no 1.", fontsize=16, weight="bold", color=VERDE)
    return ("Cinco lâmpadas em sequência. Cada porta X troca apagada por acesa: 0, 1, 0, 1, 0 depois de zero a quatro apertos.", png(f))


def certo_ou_sorteio():
    f, a = quadro("Nem toda porta quântica faz sorteio", 4.6)
    for x, nome, v, frase in ((0.6, "X", (0, 100), "Resultado certo: sempre 1"), (6.6, "H", (50, 50), "Talvez: metade a metade")):
        caixa(a, x, 2.0, 1.1, 1.1, nome, ROXO, CLARO, 27); seta(a, (x + 1.2, 2.55), (x + 2.0, 2.55))
        for j, p in enumerate(v):
            a.add_patch(Rectangle((x + 2.3 + 1.2*j, 1.5), 0.8, 2.0*p/100, fc=[ROXO, LARANJA][j]))
            a.text(x + 2.7 + 1.2*j, 1.58 + 2.0*p/100, f"{p}%", ha="center", fontsize=14, weight="bold")
            a.text(x + 2.7 + 1.2*j, 1.13, str(j), ha="center", fontsize=17, weight="bold")
        a.text(x + 2.2, 0.5, frase, ha="center", fontsize=15)
    return ("Comparação: a porta X leva o 0 ao 1 em 100% das vezes. A porta H dá 50% de 0 e 50% de 1.", png(f))


def caminhos():
    f, a = quadro("Dois H: quatro caminhos, com sinal de mais ou de menos", 6.0)
    def no(x, y, s, c=ROXO):
        a.add_patch(Circle((x, y), 0.42, fc="white", ec=c, lw=2.6)); a.text(x, y, s, fontsize=20, weight="bold", ha="center", va="center", color=c)
    a.text(1.0, 4.55, "começo", ha="center", fontsize=13); a.text(4.0, 4.75, "depois do 1º H", ha="center", fontsize=13); a.text(7.2, 4.75, "depois do 2º H", ha="center", fontsize=13)
    for p, q, c in (((1.45, 3.15), (3.55, 3.95), VERDE), ((1.45, 2.75), (3.55, 1.95), VERDE), ((4.45, 4.0), (6.75, 4.0), VERDE),
                    ((4.4, 3.8), (6.8, 2.15), VERDE), ((4.4, 2.1), (6.8, 3.75), VERDE), ((4.45, 1.85), (6.75, 1.85), LARANJA)):
        seta(a, p, q, c, 3)
    no(1.0, 2.95, "0"); no(4.0, 4.0, "0"); no(4.0, 1.85, "1"); no(7.2, 4.0, "0", VERDE); no(7.2, 1.85, "1", CINZA)
    a.text(5.55, 4.15, "+", fontsize=22, color=VERDE, weight="bold"); a.text(5.0, 3.55, "+", fontsize=22, color=VERDE, weight="bold")
    a.text(5.0, 2.15, "+", fontsize=22, color=VERDE, weight="bold"); a.text(5.5, 1.4, "menos", fontsize=15, color=LARANJA, weight="bold", ha="center")
    a.text(7.9, 4.0, "1/2 + 1/2 = 1\nos caminhos se somam", va="center", fontsize=16, color=VERDE, weight="bold", linespacing=1.4)
    a.text(7.9, 1.85, "1/2 - 1/2 = 0\nos caminhos se cancelam", va="center", fontsize=16, color=LARANJA, weight="bold", linespacing=1.4)
    a.text(0.5, 0.5, "Por isso o 0 sai sempre e o 1 nunca aparece.", fontsize=16, weight="bold")
    return ("Mapa de caminhos do zero inicial até o 0 e o 1 finais. Os dois caminhos até o 0 somam 1. Os dois até o 1 têm sinais contrários e dão 0.", png(f))


def ondas():
    f, a = quadro("Interferência: ondas que crescem ou somem", 5.0)
    t = np.linspace(0, 4*np.pi, 300)
    for x0, sinal, nome, c in ((0.5, 1, "Crista com crista: cresce", VERDE), (6.5, -1, "Crista com vale: some", LARANJA)):
        x = x0 + t*0.38
        for y, v, cor in ((3.6, np.sin(t), ROXO), (2.55, sinal*np.sin(t), ROXO), (1.35, (1 + sinal)*np.sin(t), c)):
            a.plot(x, y + 0.28*v, color=cor, lw=3.2 if cor == c else 2.4)
        a.text(x0 - 0.15, 2.55, "+", fontsize=18, ha="center", va="center"); a.text(x0 - 0.15, 1.35, "=", fontsize=18, ha="center", va="center")
        a.text(x0 + 2.4, 0.4, nome, ha="center", fontsize=15.5, weight="bold", color=c)
    return ("Duas somas de ondas. Cristas alinhadas formam uma onda maior. Crista com vale forma uma linha reta: a onda some.", png(f))


def espalhamento(dados):
    f, ax = plt.subplots(figsize=(12, 5.4)); f.subplots_adjust(left=.1, right=.97, top=.84, bottom=.16)
    for i, (n, v) in enumerate(dados.items()):
        d = np.linspace(-.24, .24, len(v)); ax.scatter(i + d, 100*np.array(v), s=60, color=ROXO, alpha=.65, edgecolor="white")
    ax.axhline(50, color=LARANJA, lw=2.5); ax.text(3.42, 51.5, "50%", color=LARANJA, weight="bold", ha="right")
    ax.set_xticks(range(len(dados)), [f"{n:,} medidas".replace(",", ".") for n in dados]); ax.set_ylim(0, 100); ax.set_ylabel("% de resultados 1")
    ax.spines[["top", "right"]].set_visible(False)
    f.text(0.033, .93, "Quanto mais medidas, menos os pontos se espalham", fontsize=21, weight="bold", color=ROXO, va="center")
    return ("Trinta repetições para cada tamanho. Com 10 medidas os pontos se espalham muito. Com 10.000 ficam colados na linha de 50%.", png(f))


def quatro_vezes():
    f, a = quadro("Para cortar o erro pela metade, meça 4 vezes mais", 4.9)
    for x, lado, n, e in ((0.8, 1, "100 medidas", 1.6), (4.3, 2, "400 medidas", .8), (8.0, 4, "1.600 medidas", .4)):
        for i in range(lado):
            for j in range(lado):
                a.add_patch(Rectangle((x + .48*i, 2.0 + .48*j), .44, .44, fc=ROXO, alpha=.85))
        a.text(x, 1.55, n, fontsize=15.5, weight="bold"); a.add_patch(Rectangle((x, .95), e*1.3, .28, fc=LARANJA))
        a.text(x + e*1.3 + .15, 1.09, "erro", fontsize=13, color=LARANJA, va="center", weight="bold")
    a.text(.8, .4, "4 vezes mais medidas, metade do erro. Outra vez: um quarto do erro.", fontsize=15)
    return ("Um quadrado, quatro quadrados e dezesseis quadrados representam 100, 400 e 1.600 medidas. A barra de erro cai pela metade a cada passo.", png(f))


def arvore():
    f, a = quadro("Cada qubit dobra a quantidade de respostas", 6.0)
    niveis = [[(6, 4.75, "")]]
    for k in range(1, 4):
        n = 2**k; niveis.append([(12*(i + .5)/n, 4.75 - 1.15*k, format(i, f"0{k}b")) for i in range(n)])
    for k in range(3):
        for i, (x, y, _) in enumerate(niveis[k]):
            for j in (0, 1):
                u = niveis[k + 1][2*i + j]; a.plot([x, u[0]], [y - .1, u[1] + .25], color=[ROXO, LARANJA][j], lw=2.5, zorder=0)
    a.add_patch(Circle((6, 4.75), .16, fc=TINTA))
    for k in range(1, 4):
        for x, y, s in niveis[k]:
            caixa(a, x - .5, y - .25, 1.0, .5, s, TINTA, "white", 15)
    for i, (x, y, _) in enumerate(niveis[3]):
        a.text(x, .72, str(i), fontsize=17, weight="bold", ha="center", color=VERDE)
    a.text(.25, 4.05, "2 respostas", fontsize=13); a.text(.25, 2.95, "4", fontsize=13); a.text(6, .25, "Três qubits juntos: 8 números possíveis", fontsize=15, ha="center", weight="bold")
    return ("Árvore com três níveis. Um qubit dá 2 respostas, dois dão 4 e três dão 8, numeradas de 0 a 7.", png(f))


def casas_421():
    f, a = quadro("Como ler 101: some as casas que têm 1", 4.6)
    for i, (b, v) in enumerate(zip("101", (4, 2, 1))):
        x = 1.0 + 2.3*i; on = b == "1"
        a.text(x + .7, 3.45, f"vale {v}", ha="center", fontsize=16, color=ROXO if on else CINZA, weight="bold")
        caixa(a, x, 1.85, 1.4, 1.3, b, ROXO if on else CINZA, CLARO if on else "white", 34)
        a.text(x + .7, 1.3, str(v if on else 0), ha="center", fontsize=20, weight="bold", color=ROXO if on else CINZA)
        if i < 2: a.text(x + 1.85, 1.3, "+", ha="center", fontsize=20)
    a.text(8.2, 1.3, "= 5", fontsize=26, weight="bold", color=VERDE); a.text(1.0, .5, "4 + 0 + 1 = 5. Quem tem o número 5 foi sorteado.", fontsize=15)
    return ("Três casas que valem 4, 2 e 1. Em 101 estão ligadas a casa do 4 e a do 1, e a soma dá 5.", png(f))


def _print_numerado(arquivo, titulo, marcas, passos, descricao):
    """Print do site (fonte/telas) com números laranja e a explicação ao lado."""
    im = plt.imread(Path(__file__).parent / "telas" / arquivo)
    f = plt.figure(figsize=(12, 6.6))
    a = f.add_axes([0.0, 0.0, 0.56, 0.9]); a.imshow(im); a.axis("off")
    for n, x, y in marcas:
        a.add_patch(Circle((x, y), 30, fc=LARANJA, ec="white", lw=2.5))
        a.text(x, y, str(n), color="white", weight="bold", fontsize=16, ha="center", va="center")
    f.text(0.03, 0.945, titulo, fontsize=21, weight="bold", color=ROXO, va="center")
    for i, d in enumerate(passos):
        y = 0.80 - i*0.8/len(passos)
        f.text(0.59, y, str(i + 1), fontsize=20, weight="bold", color=LARANJA, va="top")
        f.text(0.625, y, d, fontsize=14, va="top", linespacing=1.35)
    return descricao, png(f)


def tela_entrar():
    return _print_numerado("entrar.png", "A tela de entrada do GJQ",
        [(1, 815, 50), (2, 665, 288), (3, 556, 396)],
        ["Troque o idioma para English.\nA página abre em chinês.",
         "Ainda não tem conta?\nClique em Register.",
         "Já tem conta? Clique em\nPassword Login e entre com\no e-mail e a sua senha."],
        "Print da tela de entrada do site do GJQ, com três marcas: 1, trocar o idioma para English; 2, Register, para criar conta; 3, Password Login, para quem já tem conta.")


def tela_cadastro():
    return _print_numerado("cadastro.png", "A tela de cadastro, pelo e-mail",
        [(1, 655, 226), (2, 890, 441), (3, 625, 441), (4, 232, 817), (5, 232, 903)],
        ["Escolha Email.",
         "Escreva o e-mail e clique em\nSend Code. Chega um código.",
         "6-Digit Code: digite o código.\nDepois, apelido (Username) e\na senha, duas vezes.",
         "Leia as regras antes de marcar.\nQuem marca é a pessoa adulta.",
         "Clique em Register."],
        "Print da tela de cadastro do site do GJQ com a opção Email escolhida e cinco marcas: 1, Email; 2, Send Code; 3, código, apelido e senha; 4, aceitar as regras; 5, Register.")


def onde_fica_a_chave():
    f, a = quadro("Onde fica a chave: tela Composer, lado direito", 6.0)
    caixa(a, 0.4, 0.35, 11.2, 4.6, "", CINZA, "#FBFAFD")
    for i, n in enumerate(["Resources", "Task Management", "Composer", "Notebook"]):
        ativo = n == "Composer"
        caixa(a, 0.6 + 1.95*i, 4.3, 1.85, 0.48, n, ROXO if ativo else CINZA, ROXO if ativo else "white", 11, "white" if ativo else TINTA)
    for i, n in enumerate(["X", "Y", "Z", "H", "S", "T"]):
        caixa(a, 0.6 + 0.6*i, 3.55, 0.5, 0.5, n, ROXO, CLARO, 13)
    for i in range(3):
        a.plot([1.3, 6.6], [2.9 - 0.7*i]*2, color=CINZA, lw=1.6)
        a.text(0.65, 2.9 - 0.7*i, f"Q[{i}]", fontsize=13, va="center")
    caixa(a, 7.2, 2.35, 4.2, 1.7, "", LARANJA, "#FFF6EE")
    a.text(7.4, 3.75, "API key", fontsize=16, weight="bold", va="center")
    caixa(a, 7.4, 2.6, 2.1, 0.62, "**********", CINZA, "white", 14, TINTA)
    a.add_patch(Ellipse((9.95, 2.91), 0.5, 0.28, fc="white", ec=TINTA, lw=2)); a.add_patch(Circle((9.95, 2.91), 0.08, fc=TINTA))
    caixa(a, 10.4, 2.6, 0.9, 0.62, "Reset", CINZA, "white", 12, TINTA)
    for n, x, y in ((1, 6.25, 5.02), (2, 9.95, 3.5), (3, 10.85, 3.5)):
        a.add_patch(Circle((x if n > 1 else 5.4, y), 0.2, fc=LARANJA, ec="white", lw=2))
        a.text(x if n > 1 else 5.4, y, str(n), color="white", weight="bold", fontsize=13, ha="center", va="center")
    a.text(7.3, 1.35, "1. Abra Composer.\n2. O olho mostra a chave. Copie.\n3. Reset troca a chave se ela vazar.", fontsize=13.5, va="center", linespacing=1.5)
    return ("Desenho da tela Composer do GJQ, feito a partir do manual oficial: 1, a aba Composer no alto; 2, à direita, o quadro API key com o botão em forma de olho, que mostra a chave; 3, o botão Reset, que cria uma chave nova.", png(f))
