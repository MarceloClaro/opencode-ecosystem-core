# Prompts de orquestração — R1431

Cole no Claude Code ou no OpenCode, aberto na raiz do `opencode-ecosystem-core`.
O primário executa e os subagentes só leem e opinam, como manda o
`CLAUDE.md`: os perfis passam pelo lifecycle e nada é delegado fora do primário.

---

## Prompt 1 — Aplicar o pacote (implementação SDD/TDD)

```
Aplique o pacote SPEC-935-R1431 que está em <CAMINHO_DO_PACOTE>, seguindo o
LEIA-ME dele e o CLAUDE.md deste repositório.

1. Leia o PROGRESS.md (Estado atual), a spec
   <CAMINHO_DO_PACOTE>/arquivos/fase1/specs/SPEC-935-R1431-ciclo-aprendizagem-autonoma.md
   e o LEIA-ME do pacote.
2. Crie a branch r1431-ciclo-aprendizagem.
3. Rode `bash <CAMINHO_DO_PACOTE>/aplicar.sh . fase1`. Confirme que o RED é
   funcional: 21 falhas por AssertionError e recibo tdd-history aceito. Se o
   recibo não for aceito, pare e mostre o motivo.
4. Rode `bash <CAMINHO_DO_PACOTE>/aplicar.sh . fase2`. Os critérios C1–C10
   devem passar.
5. Rode `bash <CAMINHO_DO_PACOTE>/aplicar.sh . fase3`. Os 21 testes devem
   passar e o GREEN deve ser aceito.
6. Valide os três perfis novos pelo primário
   (MarceloClaroOrchestrator.agent_profile_action / ecosystem_agent_profile)
   antes de qualquer delegação a eles.
7. Delegue ao subagente `learning-auditor` uma revisão de
   learning/gate.py, learning/hooks.py e learning/ledger.py procurando
   fail-open, vazamento entre splits e contorno dos hooks. Corrija somente
   achados com evidência, cada um com teste RED antes.
8. Rode `python3 -m marceloclaro.cli doctor` e a suíte de testes que a
   mudança afeta. Não declare a suíte completa aprovada sem executá-la.
9. Rode `bash <CAMINHO_DO_PACOTE>/aplicar.sh . ciclo` (simulação) e, se
   estiver correto, com --execute.
10. Faça um commit escopado só com os arquivos listados em
    <CAMINHO_DO_PACOTE>/MANIFEST.sha256, mais opencode.json, os documentos
    reconciliados e evolution/cycles.json. Não faça push.

Ao final, mostre: recibos RED/GREEN, a saída de `python3 -m learning demo`,
os achados do auditor e o que ficou pendente.
```

---

## Prompt 2 — Operar o ciclo de aprendizagem (uso contínuo)

```
Use a skill ciclo-aprendizagem (R1431).

1. `python3 -m learning status`. Se a cadeia ou a trava forem inválidas, pare.
2. `python3 -m learning consolidar --escopo <categoria>` (simulação). Entregue
   o JSON ao subagente `learning-curator` e grave só as lições que ele
   recomendar, com `propor ... --execute`.
3. Para cada candidata: `python3 -m learning avaliar <id>` (só dev). Se o dev
   passar, rode `avaliar <id> --execute` uma única vez.
4. Entregue o resultado ao `learning-evaluator` (dossiê) e ao
   `learning-auditor` (reward hacking, vazamento, escopo).
5. Para `benchmark_supported`, me mostre o dossiê e espere minha decisão. Não
   rode `ativar`: a ativação é minha.
6. Depois de qualquer mudança de modelo ou executor, rode
   `reavaliar <id> --execute` nas lições ativas.

Relate: decisão por lição, p-valores, orçamento de heldout restante e o que
não foi demonstrado.
```

---

## Divisão de papéis

| Papel | Quem | Pode | Não pode |
|---|---|---|---|
| Primário | MarceloClaro | rodar a CLI, gravar com `--execute`, delegar | ativar lição sem humano |
| Curador | `learning-curator` | ler e recomendar texto e escopo | gravar, avaliar, ativar |
| Avaliador | `learning-evaluator` | ler a saída do gate, rodar o pytest R1431 | ativar, aposentar |
| Auditor | `learning-auditor` | revisar adversarialmente com evidência | editar arquivos |
| Operador | você | `ativar --aprovador`, `aposentar`, mudar a suíte (R1432) | — |
