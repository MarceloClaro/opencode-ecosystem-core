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


def envia(chave, missao, medir, barras, maquina, vezes):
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
    barras(medir(missao, vezes), "Simulador: mundo perfeito")
    barras(contagem, "Máquina real " + nome + ": com ruído")


def abrir_painel(missao, medir, barras, maquina="", vezes=200):
    """maquina vazia escolhe a máquina real com a menor fila. vezes vai de 1 a 1.000."""
    from pathlib import Path
    if not 1 <= vezes <= 1000:
        print("Use de 1 a 1.000 medidas.")
        return
    recado = ""
    while True:
        chave = pede_chave(recado)
        if not chave:
            print("Nada foi enviado. Você já fez a aula inteira sem precisar disto.")
            return
        try:
            return envia(chave, missao, medir, barras, maquina, vezes)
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
