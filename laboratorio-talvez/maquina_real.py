"""Painel dos cadernos do Laboratório Talvez para colar a chave do GJQ e usar a máquina quântica real.

O caderno baixa este arquivo de uma versão fixa do repositório (VERSAO_PAINEL, em fonte/gera.py).
A chave vai direto do campo para o programa: não fica gravada no caderno nem no computador.
"""

PAINEL = r"""
new Promise(responde => {
  const recado = __RECADO__;
  const p = document.createElement("div");
  p.innerHTML = `
  <style>
    .lt{font:18px/1.4 sans-serif;color:#211A36;background:#F1EEF8;border:3px solid #3B2A6B;border-radius:16px;padding:18px;max-width:560px;box-sizing:border-box;margin:4px}
    .lt *{box-sizing:border-box} .lt h3{margin:0 0 6px;font-size:23px;color:#3B2A6B} .lt p{margin:6px 0}
    .lt .passo{display:block;font-weight:bold;margin:16px 0 6px} .lt .n{display:inline-block;width:30px;height:30px;line-height:30px;border-radius:50%;background:#3B2A6B;color:#fff;text-align:center;margin-right:8px}
    .lt button,.lt a.b{display:block;width:100%;font:bold 19px/1.2 sans-serif;padding:16px;border-radius:12px;border:2px solid #3B2A6B;cursor:pointer;background:#fff;color:#3B2A6B;text-align:center;text-decoration:none;margin:0}
    .lt #envia{background:#3B2A6B;color:#fff} .lt #envia.espera{background:#DAD4EA;border-color:#DAD4EA;color:#4A4361}
    .lt #nao{border:0;background:none;font-size:17px;text-decoration:underline;margin-top:6px}
    .lt input{display:block;width:100%;font-size:20px;padding:20px 14px;border:4px solid #D9571E;border-radius:12px;background:#fff;color:#211A36}
    .lt #cola{margin-top:8px} .lt .aviso{font-weight:bold;min-height:25px} .lt .ruim{color:#A33A0C} .lt .bom{color:#1B6B3A}
  </style>
  <div class="lt">
    <div id="tudo">
      <h3>Use a máquina quântica real</h3>
      <p>É opcional. Faça com uma pessoa adulta.</p>
      <span class="passo"><span class="n">1</span>Copie a chave no site</span>
      <a class="b" href="https://www.tiangongqs.com/cloud/circuit" target="_blank" rel="noopener">Abrir o site do GJQ</a>
      <p>Lá, toque no botão azul ao lado de <b>API key</b>. Depois volte aqui.</p>
      <label class="passo" for="chave"><span class="n">2</span>Cole a chave aqui</label>
      <input id="chave" type="password" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="segure aqui e toque em Colar">
      <button id="cola" style="display:none">Colar a chave copiada</button>
      <p class="aviso" id="aviso" role="status"></p>
      <span class="passo"><span class="n">3</span>Envie</span>
      <button id="envia" class="espera">Enviar para a máquina real</button>
      <button id="nao">Agora não</button>
    </div>
    <h3 id="fim" style="display:none;margin:0"></h3>
  </div>`;
  document.body.appendChild(p);
  const e = n => p.querySelector("#" + n);
  const ajusta = () => { try { google.colab.output.setIframeHeight(document.documentElement.scrollHeight, true); } catch (x) {} };
  const avisa = (texto, tipo) => { e("aviso").textContent = texto; e("aviso").className = "aviso " + tipo; ajusta(); };
  const confere = () => {
    const n = e("chave").value.trim().length;
    e("envia").className = n ? "" : "espera";
    avisa(n ? "✓ Chave colada (" + n + " letras e números)" : "", "bom");
  };
  const termina = (texto, chave) => {
    e("chave").value = ""; e("fim").textContent = texto;
    e("tudo").style.display = "none"; e("fim").style.display = ""; ajusta(); responde(chave);
  };
  e("chave").oninput = confere;
  e("chave").onkeydown = k => { if (k.key === "Enter") e("envia").click(); };
  e("envia").onclick = () => {
    const c = e("chave").value.trim();
    if (c) termina("Chave recebida. Veja o andamento aqui embaixo.", c);
    else { avisa("O campo está vazio. Cole a chave no passo 2.", "ruim"); e("chave").focus(); }
  };
  e("nao").onclick = () => termina("Tudo bem! A aula já está completa.", null);
  // O botão de colar só aparece quando o navegador deixa a página ler o que foi copiado.
  const regra = document.featurePolicy;
  if (navigator.clipboard && navigator.clipboard.readText && regra && regra.allowsFeature("clipboard-read")) {
    e("cola").style.display = "";
    e("cola").onclick = async () => {
      try { e("chave").value = (await navigator.clipboard.readText()).trim(); confere(); }
      catch (x) { avisa("O navegador não deixou. Segure o dedo no campo e toque em Colar.", "ruim"); e("chave").focus(); }
    };
  }
  if (recado) avisa(recado, "ruim");
  ajusta();
})"""


def pede_chave(recado=""):
    """Abre o painel e espera. Devolve a chave, ou vazio se a pessoa escolheu Agora não."""
    import json
    try:
        from google.colab import output
    except ImportError:
        return ""                            # fora do Colab não há painel
    return (output.eval_js(PAINEL.replace("__RECADO__", json.dumps(recado))) or "").strip()


def analisa(contagem, ideal, sorteios=20000):
    """Compara o que a máquina respondeu com a teoria. ideal: {resposta: probabilidade}."""
    import numpy as np
    total = sum(contagem.values())
    ideal = {k: float(p) for k, p in ideal.items() if p > 1e-9}
    nomes = sorted(set(ideal) | {k for k, v in contagem.items() if v})
    n = np.array([contagem.get(k, 0) for k in nomes])
    p = np.array([ideal.get(k, 0.0) for k in nomes])
    p = p / p.sum()
    distancia = float(abs(n / total - p).sum() / 2)
    # O que uma máquina perfeita daria só pela sorte, com o mesmo número de medidas
    perfeitas = np.random.default_rng(7).multinomial(total, p, size=sorteios)
    sorte = abs(perfeitas / total - p).sum(axis=1) / 2
    limite = float(np.quantile(sorte, .95))
    z = 1.959964
    linhas = []
    for k, vezes, chance in zip(nomes, n.tolist(), p.tolist()):
        f = vezes / total
        meio = (f + z*z / (2*total)) / (1 + z*z / total)
        raio = z * (f*(1 - f) / total + z*z / (4*total*total))**.5 / (1 + z*z / total)
        linhas.append({"resposta": k, "vezes": vezes, "ideal": chance, "ic": (meio - raio, meio + raio)})
    return {"total": total, "linhas": linhas, "distancia": distancia, "limite": limite,
            "iguais": round(total * (1 - distancia)), "minimo": round(total * (1 - limite)),
            "p": float((1 + (sorte >= distancia - 1e-12).sum()) / (sorteios + 1)), "sorteios": sorteios,
            "fidelidade": float((n / total * p)**.5 @ np.ones(len(p)))**2,
            "fora": int(n[p == 0].sum()), "longe": distancia > limite + 1e-12,
            "ruido": distancia > limite + 1e-12 or bool(n[p == 0].sum()),
            "uniforme": len(ideal) == 2**len(nomes[0]) and max(ideal.values()) - min(ideal.values()) < 1e-6}


def tela_do_resultado(contagem, ideal, nome, profundidade=None, duplas=None):
    """Uma página com duas abas: Para adolescentes e Para doutorado."""
    from html import escape
    from uuid import uuid4
    a, nome, u = analisa(contagem, ideal), escape(nome), "lt" + uuid4().hex[:8]
    num = lambda x, casas=3: f"{x:.{casas}f}".replace(".", ",")
    N = a["total"]
    maior = max(max(l["vezes"], l["ideal"] * N) for l in a["linhas"])

    barras = ""
    for l in a["linhas"]:
        esperado = l["ideal"] * N
        dica = f'Resposta {l["resposta"]}: a máquina deu {l["vezes"]} vezes, a teoria espera {num(esperado, 0)}'
        barras += (f'<div class="linha" data-resposta="{l["resposta"]}" title="{dica}"><b>{l["resposta"]}</b><div>'
                   f'<div class="v"><i class="real" style="width:{78 * l["vezes"] / maior:.1f}%"></i>{l["vezes"]}</div>'
                   f'<div class="v"><i class="teoria" style="width:{78 * esperado / maior:.1f}%"></i>{num(esperado, 0)}</div></div></div>')

    certa = a["minimo"] == N
    regua = (f"Neste experimento, uma máquina perfeita acertaria todas as {N}." if certa else
             f'Nem uma máquina perfeita faria {N} sempre, porque as respostas são sorteadas. Só pela sorte, ela costuma ficar entre {a["minimo"]} e {N}.')
    if a["ruido"]:
        titulo, classe = "Apareceu ruído" if a["fora"] else "Sinal de ruído", "sim"
        texto = regua + (" A máquina real ficou abaixo disso. O mais provável é que seja" if a["longe"] else
                         " A máquina real ficou nessa faixa, mas mesmo assim dá para ver") + (
                         " <b>ruído</b>: calor, vibração ou um erro na hora de ler o qubit atrapalham a resposta.")
    elif certa:
        titulo, classe = "Nenhum erro apareceu", "nao"
        texto = regua + " E foi o que a máquina real fez desta vez. Com mais medidas, algum erro ainda pode aparecer."
    else:
        titulo, classe = "A diferença cabe na sorte", "nao"
        texto = regua + " A máquina real ficou nessa faixa. Então este teste não mostra ruído."
    if a["fora"]:
        texto += (" E tem uma pista clara: <b>1 resposta nunca deveria sair</b>, pela teoria." if a["fora"] == 1 else
                  f' E tem uma pista clara: <b>{a["fora"]} respostas nunca deveriam sair</b>, pela teoria.')
    if a["uniforme"] and not a["ruido"]:
        texto += " Cuidado: aqui todas as respostas têm a mesma chance, e <b>o ruído consegue se esconder</b>, porque ele também espalha as respostas."
    conte = ("mesmo uma máquina quântica de verdade erra, e dá para medir o erro." if a["ruido"] else
             "o resultado bateu com a teoria, dentro do que a sorte explica.")

    tabela = "".join(
        f'<tr><td>{l["resposta"]}</td><td>{l["vezes"]}</td><td>{num(l["vezes"] / N)}</td>'
        f'<td>{num(l["ic"][0])}–{num(l["ic"][1])}</td><td>{num(l["ideal"])}</td></tr>' for l in a["linhas"])
    valor_p = f'{"≤ " if a["p"] * (a["sorteios"] + 1) < 1.5 else "≈ "}{num(a["p"], 5 if a["p"] < .001 else 3)}'
    if a["longe"]:
        leitura = (f'TVD acima do quantil de 95% sob H₀ ({num(a["limite"])}). Os dados são incompatíveis, a 5%, com amostragem da distribuição ideal. '
                   "O teste detecta o desvio, mas não identifica a causa: erro de porta, relaxação, defasagem e erro de leitura ficam misturados.")
    elif a["fora"]:
        leitura = f'TVD dentro do quantil de 95% sob H₀ ({num(a["limite"])}), mas H₀ é rejeitada pelas contagens fora do suporte.'
    else:
        leitura = (f'TVD dentro do quantil de 95% sob H₀ ({num(a["limite"])}). Não se rejeita H₀ a 5%. '
                   f"Isso não prova que a máquina esteja sem ruído: com N = {N}, desvios menores que esse passam despercebidos.")
    if a["uniforme"]:
        leitura += " A distribuição ideal é uniforme, e um canal despolarizante global a deixa invariante. Este circuito é cego a esse tipo de erro."
    if a["fora"]:
        leitura += f' Há {a["fora"]} contagem(ns) fora do suporte ideal ({num(a["fora"] / N)}), o que tem probabilidade zero sob H₀.'
    circuito = "" if profundidade is None else f" Circuito transpilado: profundidade {profundidade}, {duplas} porta(s) de dois ou mais qubits."

    return f"""<style>
.{u}{{font:17px/1.5 sans-serif;color:#211A36;background:#F1EEF8;border:3px solid #3B2A6B;border-radius:16px;padding:16px;max-width:680px;box-sizing:border-box;margin:4px}}
.{u} *{{box-sizing:border-box}} .{u} h3{{margin:0 0 10px;font-size:22px;color:#3B2A6B}} .{u} h4{{margin:18px 0 4px;font-size:18px;color:#3B2A6B}} .{u} p{{margin:6px 0}}
.{u}>input{{position:absolute;opacity:0}} .{u}>label{{display:inline-block;width:49%;text-align:center;font-weight:bold;padding:12px 4px;border:2px solid #3B2A6B;border-radius:12px;background:#fff;color:#3B2A6B;cursor:pointer}}
.{u}>input:focus-visible+label{{outline:3px solid #D9571E}} .{u}>input:checked+label{{background:#3B2A6B;color:#fff}}
.{u} section{{display:none;margin-top:12px}} #{u}a:checked~.jovem,#{u}b:checked~.doutor{{display:block}}
.{u} .caixa{{background:#fff;border-radius:12px;padding:14px;margin-top:10px}} .{u} .grande{{font-size:38px;line-height:1.1;font-weight:bold;color:#211A36}}
.{u} .sinal{{font-weight:bold;font-size:20px}} .{u} .sinal.sim::before{{content:"⚠ "}} .{u} .sinal.nao::before{{content:"✓ "}}
.{u} .linha{{display:flex;gap:10px;align-items:center;margin:10px 0}} .{u} .linha>b{{min-width:38px;text-align:right;font-family:monospace;font-size:18px}} .{u} .linha>div{{flex:1;border-left:1px solid #C9C3D9}}
.{u} .v{{display:flex;align-items:center;gap:6px;font-size:15px;height:18px;margin:2px 0}} .{u} .v i{{display:block;height:16px;border-radius:0 4px 4px 0;min-width:1px}}
.{u} .real{{background:#D9571E}} .{u} .teoria{{background:#5B45C4}} .{u} .leg span{{display:inline-block;width:14px;height:14px;border-radius:3px;margin:0 6px 0 0;vertical-align:-1px}} .{u} .leg{{font-size:15px}} .{u} .leg b{{margin-right:16px;font-weight:normal}}
.{u} .rola{{overflow-x:auto}} .{u} table{{border-collapse:collapse;font-size:14px;width:100%;font-variant-numeric:tabular-nums}} .{u} td,.{u} th{{padding:6px 4px;border-bottom:1px solid #DAD4EA;text-align:right;white-space:nowrap}} .{u} li{{margin:5px 0}} .{u} ul{{padding-left:20px;margin:6px 0}}
</style>
<div class="{u}"><h3>O que a máquina quântica {nome} respondeu</h3>
<input type="radio" name="{u}" id="{u}a" checked><label for="{u}a">Para adolescentes</label>
<input type="radio" name="{u}" id="{u}b"><label for="{u}b">Para doutorado</label>
<section class="jovem">
<div class="caixa"><div class="grande">{a["iguais"]} de {N}</div><p>medidas bateram com o que a teoria esperava.</p></div>
<div class="caixa"><p class="leg"><span class="real"></span><b>Máquina real</b> <span class="teoria"></span><b>Teoria</b></p>{barras}<p>O número à esquerda é a resposta. A barra mostra quantas vezes ela saiu, em {N} medidas.</p></div>
<div class="caixa"><p class="sinal {classe}">{titulo}</p><p>{texto}</p></div>
<div class="caixa"><h4 style="margin-top:0">Por que isso importa?</h4><p>Com muito ruído, a resposta de um computador quântico não serve. Medir o ruído é o primeiro passo para diminuir.</p>
<h4>Conte para alguém</h4><p>“Mandei um experimento para um computador quântico de verdade: {conte}”</p>
<h4>Agora é com você</h4><p>Rode de novo. O número lá de cima vai ser o mesmo? Dê seu palpite antes.</p></div>
</section>
<section class="doutor">
<div class="caixa rola"><table><tr><th>resposta</th><th>n</th><th>frequência</th><th>IC 95%</th><th>ideal</th></tr>{tabela}</table></div>
<div class="caixa"><h4 style="margin-top:0">Medidas de comparação</h4><ul>
<li>Distância de variação total: TVD = ½ Σ|f − p| = <b>{num(a["distancia"])}</b></li>
<li>Fidelidade de Hellinger: F = (Σ√(f·p))² = <b>{num(a["fidelidade"])}</b></li>
<li>Valor p {valor_p}, por Monte Carlo ({a["sorteios"] // 1000} mil amostras, semente 7), com a TVD como estatística</li></ul>
<h4>Hipótese nula e leitura</h4><p>H₀: as {N} medidas são independentes e seguem a multinomial com as probabilidades ideais |⟨x|ψ⟩|². {leitura}</p></div>
<div class="caixa"><h4 style="margin-top:0">Limites desta análise</h4><ul>
<li>Só usa a diagonal na base Z. Não mede fase, coerência nem emaranhamento, e não é tomografia.</li>
<li>É uma única execução, sem mitigação de erro nem calibração de leitura feita por nós. A máquina muda com o tempo.</li>
<li>IC de Wilson por resposta, sem correção para comparações múltiplas.</li>
<li>F calculada direto das frequências tem viés para baixo quando N é pequeno.</li></ul>
<h4>Execução</h4><p>Máquina {nome}, N = {N}.{circuito}</p>
<h4>Próximo passo</h4><p>Meça os estados |0…0⟩ e |1…1⟩ para estimar o erro de leitura. Depois repita em horários diferentes para separar flutuação estatística de deriva.</p></div>
</section></div>"""


def envia(chave, missao, maquina, vezes):
    from gjq_client import GJQRuntimeService, Sampler, generate_preset_pass_manager
    servico = GJQRuntimeService(api_key=chave)
    print("Chave aceita. Procurando uma máquina real...")
    reais = [m for m in servico.list_backends()
             if "superconduct" in str(m.get("type")).lower() and m.get("available_qubits", 0) >= missao.num_qubits]
    if not reais:
        print("Nenhuma máquina real livre agora. Tente mais tarde.")
        return
    nome = maquina or min(reais, key=lambda m: m.get("num_of_pending_tasks", 0))["name"]
    if nome not in [m["name"] for m in reais]:
        print("Essa não é uma máquina real disponível. Escolha entre:", [m["name"] for m in reais])
        return
    real = servico.backend(nome)
    print("Enviando para", nome, "- a fila pode demorar.")
    c = missao.copy()
    c.measure_all()
    traduzido = generate_preset_pass_manager(backend=real, optimization_level=2).run(c)
    trabalho = Sampler(backend=real).run(traduzido, shots=vezes)
    contagem = dict(sorted(trabalho.result(timeout=900)["counts"].items()))
    print("Resultado bruto:", contagem)
    from IPython.display import HTML, display
    from qiskit.quantum_info import Statevector
    display(HTML(tela_do_resultado(contagem, Statevector(missao).probabilities_dict(), nome,
                                   profundidade=traduzido.depth(), duplas=traduzido.num_nonlocal_gates())))


PACOTES = ["gjq-client==0.2.4", "qiskit==2.3.0", "qiskit-aer==0.17.2"]   # as mesmas versões da aula


def instala():
    import importlib
    import subprocess
    import sys
    from importlib.metadata import PackageNotFoundError, version

    def tem(pacote):
        nome, numero = pacote.split("==")
        try:
            return version(nome) == numero
        except PackageNotFoundError:
            return False
    if not all(tem(p) for p in PACOTES):
        print("Preparando o programa do GJQ. Na primeira vez leva perto de um minuto...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *PACOTES], check=True)
        importlib.invalidate_caches()


def experimento(episodio):
    """O circuito da aula, para quem abriu o painel sem rodar os blocos de cima."""
    from qiskit import QuantumCircuit
    c = QuantumCircuit(3 if episodio == 5 else 1)
    if episodio == 2:
        c.x(0)                               # uma virada com a porta X
    elif episodio == 3:
        c.h(0)
        c.h(0)                               # dois talvez seguidos
    elif episodio == 5:
        c.h([0, 1, 2])                       # três moedas lado a lado
    else:
        c.h(0)                               # a moeda quântica
    return c


def abrir_painel(missao=None, episodio=1, maquina="", vezes=200):
    """maquina vazia escolhe a máquina real com a menor fila. vezes vai de 1 a 1.000."""
    from pathlib import Path
    if not 1 <= vezes <= 1000:
        print("Use de 1 a 1.000 medidas.")
        return
    if missao is None:
        try:
            instala()
            missao = experimento(episodio)
        except Exception as erro:
            print("Não consegui preparar o programa do GJQ:", type(erro).__name__)
            print("Confira a internet e toque no ▶ de novo.")
            return
        print("Os blocos da aula não foram rodados, então vou usar o experimento deste episódio.")
    recado = ""
    while True:
        chave = pede_chave(recado)
        if not chave:
            print("Nada foi enviado. Você já fez a aula inteira sem precisar disto.")
            return
        try:
            return envia(chave, missao, maquina, vezes)
        except Exception as erro:
            if type(erro).__name__ == "AuthenticationError":
                recado = "O GJQ não aceitou a chave. Copie de novo no site e cole aqui."
                print("O GJQ não aceitou a chave. O painel abriu de novo.")
            else:
                print("Não deu certo:", type(erro).__name__, str(erro).replace(chave, "***"))
                print("Confira a internet. Se a fila estava longa, veja o resultado em Task Management, no site do GJQ.")
                return
        finally:                             # o programa do GJQ guarda uma cópia da chave: apagamos
            (Path.home() / ".gjq_client" / "gjq_client_account.json").unlink(missing_ok=True)
            chave = None
