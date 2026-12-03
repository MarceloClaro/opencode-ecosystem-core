---
spec_id: SPEC-935-R1335
title: Capacidade persistente de processamento geoespacial no Core
component: marceloclaro.geospatial_processing
status: implemented
test_file: tests/test_r1335_geospatial_processing_specialist.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1335-PLAN:
      - tests/test_r1335_geospatial_processing_specialist.py::test_build_geospatial_plan_is_deterministic_and_covers_families
    R1335-VALIDATE:
      - tests/test_r1335_geospatial_processing_specialist.py::test_validate_manifest_accepts_complete_vector_manifest
      - tests/test_r1335_geospatial_processing_specialist.py::test_validate_manifest_fails_closed_on_crs_bbox_and_overclaim
      - tests/test_r1335_geospatial_processing_specialist.py::test_validate_manifest_checks_raster_cog_and_multicriteria_weights
    R1335-SCOPE:
      - tests/test_r1335_geospatial_processing_specialist.py::test_answer_contract_is_fail_closed_and_cites_source
    R1335-PROFILE:
      - tests/test_r1335_geospatial_processing_specialist.py::test_managed_profile_is_persistent_and_read_only
    R1335-REGISTRY:
      - tests/test_r1335_geospatial_processing_specialist.py::test_registry_and_opencode_config_expose_specialist
    R1335-PROVENANCE:
      - tests/test_r1335_geospatial_processing_specialist.py::test_provenance_links_r1334_without_executing_third_party_code
---

# SPEC-935-R1335 — Capacidade persistente de processamento geoespacial no Core

## Objetivo

Tornar o OpenCode Ecosystem Core especialista em **processamento geoespacial**
de forma persistente: um módulo determinístico no primário, um perfil gerenciado
`managed-v1` registrado pelo MarceloClaro, gates explícitos para CRS, extensão,
atribuição, operações vetoriais/raster/GeoAI e uma saída com `status`,
`findings`, `evidence` e `limitations`.

Esta spec estende R1334. Ela não instala GDAL/QGIS/GeoPandas/GeoAI, não executa
notebooks do curso, não baixa dados e não promete precisão cartográfica, nota,
Qualis, aceite ou aprovação externa.

## Contrato

1. `marceloclaro.geospatial_processing.build_geospatial_plan(task, context=None)`
   classifica a tarefa em `vector`, `raster`, `geoai`, `multicriteria` ou
   `discovery`, devolve etapas ordenadas, gates humanos e proveniência do R1334.
   A mesma entrada produz a mesma saída, sem rede e sem comandos de instalação.
2. `validate_geospatial_manifest(manifest)` falha fechado quando faltam
   artefato, fonte com SHA-256, licença/atribuição, EPSG coerente com a unidade,
   bbox válido, geometrias permitidas, operações conhecidas, parâmetros mínimos
   de `kde`/`cog`/`multicriteria`/`infer` ou revisão humana do artefato.
3. `answer_geospatial_request(task, manifest=None, context=None)` devolve
   exatamente `status`, `findings`, `evidence` e `limitations`, com hash da
   manifest e o hash da fonte R1334. Sem manifest ou com contexto insuficiente,
   devolve `blocked`; nunca contém linguagem de validação externa/garantia.
4. O perfil `geospatial-processing-specialist` é criado somente por
   `MarceloClaroOrchestrator.agent_profile_action`, no modo `managed-v1`,
   categorizado como `audit`, somente leitura, com capacidade exclusiva
   `profile_geospatial_processing_specialist`, ligado a esta spec/teste e ao
  primário. O cartão GIS legado A41 é preservado, não reescrito.
5. O registro é visível no Blackboard A2A e no `opencode.json` como subagente,
   preservando comandos e configurações preexistentes do operador.

## Critérios de aceitação executáveis

- `R1335-PLAN`: plano determinístico cobre as cinco famílias e inclui gates humanos.
- `R1335-VALIDATE`: manifestos completos passam; CRS, bbox, atribuição,
  operações, parâmetros e overclaim falham fechado.
- `R1335-SCOPE`: resposta segue o contrato de saída e bloqueia contexto insuficiente.
- `R1335-PROFILE`: validação do ciclo de vida confirma perfil gerenciado e restrito.
- `R1335-REGISTRY`: Blackboard e configuração OpenCode expõem o especialista.
- `R1335-PROVENANCE`: a capacidade cita R1334 e atribuição sem executar código externo.

## Limites e não objetivos

- Não substitui a leitura de documentação oficial de EPSG/OGC/GDAL/QGIS nem a
  inspeção humana de mapas, raster ou polígonos inferidos.
- Não executa operações geoespaciais reais: apenas planeja e verifica manifestos.
- Não modifica `agents/catalog/41_agente_gis_geoprocessamento_cartografia.md`,
  `projects/agentic-geospatial-adaptation/source/course.html` nem mudanças alheias.
- Não instala dependências, não abre socket nos testes e não usa credenciais.

## Verificação

Registrar RED antes da implementação e GREEN depois. Executar
`.venv/bin/python -m pytest tests/test_r1335_geospatial_processing_specialist.py -q`,
repetir R1334, checar `git diff --check`, `opencode.json` e
`.venv/bin/python -m marceloclaro.cli doctor`. Resultados são locais e não constituem validação externa.

## Registro de execução observado

- RED inicial: 8 falhas por módulo, perfil e registro ausentes; GREEN final:
  `8 passed` em 7,93 s por execução local de pytest.
- O `TDDHistory` registrou recibos locais (`tdd-15ac...`, `tdd-848d...`,
  `tdd-d47a...`, `tdd-e32d...`), todos com `externally_validated: false`.
- O par formal não foi aceito pelo histórico: a regra exige RED com falha de
  **asserção**, mas as fases RED disponíveis falharam por importação/coleta
  (`red_assertion_failure_required`) e a criação do perfil alterou o hash de
  `opencode.json` entre execuções. Não foi fabricada mutação apenas para forçar
  o pareamento; portanto **não se alega par RED/GREEN verificado pelo histórico**.
- A persistência foi confirmada por `AgentLifecycleService.validate`: perfil
  `managed-v1`, `definition_validated: true`, `executed: false`, somente leitura,
  capacidade exclusiva `profile_geospatial_processing_specialist`.
- Registro no Blackboard e presença em `opencode.json` foram confirmados por
  `8 passed`; nenhum agente executou inferência por esse registro.
