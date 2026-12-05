---
spec_id: SPEC-935-R1441
title: Gates das adoções (fatos, cegamento, mutação) ligados à verificação do orquestrador, com medição antes e depois
component: marceloclaro.adoption_gates; marceloclaro.orchestrator.report_completion; benchmarks/r1441_gate_wiring
status: specified
test_file: tests
depends_on:
  - SPEC-935-R1439
  - SPEC-935-R828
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
3. **Três gates, cada um disparado por um motivo.**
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

## Fora de escopo

- Descobrir alterações não declaradas pela entrega (exigiria comparar a árvore com uma base).
- Publicar, enviar ao GitHub ou emitir qualquer atestado de validação externa.
