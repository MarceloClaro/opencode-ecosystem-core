# Experimentos 21 a 40.
Y={}
Y[21]='''def caixa(tipo):
    c = QuantumCircuit(4); c.x(3); c.h([0, 1, 2, 3])
    if tipo == "balanceada": c.cx(0, 3); c.cx(1, 3); c.cx(2, 3)
    c.h([0, 1, 2])
    return sum(v for k, v in medir(c).items() if k[1:] == "000")   # k[0] é o auxiliar
print("constante:", caixa("constante"), "| balanceada:", caixa("balanceada"))
confere("constante sempre dá 000", caixa("constante") == 1000)
confere("balanceada nunca dá 000", caixa("balanceada") == 0)
confere("sem quântica, para ter certeza, até 5 perguntas", 2**(3-1) + 1 == 5)'''
Y[22]='''segredo = "1011"
n = len(segredo)
c = QuantumCircuit(n+1); c.x(n); c.h(range(n+1))
for i, bit in enumerate(reversed(segredo)):
    if bit == "1": c.cx(i, n)               # a caixa que esconde o segredo
c.h(range(n))
achados = {k[1:] for k in medir(c)}
print("segredo achado com uma pergunta:", achados)
confere("achou", achados == {segredo})'''
Y[23]='''def grover(voltas):
    c = QuantumCircuit(3); c.h([0, 1, 2])
    for _ in range(voltas):
        c.h(2); c.ccx(0, 1, 2); c.h(2)      # marca a resposta 111
        c.h([0, 1, 2]); c.x([0, 1, 2])
        c.h(2); c.ccx(0, 1, 2); c.h(2)
        c.x([0, 1, 2]); c.h([0, 1, 2])      # aumenta a marcada
    return c
for v in range(4):
    print(v, "voltas:", f"{Statevector(grover(v)).probabilities()[7]:.2%}", "| medido", medir(grover(v)).get("111", 0)/1000)
confere("2 voltas acertam 94,53%", round(Statevector(grover(2)).probabilities()[7], 4) == 0.9453)
confere("3 voltas passam do ponto", Statevector(grover(3)).probabilities()[7] < 0.35)'''
Y[24]='''def fourier(c, n):
    for j in reversed(range(n)):
        c.h(j)
        for m in reversed(range(j)): c.cp(pi/2**(j-m), m, j)
    for i in range(n//2): c.swap(i, n-1-i)
c = QuantumCircuit(3); c.h([1, 2])          # só números pares: 0, 2, 4, 6 (repete de 2 em 2)
fourier(c, 3)
p = Statevector(c).probabilities().round(3)
print({i: float(v) for i, v in enumerate(p)})
confere("dois picos, em 0 e em 4", abs(p[0]-.5) < .01 and abs(p[4]-.5) < .01)
confere("8 dividido por 4 devolve o passo 2", 8//4 == 2)'''
Y[25]='''a, N = 7, 15
passo = next(r for r in range(1, N) if pow(a, r, N) == 1)
U = np.zeros((16, 16))
for y in range(16): U[(a*y) % N if y < N else y, y] = 1   # multiplicar por 7, resto por 15
c = QuantumCircuit(7); c.h([0, 1, 2]); c.x(3)
for j in range(3):
    c.append(UnitaryGate(np.linalg.matrix_power(U, 2**j)).control(1), [j, 3, 4, 5, 6])
volta = QuantumCircuit(3); fourier(volta, 3)
c.append(volta.inverse().to_gate(), [0, 1, 2])
p = Statevector(c).probabilities([0, 1, 2]).round(3)
print("leituras:", {i: float(v) for i, v in enumerate(p) if v > 0}, "| passo:", passo)
print("fatores:", gcd(a**(passo//2)-1, N), "e", gcd(a**(passo//2)+1, N))
confere("leituras 0, 2, 4 e 6 (passo 4)", [i for i, v in enumerate(p) if v > .2] == [0, 2, 4, 6] and passo == 4)
confere("15 = 3 x 5", {gcd(48, 15), gcd(50, 15)} == {3, 5})'''
Y[26]='''def conversa(espiao, n=8000):
    erros = usados = 0
    for _ in range(n):
        bit, base_a, base_b = [random.randint(0, 1) for _ in range(3)]
        valor, base = bit, base_a
        if espiao:
            b = random.randint(0, 1)
            if b != base: valor = random.randint(0, 1)   # base errada vira sorteio
            base = b
        lido = valor if base_b == base else random.randint(0, 1)
        if base_a == base_b: usados += 1; erros += lido != bit
    return erros/usados
sem, com = conversa(False), conversa(True)
print(f"sem espião: {sem:.1%} de erro | com espião: {com:.1%}")
confere("sem espião não há erro", sem == 0)
confere("com espião perto de 25%", abs(com - 0.25) < 0.04)
confere("10 letras conferidas pegam o espião em 94,37%", round(1-.75**10, 4) == 0.9437)'''
Y[27]='''ruas = [(0, 1), (1, 2), (2, 3), (3, 0)]
def corte(texto): return sum(texto[i] != texto[j] for i, j in ruas)
exato = max(corte(f"{i:04b}") for i in range(16))
def qaoa(g, b):
    c = QuantumCircuit(4); c.h(range(4))
    for i, j in ruas: c.rzz(-g, i, j)
    c.rx(2*b, range(4)); return c
def media(g, b): return sum(p*corte(k[::-1]) for k, p in Statevector(qaoa(g, b)).probabilities_dict().items())
grade = [(media(g, b), g, b) for g in np.linspace(0, pi, 25) for b in np.linspace(0, pi, 25)]
melhor, g, b = max(grade)
print("melhor corte, testando os 16 casos:", exato, "| média do QAOA de 1 camada:", round(melhor, 3))
confere("o método comum acha 4", exato == 4)
confere("QAOA de 1 camada fica em 3 de 4", abs(melhor - 3) < 0.02)'''
Y[28]='''H2 = SparsePauliOp.from_list([("II", -1.052373245772859), ("IZ", 0.39793742484318045),
     ("ZI", -0.39793742484318045), ("ZZ", -0.01128010425623538), ("XX", 0.18093119978423156)])
nuclear = 0.719968994449                     # repulsão dos núcleos, a 0,735 angstrom
exato = np.linalg.eigvalsh(H2.to_matrix())[0] + nuclear
def energia(t):
    c = QuantumCircuit(2); c.x(0); c.ry(t, 1); c.cx(1, 0)
    return Statevector(c).expectation_value(H2).real + nuclear
melhor = min((energia(t), t) for t in np.linspace(-pi, pi, 2001))
print(f"conta exata: {exato:.5f} hartree | circuito ajustado: {melhor[0]:.5f} hartree")
confere("menos 1,13731 hartree", round(exato, 5) == -1.13731)
confere("erro menor que a precisão química (0,0016)", abs(melhor[0]-exato) < 0.0016)'''
Y[29]='''def parecido(x, y):                          # quanto dois dados se parecem
    c = QuantumCircuit(1); c.ry(x, 0); c.ry(-y, 0); return 1 - chance(c, 2000)
curtos, longos = [0.2, 0.4, 0.5], [2.2, 2.5, 2.8]
acertos = 0
for novo, certo in [(0.3, "curto"), (0.7, "curto"), (2.0, "longo"), (2.9, "longo")]:
    q = "curto" if sum(parecido(novo, v) for v in curtos) > sum(parecido(novo, v) for v in longos) else "longo"
    comum = "curto" if novo < 1.5 else "longo"     # regra simples, sem quântica
    print(novo, "| quântico:", q, "| regra simples:", comum); acertos += q == certo == comum
confere("os dois acertam tudo: empate", acertos == 4)
confere("60 graus de diferença: 75%", abs(parecido(0, radians(60)) - 0.75) < 0.03)'''
Y[30]='''comum = lambda N: N/2                        # tentativas em média
quantico = lambda N: pi/4*sqrt(N)
N = 10**6
print("um milhão de gavetas: comum", int(comum(N)), "| Grover", round(quantico(N)))
# e se cada passo quântico for 100 mil vezes mais lento? (suposição para o exercício)
empate = (pi/2 * 1e5)**2
print(f"só empata a partir de {empate:.3g} gavetas")
confere("785 passos", round(quantico(N)) == 785)
confere("empate", isclose(comum(empate)/1e9, quantico(empate)/1e4))'''
Y[31]='''bell = QuantumCircuit(2); bell.h(0); bell.cx(0, 1)
inteiro = DensityMatrix(bell)
metade = partial_trace(inteiro, [1])
print("pureza do par:", round(inteiro.purity().real, 3), "| pureza de uma metade:", round(metade.purity().real, 3))
confere("par puro, metade totalmente misturada", isclose(inteiro.purity().real, 1) and isclose(metade.purity().real, .5))'''
Y[32]='''def eixo(nome, n=8000):
    c = QuantumCircuit(1); c.ry(radians(60), 0)
    if nome == "X": c.h(0)
    if nome == "Y": c.sdg(0); c.h(0)
    return 1 - 2*chance(c, n)
v = np.array([eixo(e) for e in "XYZ"])
print("medido:", v.round(3), "| teoria: [0.866 0.    0.5  ]")
confere("bateu", np.allclose(v, [sin(pi/3), 0, cos(pi/3)], atol=0.04))'''
Y[33]='''p = 0.10
rho = DensityMatrix.from_label("0").data
canal = (1-p)*rho + p*np.eye(2)/2           # despolarizante: com chance p vira bagunça total
F = canal[0, 0].real
print("fidelidade:", round(F, 4), "| fórmula 1 - p/2 =", 1-p/2)
confere("95%", isclose(F, 0.95))'''
Y[34]='''def protegido(p, n=40000):
    return sum(sum(random.random() < p for _ in range(3)) >= 2 for _ in range(n))/n
for p in [0.01, 0.10, 0.50, 0.60]:
    f = 3*p**2 - 2*p**3
    print(f"erro de cada um {p:.0%} -> do trio: fórmula {f:.2%}, sorteado {protegido(p):.2%}")
confere("10% viram 2,8%", isclose(3*.1**2-2*.1**3, 0.028))
confere("acima de 50% piora", protegido(0.6) > 0.6)'''
Y[35]='''E = lambda escala: exp(-0.1*escala)          # valor certo: 1 (sem ruído)
cru = E(1); reta = (3*E(1) - E(3))/2
print(f"cru: {cru:.4f} | corrigido pela reta: {reta:.4f} | certo: 1")
confere("o erro caiu de 9,5% para 1,3%", round(1-cru, 3) == 0.095 and round(1-reta, 3) == 0.013)
preco = sqrt(1.5**2 + 0.5**2)
print("preço: a margem de erro estatística cresce", round(preco, 2), "vezes")
confere("1,58 vez", round(preco, 2) == 1.58)'''
Y[36]='''def logico(d, p=1e-3, limiar=1e-2): return 0.1*(p/limiar)**((d+1)/2)   # lei aproximada
d = 3
while logico(d) > 1.0001e-12: d += 2
print("distância:", d, "| qubits físicos para 1 qubit lógico:", 2*d*d - 1)
confere("distância 21 e 881 físicos", d == 21 and 2*d*d-1 == 881)'''
Y[37]='''rng = np.random.default_rng(7)
def variancia(n, amostras=400000):
    t = rng.uniform(-pi, pi, (amostras, n))
    return (0.5*np.sin(t[:, 0])*np.prod(np.cos(t[:, 1:]/2)**2, axis=1)).var()
for n in [1, 2, 4, 6]:
    previsto, sorteado = (1/8)*(3/8)**(n-1), variancia(n)
    print(n, "qubits: fórmula", f"{previsto:.2e}", "| sorteado", f"{sorteado:.2e}")
    confere("bateu", abs(sorteado/previsto - 1) < 0.1)'''
Y[38]='''n = 100
c = QuantumCircuit(n); c.h(0)
for i in range(n-1): c.cx(i, i+1)            # 100 qubits emaranhados
estado = StabilizerState(c); estado.seed(7)   # semente fixa: todo mundo vê o mesmo sorteio
texto = estado.measure()[0]
print("100 qubits, todos iguais:", set(texto))
print(f"guardar tudo do jeito direto pediria {2**n*16:.3g} bytes")
confere("todos iguais", len(set(texto)) == 1)'''
Y[39]='''from statistics import NormalDist
z = NormalDist().inv_cdf(0.975)
n = (z*0.5/0.01)**2
print("repetições para margem de 1 ponto, com 95% de confiança:", ceil(n))
confere("9.604", ceil(n) == 9604)
moeda = QuantumCircuit(1); moeda.h(0)
fora = sum(abs(medir(moeda, 9604, s)["1"]/9604 - .5) > .01 for s in range(1, 201))
print("em 200 repetições do experimento inteiro, ficaram fora da margem:", fora)
confere("perto de 5% (10 em 200)", fora <= 22)'''
Y[40]='''anel = [(i, (i+1) % 6) for i in range(6)]
bits = np.array([[i >> q & 1 for q in range(6)] for i in range(64)])
cortes = sum((bits[:, i] != bits[:, j]).astype(int) for i, j in anel)
def media_qaoa(angulos):
    psi = np.ones(64, complex)/8
    for g, b in zip(angulos[::2], angulos[1::2]):
        psi = psi*np.exp(-1j*g*cortes)
        for q in range(6): psi = cos(b)*psi - 1j*sin(b)*psi[np.arange(64) ^ (1 << q)]
    return float((abs(psi)**2*cortes).sum())
rng = np.random.default_rng(7); achado = {}
for camadas in [1, 2]:
    melhor = 0
    for _ in range(12):                      # 12 começos diferentes, regra escrita antes de rodar
        x = rng.uniform(0, pi, 2*camadas); passo = 0.4; v = media_qaoa(x)
        while passo > 1e-4:
            testes = [x + s*passo*e for e in np.eye(2*camadas) for s in (1, -1)]
            notas = [media_qaoa(t) for t in testes]; i = int(np.argmax(notas))
            if notas[i] > v: x, v = testes[i], notas[i]
            else: passo /= 2
        melhor = max(melhor, v)
    achado[camadas] = melhor; print(camadas, "camada(s):", round(melhor, 3), "de", int(cortes.max()))
confere("1 camada: 4,5 de 6", abs(achado[1]-4.5) < 0.01)
confere("2 camadas: 5 de 6", abs(achado[2]-5) < 0.01)
confere("testar os 64 casos acha 6 na hora", cortes.max() == 6)'''
