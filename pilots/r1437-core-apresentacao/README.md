# Vídeo — OpenCode Ecosystem Core (apresentação do autor, orquestração e professor pesquisador)

**Spec:** `specs/SPEC-935-R1437-video-apresentacao-core.md` · **Testes:**
`tests/test_r1437_video_apresentacao.py`

Vídeo didático em PT-BR sobre o Core, com a apresentação do autor **Marcelo Claro
Laranjeira**, a orquestração, as funcionalidades, as limitações, as correlações
conceituais com sistemas similares e a contribuição para o professor da educação
básica como **pesquisador e mediador** na era das IAs agênicas.

Base indicada pelo operador: `MarceloClaro/economia-de-tokens-curso`.

## Entregáveis (em `out/`, fora do Git)

| Arquivo | O que é |
|---|---|
| `core-apresentacao.mp4` | 1920×1080, 30 fps, H.264 + AAC, com faixa de legenda (mov_text, desligada por padrão) e capítulos por cena |
| `core-apresentacao.srt` | legenda externa em PT-BR (≤2 linhas, ≤17 CPS) |
| `capitulos.ffmeta` | capítulos por cena |
| `timeline.json` | início e duração de cada cena, derivados do áudio |
| `qa.json` e `contato.png` | QC técnico e contato de frames |
| `manifesto.json` | SHA-256 de roteiro, código e saída; `publicado=false`, `revisao_humana=pendente` |

## Fontes e evidência

- **Core:** `README.md`, `ARCHITECTURE.md`, `docs/ESTADO_ATUAL_CORE_R1430.md`,
  `marceloclaro/orchestrator.py`, `transformer/attention.py`, `trust/trust_engine.py`,
  `trust/behavioral_gate.py`, `reports/r1054/real-meta-benchmark.json`.
- **Curso-base:** leitura somente GET do repositório privado do próprio operador via
  `gh`, sem clonar a mídia (128 arquivos de texto). Foram usados o roteiro, os dados
  de `analise/` e a foto publicada do autor (`docs/img/autor.png`).
- **Sistemas similares:** documentação oficial de LangGraph, CrewAI, MetaGPT,
  Microsoft Agent Framework e o aviso de arquivamento do AutoGen, consultados em
  04/12/2026. A comparação é **conceitual**, sem benchmark.
- **Ledger:** `claims.json` traz cada afirmação com fonte, data e tipo de evidência,
  além da lista do que **não** foi medido.

## Método de produção

1. `audio.py` (venv do Core): narração sintética com Piper `faber-medium`, uma fala
   por linha; a duração de cada cena vem do áudio, o que garante a sincronia por
   construção.
2. `render.py`: cenas desenhadas em Pillow, com camadas que entram por fade/subida
   curta derivada do frame (sem Remotion e sem rede).
3. `build.py`: codificação por cena, concatenação, normalização de loudness
   (−16 LUFS alvo), legendas, capítulos, QC e manifesto.

## Limites (não são defeitos, são fronteiras)

- A narração é **sintética**; nenhuma voz humana foi clonada. O autor não gravou o
  áudio e ainda não revisou o conteúdo.
- Métricas técnicas (frames, loudness, duração) **não provam** inteligibilidade,
  sincronia perfeita, estética ou valor didático: exigem revisão humana.
- A foto e os textos do curso pertencem ao operador; o repositório do curso não
  declara licença e a redistribuição/publicação **não está autorizada** por este
  trabalho.
- Números citados são datados (03/12/2026 para o Core e o curso; 04/12/2026 para a
  documentação externa) e podem divergir de versões futuras.
- Nada aqui afirma eficácia pedagógica, aceite editorial, Qualis ou aprendizagem.

## Reproduzir

```bash
# 1. contratos (sem mídia)
.venv/bin/python -m pytest tests/test_r1437_video_apresentacao.py -q

# 2. narração (Piper local)
.venv/bin/python pilots/r1437-core-apresentacao/audio.py

# 3. renderização e montagem (venv com Pillow)
/tmp/opencode/render-core-venv/bin/python pilots/r1437-core-apresentacao/build.py

# 4. amostra de uma cena
/tmp/opencode/render-core-venv/bin/python pilots/r1437-core-apresentacao/build.py --cena S12
```

## Revisão humana pendente

- [ ] conteúdo e tom (o autor fala de si em terceira pessoa, por escolha didática);
- [ ] foto e identidade visual;
- [ ] voz, ritmo e legibilidade das legendas;
- [ ] direitos de publicação (foto, curso, marcas de terceiros citados);
- [ ] publicação somente após autorização explícita.
