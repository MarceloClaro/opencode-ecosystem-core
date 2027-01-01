# SPEC-935-R1518 — Gitreverse do ecossistema e primeiras melhorias

**Origem:** pedido do autor em 01/01/2027: aplicar ao próprio repositório uma engenharia reversa no
estilo gitreverse, com melhorias, e enviá-la ao Antigravity.

## Entregas

- Prompt do ecossistema: [`_reversa_sdd/PROMPT_GITREVERSE.md`](../_reversa_sdd/PROMPT_GITREVERSE.md)
- Especificação por unidade, no formato do agente `reversa-writer`
- Implementação das unidades U1 e U2
- Próximas unidades em [`_reversa_sdd/backlog.md`](../_reversa_sdd/backlog.md)

## Critérios de aceite

| Critério | Verificação |
|---|---|
| AC1 Notas de ideias sem sorteio, repetíveis e rotuladas como heurística | `tests/test_r1518_melhorias_gitreverse.py -k notas` |
| AC2 Ficha PIP só é anunciada quando o arquivo existe | `tests/test_r1518_melhorias_gitreverse.py -k ficha` |
| AC3 Testes existentes dos módulos alterados sem falha nova | `tests/test_r101_*`, `test_r102_*`, `test_r103_*`, `test_r105_*`, `test_educ_diretor.py` |

## Limite

As notas ficam repetíveis, não validadas. Elas medem tamanho de texto e número de conceitos e não
servem como evidência científica.
