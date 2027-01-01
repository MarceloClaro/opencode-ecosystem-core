# Laboratório Talvez

Computação quântica do zero, com prática. Cada episódio da série tem um caderno
com desenhos, explicação linha a linha, desafio e correção. Não precisa instalar
nada, nem ter chave. O Google Colab é grátis e pede uma conta Google.

## Abra e faça

| Episódio | Caderno | QR code |
|---|---|---|
| 1. A moeda que não decide | [![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep01.ipynb) | [ver](videos/qr/ep01-qr.png) |
| 2. O interruptor quântico | [![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep02.ipynb) | [ver](videos/qr/ep02-qr.png) |
| 3. Dois talvez viram certeza | [![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep03.ipynb) | [ver](videos/qr/ep03-qr.png) |
| 4. Quantas vezes preciso repetir? | [![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep04.ipynb) | [ver](videos/qr/ep04-qr.png) |
| 5. O sorteio da turma | [![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/ep05.ipynb) | [ver](videos/qr/ep05-qr.png) |
| Oficina com os 40 experimentos, para docentes | [![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/MarceloClaro/opencode-ecosystem-core/blob/main/laboratorio-talvez/oficina-40-experimentos.ipynb) |  |

## O resultado sai igual ao do vídeo?

Sim, no simulador. As versões das bibliotecas e as sementes do sorteio são fixas.
O que cada bloco deve imprimir está em [resultados-esperados.json](resultados-esperados.json).
Em máquina quântica real, os números mudam a cada rodada. Essa parte vem desligada.

## Regra dos vídeos

Todo vídeo mostra o QR code do seu caderno na hora da prática (10 segundos ou mais)
e no fim (8 segundos ou mais). O mesmo endereço vai na descrição e no comentário
fixado. Nenhum vídeo sai antes de o caderno estar neste ramo. A especificação completa
está em [SPEC-1072](../specs/SPEC-1072-laboratorio-talvez.md).

## Para quem mantém

Não edite os `.ipynb` à mão. Mude os arquivos de `fonte/` e gere de novo:

```bash
pip install -r requirements.txt
python fonte/gera.py
python -m pytest testes -q -n 4 --rootdir=. -c /dev/null
```

## O que ainda não foi testado

- Os cadernos dentro do site do Colab. Os testes rodam fora dele, com as mesmas
  versões de Python e NumPy.
- O envio a uma máquina quântica real.
