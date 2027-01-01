# Roteiro do episódio 1: A moeda que não decide

Caderno do episódio: https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep01.ipynb

Cartão do QR code: [deitado, 16:9](qr/ep01-cartao-16x9.png) e [em pé, 9:16](qr/ep01-cartao-9x16.png).

Duração: 4 minutos e 50 segundos, com o tempo de cada cena calculado pela quantidade de falas. Público: a partir de 12 anos, sem nenhum conhecimento anterior. Habilidades: EF06MA30, EF07MA34 e EM13CHS404.

**Objetivo:** ao terminar, a pessoa sabe explicar por que estuda isto, roda o primeiro circuito e diz com as próprias palavras o que é um qubit no talvez.

### Cena 1 (0:00 a 0:20): O sinal

**Imagem:** noite na serra, câmera em voo rápido até uma rádio em ruínas. As luzes acendem sozinhas. O ponteiro do rádio gira.  
**Som:** grilos, chiado, dois tons que se alternam.

- **Téo:** Essa rádio está desligada há vinte anos. Não tem nem energia!
- **Nara:** Então quem está transmitindo?
- **Rádio:** Zero. Um. Um. Zero. Um.
- **Téo:** Para mim, é defeito.
- **Nara:** Para mim, é um recado. E eu quero saber ler.

### Cena 2 (0:20 a 0:50): Por que saber

**Imagem:** Dona Lume aparece com uma lanterna. O facho de luz vira cenas: uma vacina, uma ponte, um celular, uma cisterna cheia.  
**Som:** música sobe, com um toque a cada cena.

- **Dona Lume:** Quem não sabe ler o sinal depende de quem sabe. Com o mundo é igual.
- **Dona Lume:** A vacina, a ponte, o celular e a cisterna nasceram de gente que perguntou e testou.
- **Nara:** Gente gênio, né?
- **Dona Lume:** Gente teimosa! No século vinte e um, saber aprender é ferramenta. Ajuda você a escolher, a desconfiar de mentira e a resolver o problema da sua rua.

### Cena 3 (0:50 a 1:20): Estudo e dinheiro

**Imagem:** duas colunas de moedas crescem no chão da rádio, com os números na tela. No rodapé: “Brasil, 2025. Dados do IBGE. Média, não promessa.”  
**Som:** moedas caindo, depois silêncio.

- **Téo:** E paga as contas?
- **Dona Lume:** Em 2025, quem tinha faculdade completa recebeu em média perto de sete mil reais por mês. Quem parou no ensino médio, perto de dois mil e seiscentos.
- **Téo:** Então é só pegar o diploma?
- **Dona Lume:** Não. Isso é média, não promessa. E a vantagem do diploma vem caindo. Por isso vale aprender a fazer, e não só a decorar.

### Cena 4 (1:20 a 1:50): O centro da Paraíba

**Imagem:** mapa do Nordeste em 3D. A câmera sai de Crateús e pousa em João Pessoa, na Estação das Artes. Surge um cilindro dourado, desenhado, com a etiqueta “ilustração”.  
**Som:** vento do voo, pulso grave.

- **Nara:** O sinal vem de lá!
- **Dona Lume:** João Pessoa. A Paraíba recebeu dois computadores quânticos, um de vinte e outro de cem qubits. A inauguração do centro está marcada para dezoito de março de 2027.
- **Téo:** Aqui no Nordeste?
- **Dona Lume:** Aqui. O governo diz que são os primeiros em operação na América Latina. E máquina nenhuma trabalha sem gente que saiba usar.

### Cena 5 (1:50 a 2:15): A moeda-robô

**Imagem:** uma moeda prateada cai do rádio, gira no balcão e não para. Um olho em cada lado.  
**Som:** zumbido metálico.

- **Talvez:** Olá! Ou não. Meio a meio.
- **Nara:** Quem é você?
- **Talvez:** O bit do seu celular é zero ou um, como uma luz. Eu sou um qubit. Posso ficar no talvez até alguém me medir.
- **Téo:** E quando medem?
- **Talvez:** Eu respondo zero ou um. Um só!

### Cena 6 (2:15 a 2:40): O seu palpite

**Imagem:** Nara olha para a câmera. Tela com a pergunta grande e um cronômetro de 8 segundos.  
**Som:** relógio. Nada de fala durante a contagem.

- **Nara:** Agora é com você. Vamos medir a Talvez mil vezes. Quantas vezes vai dar um? Escreva o seu palpite. Errar vale. Pular, não.
- **Téo:** Eu digo mil!

### Cena 7 (2:40 a 3:15): Mão no código

**QR na tela (prática):** 2:40 a 2:50, em tela cheia, com o cartão pronto.  
**Imagem:** depois do cartão, a tela do Colab ocupa o quadro. Cada linha acende quando é falada.  
**Som:** teclado, um clique forte no botão de rodar.

- **Nara:** Aponte a câmera para este código, pause o vídeo e abra o caderno. No celular, use o link da descrição. É de graça.
- **Nara:** Primeira linha: eu peço um qubit. Ele nasce no zero.
- **Nara:** Segunda linha: a porta H. Ela põe o qubit no talvez.
- **Nara:** Terceira linha: medir mil vezes. Aperte o botão de rodar. Agora!

Código na tela:

```python
moeda = QuantumCircuit(1)   # um qubit, começa em 0
moeda.h(0)                  # porta H: entra no talvez
r = medir(moeda, 1000)      # mede 1.000 vezes
print(r)                    # {'0': 514, '1': 486}
```

### Cena 8 (3:15 a 3:40): O susto

**Imagem:** duas barras sobem quase iguais. O número 1.000 do palpite do Téo cai e quebra. **Som:** tambor, queda, riso.

- **Téo:** Quatrocentos e oitenta e seis? Não deu nem quinhentos certinho!
- **Dona Lume:** E está certo assim. Jogue uma moeda dez vezes: nem sempre saem cinco caras. Com mil, a conta chega perto da metade.
- **Nara:** Uma medida não conta nada. Mil contam a história!

### Cena 9 (3:40 a 4:05): O vendedor de milagre

**Imagem:** Doutor Garantido entra por uma cortina de fumaça com um frasco brilhante. Talvez gira e apaga a fumaça. **Som:** trompete desafinado.

- **Doutor Garantido:** Computador quântico testa todas as respostas de uma vez! Cura, enriquece e faz café!
- **Nara:** Então mede aí.
- **Talvez:** Zero.
- **Nara:** Uma resposta. Cadê as outras?
- **Dona Lume:** Ele é bom em alguns problemas, não em todos. E para ganhar, precisa de um truque. Esse truque a gente roda no episódio três.

### Cena 10 (4:05 a 4:25): Fora da tela

**Imagem:** mãos de verdade, sem rosto, jogando uma moeda e riscando um caderno. **Som:** moeda na mesa, lápis.

- **Téo:** Está sem internet? Pegue uma moeda. Jogue vinte vezes e anote.
- **Téo:** Divida as caras por vinte e compare com a Talvez. Olhando só os números, dá para saber quem é quem?

### Cena 11 (4:25 a 4:50): O recado

**QR na tela (final):** 4:40 a 4:50, em tela cheia, durante a última fala da Nara.  
**Imagem:** o rádio estala. Na parede, a luz escreve 0 1 1 0 1. Um interruptor antigo começa a piscar sozinho. **Som:** os dois tons da abertura e um corte seco.

- **Nara:** Se zero e um são letras, isto é uma palavra.
- **Talvez:** E alguém acabou de apertar o interruptor.
- **Téo:** Não fui eu!
- **Nara:** Rode o caderno, mexa em uma linha e conte nos comentários o que mudou. No próximo episódio, a gente aperta de volta.

### Cuidados de gravação

- Não corte, não anime e não cubra o QR code. A margem branca faz parte dele.
- O mesmo endereço vai na descrição e no comentário fixado, porque quem assiste no celular não consegue ler a própria tela.
- Só publique depois de abrir o QR code do vídeo pronto com um celular de verdade.
- A cena 4 depende da data. Se o vídeo sair depois de 18 de março de 2027, confira a inauguração e troque a fala.
- Os 514 e 486 saem sempre iguais porque o caderno usa a mesma semente. O simulador imita a sorte com uma conta, e o caderno avisa isso.
- A cena 10 mostra só mãos de pessoa adulta. A série não usa imagem de menor de idade.
