---
spec_id: SPEC-935-R1437
title: Vídeo de apresentação do OpenCode Ecosystem Core (autor, orquestração, diferenciais e professor pesquisador)
component: pilots.r1437-core-apresentacao
status: specified
test_file: tests/test_r1437_video_apresentacao.py
depends_on:
  - SPEC-935-R1430
---

# SPEC-935-R1437 — vídeo de apresentação do Core

## Objetivo

Produzir, localmente, um vídeo didático em PT-BR sobre o **OpenCode Ecosystem
Core**, apresentando o autor Marcelo Claro Laranjeira, a orquestração, as
funcionalidades, as limitações, as correlações conceituais com sistemas similares
e a contribuição para o professor da educação básica como pesquisador e mediador
na era das IAs agênicas. Base indicada pelo operador: o repositório
`MarceloClaro/economia-de-tokens-curso` (privado; lido por `gh`, somente GET, na
conta do próprio operador).

## Escopo e fronteiras

- Narração **sintética** (Piper `pt_BR-faber-medium`, já instalada), em terceira
  pessoa quando fala do autor; **sem clonagem de voz** e sem consentimento
  presumido.
- Sem Remotion: a skill `remotion-auditavel` exige aprovação explícita de render,
  que não foi dada. Renderização própria em Pillow + FFmpeg, local e sem rede.
- Sem imagens geradas por IA: diagramas, tipografia e a foto do autor publicada
  no repositório do curso (mesma conta do operador). Sem licença presumida para
  publicação; o repositório do curso não declara licença.
- Comparação com sistemas similares é **correlação conceitual datada**, não
  benchmark: nenhum concorrente foi executado nas mesmas tarefas.
- Nada é publicado; a revisão humana do autor é condição de entrega.

## Critérios de aceitação

| ID | Critério | Teste |
|---|---|---|
| C1 | Toda cena tem kicker, título, função didática e narração; nenhuma cena fica sem visual | `test_c1_cenas_completas` |
| C2 | Abertura e encerramento nomeiam os três pontos do roadmap; a síntese final os repete | `test_c2_roadmap_coerente` |
| C3 | Nenhuma alegação numérica fora do ledger `claims.json` (fonte, valor e data) | `test_c3_claims_com_fonte` |
| C4 | Não há sobre-promessa: proibidas expressões de superioridade medida, validação externa, Qualis/aceite garantidos e substituição do professor | `test_c4_sem_overclaim` |
| C5 | Cobertura obrigatória: autor, orquestração (ciclo, Blackboard, roteador, memória/confiança), funcionalidades, limitações, comparação com ≥4 sistemas datados e professor pesquisador/mediador | `test_c5_cobertura` |
| C6 | Legendas: no máximo duas linhas, ≤17 caracteres por segundo e com áudio correspondente; duração total coerente com a soma das cenas | `test_c6_legendas_e_duracao` |
| C7 | Vídeo final: 1920×1080, 30 fps, H.264 + AAC, duração igual à timeline (±0,3 s), loudness integrado entre −20 e −12 LUFS, sem frames pretos, com faixa de legenda e capítulos | `test_c7_video_final` |
| C8 | Reprodutibilidade do processo: manifesto com SHA-256 de roteiro, código, áudios e saída; nenhuma publicação | `test_c8_manifesto_e_nao_publicacao` |

## Método

1. RED: testes C1–C6 antes de gerar mídia.
2. Roteiro + ledger + renderizador + narração (Piper) + montagem.
3. QC técnico com `scripts/video_qa.py` e contato de frames.
4. Revisão humana pendente: contenido, estética, voz e direitos.

## Limites declarados

- Métricas técnicas não provam sincronia perfeita, inteligibilidade, qualidade
  editorial nem adequação didática.
- A foto e os textos do curso são do operador; a licença de redistribuição não foi
  verificada e a publicação não está autorizada.
- Números citados são datados e podem divergir do checkout futuro.
