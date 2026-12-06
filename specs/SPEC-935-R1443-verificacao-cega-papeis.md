---
spec_id: SPEC-935-R1443
title: Verificação cega com separação de papéis selada e julgada por especialistas do Core, ligada ao gate e ao orquestrador
component: scientific_lab.blind_guardian; scientific_lab.blind_protocol; marceloclaro.adoption_gates; marceloclaro.orchestrator.report_completion
status: specified
test_file: tests/test_r1443_blind_protocol.py
depends_on:
  - SPEC-935-R1441
  - SPEC-935-R1439
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1443-1:
      - tests/test_r1443_blind_protocol.py::test_selar_com_selador_igual_ao_implementador_reprova
      - tests/test_r1443_blind_protocol.py::test_contrato_congela_os_papeis_no_hash
      - tests/test_r1443_blind_protocol.py::test_julgar_exige_juiz_distinto_do_selador_e_do_implementador
      - tests/test_r1443_blind_protocol.py::test_julgar_recusa_juiz_quando_o_contrato_nao_declarou_papeis
      - tests/test_r1443_blind_protocol.py::test_veredito_com_papeis_marca_revisao_interna_e_nao_validacao_externa
      - tests/test_r1443_blind_protocol.py::test_veredito_sem_papeis_fica_identico_ao_de_antes
      - tests/test_r1443_blind_protocol.py::test_nem_o_contrato_nem_o_veredito_guardam_a_referencia
      - tests/test_r1443_blind_protocol.py::test_recibo_com_papeis_cobre_o_veredito_inteiro_e_legado_fica_igual
    R1443-2:
      - tests/test_r1443_blind_protocol.py::test_atribuir_papeis_reprova_colisao
      - tests/test_r1443_blind_protocol.py::test_atribuir_papeis_reprova_id_fora_do_catalogo_e_scanner
      - tests/test_r1443_blind_protocol.py::test_atribuir_papeis_reprova_papel_que_alega_validacao_externa
      - tests/test_r1443_blind_protocol.py::test_atribuir_papeis_aceita_tres_especialistas_reais_distintos
      - tests/test_r1443_blind_protocol.py::test_resolver_scanner_pelo_prefixo
      - tests/test_r1443_blind_protocol.py::test_gate_resolve_os_especialistas_no_fluxo_de_aceitacao
    R1443-3:
      - tests/test_r1443_blind_protocol.py::test_gate_aprova_cegamento_com_papeis_e_marca_separacao_declarada
      - tests/test_r1443_blind_protocol.py::test_gate_marca_separacao_ausente_quando_nao_ha_papeis
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_papeis_colididos_no_veredito
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_papeis_sem_marca_interna
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_contrato_com_papeis_alterado_depois_do_veredito
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_adulteracao_so_do_veredito_com_custodia_intacta
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_papeis_introduzidos_em_contrato_legado
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_recibo_antigo_para_julgamento_com_papeis
      - tests/test_r1443_blind_protocol.py::test_resumo_de_papeis_independe_da_ordem_das_alegacoes
    R1443-4:
      - tests/test_r1443_blind_protocol.py::test_gate_reprova_quando_o_juiz_relata_a_entrega
      - tests/test_r1443_blind_protocol.py::test_gate_aprova_quando_o_implementador_relata_a_entrega
      - tests/test_r1443_blind_protocol.py::test_gate_sem_relator_conhecido_checa_so_a_estrutura
      - tests/test_r1443_blind_protocol.py::test_orquestrador_passa_o_relator_e_o_juiz_relatando_perde_o_stake
    R1443-5:
      - tests/test_r1443_blind_protocol.py::test_veredito_do_gate_continua_sem_validacao_externa_com_papeis
      - tests/test_r1443_blind_protocol.py::test_o_modulo_declara_o_limite_interno_e_nao_promete_externo
      - tests/test_r1443_blind_protocol.py::test_entrega_cega_do_r1441_sem_papeis_continua_passando
      - tests/test_r1443_blind_protocol.py::test_a_spec_carrega_e_os_criterios_apontam_para_estes_testes
---

# SPEC-935-R1443 — Verificação cega com separação de papéis por especialistas do Core

**Pedido (06/12/2026):** adotar no OpenCode Ecosystem a verificação cega real **selada e julgada
pelos agentes e scanners especialistas do Core**, aumentando o escopo de rigor da camada que o
R1441 ligou ao orquestrador.

## Problema

O R1439 criou o guardião cego (`scientific_lab.blind_guardian`) e o R1441 ligou a alegação
`blinded_replication` ao `report_completion`. Mas o guardião só confere **números**: ele não sabe
**quem** selou a referência, **quem** produziu o resultado cego nem **quem** julgou. Nada impede que
o mesmo agente sele, implemente e julgue o próprio trabalho — a cegueira existe no dado, não nos
papéis. O gate do R1441 confere a consistência entre contrato, veredito e recibo, mas não exige
separação de papéis nem amarra o relator da entrega a um papel.

## Fronteira honesta (inviolável)

Fazer os especialistas do Core selarem e julgarem um contrato cego aumenta o rigor **interno**:
separação de papéis (quem implementa ≠ quem sela ≠ quem julga) e custódia por papel distinto, tudo
registrado e auditável. **Não** é validação externa nem independente: continua a mesma conta, a mesma
máquina e o mesmo ecossistema. Um processo com acesso à conta ainda pode forjar selo, veredito e
recibo (limite A5 já declarado no guardião), e um modelo pode já conhecer a referência pelo
treinamento. A separação é imposta por convenção, registro e gate — não por criptografia contra um
adversário com a conta; o próprio processo orquestrador é a raiz de confiança. Este spec codifica
esse limite no veredito (`internal_blind_review: true`, `external_validation: false`), no módulo do
protocolo (constante de limite) e aqui. **Não** promove nenhum nível da escada de evidências.

## Decisões de projeto

1. **Papéis selados no guardião (camada 1).** `seal` aceita `roles={"sealed_by", "implementer"}` e os
   congela dentro do contrato, de modo que o hash do contrato passa a cobri-los; recusa
   `sealed_by == implementer`. `judge` aceita `judged_by`; quando o contrato declarou papéis, exige
   `judged_by` distinto do selador e do implementador e grava no veredito
   `roles={sealed_by, implementer, judged_by}` com `internal_blind_review: true`. Sem papéis no
   contrato, o veredito fica **idêntico** ao de antes (compatibilidade com o R1441) e `judged_by` é
   recusado. A referência nunca entra no contrato nem no veredito.
2. **Atribuição a especialistas reais e distintos (camada 2).** `scientific_lab.blind_protocol`
   oferece `assign_roles(sealed_by, implementer, judged_by)`: os três têm de ser distintos e cada um
   tem de resolver para um especialista real do Core — um card de `agents/catalog/<id>.md` ou um
   scanner (`scanner:<chave>` de `scanners/cli.py`). Recusa colisão, id inexistente e papel cujo card
   declara `output_contract.external_validation: true` (contradição com revisão cega interna).
   Devolve o limite textual e `external_validation: false`, `internal_blind_review: true`. O que a
   máquina **não** prova: que um processo é de fato aquele agente.
3. **Gate impõe a separação e marca quando ela falta (camada 3).** `check_blinding` passa a validar,
   quando o veredito traz `roles`, que os três papéis existem, são distintos e vêm com
   `internal_blind_review: true`; registra `separacao_de_papeis` como `declarada` (com os papéis) ou
   `ausente` (alegação cega sem papéis ainda passa, mas é honestamente marcada como sem separação).
    Papéis colididos ou sem a marca interna reprovam. O hash detecta alteração do **contrato**, não
    dos papéis copiados para o veredito: estes devem corresponder aos papéis selados. A ausência ou
    nulidade de papéis no veredito de um contrato com papéis reprova, assim como introduzi-los num
    contrato legado. O gate chama `assign_roles` na raiz conferida, recusando IDs inexistentes ou
    que alegam validação externa. A resolução confirma o catálogo, não a execução do especialista.
4. **Relator amarrado ao implementador (camada 3).** `verify_delivery` aceita `reporting_agent`;
   `report_completion` passa o `agent_id` que reportou. Quando o veredito traz papéis e o relator é
   conhecido, o relator tem de ser o implementador e não pode ser o selador nem o juiz — senão
   reprova. Sem relator conhecido, só a estrutura é checada.
5. **Compatibilidade e desligamento.** Entrega cega do R1441 sem papéis segue pelos mesmos caminhos.
   O veredito do gate continua `external_validation: false` e `truth_claim: false`. Tudo é desligável
    pelos mesmos atributos `adoption_gates_*` do R1441.
6. **Custódia vinculada ao julgamento.** Para vereditos com papéis, o recibo acrescenta
   `verdict_sha256`, hash canônico de todo o veredito (inclui juiz e marca interna). A conferência
   exige esse campo quando há papéis; recibos antigos de quatro campos não bastam para R1443.
   Contratos e vereditos genuinamente sem papéis conservam o recibo e o veredito anteriores.
   Sem custódia, a identidade do juiz não é autenticada; `autenticidade` continua `nao_verificada`.
7. **Múltiplas alegações.** O estado global segue a precedência `nao_confere > ausente > declarada`,
   independente da ordem. Para mais de uma alegação, `alegacoes` traz estados e papéis por contrato,
   em ordem canônica. `papeis` global só aparece se todas declararem o mesmo trio válido.
8. **Métrica histórica.** O relatório R1440 descreve números da R1439, não a contagem corrente.
   Seu teste passa a conferir as fontes fixadas no commit
   `f9a310763c52a159d4f5e1ec140d5b734d998e6f`, anterior à R1443, sem reescrever as métricas
   históricas nem regenerar o PDF/DOCX com contagens posteriores. As contagens R1443 ficam no dossiê
   próprio. Testes de protocolos omitidos por `skip-worktree` serão conferidos em cópia temporária,
   sem restaurar ou alterar esses caminhos no repositório compartilhado.

### Emenda de auditoria interna (antes da correção)

Revisão em executor separado pelo Core (`task-2890aa3b`, Codex, leitura estática) encontrou quatro
lacunas: veredito não vinculado aos papéis selados; recibo não cobrindo o juiz; resolução de catálogo
isolada; resumo dependente da última alegação. As contraprovas serão executadas como RED antes de
corrigir esses caminhos. O parecer é revisão **interna**, não validação externa. Não se apresenta
contagem de condições mutadas como cobertura semântica de todas as garantias.

## Critérios de aceitação executáveis

- `R1443-1` — **Papéis selados e separação imposta no guardião.** `seal` congela
  `{sealed_by, implementer}` no contrato (o hash passa a cobri-los) e recusa selador igual ao
  implementador; `judge` exige `judged_by` distinto dos dois quando há papéis, recusa `judged_by` em
  contrato sem papéis, e grava um veredito com `internal_blind_review: true` e
  `external_validation: false`. Sem papéis o veredito fica idêntico ao de antes. Nem o contrato nem o
  veredito guardam a referência.
- `R1443-2` — **Atribuição a especialistas reais e distintos.** `assign_roles` reprova colisão, id
  fora do catálogo e dos scanners, e papel cujo card alega validação externa; aceita três
  especialistas reais distintos (cards do catálogo e um scanner) e devolve o limite com
  `external_validation: false`. `resolve_role` resolve um scanner pelo prefixo `scanner:`.
- `R1443-3` — **Gate impõe a separação e marca quando falta.** Alegação cega com papéis, custódia e
  relator correto aprova e marca `separacao_de_papeis: declarada`; sem papéis aprova e marca
  `ausente`; papéis colididos no veredito e papéis sem a marca interna reprovam; contrato com papéis
   alterado depois do veredito reprova pelo hash. Adulteração apenas do veredito (troca, remoção,
   nulidade de papéis ou troca do juiz) reprova com contrato e custódia intactos. O recibo R1443
   cobre o veredito e recibo legado não substitui esse vínculo. O gate resolve os especialistas na
   aceitação e o resumo de várias alegações independe da ordem.
- `R1443-4` — **Relator amarrado ao implementador.** `verify_delivery` com `reporting_agent` igual ao
  juiz reprova; igual ao implementador aprova; sem relator conhecido checa só a estrutura. Em
  `report_completion` o `agent_id` chega ao gate, e o juiz relatando a entrega perde o *stake*.
- `R1443-5` — **Fronteira honesta e compatibilidade.** O veredito do gate continua sem validação
  externa mesmo com papéis; o módulo do protocolo declara o limite interno e não promete externo;
  a entrega cega do R1441 sem papéis continua passando; a spec carrega e seus critérios apontam para
  os testes deste arquivo.

## Limites declarados

- Mesma conta e máquina (A5): quem tem o processo pode forjar selo, veredito e recibo; a separação é
  registro e gate, não criptografia contra a conta.
- A máquina valida que um id corresponde a um especialista real, não que um processo **é** aquele
  especialista; o orquestrador é a raiz de confiança.
- Um modelo pode já conhecer a referência pelo treinamento; a cegueira do dado não cobre isso.
- O gate só vê o que a entrega declara e o que o veredito gravou; alteração não declarada não é
  descoberta. Nada aqui promove nível de evidência nem conta como validação externa.
