# SPEC-1072: Laboratório Talvez (cadernos, vídeos e QR code)

- **Data:** 2027-01-01
- **Pasta:** `laboratorio-talvez/`
- **Público:** jovens a partir de 12 anos, sem conhecimento anterior

## 1. Por que existe

A série ensina computação quântica com prática. Cada vídeo tem um caderno do
Google Colab. Quem assiste precisa abrir o caderno certo, entender o que faz e
chegar ao mesmo resultado que apareceu no vídeo.

## 2. Requisitos e como cada um é verificado

Os testes ficam em `laboratorio-talvez/testes/`.

| ID | Requisito | Teste |
|---|---|---|
| R1 | Todo episódio publicado tem caderno válido, sem respostas gravadas antes do palpite | `test_r1_*` |
| R2 | Cada caderno guiado tem no mínimo 4 imagens didáticas, legíveis e com descrição em texto | `test_r2_*` |
| R3 | Cada caderno explica o código linha a linha, diz o que deve aparecer e o que fazer se der erro | `test_r3_*` |
| R4 | As versões das bibliotecas são fixas | `test_r4_*` |
| R5 | Rodar duas vezes, com 1 ou 4 processadores, dá as mesmas respostas, iguais a `resultados-esperados.json` | `test_r5_*` |
| R6 | Cada um dos 40 experimentos dá o mesmo resultado sozinho ou depois dos outros | `test_r6_*` |
| R7 | As mudanças sugeridas em "Mexa e descubra" funcionam | `test_r7_*` |
| R8 | O palpite aceita do mínimo ao máximo e o quiz aceita qualquer resposta | `test_r8_*` |
| R9 | O roteiro do vídeo usa o mesmo código e os mesmos números do caderno | `test_r9_*` |
| R10 | Todo vídeo mostra o QR code do seu caderno, e o QR lido abre o endereço certo | `test_r10_*` |
| R11 | A máquina real só é usada depois de um sim no painel, e nenhuma chave aparece nos arquivos | `test_r11_*` |
| R12 | Todo caderno começa dizendo para que serve, liga com o episódio anterior e com o próximo, e o episódio 1 explica por que medir e por que mil vezes | `test_r12_*` |
| R13 | O caderno casa com o vídeo: mostra qual parte continua cada cena, explica os mesmos termos, traz o exercício do número 5, e a tarefa pedida no vídeo roda sem erro | `test_r13_*`, `test_r7_*` |
| R14 | Todo caderno guiado tem alfabetização quântica (palavras, ler, escrever, julgar) e diz o que o episódio dá ao projeto final, com o aviso de que ele não dá diagnóstico | `test_r14_*` |
| R15 | Todo caderno guiado ensina, com três imagens, a criar a conta e achar a chave do GJQ. Quem nunca usou o Colab vê só um painel com três passos (copiar, colar, enviar) e o campo já aberto: o código do painel fica em `maquina_real.py`, baixado de uma versão fixa, e o bloco do caderno tem no máximo quatro linhas. Chave recusada reabre o painel com o aviso. A célula escolhe uma máquina real (nunca um simulador) com a menor fila, apaga a cópia da chave no fim e não a mostra nem quando há erro | `test_r15_*` |
| R16 | O resultado da máquina real abre numa tela com duas abas. Para adolescentes: gráfico, quantas medidas bateram com a teoria, comparação com a sorte e o que é ruído, sem termo técnico. Para doutorado: contagens, intervalo de Wilson, distância de variação total, fidelidade de Hellinger, valor p por Monte Carlo e limites. Diferença que cabe na sorte nunca é chamada de ruído | `test_r16_*` |
| R17 | O último bloco funciona sozinho: se a pessoa não rodou a aula, ou se o Colab reiniciou, ele instala as mesmas versões e monta o experimento do episódio antes de abrir o painel. Se a aula já rodou, usa o circuito do aluno | `test_r17_*` |

## 3. Regra dos vídeos (pedido do dono em 2027-01-01)

1. O QR code aparece na hora da prática por pelo menos 10 segundos.
2. Ele volta no cartão final por pelo menos 8 segundos.
3. Quem assiste pelo celular não consegue ler a própria tela. Por isso o mesmo
   endereço vai escrito na descrição e no comentário fixado.
4. Nenhum vídeo sai antes de o caderno estar publicado no ramo `main`.

## 4. Limites conhecidos

- Os testes rodam fora do site do Colab, com as mesmas versões de Python e NumPy.
- O envio a uma máquina quântica real não é testado aqui. Ele depende de conta
  e chave próprias.
- O simulador usa números pseudoaleatórios com semente fixa. É isso que torna o
  resultado repetível. Em máquina real, os números mudam a cada rodada.
- Os testes do vídeo conferem o roteiro e os QR codes. O vídeo gravado ainda não
  existe.
