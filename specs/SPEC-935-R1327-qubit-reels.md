---
spec_id: SPEC-935-R1327
title: Reels 9:16 cinematográfico explicando o que é qubit
component: entrega.midia.qubit_reels
status: specified
version: 1.0.0
test_file: tests/test_r1327_qubit_reels.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1327-BRIEF:
      - tests/test_r1327_qubit_reels.py::TestBrief
    R1327-ASSETS:
      - tests/test_r1327_qubit_reels.py::TestAssets
    R1327-MP4:
      - tests/test_r1327_qubit_reels.py::TestMp4
    R1327-CAPTIONS:
      - tests/test_r1327_qubit_reels.py::TestCaptions
    R1327-QA:
      - tests/test_r1327_qubit_reels.py::TestQa
---

# SPEC-935-R1327 — Reels: o que é um qubit?

## Objetivo

Produzir, localmente, um vídeo vertical para o Facebook que explique o que é
um qubit com visuais cinematográficos gerados de forma procedural, trilha
ambiente e legendas em português brasileiro. Nenhuma voz clonada, nenhum
serviço pago contratado e nenhuma publicação automatizada.

## Decisões do operador

- Formato: Reels 9:16, 1080×1920.
- Duração: 45 a 60 segundos.
- Imagens: o operador autorizou geração por modelo, mas as seis requisições
  falharam com HTTP 404 e não há chave `OPENAI_API_KEY` nem modelo local.
  Segue o fallback local com seis cenas procedurais e paleta contínua; o
  resultado é cinematográfico, não hiper-realista por modelo.
- Áudio: trilha ambiente + legendas em PT-BR; sem narração.

## Ficha de direção

Público: pessoas curiosas sobre tecnologia, sem formação em física. Mensagem:
um qubit é um estado quântico com amplitudes para 0 e 1; a medição devolve um
resultado clássico. O que preservar: rigor conceitual e legibilidade no celular.
O que não pode entrar: afirmação de que o qubit "é 0 e 1 ao mesmo tempo" como
descrição literal, comunicação mais rápida que a luz, promessa de curse de
energia ouQL, marca, logotipo e texto gerado dentro das imagens.

## Mapa de cenas

1. 0–6 s — partícula luminosa; gancho "O que é um qubit?"
2. 6–14 s — interruptor macro; bit clássico é 0 ou 1.
3. 14–26 s — esfera translúcida com vetor; superposição como combinação de estados.
4. 26–36 s — feixe convergindo em sensor; medição produz 0 ou 1.
5. 36–45 s — orbes conectados; correlação por emaranhamento, sem sinal superluminar.
6. 45–52 s — chip criogênico; fechamento e CTA de engajamento.

## Critérios de aceitação executáveis

- `R1327-BRIEF` — ficha e mapa de cenas presentes com público, mensagem e limites.
- `R1327-ASSETS` — seis imagens locais com manifesto e hashes SHA-256 íntegros.
- `R1327-MP4` — MP4 H.264/AAC, 1080×1920, 45–60 s, gerado localmente.
- `R1327-CAPTIONS` — legendas PT-BR com os quatro conceitos e sem simplificações proibidas.
- `R1327-QA` — relatório técnico com duração de preto/silêncio, loudness e pico dentro dos limites.

## Limites

A qualidade estética exigirá revisão humana: este gate verifica apenas
propriedades técnicas e conteúdo declarado. Não há hiper-realismo gerado por
modelo, pois o provedor retornou 404 e não há alternativa habilitada. Todos os
artefatos são locais e nada é publicado automaticamente.
