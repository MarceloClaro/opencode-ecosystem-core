"""Gera os cadernos, os resultados esperados e os QR codes (SPEC-1072).

Uso: python fonte/gera.py
"""
import base64,json,re
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import nbformat as nf
from nbformat.v4 import new_notebook,new_markdown_cell as M,new_code_cell as C
from nbclient import NotebookClient
from base import BASE
from exp1 import X
from exp2 import Y
import mapaq
import imagens as I
import qr
X.update(Y)
RAIZ=Path(__file__).resolve().parents[1]
INST='''# Rode esta célula primeiro. Na primeira vez leva perto de um minuto.
# As versões são fixas para o resultado sair igual ao do vídeo.
from importlib.metadata import version, PackageNotFoundError
def tem(pacote):
    try: return version(pacote.split("==")[0]) == pacote.split("==")[1]
    except PackageNotFoundError: return False
if not all(tem(p) for p in ["gjq-client==0.2.4", "qiskit==2.3.0", "qiskit-aer==0.17.2"]):
    %pip install -q "gjq-client==0.2.4" "qiskit==2.3.0" "qiskit-aer==0.17.2"
'''
GRAF='''

def barras(resultado, titulo):
    import matplotlib.pyplot as plt
    total = sum(resultado.values())
    fig, ax = plt.subplots(figsize=(6, 3))
    b = ax.bar(list(resultado), [100*v/total for v in resultado.values()], color="#3B2A6B", width=0.6)
    ax.bar_label(b, fmt="%.1f%%", padding=2); ax.set_ylim(0, 112)
    ax.set_ylabel("% das medidas"); ax.set_title(titulo, loc="left")
    ax.spines[["top", "right"]].set_visible(False); plt.show()'''
REAL='''QUERO_MAQUINA_REAL = False  #@param {type:"boolean"}
MAQUINA = "Guoji08"  #@param {type:"string"}
VEZES = 200  #@param {type:"integer"}

if not QUERO_MAQUINA_REAL:
    print("Desligado. Você já fez a aula inteira sem precisar disto.")
else:
    from google.colab import userdata
    from gjq_client import GJQRuntimeService, generate_preset_pass_manager
    assert 1 <= VEZES <= 1000, "Use de 1 a 1.000 medidas."
    servico = GJQRuntimeService(api_key=userdata.get("GJQ_API_KEY"))
    print(servico.list_backends())           # veja os nomes e quem está livre
    maquina = servico.backend(MAQUINA)
    c = missao.copy(); c.measure_all()
    traduzido = generate_preset_pass_manager(backend=maquina, optimization_level=2).run(c)
    trabalho = Sampler(backend=maquina).run(traduzido, shots=VEZES)
    real = dict(sorted(trabalho.result(timeout=900)["counts"].items()))
    barras(medir(missao, VEZES), "Simulador: mundo perfeito")
    barras(real, "Máquina real: com ruído")'''
REALTXT='''## Bônus: a máquina de verdade (opcional)

Esta parte vem **desligada**. Só ligue com a ajuda de uma pessoa adulta responsável.

1. A pessoa adulta cria a conta em [tiangongqs.com](https://tiangongqs.com/cloud), lê as regras, confere a idade mínima e **vê se há cobrança**.
2. No Colab, clique na chave na barra da esquerda (**Secrets**), crie `GJQ_API_KEY`, cole a chave e permita o acesso deste caderno.
3. **Nunca** escreva a chave em uma célula, em print, em vídeo ou em mensagem.
4. Marque a caixa abaixo e rode. Pode haver fila.

*Aviso honesto: o caminho desta célula foi testado com uma imitação do serviço. O envio a uma máquina real ainda não foi testado.*'''
EP={
1:dict(t='A moeda que não decide',fala='**Nara:** "Se eu não sei o que vai sair, como é que isso serve para alguma coisa?"  \n**Talvez, a moeda-robô:** "Serve metade das vezes. E metade já é muito."',
 pal=('Em 1.000 medidas, quantas vezes vai dar 1?',500,1000),
 alvo='r["1"]',missao='moeda',tit='A moeda quântica em 1.000 medidas',
 oque='O qubit começou em 0. A porta **H** o colocou no *talvez*. Quando você mede, ele responde 0 ou 1, e só um dos dois. Uma medida sozinha não conta nada. Mil medidas contam a história.',
 mexa=['Troque `1000` por `10` e rode três vezes, com `semente=1`, `semente=2` e `semente=3`. Muda muito?','Apague a linha `moeda.h(0)`. O que acontece com o talvez?','Ponha `moeda.x(0)` antes do `moeda.h(0)`. A conta de metade muda?'],
 mcod='''teste = QuantumCircuit(1)
teste.h(0)                      # mexa aqui
print(medir(teste, 10, semente=1))''',
 v='Metade de 1.000 é 500. Deu perto, não deu igual, e está certo assim.',
 a='Probabilidade = vezes que saiu dividido por total. Com 486 em 1.000, a frequência é 48,6%. A probabilidade do modelo é 1/2 = 50%.',
 r='O estado é $\\frac{1}{\\sqrt2}(|0\\rangle+|1\\rangle)$. A regra de Born dá $P(1)=|1/\\sqrt2|^2=1/2$. O simulador usa números pseudoaleatórios: com a mesma semente, o resultado se repete.',
 fora='Jogue uma moeda comum 20 vezes e anote. Compare a sua porcentagem com a do qubit. Agora pense: olhando **só** estes números, dá para saber qual é qual? Não dá. O episódio 3 mostra a diferença.',
 q=('Medi um qubit no talvez uma única vez e deu 1. O que eu sei sobre a chance dele?',['Que ele sempre dá 1','Quase nada, preciso repetir','Que a chance é 50%, com certeza'],2,'Uma medida mostra um resultado, não a chance.')),
2:dict(t='O interruptor quântico',fala='**Téo:** "Interruptor eu conheço. Aperta, acende. Aperta, apaga."  \n**Talvez:** "Então você já sabe a primeira porta quântica."',
 pal=('Apertando o X duas vezes, em quantas de 1.000 medidas vai dar 1?',0,1000),
 alvo='medir(duas).get("1", 0)',missao='uma',tit='Uma virada com a porta X',
 oque='A porta **X** troca 0 por 1 e 1 por 0. Aqui não há talvez: o resultado é certo. Nem tudo que é quântico é sorteio.',
 mexa=['Aperte o X três vezes. E sete? Descubra a regra sem rodar.','Ponha um `h(0)` depois do X. O que volta?','Troque a ordem: primeiro H, depois X. O X muda uma moeda no talvez?'],
 mcod='''teste = QuantumCircuit(1)
for aperto in range(3):         # mude o 3
    teste.x(0)
print(medir(teste))''',
 v='Número par de apertos volta ao começo. Número ímpar vira.',
 a='É um algoritmo: se a quantidade de apertos é par, a saída é 0; se é ímpar, a saída é 1. Desenhe o fluxograma.',
 r='$X=\\begin{pmatrix}0&1\\\\1&0\\end{pmatrix}$ e $X^2=I$. Toda porta quântica é unitária, logo tem volta. Medir não tem volta.',
 fora='Use um interruptor de verdade com uma pessoa de costas. Diga quantas vezes apertou e peça que ela adivinhe se a luz está acesa.',
 q=('Apertei o X 101 vezes, começando em 0. O que sai?',['0','1','Metade a metade'],2,'101 é ímpar, então vira.')),
3:dict(t='Dois talvez viram certeza',fala='**Doutor Garantido:** "Talvez com talvez? Dá talvez dobrado! Compre dois!"  \n**Nara:** "Espera. Deixa a gente medir antes."',
 pal=('Com dois H seguidos, em quantas de 1.000 medidas vai dar 1?',500,1000),
 alvo='medir(c).get("1", 0)',missao='c',tit='Dois H seguidos',
 oque='Uma moeda comum jogada duas vezes continua incerta. O qubit, não. Os dois caminhos até o 1 têm sinais contrários e se **cancelam**. Os dois caminhos até o 0 se **somam**. Isso é interferência, e é o que separa o qubit de uma moeda.',
 mexa=['Use três H. E quatro? Ache a regra.','Meça no meio: compare `h, medir` com `h, h, medir`. Por que olhar antes estraga?','Ponha um `z(0)` entre os dois H. Guarde o susto para o episódio 8.'],
 mcod='''teste = QuantumCircuit(1)
for vez in range(3):            # mude o 3
    teste.h(0)
print(medir(teste))

# olhar no meio: o resultado do primeiro H vira 0 ou 1 de verdade
vezes_um = 0
for s in range(1, 201):
    saiu = list(medir(QuantumCircuit(1).compose(teste) if False else missao_meio, 1, s))[0]
    vezes_um += saiu == "1"
print("olhando no meio, deu 1 em", vezes_um, "de 200")''',
 v='Imagine duas ondas na água. Crista com crista cresce. Crista com vale some.',
 a='Chegar ao 0: 1/2 + 1/2 = 1. Chegar ao 1: 1/2 - 1/2 = 0. O sinal de menos faz toda a diferença.',
 r='$H=\\frac{1}{\\sqrt2}\\begin{pmatrix}1&1\\\\1&-1\\end{pmatrix}$ e $H^2=I$. Somam-se amplitudes, não probabilidades. Por isso a frase "testa todas as respostas ao mesmo tempo" engana: sem interferência, a medida devolve só um sorteio.',
 fora='Estique uma corda com outra pessoa. Mandem um pulso para cima de cada lado e vejam no meio. Depois, um para cima e outro para baixo.',
 q=('O que faz o 1 sumir depois de dois H?',['O qubit decorou o primeiro resultado','Os caminhos até o 1 se cancelam','O computador testou tudo e escolheu o 0'],2,'É interferência: 1/2 - 1/2 = 0.')),
4:dict(t='Quantas vezes preciso repetir?',fala='**Dona Lume:** "Provar o feijão com um caroço só é fé. Com uma colherada é ciência."',
 pal=('Se eu medir 100 vezes mais, o erro fica quantas vezes menor?',100,100),
 alvo='round(erro100/media)',missao='moeda',tit='A mesma moeda em 1.000 medidas',
 oque='Medir mais ajuda, mas cada vez menos. Para o erro cair perto de 10 vezes, foi preciso medir 100 vezes mais. Essa conta manda em pesquisa eleitoral, em teste de remédio e em computador quântico.',
 mexa=['Quantas medidas para o erro cair pela metade? Chute antes: 2 vezes mais ou 4?','Mude a semente da lista para `range(31, 61)`. O quadro muda? E a lição?','Meça 10 vezes e veja se alguém juraria que a moeda é viciada.'],
 mcod='''n = 400                         # mude: 100, 400, 1600
erros = [abs(medir(moeda, n, s).get("1", 0)/n - 0.5) for s in range(1, 31)]
print(f"{n} medidas: erro médio de {100*sum(erros)/30:.2f} pontos")''',
 v='Quer metade do erro? Meça 4 vezes mais.',
 a='O erro cai com a raiz quadrada: $\\sqrt{100}=10$. Se a margem é de 4 pontos com 600 entrevistas, para 2 pontos são 2.400.',
 r='O desvio padrão da frequência é $\\sqrt{p(1-p)/N}$. Com p = 1/2 e N = 10.000, dá 0,5 ponto; o erro absoluto médio esperado é $\\sqrt{2/\\pi}$ vezes isso, perto de 0,4 ponto.',
 fora='Em grupo: cada pessoa joga a moeda 10 vezes. Anotem a porcentagem de cada uma e depois a da turma toda junta.',
 q=('Quero o erro 10 vezes menor. Preciso medir quantas vezes mais?',['10','20','100'],3,'Raiz de 100 é 10.')),
5:dict(t='O sorteio da turma',fala='**Téo:** "Três moedas, oito pessoas, ninguém reclama."  \n**Nara:** "Alguém sempre reclama. Mostra a conta."',
 pal=('Em 8.000 sorteios, quantas vezes sai o número 5?',1000,2000),
 alvo='r["101"]',missao='c',tit='Oito números com três qubits',
 oque='Cada qubit dobra a quantidade de respostas: 2, 4, 8. Cada número tem a mesma chance, 1 em 8. Mas atenção: este simulador **imita** a sorte com uma conta. Sorte física, só em aparelho de verdade.',
 mexa=['Sorteie entre 16 pessoas. Quantos qubits?','A turma tem 6 pessoas. O que fazer quando sair 6 ou 7? (Sortear de novo mantém justo?)','Tire o H de um dos qubits. Quem nunca mais é sorteado?'],
 mcod='''turma = ["Ana", "Beto", "Caio", "Duda", "Elis", "Fábio", "Gil", "Hilda"]   # troque os nomes
sorteio = QuantumCircuit(3); sorteio.h([0, 1, 2])
numero = int(list(medir(sorteio, 1, semente=random.randint(1, 10**6)))[0], 2)
print("Saiu:", turma[numero])''',
 v='Três perguntas de sim ou não escolhem uma pessoa entre oito.',
 a='2 x 2 x 2 = 2³ = 8. Chance de cada um: 1/8 = 12,5%. Somando as oito: 100%.',
 r='$H^{\\otimes3}|000\\rangle=\\frac{1}{\\sqrt8}\\sum_x|x\\rangle$. Com n qubits há $2^n$ amplitudes, mas a medida entrega só n bits.',
 fora='Três moedas comuns fazem o mesmo sorteio: coroa vale 0, cara vale 1. Leiam da esquerda para a direita usando 4, 2 e 1.',
 q=('Com 10 qubits no talvez, quantos resultados são possíveis?',['20','100','1.024'],3,'2 multiplicado por ele mesmo 10 vezes dá 1.024.')),
}
EP[3]['mcod']='''teste = QuantumCircuit(1)
for vez in range(3):            # mude o 3
    teste.h(0)
print("três H:", medir(teste))

# Olhar no meio: o primeiro resultado vira 0 ou 1 de verdade, e só então vem o segundo H
deu_um = 0
um_h = QuantumCircuit(1); um_h.h(0)
for s in range(1, 401):
    visto = list(medir(um_h, 1, s))[0]
    segue = QuantumCircuit(1)
    if visto == "1": segue.x(0)
    segue.h(0)
    deu_um += list(medir(segue, 1, s + 10000))[0] == "1"
print("olhando no meio, deu 1 em", deu_um, "de 400 vezes")'''

# ---- leitura do codigo em portugues, linha por linha ----
LER={
1:[('moeda = QuantumCircuit(1)','Quero um circuito com 1 qubit. O nome dele é `moeda`. Todo qubit começa em 0.'),
   ('moeda.h(0)','Aplique a porta H no qubit número 0. Em programação, a contagem começa no zero.'),
   ('r = medir(moeda, 1000)','Meça 1.000 vezes e guarde a contagem em `r`.'),
   ('print(r)','Mostre a contagem na tela.'),
   ('confere(...)','O caderno confere a conta sozinho e escreve OK.')],
2:[('uma.x(0)','Aperte o interruptor X uma vez.'),
   ('duas.x(0); duas.x(0)','Aperte duas vezes. O ponto e vírgula separa dois comandos na mesma linha.'),
   ('medir(uma)','Sem dizer quantas vezes, o caderno mede 1.000.'),
   ('== {"1": 1000}','Dois iguais fazem uma pergunta: saiu 1 nas mil vezes?')],
3:[('c = QuantumCircuit(1)','Um circuito com 1 qubit, começando em 0.'),
   ('c.h(0)','Primeiro H: entra no talvez.'),
   ('c.h(0)','Segundo H, sem olhar no meio.'),
   ('medir(c)','Só agora medimos, 1.000 vezes.')],
4:[('for n in [10, 100, 1000, 10000]:','Repita o que vem abaixo para cada tamanho da lista.'),
   ('for s in range(1, 31)','Faça 30 sorteios diferentes. A semente `s` vai de 1 a 30.'),
   ('abs(... - 0.5)','A distância até a metade, sem ligar para o sinal. É o erro.'),
   ('media = sum(erros)/30','Some os 30 erros e divida por 30: é o erro médio.')],
5:[('c = QuantumCircuit(3)','Agora são 3 qubits: 0, 1 e 2.'),
   ('c.h([0, 1, 2])','Uma porta H em cada um.'),
   ('int(texto, 2)','Leia o texto como número escrito só com 0 e 1. `101` vira 5.'),
   ('len(r) == 8','Apareceram 8 resultados diferentes?')],
}
ERRO='''## Se algo der errado

| O que apareceu | O que fazer |
|---|---|
| Um aviso dizendo que o caderno não foi criado pelo Google | É normal em cadernos abertos do GitHub. Confira se o endereço tem `MarceloClaro` e escolha executar assim mesmo |
| `NameError` | Você pulou um bloco. Volte à parte 1 e rode de cima para baixo |
| O botão gira há mais de 3 minutos | No menu, escolha **Ambiente de execução** e depois **Reiniciar sessão**. Rode a parte 1 de novo |
| Meu número não é igual ao do vídeo | Você mudou a semente, a quantidade de medidas ou o circuito. Para voltar, abra o caderno de novo pelo QR code |
| Quero guardar o que fiz | No menu, escolha **Arquivo** e depois **Salvar uma cópia no Drive** |'''

def circ(n):
    if n==1: return I.circuito('O circuito, da esquerda para a direita',1,[('H','moeda.h(0)','põe o qubit no talvez'),('medir','medir(moeda, 1000)','pergunta: 0 ou 1? Mil vezes')],'Circuito do episódio 1: o qubit começa em 0, passa pela porta H, que o põe no talvez, e é medido mil vezes.')
    if n==2: return I.circuito('O circuito com dois apertos',1,[('X','duas.x(0)','primeiro aperto'),('X','duas.x(0)','segundo aperto'),('medir','medir(duas)','o que sobrou?')],'Circuito do episódio 2: o qubit começa em 0, passa por duas portas X seguidas e é medido.')
    if n==3: return I.circuito('O circuito com dois talvez seguidos',1,[('H','c.h(0)','entra no talvez'),('H','c.h(0)','outro talvez, sem olhar'),('medir','medir(c)','só agora a gente olha')],'Circuito do episódio 3: o qubit começa em 0, passa por duas portas H seguidas, sem medida no meio, e é medido no fim.')
    if n==4: return I.circuito('O mesmo circuito, repetido muitas vezes',1,[('H','moeda.h(0)','entra no talvez'),('medir','medir(moeda, n, s)','n = quantas vezes, s = semente')],'Circuito do episódio 4: uma porta H e uma medida, repetidas 10, 100, 1.000 e 10.000 vezes.')
    return I.circuito('Três moedas quânticas lado a lado',3,[('H','c.h([0, 1, 2])','uma porta H em cada qubit'),('medir','medir(c, 8000)','lê os três juntos: 000 até 111')],'Circuito do episódio 5: três qubits começam em 0, cada um passa por uma porta H e os três são medidos juntos.')

def figura(par):
    return f"![{par[0]}](data:image/png;base64,{base64.b64encode(par[1]).decode()})\n\n*{par[0]}*"

def dados4():
    g={}; exec(BASE,g); c=g['QuantumCircuit'](1); c.h(0)
    return {n:[g['medir'](c,n,s).get('1',0)/n for s in range(1,31)] for n in (10,100,1000,10000)}

def ideias(n,saida):
    """Imagens de antes do palpite (sem contar a resposta) e de depois."""
    if n==1:
        z,u=re.search(r"\{'0': (\d+), '1': (\d+)\}",saida).groups()
        return [I.bit_e_qubit()],[I.uma_ou_mil(int(z),int(u))]
    if n==2: return [],[I.apertos(),I.certo_ou_sorteio()]
    if n==3: return [],[I.caminhos(),I.ondas()]
    if n==4: return [],[I.espalhamento(dados4()),I.quatro_vezes()]
    return [I.arvore()],[I.casas_421()]

def so_texto(nb):
    return ["".join(o.get('text','') for o in c.outputs) for c in nb.cells if c.cell_type=='code']

def grava(nome,cells):
    nb=new_notebook(cells=cells,metadata={'colab':{'provenance':[]},'kernelspec':{'name':'python3','display_name':'Python 3'},'language_info':{'name':'python'}})
    for i,c in enumerate(nb.cells): c['id']=f'c{i:02d}'          # numero fixo: gerar de novo nao muda o arquivo
    nb2=nf.from_dict(json.loads(json.dumps(nb)))
    NotebookClient(nb2,timeout=180,kernel_name='python3').execute()
    nf.validate(nb); nf.write(nb,RAIZ/f'{nome}.ipynb')
    print(nome,len(nb.cells),'celulas'); return so_texto(nb2)

def episodio(n):
    e=EP[n]; m=mapaq.E[n-1]; p,ini,mx=e['pal']; q,op,cer,pq=e['q']
    g={}; exec(BASE,g); b=StringIO()
    with redirect_stdout(b): exec(X[n],g)
    saida=b.getvalue().rstrip(); antes,depois=ideias(n,saida)
    url=qr.URL.format(n)
    ler='\n'.join(f'| `{a}` | {t} |' for a,t in LER[n])
    return [M(f"# Laboratório Talvez, episódio {n}\n## {e['t']}\n\n[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)]({url})\n\nTemporada 1, nível zero. Tempo: cerca de 20 minutos. Não precisa instalar nada nem ter chave. O Colab é grátis e pede uma conta Google. Se você tem menos de 13 anos, faça com uma pessoa adulta.\n\n{e['fala']}"),
    M(figura(I.passos_do_colab())),
    M('## 1. Prepare a bancada\n\nRode os dois blocos abaixo. O segundo guarda as ferramentas da aula. Você não precisa entender esse código hoje.'),C(INST),C(BASE+GRAF+'\n\nprint("Bancada pronta!")'),
    *[M(figura(i)) for i in antes],
    M(f"## 2. Dê o seu palpite antes de olhar\n\n{p}\n\nErrar aqui ajuda a aprender. O que não vale é pular."),
    C(f'palpite = {ini}  #@param {{type:"slider", min:0, max:{mx}, step:1}}\nprint("Palpite anotado:", palpite)'),
    M(f"## 3. Rode o experimento\n\n### O desenho\n\n{figura(circ(n))}\n\n### Lendo o código em português\n\n| No código | Quer dizer |\n|---|---|\n{ler}"),C(X[n]),
    M(f"**Você deve ver:**\n\n```\n{saida}\n```\n\nSe saiu igual, seu experimento reproduziu o nosso. Cientistas chamam isso de *reprodutibilidade*. Aqui ela funciona porque usamos a mesma semente de sorteio, a de número 7."),
    C(f'resposta = {e["alvo"]}\nprint("Seu palpite:", palpite, "| O que aconteceu:", resposta, "| Diferença:", abs(palpite - resposta))\nmissao = {e["missao"]}\nbarras(medir(missao), "{e["tit"]}")'),
    M(f"## 4. O que aconteceu?\n\n{e['oque']}\n\n"+'\n\n'.join(figura(i) for i in depois)),
    M("## 5. Mexa e descubra\n\nMude uma coisa de cada vez e rode de novo. Não há como estragar nada.\n\n"+'\n'.join(f'{i+1}. {x}' for i,x in enumerate(e['mexa']))),C(e['mcod']),
    M(f"## 6. As três portas da conta\n\nEntre na que couber hoje. As outras esperam.\n\n**Porta verde (nível zero).** {e['v']}\n\n**Porta azul (escola).** {e['a']}\n\n**Porta roxa (faculdade e além).** {e['r']}"),
    M(f"## 7. Fora da tela\n\n{e['fora']}"),
    M(f"## 8. Você pegou?\n\n{q}\n\n"+'\n'.join(f'{i+1}. {x}' for i,x in enumerate(op))),
    C(f'minha_resposta = 0  #@param {{type:"integer"}}\nif minha_resposta == 0: print("Troque o 0 pela sua resposta e rode de novo.")\nelif minha_resposta == {cer}: print("Isso! {pq}")\nelse: print("Ainda não. Volte à parte 4 e tente outra vez.")'),
    M('## 9. Diário de bordo\n\nClique duas vezes aqui e escreva:\n\n- Meu palpite foi:\n- Aconteceu:\n- Agora eu acho que:\n- Ainda não entendi:\n\n'+f'**No próximo episódio:** {m[7]}'),
    M(ERRO),M(REALTXT),C(REAL)]

def oficina():
    cs=[M('# Laboratório Talvez: oficina com os 40 experimentos\n\nDo nível zero ao doutorado, um experimento por episódio, com a conta conferida no fim. É código curto, para docentes e para quem já tem prática. Quem está começando deve abrir os cadernos guiados, que têm desenhos e explicação passo a passo.\n\nRode os dois blocos de preparo e vá ao episódio que quiser. O 25 usa uma peça do 24: rode o 24 antes.'),C(INST),C(BASE)]
    for e in mapaq.E:
        if e[0]%5==1:
            t=mapaq.T[e[0]//5]; cs.append(M(f'# Temporada {e[0]//5+1}: {t[0]}\n\n{t[1]}. Antes de começar: {t[2]}.'))
        cs.append(M(f'### {e[0]}. {e[1]}\n\n{e[2]}. **Conta:** {e[3]}. **Serve para:** {e[4]}.'))
        # semente no comeco: o resultado nao depende de quais blocos rodaram antes
        cs.append(C(('random.seed(7)\n' if 'random' in X[e[0]] or 'protegido' in X[e[0]] else '')+X[e[0]]))
    return cs

if __name__=='__main__':
    res={f'ep{n:02d}':grava(f'ep{n:02d}',episodio(n)) for n in EP}
    res['oficina-40-experimentos']=grava('oficina-40-experimentos',oficina())
    (RAIZ/'resultados-esperados.json').write_text(json.dumps(res,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    qr.grava(RAIZ/'videos/qr',{n:EP[n]['t'] for n in EP})
