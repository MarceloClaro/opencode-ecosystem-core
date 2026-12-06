---
spec_id: SPEC-935-R1441
title: Gates das adoções (fatos, cegamento, mutação) ligados à verificação do orquestrador, com medição antes e depois
component: marceloclaro.adoption_gates; marceloclaro.orchestrator.report_completion; benchmarks/r1441_gate_wiring
status: specified
test_file: tests
depends_on:
  - SPEC-935-R1439
  - SPEC-935-R828
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1441-1:
      - tests/test_r1441_gates_no_orquestrador.py::test_entrega_sem_declaracao_relevante_passa_sem_mudar_nada
      - tests/test_r1441_gates_no_orquestrador.py::test_gate_que_reprova_marca_falha_ensina_o_trust_engine_e_aplica_slashing
      - tests/test_r1441_gates_no_orquestrador.py::test_gate_nao_transforma_falha_em_sucesso
      - tests/test_r1441_gates_no_orquestrador.py::test_falha_do_proprio_gate_reprova_a_entrega_que_declarou_algo
      - tests/test_r1441_gates_no_orquestrador.py::test_gate_desligado_ignora_a_declaracao
      - tests/test_r1441_gates_no_orquestrador.py::test_artefato_fora_da_raiz_nao_reprova_mas_o_evento_diz_que_nao_foi_verificado
    R1441-2:
      - tests/test_r1441_gates_no_orquestrador.py::test_fatos_consistentes_aprovam
      - tests/test_r1441_gates_no_orquestrador.py::test_fatos_json_adulterado_reprova
      - tests/test_r1441_gates_no_orquestrador.py::test_numero_marcado_sem_fonte_reprova
      - tests/test_r1441_gates_no_orquestrador.py::test_agente_novo_em_opencode_json_sem_atualizar_os_guias_reprova
      - tests/test_r1441_gates_no_orquestrador.py::test_fatos_nao_escreve_nada_na_raiz
      - tests/test_r1441_gate_rules.py::test_adocoes_fact_paths_opencode_json_e_gatilho_porque_as_contagens_saem_dele
      - tests/test_r1441_gate_rules.py::test_adocoes_check_facts_roda_em_modo_isolado_com_prazo_e_limite_de_memoria
    R1441-3:
      - tests/test_r1441_gates_no_orquestrador.py::test_cegamento_com_veredito_que_confere_aprova
      - tests/test_r1441_gates_no_orquestrador.py::test_cegamento_contrato_alterado_depois_do_veredito_reprova
      - tests/test_r1441_gates_no_orquestrador.py::test_cegamento_com_recibo_que_declara_referencia_visivel_reprova
      - tests/test_r1441_gates_no_orquestrador.py::test_veredito_escrito_a_mao_passa_sem_custodia_e_reprova_com_ela
      - tests/test_r1441_gate_rules.py::test_adocoes_blinded_contrato_alterado_depois_do_veredito
    R1441-4:
      - tests/test_r1441_gates_no_orquestrador.py::test_mutacao_roda_so_o_portao_que_a_entrega_tocou
      - tests/test_r1441_gates_no_orquestrador.py::test_mutacao_real_reprova_regra_nova_sem_caso
      - tests/test_r1441_gates_no_orquestrador.py::test_saida_incoerente_do_motor_e_inconclusiva_e_reprova
      - tests/test_r1441_gates_no_orquestrador.py::test_orcamento_de_mutacao_configurado_no_orquestrador_chega_ao_gate
      - tests/test_r1441_gate_rules.py::test_adocoes_mutation_targets_sem_motor_e_com_alvo_declarado_e_erro
    R1441-5:
      - tests/test_r1441_gates_no_orquestrador.py::test_entrega_que_altera_o_instrumento_do_gate_perde_o_stake_sem_revisao_humana
      - tests/test_r1441_gates_no_orquestrador.py::test_revisao_humana_declarada_pelo_operador_libera_a_alteracao_do_instrumento
      - tests/test_r1441_gate_rules.py::test_adocoes_infrastructure_sem_revisao_reprova_e_diz_que_a_mutacao_nao_rodou
      - tests/test_r1441_gate_rules.py::test_adocoes_infrastructure_o_conjunto_cobre_o_gate_os_casos_e_a_regua
    R1441-6:
      - tests/test_r1441_gates_no_orquestrador.py::test_o_criterio_do_spec_e_o_do_harness
      - tests/test_r1441_gates_no_orquestrador.py::test_o_recibo_do_antes_segue_o_corpus_pre_registrado
---

# SPEC-935-R1441 — Gates das adoções no orquestrador

**Pedido (05/12/2026):** ligar ao orquestrador pelo menos um dos gates vindos do M1 (guardião,
mutação, fatos), provar com testes e medir antes e depois com o mesmo critério. Os três foram
ligados; a auditoria independente das cinco adoções é tratada no fim deste spec.

## Problema

Os três módulos das adoções (`blind_guardian`, `gate_mutation`, `reconcile_operational_docs` com
`fatos.json`) só rodam quando alguém os chama: o orquestrador não referencia nenhum (conferido por
busca em `marceloclaro/`, `trust/` e em todo o repositório em 05/12/2026). Uma entrega que quebra um
número do README, alega replicação cega sem guardião ou enfraquece um portão passa por
`report_completion` sem ser notada.

## Decisões de projeto

1. **Onde atua.** Em `MarceloClaroOrchestrator.report_completion`, logo depois do gate SDD e antes
   de publicar `task.complete`. Reprovar ali propaga a consequência real: `success=False` chega ao
   Trust Engine e à Token Economy (*slashing*), como já acontece com o gate SDD.
2. **O que verifica.** Só o que a entrega declara: `result["artifacts"]` (arquivos tocados) e
   `result["claims"]` (alegações estruturadas). Entrega sem declaração passa sem nenhuma mudança.
   **Limite:** o gate não descobre alteração não declarada.
3. **Três gates de conteúdo, cada um disparado por um motivo** (a auditoria cruzada acrescentou
   depois um quarto, de infraestrutura; ver "Endurecimento após a auditoria cruzada").
   - `fatos`: algum artefato é um guia reconciliado, `docs/fatos.json` ou uma fonte citada por ele.
     Usa `scripts.reconcile_operational_docs.synchronize` em modo de conferência.
   - `cegamento`: alguma alegação tem `type = "blinded_replication"`. Exige contrato e veredito do
     guardião, ligados pelo hash, com o resultado alegado igual ao do veredito, e recusa recibo que
     declare `reference_visible`.
   - `mutacao`: algum artefato é módulo de um portão de `scripts/gate_mutation.py` ou o arquivo de
     casos dele. Roda o motor **em subprocesso**, com *timeout*: ele troca `sys.meta_path` e roda
     `pytest.main`, então não pode rodar dentro do processo do orquestrador.
4. **Fail-closed.** Falha do próprio gate, *timeout* ou saída que não se entende reprova a entrega
   que declarou algo; não a deixa passar.
5. **Desligável e observável.** `adoption_gates_enabled = False` desliga. O veredito entra em
   `task.complete` como `adoption_gates`, só quando algum gate se aplicou.

## Critérios de aceitação executáveis

- `R1441-1` — **Ligação fail-closed e desligável.** O gate roda em `report_completion`, depois do
  gate SDD, e só quando a entrega ainda está em sucesso e declara `artifacts` ou `claims`. Entrega
  sem declaração relevante publica o mesmo evento de antes. Reprovar faz `task.complete` sair com
  falha, ensina `success=False` ao Trust Engine e aplica *slashing*; falha do próprio gate reprova a
  entrega que declarou algo e nunca transforma falha em sucesso. `adoption_gates_enabled = False`
  desliga. Artefato declarado fora da raiz não aciona gate, mas o evento registra que não foi
  verificado em vez de descartá-lo em silêncio.
- `R1441-2` — **Gate de fatos.** Tocar um guia reconciliado, `docs/fatos.json`, uma fonte citada por
  ele ou `opencode.json` (de onde saem as contagens) aciona a conferência por
  `scripts.reconcile_operational_docs`. Número diferente da fonte, fonte adulterada, número marcado
  sem fonte e guia desatualizado em relação ao catálogo reprovam; a conferência roda em subprocesso
  isolado, com prazo e limite de memória, e não escreve nada na raiz.
- `R1441-3` — **Gate de cegamento.** Uma alegação `blinded_replication` exige contrato e veredito do
  guardião ligados pelo hash do contrato, com o resultado alegado igual ao julgado; recibo que
  declara `reference_visible` reprova. Sem a pasta de custódia a autenticidade fica
  `nao_verificada` (um veredito escrito à mão passa, limite declarado); com a custódia informada, o
  recibo do julgamento tem de existir lá e coincidir com o veredito.
- `R1441-4` — **Gate de mutação em subprocesso.** Tocar o módulo de um portão aciona a mutação só
  daquele portão; tocar o arquivo de casos aciona todos. O motor roda em subprocesso, com prazo e
  orçamento total configuráveis. Regra sobrevivente, saída incoerente com o código de saída, motor
  ausente com alvo declarado e *timeout* reprovam a entrega por inconclusão.
- `R1441-5` — **Gate de infraestrutura.** Tocar o próprio gate, o motor de mutação, os casos do
  gate, a conciliação de fatos, `tests/conftest.py` ou `pytest.ini` reprova a entrega sem
  `adoption_gates_infra_review = True`, e a mutação não roda sobre uma árvore cuja régua foi
  alterada. O conjunto protegido cobre o gate, os casos e a régua. **Limite:** a revisão é uma
  declaração do operador, não uma prova, e o próprio orquestrador não é tratado como instrumento.
- `R1441-6` — **Medição antes e depois com o mesmo critério.** O texto do critério no spec é igual
  ao da constante `CRITERION` do harness, o recibo "antes" segue o corpus pré-registrado, e a
  comparação só vale com o mesmo SHA-256 de harness e de critério nos dois recibos.

## Critério de medição (pré-registrado, antes da ligação)

Este texto é a constante `CRITERION` de `benchmarks/r1441_gate_wiring/measure.py`; o SHA-256 dela e
o do arquivo entram nos dois recibos. Se um mudar entre "antes" e "depois", a comparação não vale.

> **Unidade:** uma entrega passada a `MarceloClaroOrchestrator.report_completion` (método real,
> orquestrador sem agentes carregados, como em `tests/test_r828_*`). Os grupos A, C e D rodam em modo
> SDD legado (`strict_sdd=False`) para isolar o efeito da camada nova; o grupo B roda no gate SDD.
> **Reprovada** se `task.complete` sai com `status=failed` **e** o Trust Engine recebe
> `success=False` **e** a Token Economy resolve com `success=False`. **Aceita** se
> `status=completed` e os dois recebem `True`.
> **Corpus fixo** (arquivos do commit `83fb45c6a87e5368e3fd2d48bc6481925edb6c55`):
> A = 11 falhas que só os gates das adoções detectam (4 desvios reais do README no R1439, fatos.json
> adulterado, número marcado sem fonte, 4 alegações de cegamento inválidas, 1 regra de portão sem
> caso de teste); B = 2 falhas que o gate SDD já reprova (controle); C = 8 entregas corretas; D = 3
> entregas sem declaração, subconjunto de C, para neutralidade.
> **Métricas:** M1 detecção em A = reprovadas/11; M2 falsos positivos em C = reprovadas/8; M3
> controle B = reprovadas/2; M4 neutralidade D = SHA-256 do `task.complete` igual antes e depois;
> M5 custo = mediana de `report_completion` por caso, 15 repetições (3 nos que rodam subprocesso).
> **Aceite da ligação:** M1 = 11/11 depois; M2 = 0/8; M3 = 2/2 antes e depois; M4 igual; M5 em D:
> mediana depois ≤ mediana antes + 5 ms.
> **Limites declarados:** as falhas foram injetadas por quem implementou os gates; corpus pequeno;
> orquestrador sem agentes carregados; uma máquina; sem validação externa.

O "antes" é medido **antes** de existir qualquer linha da ligação e fica versionado em
`reports/r1441/antes.json`. Para M1 o "antes" é zero por construção (os gates não estavam ligados);
as medidas que informam são M2, M3, M4 e M5.

## Auditoria independente das cinco adoções

O gate de L4 do Core (`scientific_lab/external_validation.py`, R1054) só **confere o arquivo** de um
verificador que se declara `independent=true`; ele não verifica a independência. O `maturity.py`
em elaboração por outra sessão lista `claude`, `codex` e `antigravity` entre os emissores próprios,
que não contam como externos. Portanto:

- uma revisão por executores do Core é **revisão cruzada entre fornecedores**, útil para achar
  defeitos, e não validação externa;
- este spec **não** anexa essa revisão como `external-validation.json` e **não** promove nenhum
  nível. A escada do README diz que um nível não promove o outro;
- o que se entrega para um auditor humano ou terceiro é o dossiê: achados, reproduções, comandos e
  hashes.

## Endurecimento após a auditoria cruzada

A revisão foi executada (workflow `r1441-auditoria-cruzada-3`: duas leituras do Codex e uma do
Claude, em leitura estática; o Antigravity não produziu saída útil). Os revisores apontaram 23
achados distintos e o autor acrescentou 2; todos os 23 se reproduziram por execução no código
anterior às correções. Desfecho dos 25: 18 corrigidos, 3 mitigados, 4 mantidos como limite. O
dossiê, com a tabela de achados, as reproduções e o roteiro para um auditor humano, está em
[`reports/r1441/auditoria/RELATORIO.md`](../reports/r1441/auditoria/RELATORIO.md).

Mudanças no projeto do gate, já refletidas nos critérios acima:

- **Quarto gate, de infraestrutura** (achados `claude/C1`, `claude/C2`): a entrega que toca o próprio
  gate, o motor de mutação, os casos do gate, a conciliação de fatos, `tests/conftest.py` ou
  `pytest.ini` é reprovada sem `adoption_gates_infra_review = True`, e a mutação não roda sobre uma
  árvore cuja régua foi alterada. É declaração do operador, não prova; o orquestrador em si não é
  instrumento (um arquivo grande tocado por muito trabalho legítimo).
- **`fora_da_raiz`** (achado `claude/C6`): artefato declarado fora da raiz deixou de ser descartado
  em silêncio; o veredito passa a listá-lo em `fora_da_raiz` e o evento diz que não foi verificado.
- **Fatos em subprocesso isolado** (achado do autor `F2`): `check_facts` roda `-I`, com
  `RLIMIT_AS` de 1 GiB e *timeout* de 30 s, para que um padrão hostil no catálogo não trave o
  processo do orquestrador.
- **Custódia e orçamento** (achados `codex_a/A5`, `claude/C5`): a conferência do recibo do guardião
  é opcional (`adoption_gates_custody`) e sem ela a autenticidade fica `nao_verificada`; a mutação
  ganhou orçamento total (`adoption_gates_mutation_budget`, padrão 900 s) além do prazo por portão.

Resultado da medição com o harness inalterado (mesmo SHA-256 de arquivo `643e169a8c70…` e de
critério nos recibos `reports/r1441/antes.json` e `reports/r1441/depois-pos-auditoria.json`): M1
0/11 → 11/11, M2 0/8 → 0/8, M3 2/2 → 2/2, M4 (eventos neutros) idêntico, M5 em D de 0,003 ms para
0,013 ms (aceite: até +5 ms). O aceite pré-registrado foi mantido. A mutação do gate das adoções dá
85 regras e 0 sem proteção (controle de vacuidade coerente), e a dos sete portões do R1439 segue em
226 regras e 0 sem proteção. Nada disto é validação externa nem promove nível da escada do README.

## Fora de escopo

- Descobrir alterações não declaradas pela entrega (exigiria comparar a árvore com uma base).
- Publicar, enviar ao GitHub ou emitir qualquer atestado de validação externa.
