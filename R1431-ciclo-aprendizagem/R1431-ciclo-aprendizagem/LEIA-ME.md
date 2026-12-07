# Pacote SPEC-935-R1431 — Ciclo de aprendizagem autônoma

Pacote para o `opencode-ecosystem-core`, preparado sobre o commit
`f1d4f216` (03/12/2026). Ele fecha o ciclo **refletir → aprender**: falhas
recorrentes viram lições candidatas, cada lição é testada contra um conjunto
congelado de tarefas que o otimizador não vê, e só um humano ativa o que
passou. Uma regressão posterior aposenta a lição.

## 1. O que o pacote resolve

| Já existia no Core | Faltava | O pacote entrega |
|---|---|---|
| Episódios de reflexão (`MetacognitiveLoop`) | unidade de lição | `learning/ledger.py`: lição com id por conteúdo, livro-razão com cadeia de hash |
| Harness com tarefas reservadas (R1105) | critério de promoção | `learning/gate.py`: comparação pareada, teste do sinal, dev antes do heldout, orçamento |
| Gate MCI (R1050) | ligação com o ciclo | claim da lição avaliado pela MCI; `truth_claim` sempre falso |
| Hooks R653 | proteção do conjunto de teste | `learning/hooks.py` + guarda shell da trava |
| — | reversão | `recheck`: regressão aposenta a lição |

**Definição operacional (spec, seção "Definição operacional"):** o sistema
aprende quando uma lição, acrescentada ao conjunto ativo, melhora o desempenho
pareado em tarefas que não foram usadas para escolhê-la, sem regressão de alto
risco, e um humano aprova.

## 2. Conteúdo

```
R1431-ciclo-aprendizagem/
├── LEIA-ME.md                ← este arquivo
├── aplicar.sh                ← aplicação por fases (checar, fase1, fase2, fase3, ciclo, tudo)
├── MANIFEST.sha256           ← hash de cada arquivo que entra no repositório
├── arquivos/
│   ├── fase1/  (SDD + RED)   specs R1431–R1434, testes, suíte dev, trava do heldout, 3 agentes
│   ├── fase2/  (implementação) learning/, guarda da suíte, script de ciclo
│   └── fase3/  (fechamento)  skill e documentação
├── integracao/               hooks do Claude Code, exemplo do motor R653, pre-commit
└── prompts/orquestracao.md   prompts para o primário e divisão de papéis dos subagentes
```

| Peça | Arquivo | Papel |
|---|---|---|
| **Spec (SDD)** | `specs/SPEC-935-R1431-ciclo-aprendizagem-autonoma.md` | 11 critérios com `evidence_contract` |
| **Testes (TDD)** | `tests/test_r1431_learning_loop_criteria.py` | 21 testes; RED funcional por asserção |
| **Specs de continuação** | `R1432`, `R1433`, `R1434` (`proposed`) | suíte ampliada, forja de habilidades, calibração |
| **Harness** | `benchmarks/learning_dev_tasks.json`, `benchmarks/autonomy_suite.lock` | 14 tarefas dev sem vazamento; trava do heldout (13 tarefas) |
| **Núcleo** | `learning/{ledger,consolidator,gate,adapters,hooks,cli}.py` | ciclo completo, stdlib apenas |
| **Hooks** | `learning/hooks.py`, `.opencode/hooks/learning_suite_guard.sh` | bloqueia a edição da suíte, da trava e do livro-razão |
| **Skill** | `.opencode/skills/ciclo-aprendizagem/SKILL.md` | procedimento e proibições |
| **Agentes (subagentes)** | `learning-curator`, `learning-evaluator`, `learning-auditor` | perfis `managed-v1`, `parent: marceloclaro`, sem edição |
| **Docs** | `docs/CICLO_APRENDIZAGEM_R1431.md` | operação, limites e continuação |
| **Ciclo** | `scripts/r1431_registrar_ciclo.py` | registro no `EvolutionRegistry` com cópia e verificação de perda |

## 3. Pré-requisitos

- Checkout do Core com `benchmarks/autonomy_tasks.json` **sem alteração
  local**. A trava confere o hash
  `b38cb68e…39ab1`; o `aplicar.sh checar` recusa se não bater.
- Python do Core (`.venv` é usado automaticamente quando existe) com
  `requirements.txt` instalado. `marceloclaro.cli` importa `whoosh`.
- Árvore de trabalho limpa nos caminhos do pacote. O script nunca sobrescreve
  arquivo diferente.

## 4. Execução (SDD → RED → GREEN)

```bash
cd ~/opencode-ecosystem-core
git switch -c r1431-ciclo-aprendizagem
unzip ~/Downloads/R1431-ciclo-aprendizagem.zip -d /tmp/

bash /tmp/R1431-ciclo-aprendizagem/aplicar.sh . checar
bash /tmp/R1431-ciclo-aprendizagem/aplicar.sh . fase1   # opencode.json + docs; 21 falhas; recibo RED aceito
bash /tmp/R1431-ciclo-aprendizagem/aplicar.sh . fase2   # C1–C10 verdes; C11 aguarda fase3
bash /tmp/R1431-ciclo-aprendizagem/aplicar.sh . fase3   # 21 verdes + recibo GREEN verificado
bash /tmp/R1431-ciclo-aprendizagem/aplicar.sh . ciclo            # simula o registro
bash /tmp/R1431-ciclo-aprendizagem/aplicar.sh . ciclo --execute  # grava o ciclo (R1436 no checkout atual)
```

A ordem importa. O recibo RED da R839 só é aceito se os testes falharem **por
asserção** antes de a implementação existir. Por isso os testes importam
`learning` dentro de cada teste, e não no topo do arquivo.

Na fase 1, o script também regenera o `opencode.json` (`python3 -m
integrations.opencode_cli`, de 341 para 344 agentes) e reconcilia as contagens
dos documentos. Isso precisa acontecer **antes** do RED: o `opencode.json` entra
no manifesto do recibo, e mudá-lo entre RED e GREEN desfaz o pareamento. As
duas etapas **precisam rodar na sua máquina**, porque o `opencode.json` contém
caminhos absolutos do seu `$HOME`. Por isso o pacote não traz esses arquivos
prontos.

## 5. Hooks (passo manual)

1. **Claude Code:** mescle `integracao/claude-settings-hooks.json` no
   `.claude/settings.json` (chave `hooks`).
2. **Motor do Core:** onde o PreToolUse é montado, use
   `default_matchers() + learning.hooks.matchers()`; veja
   `integracao/core_hooks_exemplo.py`.
3. **pre-commit:** copie `integracao/pre-commit-exemplo.sh` para
   `.git/hooks/pre-commit` ou chame a guarda no CI.

## 6. Commit escopado

Seguindo o `CLAUDE.md`, inclua só os arquivos do ciclo:

```bash
git add specs/SPEC-935-R143{1,2,3,4}-*.md tests/test_r1431_learning_loop_criteria.py \
  benchmarks/learning_dev_tasks.json benchmarks/autonomy_suite.lock learning/ \
  .opencode/hooks/learning_suite_guard.sh scripts/r1431_registrar_ciclo.py \
  agents/catalog/learning-{curator,evaluator,auditor}.md .opencode/skills/ciclo-aprendizagem/ \
  docs/CICLO_APRENDIZAGEM_R1431.md opencode.json evolution/cycles.json
git add -p README.md MANUAL.md ARCHITECTURE.md CLAUDE.md PROGRESS.md installer/   # só as contagens
git commit -m "feat(learning): ciclo de aprendizagem autônoma com gate pareado (SPEC-935-R1431)"
```

## 7. Uso depois de instalado

```bash
python3 -m learning status
python3 -m learning demo                                        # mecanismo, sem LLM
python3 -m learning propor --texto "..." --escopo safe_abstention --execute
python3 -m learning consolidar --escopo evidence_support        # lê o MetaBus; simula
python3 -m learning avaliar les-XXXXXXXXXXXXXXXX                # só dev
python3 -m learning avaliar les-XXXXXXXXXXXXXXXX --execute      # dev + heldout (gasta orçamento)
python3 -m learning ativar les-XXXXXXXXXXXXXXXX --aprovador "Marcelo" --execute
python3 -m learning reavaliar les-XXXXXXXXXXXXXXXX --execute
```

`avaliar` usa o executor real (`EcosystemRunAdapter`, R1106) com as lições
num bloco de orientações rotulado. Cada avaliação completa faz até 54
chamadas ao coordenador.

## 8. O que esperar (e o que não esperar)

- A `demo` deve terminar em **`inconclusive`**: dev passa (6 vitórias,
  p ≈ 0,016), heldout não (3 vitórias, p = 0,125). Esse é o comportamento
  correto, não uma falha. Treze tarefas reservadas não sustentam uma promoção.
- Por isso a **R1432 é o próximo passo de maior valor**: chegar a ≥ 100
  tarefas reservadas, incluindo reproduções de meta-análise e detecção de
  erros plantados, que é onde está a pesquisa científica de verdade.
- `BENCHMARK_SUPPORTED` não é `VERIFIED`. Nenhuma peça do pacote altera pesos,
  `confidence_ledger` ou o estado epistêmico de claims científicos.

## 9. Verificação feita antes da entrega

Num clone limpo do commit `f1d4f216`, com `aplicar.sh . tudo`:

- **RED aceito** pelo `tdd-history` (21 falhas, todas `AssertionError`);
- **GREEN verificado** (`verified: true`, par RED/GREEN, sem `reason_codes`);
- 21/21 testes R1431 passando, `demo` em `inconclusive` como esperado, guarda
  da suíte OK;
- 64 arquivos de teste relacionados (specs, catálogo, hooks, skills, SDD):
  **nenhuma falha nova** em relação ao mesmo commit sem o pacote. As falhas
  que já existiam continuam iguais nos dois lados (por exemplo,
  `test_sdd_tdd::test_spec_registry_loads_formal_specs`, causada pelo
  `test_file` com lista na SPEC-1052, e quatro testes de
  `test_r448_sdd_contracts`);
- `scripts/r1431_registrar_ciclo.py --execute` testado numa cópia do
  `cycles.json`: 1019 → 1020 ciclos, histórico intacto.

Isto é verificação local de engenharia, não auditoria externa.
