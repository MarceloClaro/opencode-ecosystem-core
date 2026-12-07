# Descobertas — R1437 (vídeo de apresentação do Core)

Formato: observação, impacto e decisão. Nada aqui promove confiança por sucesso local.

## D1 — O repositório-base é privado e o acesso anônimo falha

- **Observação:** `GET /repos/MarceloClaro/economia-de-tokens-curso` retorna 404 sem
  autenticação; com `gh` na conta do operador, o mesmo GET retorna `private: true`.
- **Impacto:** a base só podia ser lida com a identidade do próprio operador; a mídia
  (≈ 1,1 GB) não precisava ser baixada para o roteiro.
- **Decisão:** somente GET via `gh`, sem clonar; 128 arquivos de texto (598 KB). O
  PAT do checkpoint automático não foi usado para isso.

## D2 — Referência de Nii escrita sem verificação

- **Observação:** uma primeira versão do roteiro citava `10.1016/0004-3702(86)90020-8`
  para Nii; o DOI retorna 404. O registro correto é `10.1609/aimag.v7i2.537`, que
  resolve no doi.org para o artigo 537 da AI Magazine (AAAI).
- **Impacto:** uma referência inventada teria entrado num vídeo sobre evidência.
- **Decisão:** corrigir roteiro e ledger; todos os demais identificadores citados
  foram verificados por HTTP 200 (arXiv 1706.03762, 0902.2206, 2303.11366,
  2305.15425 e o DOI de Ahia et al. 2023).

## D3 — Cartões com texto cortado

- **Observação:** a primeira versão do motor desenhava o texto antes de medir a
  altura do painel; nas grades de 8 cartões, a última linha ficava cortada.
- **Impacto:** defeito visual só visível na prévia, não nos testes estruturais.
- **Decisão:** medir os blocos antes de criar o painel e recalcular as linhas pela
  altura real; prévia regenerada e inspecionada. Teste de conteúdo não substitui
  inspeção visual.

## D4 — Sparse-checkout e artefatos locais mudam o resultado dos testes

- **Observação:** o repositório usa `core.sparseCheckout=true` em modo cone; um
  worktree herdou esse recorte e falhou em dezenas de testes que dependem de
  `projects/` e de `producao_cientifica/` (ignorado pelo Git).
- **Impacto:** um resultado negativo em checkout limpo não prova defeito.
- **Decisão:** declarar no documento de estado e no vídeo que parte da evidência é
  local; nenhuma falha foi tratada como defeito sem reexecução no ambiente real.

## D5 — Empacotamento npm do Claude Code deixa stub sem postinstall

- **Observação:** com `--ignore-scripts --offline`, o `claude` 2.1.336 falha com
  "claude native binary not installed"; o binário nativo vem de um pacote opcional
  por plataforma e do `postinstall`.
- **Impacto:** o instalador verificado do Core pode entregar um CLI inutilizável.
- **Decisão:** documentado em `docs/CLAUDE_CODE_CLI_CORE.md` e nos instaladores;
  a correção do instalador exige spec e testes próprios, fora desta rodada.

## D6 — Teste anti-overclaim com falso positivo por negação

- **Observação:** proibir a substring "substitui o professor" também proibia a frase
  "não substitui o professor", que é exatamente o limite desejado.
- **Impacto:** teste lexical simples reprova a formulação correta.
- **Decisão:** o teste passou a exigir negação explícita para esse predicado, em vez
  de proibir a substring.
