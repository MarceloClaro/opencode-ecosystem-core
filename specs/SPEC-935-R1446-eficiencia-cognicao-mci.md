---
spec_id: SPEC-935-R1446
title: Eficiência do carregamento de specs e recuperação ranqueada na MCI
component: sdd/spec_engine.py; mci/metabus.py; mci/metabus_store.py; marceloclaro/orchestrator.py
status: specified
test_file: tests/test_r1446_eficiencia_cognicao.py
depends_on:
  - SPEC-935-R1246
  - SPEC-935-R886
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1446-1:
      - tests/test_r1446_eficiencia_cognicao.py::test_publish_many_grava_em_uma_transacao_e_despacha_em_ordem
      - tests/test_r1446_eficiencia_cognicao.py::test_publish_many_falha_fechado_sem_despachar
      - tests/test_r1446_eficiencia_cognicao.py::test_carga_de_specs_publica_os_mesmos_eventos_em_lote
    R1446-2:
      - tests/test_r1446_eficiencia_cognicao.py::test_frontmatter_com_libyaml_equivale_ao_parser_python_em_todas_as_specs
    R1446-3:
      - tests/test_r1446_eficiencia_cognicao.py::test_busca_ignora_acentos_em_portugues
      - tests/test_r1446_eficiencia_cognicao.py::test_rank_memory_ordena_por_relevancia_e_nao_so_por_recencia
      - tests/test_r1446_eficiencia_cognicao.py::test_rank_memory_inclui_licoes_semanticas_e_respeita_limite
      - tests/test_r1446_eficiencia_cognicao.py::test_rank_memory_nao_promove_confianca
    R1446-4:
      - tests/test_r1446_eficiencia_cognicao.py::test_perceive_preserva_chaves_e_acrescenta_memorias_relevantes
---

# SPEC-935-R1446 — Eficiência do carregamento de specs e recuperação ranqueada na MCI

## Pedido e limites

Em 10/12/2026 o usuário pediu a análise do repositório e melhorias de eficiência e de
"alta cognição", entregues em PR para revisão. Esta rodada não altera credenciais,
provedor padrão, `opencode.json`, registro de evolução nem a branch principal. O merge é
decisão do usuário.

## Diagnóstico medido (checkout `25ccea7a`, Python 3.13, Linux)

- `import marceloclaro.orchestrator` custava cerca de 2,5 s; `sdd.spec_engine` sozinho,
  cerca de 1,1 s.
- O carregamento de 425 specs formais grava 425 eventos `sdd.spec.loaded`, cada um em
  uma transação SQLite própria (cerca de 0,58 s em commits e aberturas de conexão).
- O frontmatter usa `yaml.safe_load` em Python puro (cerca de 0,72 s), embora a
  extensão libyaml esteja disponível.
- `search_memory` é sensível a acentos ("validacao" não encontra "validação") e devolve
  por recência, sem medida de relevância.
- `perceive(topic)` devolve as últimas entradas e as lições do tópico exato; o texto da
  tarefa não influencia o que é recuperado.

## Critérios de aceitação executáveis

- `R1446-1` — `MetaBusSQLiteStore.append_events` grava vários eventos em uma única
  transação; `MetaBus.publish_many` só despacha depois do commit, preserva a ordem e,
  se a gravação falhar, não despacha nenhum evento. A carga de specs publica os mesmos
  eventos `sdd.spec.loaded` (mesmo tópico, fonte e payload, um por spec) em lote.
- `R1446-2` — o frontmatter é lido com `yaml.CSafeLoader` quando disponível, com
  retorno a `yaml.SafeLoader`; para todas as specs do repositório o resultado é igual ao
  do parser em Python.
- `R1446-3` — a busca lexical ignora acentos e caixa; `rank_memory(query, limit)`
  ordena entradas episódicas e lições semânticas por BM25 com decaimento leve por
  recência, devolve `relevance` em cada item, respeita o limite e não altera o
  `confidence_ledger`.
- `R1446-4` — `perceive` mantém `recent_context`, `lessons` e `confidence_ledger` e
  acrescenta `relevant_memories`, ranqueadas pelo texto do tópico.

## Fora do escopo

Reduzir o número de eventos `sdd.spec.loaded` por partida (cada processo ainda grava um
evento por spec) exige decidir o contrato do narrador R1395; fica registrado como
proposta. Relevância lexical não é inferência semântica nem validação externa.
