# R1445 — atualização do README após a comparação com o M1

## Escopo e avaliação

O usuário pediu atualização do README, commit e pull. A seção delimitada por
`pos-m1-r1445:start/end` resume R1439–R1443 e diferencia avanço de engenharia/governança
de desempenho científico. Os números são snapshots dos recibos existentes, não novas medições.
O histórico TDD formal pendente no R1443, o limite A5 e a ausência de validação externa continuam
explícitos. Os 40 testes focais integram os 538 selecionados, não devem ser somados a eles.

## Verificação documental

- Spec: `specs/SPEC-935-R1445-readme-pos-m1.md`.
- Testes: `tests/test_r1445_readme_pos_m1.py`.
- RED observado antes da inclusão: cinco falhas pela ausência do bloco.
- GREEN observado depois da inclusão: cinco testes passando; normalização de whitespace permite
  quebras de linha editoriais sem relaxar o conteúdo exigido.
- A conferência do SpecVerifier encontrou zero critérios porque o título da seção não era o
  reconhecido pelo parser. Um teste adicional reproduziu a falha; o título foi corrigido para
  `Critérios de aceitação executáveis`. Resultado final: **seis testes R1445** e **16 testes**
  na regressão documental com o R1440, todos passando; Ruff sem apontamentos no teste novo.
  SpecVerifier: **3/3 critérios em `criteria_only`**. Não se afirma aprovação do histórico formal
  de entrega de software por esse resultado documental.
- Revisão interna separada pelo gateway: `TSPEC-a1d0c4da`, `task-15d41ef8`, perfil existente
  `readme-contract-audit`, executor Codex CLI read-only, uma execução concluída.
  Parecer: **“conforme por leitura documental”**; números, escopos e limites conferem com os recibos.
  A sugestão de apontar também para `REVISAO.md` e explicitar que os focais integram os 538 foi
  incorporada. O revisor não executou testes nem auditou o commit/pull; não é validação externa.

## Preservação e Git

O README já tinha alterações de outra sessão. O commit R1445 usa a versão de HEAD mais somente
o novo bloco; essas alterações anteriores permanecem fora do commit. A spec R1444 de outra
sessão não foi alterada ou usada como autorização para recolher todos os arquivos pendentes.
O índice temporário também inclui apenas o ciclo R1445 do registro compartilhado.

Hooks foram desativados por invocação para impedir push automático. O commit documental é
`1473448fa248e84b073f8d02510b594f8ee3cffe`. O pull sem rebase foi executado em worktree separado,
produziu o merge `8c2f4a0eeca2a35ead8b9d8dd8810612a809c78c` e integrou o `origin/main` consultado
(`89f4612820b5cf9b0b86691ad49faf684a554e11`) sem conflitos. A promoção para `main` foi por
fast-forward, preservando ambos os históricos, 26 arquivos modificados, 165 arquivos não rastreados
e o conteúdo anteriormente preparado no índice. A conferência abortou uma preparação inicial
quando outra sessão reconciliou contagens no README; essas alterações foram reexaminadas e
preservadas, não incorporadas ao bloco próprio nem sobrescritas.

Depois da integração: **16 testes documentais passando**, Ruff sem apontamentos no teste novo e
doctor com 17 pass, cinco avisos e zero falhas estruturais. Isso não reexecuta a suíte global nem
certifica todo o código trazido pelo remoto. O recibo operacional está em `git-result.json`, os
testes em `recibos/pos-pull.*` e os logs completos em `/tmp/opencode/r1445-readme/`. A operação foi
registrada na memória metacognitiva; nenhum push foi realizado.
