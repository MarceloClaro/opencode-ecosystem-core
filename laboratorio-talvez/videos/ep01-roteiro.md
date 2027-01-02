# Roteiro do episódio 1: Por que medir um qubit?

Caderno do episódio: https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep01.ipynb

Cartão do QR code: [deitado, 16:9](qr/ep01-cartao-16x9.png) e [em pé, 9:16](qr/ep01-cartao-9x16.png).

Duração: 4 minutos e 39 segundos. Este texto é igual ao vídeo pronto. Público: a partir de 12 anos, sem nenhum conhecimento anterior. Habilidades: EF06MA30, EF07MA34 e EM13CHS404.

**Objetivo:** ao terminar, a pessoa diz com as próprias palavras para que serve medir um qubit e por que se mede mil vezes, e roda o primeiro circuito.

### Cena 1 (0:00 a 0:20): A dúvida do Téo

- **Téo:** Nara, eu vi um vídeo sobre qubit e não entendi nada. Mediram mil vezes. Para quê?
- **Nara:** Boa pergunta! Hoje a gente responde, um passo de cada vez.
- **Nara:** Primeiro, o problema que esse computador quer resolver. Depois, o que é um qubit.
- **Nara:** Aí você vai entender por que medir, e por que medir mil vezes. No fim, você mesmo faz a medida.

### Cena 2 (0:20 a 0:49): O problema

- **Nara:** Vamos começar pelo problema. Um remédio é feito de moléculas. Cada molécula é um grupinho de átomos.
- **Nara:** Para criar um remédio novo, ajuda muito calcular como esses átomos se comportam juntos.
- **Nara:** Só que, a cada átomo a mais, a conta exata cresce demais. Nem os maiores computadores dão conta.
- **Téo:** E o computador quântico dá conta?
- **Nara:** Ainda não. Os de hoje erram muito. Mas é por isso que tanta gente trabalha nele: ele funciona com as mesmas regras dos átomos.

### Cena 3 (0:49 a 1:19): O qubit

- **Nara:** Agora, a peça. No seu celular, a peça mais simples é o bit. Ele é como uma lâmpada.
- **Nara:** Apagada é zero. Acesa é um. É sempre um dos dois.
- **Nara:** No computador quântico, a peça se chama qubit. Conheça a Talvez!
- **Talvez:** Oi! Quando me perguntam, eu também respondo zero ou um.
- **Talvez:** Mas, antes da pergunta, eu posso ficar no talvez: com uma chance de dar zero, e uma chance de dar um.
- **Téo:** Igual a uma moeda girando no ar?
- **Nara:** Para começar, é uma boa comparação. Enquanto gira, ela não mostra cara nem coroa.

### Cena 4 (1:19 a 1:43): Por que medir

- **Téo:** Entendi. Mas por que medir?
- **Nara:** Porque ninguém enxerga o talvez. Ele fica escondido dentro da máquina.
- **Nara:** Medir é fazer a pergunta: zero ou um? É o único jeito de tirar uma resposta lá de dentro.
- **Talvez:** Quando alguém me mede, eu paro de girar e respondo. Deu um!
- **Nara:** Guarde esta ideia: medir é ler a resposta. Sem medir, a máquina fez a conta, mas ninguém fica sabendo.

### Cena 5 (1:43 a 2:21): Por que mil vezes

- **Téo:** Então é só medir uma vez, e pronto!
- **Nara:** Vamos ver. Medimos uma vez, e deu um. Qual era a chance de dar um?
- **Téo:** Não dá para saber com uma só.
- **Nara:** Isso! Pense em um saco fechado, com feijão preto e feijão branco. Você tira um, e ele é preto.
- **Nara:** O saco está meio a meio? Ou quase todo de feijão preto? Com um feijão só, ninguém sabe.
- **Téo:** Tem que tirar muitas vezes!
- **Nara:** Com o qubit é igual. A gente prepara, mede e anota. Depois prepara de novo, mede e anota.
- **Nara:** Com dez medidas, o um apareceu seis vezes. Com cem medidas, apareceu quarenta e seis vezes.
- **Nara:** E com mil? Isso quem vai descobrir é você.

### Cena 6 (2:21 a 3:24): O experimento

Código na tela:

```python
moeda = QuantumCircuit(1)   # um qubit, começa em 0
moeda.h(0)                  # porta H: entra no talvez
r = medir(moeda, 1000)      # prepara e mede 1.000 vezes
print(r)                    # {'0': 514, '1': 486}
```

**QR na tela (prática):** 2:37 a 2:48, em tela cheia.

- **Nara:** O programa tem três linhas. E você já entendeu o que cada uma faz.
- **Nara:** Linha um: crio um qubit. Ele começa no zero.
- **Nara:** Linha dois: a porta H coloca o qubit no talvez.
- **Nara:** Linha três: preparar e medir, mil vezes, e contar as respostas.
- **Nara:** Agora faça comigo. Aponte a câmera para este código, e abra o caderno. É de graça.
- **Nara:** Está no celular? O link está na descrição. Pause o vídeo, se precisar.
- **Nara:** Antes de rodar, dê o seu palpite. Em mil medidas, quantas vezes vai dar um?
- **Nara:** Pronto, vamos rodar!
- **Nara:** O zero apareceu quinhentas e quatorze vezes. O um apareceu quatrocentas e oitenta e seis.
- **Téo:** E o que isso quer dizer?
- **Nara:** Que a chance escondida era meio a meio. Uma medida não mostrava isso. Mil medidas mostraram.
- **Téo:** Mas não deu quinhentos certinho.
- **Nara:** E não precisa. É um sorteio. Ele chega perto da metade, e está certo assim.

### Cena 7 (3:24 a 3:47): Para que serve

- **Nara:** Agora junte tudo. Um programa quântico de verdade usa muitos qubits.
- **Nara:** Ele muda as chances, passo a passo, até a resposta certa ficar com a chance maior.
- **Nara:** Aí a gente mede muitas vezes, e olha qual resposta apareceu mais. É a barra mais alta.
- **Téo:** Ah! Então medir é como a gente descobre o resultado da conta!
- **Nara:** Exatamente. É para isso que a gente mede.

### Cena 8 (3:47 a 4:02): Teste rápido

- **Nara:** Teste rápido. Em mil medidas, o um apareceu novecentas vezes. Esse qubit estava meio a meio?
- **Téo:** Não! A chance de dar um era perto de noventa por cento.

### Cena 9 (4:02 a 4:11): Três ideias

- **Nara:** Três ideias para levar. Um: o qubit pode ficar no talvez.
- **Nara:** Dois: medir é ler a resposta.
- **Nara:** Três: medir muitas vezes mostra a chance.

### Cena 10 (4:11 a 4:39): Próximos episódios e tarefa

**QR na tela (final):** 4:25 a 4:39, em tela cheia, até o fim.

- **Nara:** Hoje, a porta H criou o talvez. No próximo episódio, outra porta faz o zero virar um, com certeza. É o interruptor quântico.
- **Talvez:** E no terceiro episódio, dois talvez seguidos viram uma certeza. Duvida?
- **Nara:** Abra o caderno, e troque mil por dez. Rode e veja o que muda. Conte nos comentários!
- **Nara:** Até o próximo episódio do Laboratório Talvez!

### Cuidados de gravação

- Não corte, não anime e não cubra o QR code. A margem branca faz parte dele.
- O mesmo endereço vai na descrição e no comentário fixado, porque quem assiste no celular não consegue ler a própria tela.
- Só publique depois de abrir o QR code do vídeo pronto com um celular de verdade.
- Os 514 e 486 saem sempre iguais porque o caderno usa a mesma semente. Quatrocentos e oitenta e seis em mil dá 48,6%, perto da metade. O simulador imita a sorte com uma conta, e o caderno avisa isso.
