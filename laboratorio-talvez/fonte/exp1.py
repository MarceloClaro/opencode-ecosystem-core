# Experimentos 1 a 20. X[n] = codigo mostrado ao aluno.
X={}
X[1]='''moeda = QuantumCircuit(1)
moeda.h(0)                      # a porta H põe o qubit no talvez
r = medir(moeda, 1000)
print(r)
if sum(r.values()) >= 1000:     # com poucas medidas, ainda não dá para conferir
    confere("perto de metade deu 1", abs(r["1"]/sum(r.values()) - 0.5) < 0.06)'''
X[2]='''uma = QuantumCircuit(1); uma.x(0)               # aperta o interruptor uma vez
duas = QuantumCircuit(1); duas.x(0); duas.x(0)  # aperta duas vezes
print("uma vez:", medir(uma), " duas vezes:", medir(duas))
confere("uma vez dá sempre 1", medir(uma) == {"1": 1000})
confere("duas vezes volta ao 0", medir(duas) == {"0": 1000})'''
X[3]='''c = QuantumCircuit(1)
c.h(0)
c.h(0)                          # dois talvez seguidos
print(medir(c))
confere("dois talvez viram certeza", medir(c) == {"0": 1000})'''
X[4]='''moeda = QuantumCircuit(1); moeda.h(0)
for n in [10, 100, 1000, 10000]:
    erros = [abs(medir(moeda, n, s).get("1", 0)/n - 0.5) for s in range(1, 31)]
    media = sum(erros)/30
    print(f"{n:>6} repetições: erro médio de {100*media:.2f} pontos percentuais")
    if n == 100: erro100 = media
confere("100 vezes mais repetições, erro perto de 10 vezes menor", 6 < erro100/media < 16)'''
X[5]='''c = QuantumCircuit(3)
c.h([0, 1, 2])                  # três moedas quânticas
r = medir(c, 8000)
for texto in sorted(r): print(texto, "= número", int(texto, 2), "saiu", r[texto], "vezes")
confere("oito resultados possíveis", len(r) == 8)
confere("cada um perto de 1000", all(abs(v-1000) < 150 for v in r.values()))'''
X[6]='''for graus in [0, 60, 90, 120, 180]:
    c = QuantumCircuit(1); c.ry(radians(graus), 0)
    previsto = sin(radians(graus)/2)**2
    print(graus, "graus | previsto", f"{previsto:.0%}", "| medido", f"{chance(c):.1%}")
    confere("bateu", abs(chance(c) - previsto) < 0.02)'''
X[7]='''alvo = 0.10                     # quero que o 1 saia em 10% das vezes
angulo = 2*asin(sqrt(alvo))
c = QuantumCircuit(1); c.ry(angulo, 0)
print("ângulo:", round(degrees(angulo), 2), "graus | medido:", f"{chance(c):.1%}")
confere("ângulo de 36,87 graus", abs(degrees(angulo) - 36.87) < 0.01)
confere("roleta acertou", abs(chance(c) - alvo) < 0.02)'''
X[8]='''sem = QuantumCircuit(1); sem.h(0); sem.h(0)
com = QuantumCircuit(1); com.h(0); com.z(0); com.h(0)   # o Z troca só o sinal
print("sem o sinal:", medir(sem), "| com o sinal:", medir(com))
confere("o sinal invisível mudou tudo", medir(com) == {"1": 1000})'''
X[9]='''for graus in [0, 90, 120, 180]:
    c = QuantumCircuit(1); c.h(0); c.p(radians(graus), 0); c.h(0)
    previsto = cos(radians(graus)/2)**2     # chance de dar 0
    print(graus, "graus | previsto", f"{previsto:.0%}", "| medido", f"{1-chance(c):.1%}")
    confere("bateu", abs(1-chance(c) - previsto) < 0.02)'''
X[10]='''vitorias = 0
for rodada in range(100):
    c = QuantumCircuit(1)
    c.h(0)                                   # jogada quântica
    if random.random() < 0.5: c.x(0)         # o adversário vira (ou não) escondido
    c.h(0)                                   # segunda jogada quântica
    vitorias += medir(c, 1) == {"0": 1}
print("vitórias em 100 rodadas:", vitorias)
confere("jogada imbatível", vitorias == 100)'''
X[11]='''c = QuantumCircuit(2); c.h([0, 1])
r = medir(c, 4000); print(r)
confere("quatro respostas, perto de 25% cada", len(r) == 4 and all(abs(v/4000-.25) < .03 for v in r.values()))'''
X[12]='''print("controle alvo -> controle alvo")
for controle in [0, 1]:
    for alvo in [0, 1]:
        c = QuantumCircuit(2)
        if controle: c.x(0)
        if alvo: c.x(1)
        c.cx(0, 1)
        saida = list(medir(c))[0]            # o texto sai de trás para frente: q1 q0
        print("   ", controle, "   ", alvo, " ->   ", saida[1], "   ", saida[0])
        confere("só vira se o controle for 1", int(saida[0]) == (alvo ^ controle))'''
X[13]='''par = QuantumCircuit(2); par.h(0); par.cx(0, 1)
r = medir(par, 1000); print(r)
confere("só respostas iguais", set(r) == {"00", "11"})
confere("perto de metade cada", abs(r["00"]/1000 - 0.5) < 0.06)'''
X[14]='''def rodada(x, y, n=4000):
    c = QuantumCircuit(2); c.h(0); c.cx(0, 1)
    a = [0, 90][x]; b = [45, -45][y]         # ângulos combinados antes do jogo
    c.ry(radians(-a), 0); c.ry(radians(-b), 1)
    r = medir(c, n)
    iguais = (r.get("00", 0) + r.get("11", 0))/n
    return 1 - iguais if x and y else iguais  # regra do jogo
placar = sum(rodada(x, y) for x in [0, 1] for y in [0, 1])/4
print(f"placar quântico: {placar:.1%} | melhor placar sem quântica: 75% | teoria: {cos(pi/8)**2:.2%}")
confere("passou de 75%", placar > 0.83)'''
X[15]='''c = QuantumCircuit(3)
c.ry(radians(60), 0)            # mensagem secreta: 25% de chance de dar 1
c.h(1); c.cx(1, 2)              # par emaranhado dividido entre Crateús (1) e João Pessoa (2)
c.cx(0, 1); c.h(0)              # Crateús mistura a mensagem com a sua metade
c.cx(1, 2); c.cz(0, 2)          # as correções, que na vida real viajam por um canal comum
r = medir(c, 4000)
p = sum(v for k, v in r.items() if k[0] == "1")/4000
print(f"chance de 1 no destino: {p:.1%} (a mensagem tinha 25%)")
confere("a mensagem chegou", abs(p - 0.25) < 0.03)'''
X[16]='''h, k = 6.62607015e-34, 1.380649e-23      # constantes do SI
def atrapalha(kelvin, freq=5e9):
    return exp(-h*freq/(k*kelvin))        # razão entre qubits agitados e calmos
for nome, T in [("sala a 27 graus", 300), ("nitrogênio líquido", 77), ("chip a 10 milikelvin", 0.010)]:
    print(f"{nome:>22}: razão {atrapalha(T):.3g}")
confere("na sala é quase metade a metade", atrapalha(300) > 0.999)
confere("a 10 milikelvin quase nada atrapalha", atrapalha(0.010) < 1e-10)'''
X[17]='''erro = 0.03                                 # cada leitura erra 3 vezes em 100
par = QuantumCircuit(2); par.h(0); par.cx(0, 1)
iguais = 0
for texto, vezes in medir(par, 20000).items():
    for _ in range(vezes):
        lido = [b if random.random() > erro else str(1-int(b)) for b in texto]
        iguais += lido[0] == lido[1]
previsto = (1-erro)**2 + erro**2
print(f"pares iguais: previsto {previsto:.2%}, medido {iguais/20000:.2%}")
confere("bateu", abs(iguais/20000 - previsto) < 0.01)'''
X[18]='''troca = QuantumCircuit(2); troca.swap(0, 1)
chip = transpile(troca, basis_gates=["rz", "sx", "x", "cx"], optimization_level=0)
print("SWAP vira:", dict(chip.count_ops()))
h1 = QuantumCircuit(1); h1.h(0)
chip_h = transpile(h1, basis_gates=["rz", "sx", "x", "cx"])
print("H vira:", dict(chip_h.count_ops()))
confere("uma troca custa 3 portas de dois qubits", chip.count_ops()["cx"] == 3)
confere("a tradução não mudou a conta", Operator(troca).equiv(Operator(chip)))'''
X[19]='''T1 = 100                                    # microssegundos (valor de exemplo)
for t in [0, 25, 50, 100, 200]:
    restam = sum(random.random() < exp(-t/T1) for _ in range(20000))/20000
    print(f"{t:>4} microssegundos: previsto {exp(-t/T1):.1%}, sorteado {restam:.1%}")
    confere("bateu", abs(restam - exp(-t/T1)) < 0.015)
confere("em 50 microssegundos restam 60,65%", round(exp(-0.5), 4) == 0.6065)'''
X[20]='''from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error
trio = QuantumCircuit(3); trio.h(0); trio.cx(0, 1); trio.cx(1, 2)
limpo = medir(trio, 4000)
ruido = NoiseModel()
ruido.add_all_qubit_quantum_error(depolarizing_error(0.05, 2), ["cx"])   # ruído de exemplo
m = trio.copy(); m.measure_all()
sujo = AerSimulator(noise_model=ruido, seed_simulator=7).run(m, shots=4000).result().get_counts()
def distancia(a, b, n=4000): return sum(abs(a.get(k, 0)-b.get(k, 0)) for k in set(a) | set(b))/(2*n)
print("limpo:", limpo); print("sujo :", dict(sujo))
print(f"distância entre os dois: {distancia(limpo, sujo):.1%}")
confere("o ruído deixou marca", 0.03 < distancia(limpo, sujo) < 0.15)'''
