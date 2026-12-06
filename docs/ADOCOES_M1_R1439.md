# Adoções da comparação com o M1 (R1439)

Cinco práticas vistas no M1 (Jorge Yuri dos Santos Correa; estudo de caso
doi:10.5281/zenodo.23891979 e auditoria doi:10.5281/zenodo.24785071), adaptadas ao Core em
04/12/2026. Nenhum código do M1 foi copiado nem executado: as adoções são implementação própria.
O repositório do M1 (<https://github.com/JorgeYuriDj/pesquisa-automatizada-m1>) é público e traz o
código da primeira versão sob Apache-2.0; o código da arquitetura reduzida descrita na auditoria
permanece privado, segundo o README da auditoria (conferido em 05/12/2026). Reutilizar código do
M1 exigiria atribuição. Isto é implementação local, com testes; não é validação externa nem
revisão por pares.

> **Correção (05/12/2026):** a versão anterior desta nota dizia que o código do M1 "não é
> público". Estava impreciso, e a justificativa foi trocada pela acima.

## 1. Guardião cego para a replicação L3

O BCG de R1054 continua sendo **replicação com a referência visível**: prova que a conta fecha,
não que ninguém ajustou o código ao gabarito. O resultado agora declara `blinding:
reference_visible`.

Para uma replicação realmente cega, **uma pessoa** escolhe a referência e a guarda. Em um terminal
dela, na raiz do projeto:

```bash
.venv/bin/python -m scientific_lab.blind_guardian selar <nome> METRICA=TOLERANCIA [...]
.venv/bin/python -m scientific_lab.blind_guardian julgar <nome> resultado.json
# ou, para a conferência por terceiros, no mesmo ato (o selo é consumido: não há segunda chance):
.venv/bin/python -m scientific_lab.blind_guardian julgar <nome> resultado.json --revelar
```

- `selar` pergunta cada referência e uma senha, sem ecoar. Guarda `reports/guardian/<nome>/
  contract.json` no repositório (métricas, tolerâncias, data e um compromisso SHA-256) e o valor
  cifrado em `~/.local/state/opencode-ecosystem-core/guardian/`, fora do repositório, com permissão
  `0600`. Outra pasta pode ser dada com `--custodia`; dentro do repositório é recusado.
- `julgar` abre a referência com a senha, compara uma vez e grava `verdict.json` com `pass`/`fail`
  por métrica, sem a referência nem a diferença. Com `--revelar`, no mesmo ato do julgamento, a
  referência e o *nonce* são **impressos no terminal**, não gravados no repositório; qualquer pessoa
  confere que são os mesmos do compromisso fixado antes: `sha256(json.dumps(segredo,
  sort_keys=True))` tem de ser igual ao `secret_sha256` do `contract.json`.

Regras: recusa referência que já apareça em arquivo do repositório (o BCG é recusado), contrato
alterado depois de selado, compromisso do segredo trocado, tolerância negativa, senha curta,
resultado com métricas erradas e segundo julgamento do mesmo contrato. O selo consumido vira
`<nome>.judged`, e um recibo append-only fora do repositório (`<nome>.judgments.jsonl`) mais o
`verdict.json` recusam um selo restaurado. De dois julgamentos concorrentes só um segue: o selo é
reivindicado por renomeação atômica (`<nome>.judging`) antes de qualquer gravação, e se o processo
morrer depois disso o selo fica assim, sem poder ser reutilizado. Resultado errado é `fail`, com
código de saída 1;
entrada inválida não gasta o julgamento.

**Limites.** Impede ajustar o código ao gabarito depois de vê-lo. Não impede que um modelo de
linguagem já conheça o valor pelo treinamento, nem uma senha fraca de cair por tentativa e erro.
Valores com menos de oito dígitos significativos não são procurados no repositório, porque
apareceriam em qualquer texto; a checagem de referência visível não é exaustiva. A custódia é da
mesma conta do repositório: o recibo e o veredito bloqueiam rejulgamento acidental, não um processo
com acesso à conta, que pode editar os três. `--revelar` deixa a referência no histórico do
terminal; não redirecione essa saída para arquivo. O compromisso SHA-256 prova que a referência não
mudou; não prova que ela é verdadeira, e o veredito não é validação externa.

## 2. Números do README com fonte

Cada número marcado vem de `docs/fatos.json`, com `valor`, `fonte` (arquivo versionado) e método
(`campo`, caminho no JSON, ou `padrao`, expressão regular). No texto:

```markdown
<!-- fato:bcg.or:.9f -->0,474649896<!-- /fato -->
```

O mesmo comando que já sincroniza os inventários recalcula os fatos e reescreve os números:

```bash
.venv/bin/python scripts/reconcile_operational_docs.py --check   # falha se divergir
.venv/bin/python scripts/reconcile_operational_docs.py           # corrige texto e fatos.json
```

Número marcado sem entrada em `fatos.json` é erro. O primeiro passe corrigiu 4 valores: o README
dizia 584 nós, 776 arestas, 337 agentes e 54 skills, mas `reports/r1050/macro-network.json` traz
576, 768, 333 e 50. Também foi retirada a frase "22/22 checks estruturais", que confundia checks
avaliados com aprovados (hoje são 22 avaliados, 17 aprovados e 5 avisos).

Os demais números do README continuam manuais: a maioria é recibo datado de execução, sem fonte
legível por máquina no clone. Cada um deles pode virar fato quando a fonte for versionada.

## 3. Uma mutação por regra dos portões

```bash
.venv/bin/python scripts/gate_mutation.py <portao>   # ou todos os nomes abaixo
```

Portões: `publicacao`, `submissao`, `alegacoes`, `auditoria`, `registro`, `guardiao`, `entrega`.
Cada condição `if`, expressão condicional, `and`/`or` dentro de um teste e filtro de compreensão das
funções listadas é desligada sozinha, e os casos de `tests/test_r1439_gate_rules.py` são reexecutados. Regra que ninguém nota é listada e faz o comando falhar. Entra na suíte por
`tests/test_r1439_adocoes.py`.

Na primeira medição, o portão de publicação tinha **25 das 36 condições sem nenhum caso de teste**.
Hoje os casos cobrem as 226 regras encontradas nos sete portões: 215 protegidas e 11 declaradas
redundantes. Uma regra que aparentava ser redundante (`record_audited: self.state_path`) foi
removida do código: o `except OSError` já cobre caminho vazio ou inválido, então a guarda não tinha
efeito próprio. O `skipped` passou a contar como proteção perdida: um mutante que faz o caso
desaparecer não pode passar por verde.

Cada redundância declarada tem uma base verificável:

| Regra | Por que desligá-la não muda o resultado |
|---|---|
| `_load: not path.exists()` | a leitura seguinte lança `OSError`, capturado pelo mesmo `except` que devolve `{}` |
| `_number: not math.isfinite(value)` | `low <= value <= high` é falso para NaN e infinito |
| `_evidence: not items` | o laço sobre lista vazia devolve `[]` |
| `_strict_contract_targets_for_spec: hash inválido` | o contrato canônico recalculado não bate com o SHA-256 registrado |
| `_strict_contract_targets_for_spec: test_file nulo` | sem arquivo canônico, todo alvo é inválido e o contrato canônico falha |
| `_strict_contract_targets_for_spec: alvo nulo` | o alvo nulo diverge do alvo original e o contrato canônico falha |
| `_strict_contract_targets_for_spec: alvo não canônico` | o contrato canônico recalculado deixa de bater com o SHA-256 |
| `_validate_criterion_runtime_evidence: test_file nulo` | só é alcançável se o contrato estrito já falhou, e ele retorna antes |
| `_validate_criterion_runtime_evidence: sem critérios` | sem critérios, o contrato estrito retorna `None` antes |
| `_validate_criterion_runtime_evidence: sem registros` | os alvos validados são não vazios, logo a lista de registros também é |
| `_record_has_passing_runtime_outcome: contagem negativa` | as comparações `>= 1` e `== 0` rejeitam qualquer contagem negativa |

Isso mede a proteção daquelas regras, não a correção do portão inteiro, nem a semântica: a mutação
desliga condições da AST, não reescreve o algoritmo. Também não cobre as condições fora das funções
listadas. **Não são mutados** predicados devolvidos ou atribuídos diretamente (`return a > b`,
`ok = not r`), `or` fora de teste e chamadas como `all()` e `any()`. O motor passou a recusar casos
que leem a chave da mutação (`MUTANT`, que mataria qualquer mutante), função do portão que não existe
no módulo e portão sem nenhuma regra; um caso que esconda a chave (por exemplo, montando o nome em
partes) ainda pode contornar a primeira recusa, porque o teste roda no mesmo processo. A mutação
mostra regra sem caso, não prova que o caso presta. A CI do GitHub não executou: a conta está
bloqueada por cobrança.

## 4. DOI no Zenodo — preparado, não publicado

`CITATION.cff` já traz o ORCID do autor e valida contra o esquema oficial `citation-file-format`
1.2.0. **Não criamos `.zenodo.json`**: o FAQ do Zenodo diz que, se ele existir, só os metadados
dele valem.

Passos do autor, nenhum executado aqui:

1. Retirar do repositório o que não pode ser publicado e conferir o pacote da release.
2. Em <https://zenodo.org/account/settings/github/>, ligar o repositório (só funciona público).
3. Criar uma release no GitHub. O Zenodo arquiva o pacote de código e emite o DOI.
4. Preencher `doi` no `CITATION.cff` com o DOI da versão e citar o DOI-conceito (todas as versões).

O Zenodo arquiva o `.zip` que o GitHub gera para a release. A pasta `artigos/AIRAM VERA-SISTEMA*`
está marcada `export-ignore` para ficar de fora do pacote gerado por `git archive` (o teste confere
isso num repositório temporário). **Não foi verificado** que o pacote que o Zenodo recebe honre a
marca: conferir a lista de arquivos dele é do autor, antes de depositar. A marca não remove nada do
repositório nem do histórico e não substitui a retirada de dados pessoais já publicados.

## 5. Intervenções humanas por ciclo

```bash
.venv/bin/python -m evolution.interventions [--por-ciclo]
```

Conta mensagens da pessoa e respostas dela à ferramenta de pergunta, na sessão principal do
OpenCode que registrou o ciclo, desde o ciclo anterior da mesma sessão. Lê o banco do OpenCode
sem escrita e sem extrair o texto das conversas. Ciclos com mais de uma sessão possível ficam
`null`, não estimados.

Medição de 04/12/2026 nesta máquina (critério `r1439-v1`): o banco de sessões começa em 11/11/2026. Dos 1021
ciclos do registro, 1019 têm data e **835 são anteriores ao banco**; só 184 são mensuráveis. Desses,
161 têm uma única sessão de origem (23 ficam `null`), com mediana de 2 intervenções por ciclo e
média de 2,6; medianas semanais de 1, 2, 2 e 2. O relatório passou a declarar essa cobertura
(`ciclos_no_arquivo`, `anteriores_ao_banco`) para que 184 não seja lido como o histórico inteiro.

O identificador do ciclo é delimitado dos dois lados (`R1` não casa com `R10` nem com `XR1`), e a
resposta à ferramenta de pergunta conta pelo horário em que foi respondida (o banco o guarda em
`time.completed`), não pelo da criação da mensagem do assistente. É o critério `r1441-v2`, motivado
pela auditoria cruzada do R1441. Na comparação de 05/12/2026 o efeito foi pequeno: com 186 ciclos
mensuráveis (dois a mais que na medição de 04/12, registrados depois dela), 2 de 186 ciclos mudaram em uma
intervenção (R1274 de 18 para 17, R1278 de 2 para 3),
a atribuição de nenhum mudou, e a mediana (2) e a média (2,62) ficaram iguais. Um ciclo sem sessão
única não atualiza a janela da sessão; o próximo ciclo atribuído conta desde o último atribuído,
o que pode somar mais de um ciclo. Não é taxa de sucesso nem prova de que o Core reduz trabalho:
sessões do Claude Code e do Codex não estão nesse banco, e só se comparam medições com o mesmo
critério.

## Revisão de segurança (12 achados)

| # | Achado | Destino |
|---|---|---|
| 1 | A custódia usa senha da mesma pessoa, não um terceiro humano | limite aceito e declarado acima |
| 2 | Rejulgar restaurando o `.sealed` | corrigido: veredito + recibo append-only + `.judged` recusam |
| 3 | `--revelar` gravava a referência em claro no `verdict.json` | corrigido: revelação só na resposta ao terminal |
| 4 | O selo era criado com a permissão do `umask` | corrigido: `O_EXCL` + `0600` no selo e no recibo |
| 5 | O juiz não conferia `contract["secret_sha256"]` | corrigido: confere o compromisso do segredo |
| 6 | Tolerância negativa era aceita | corrigido: `selar` e `julgar` exigem tolerância `>= 0` |
| 7 | A mutação mede condições da AST, não semântica | limite aceito e declarado na seção 3 |
| 8 | O portão de mutação contava caso pulado como verde | corrigido: `skipped` reprova o mutante |
| 9 | `record_audited: self.state_path` era declarada redundante sem base | corrigido: guarda removida do código |
| 10 | As demais redundâncias não traziam base | corrigido: tabela de justificativa na seção 3 |
| 11 | A busca de intervenções confundia `R1` com `R10` | corrigido: GLOB delimita o identificador |
| 12 | A cobertura de 184 ciclos era apresentada como o histórico inteiro | corrigido: relatório declara 835 anteriores ao banco |

Achados rejeitados: nenhum. O que não foi corrigido por decisão está na coluna de limite, não
como se estivesse resolvido.

## Auditoria cruzada (R1441)

Depois da ligação dos gates ao orquestrador, as cinco adoções e a ligação foram revisadas por três
execuções de IA em leitura estática: duas do Codex e uma do Claude (o mesmo fornecedor de quem escreveu o
código). O Antigravity estava indisponível. **Isto não é validação externa nem L4**: o gate do R1054 só
confere o hash de um manuscrito e o campo `independent=true`, e nada foi anexado a ele.

- 23 achados distintos dos revisores e 2 meus (F1, F2). Todos os 23 se reproduziram **por execução** no
  código antigo antes de qualquer correção; o revisor cruzado confirmou só 11 dos 14 do Codex (a entrega
  do `codex_b` chegou truncada).
- Desfecho dos 25: 18 corrigidos, 3 mitigados e 4 mantidos como limite. Entre os limites: a contagem de checks
  vem do próprio README, o recibo da alegação de cegamento é opcional e a mutação não instrumenta predicados
  devolvidos ou atribuídos diretamente.
- Correções nos módulos do R1439: o guardião passou a reivindicar o selo por renomeação atômica; a conciliação de
  fatos recusa marcador partido, fonte fora da raiz, valor que não é número e estilo de formatação fora de uma
  lista fechada; o motor de mutação recusa caso que lê `MUTANT`, função ausente e portão sem regra; o critério
  das intervenções mudou para `r1441-v2`.
- Prova das correções: 31 dos 40 testes de regressão falham no código antigo e passam no corrigido (9 são
  controles que passam nos dois); a medição antes/depois do gate no orquestrador, com o mesmo harness,
  manteve o aceite pré-registrado.
- Tudo, com a tabela de achados, os comandos e o que um auditor humano ainda precisa fazer, está em
  [`reports/r1441/auditoria/RELATORIO.md`](../reports/r1441/auditoria/RELATORIO.md).

## Evidência e limites desta rodada

- RED observado com os testes originais e a implementação fora da árvore: 18 falhas em 4,81 s
  (artefatos em `.mci_state/tdd-history/runs/tdd-038732e1e097402eb2b4d304801b76cb`). GREEN
  observado depois da implementação, com os mesmos testes. O par formal não foi emitido porque o
  ledger do histórico TDD está quebrado por defeito anterior (ver abaixo). Os casos de
  endurecimento acrescentados na revisão são regressões: não têm par RED/GREEN próprio.
- Testes na rodada R1439: `tests/test_r1439_gate_rules.py` (167) e `tests/test_r1439_adocoes.py` (14).
  A auditoria do R1441 acrescentou um teste ao segundo (hoje 15) e criou `tests/test_r1441_gate_rules.py`
  (155), `tests/test_r1441_gates_no_orquestrador.py` (90) e `tests/test_r1441_auditoria.py` (40, regressões
  das correções).
- Mutação completa dos sete portões depois da revisão: 226 regras, 0 sem proteção.
- Guardião exercitado de ponta a ponta em pseudo-terminal, com referência de mentira: senha errada
  recusada, julgamento emitido e nenhum arquivo com o valor em claro.
- Nenhum contrato cego real foi selado: isso depende de uma referência guardada por uma pessoa.
- Nada foi publicado, enviado ao GitHub ou submetido a periódico.
- Defeito anterior a esta rodada: o histórico TDD (`.mci_state/tdd-history/ledger.jsonl`) referencia
  um artefato ausente no recibo `tdd-921b0a7c1ee04376a9f8df71649ab0fe` e por isso recusa recibos
  novos. Foi deixado intacto.
- Falhas anteriores a esta rodada: 5 testes em `tests/test_r448_sdd_contracts.py`.
