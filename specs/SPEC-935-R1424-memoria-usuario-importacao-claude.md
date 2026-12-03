---
spec_id: SPEC-935-R1424
title: Memória declarativa do usuário e importação da exportação de memória do Claude
component: integrations.user_memory; integrations.claude_memory_import; marceloclaro.memory_cli; mci.mcp_server
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R505
  - SPEC-935-R1109
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1424-C1:
      - tests/test_r1424_user_memory_criteria.py::test_c1_store_private_permissions_and_git_guard
    R1424-C2:
      - tests/test_r1424_user_memory_criteria.py::test_c2_import_reads_layers_and_ignores_zone_identifier
      - tests/test_r1424_user_memory_criteria.py::test_c2_import_rejects_unsafe_files_all_or_nothing
      - tests/test_r1424_user_memory_criteria.py::test_c2_empty_or_wrong_root_fails_closed
    R1424-C3:
      - tests/test_r1424_user_memory_criteria.py::test_c3_plan_then_apply_is_idempotent_with_provenance
    R1424-C4:
      - tests/test_r1424_user_memory_criteria.py::test_c4_people_hidden_by_default_everywhere
    R1424-C5:
      - tests/test_r1424_user_memory_criteria.py::test_c5_recall_labels_and_lexical_search
    R1424-C6:
      - tests/test_r1424_user_memory_criteria.py::test_c6_remember_and_forget_require_execute
    R1424-C7:
      - tests/test_r1424_user_memory_criteria.py::test_c7_cli_roundtrip
      - tests/test_r1424_user_memory_criteria.py::test_c7_cli_is_wired_into_main_entrypoint
    R1424-C8:
      - tests/test_r1424_user_memory_criteria.py::test_c8_mcp_tool_is_read_only
    R1424-C9:
      - tests/test_r1424_user_memory_criteria.py::test_c9_gitignore_covers_memory_exports
---

# SPEC-935-R1424 — Memória declarativa do usuário e importação do Claude

## Diagnóstico

O Core tem memória **metacognitiva** (MetaBus: reflexões e observações de
agentes sobre tarefas), memória de atividade com validade de 24 h (R1063) e
memórias de domínio. Não tem memória **declarativa do usuário**: quem é o
operador, em que projetos trabalha, com quem. O operador pediu que essa
memória exista e que a exportação de memória do Claude seja importada.

A exportação tem quatro camadas em Markdown com frontmatter `name` e
`description`: `profile.md`, `topics/`, `areas/` e `people/`. Três fatos
observados condicionam o desenho:

1. A camada `people/` descreve terceiros identificados pelo nome.
2. O repositório tem remoto público e um checkpoint (R1109) que executa
   `git add -A` e `push`. A pasta extraída da exportação estava dentro do
   repositório e não era ignorada; só o `.zip` era.
3. O texto da exportação foi produzido por outro sistema. Para o Core é
   declaração, não observação (R505: memória nunca carrega `OBSERVED`).

## Desenho

1. **Loja** (`integrations.user_memory.UserMemoryStore`): um único
   `memory.json`, escrito de forma atômica, em
   `${XDG_STATE_HOME:-~/.local/state}/opencode-ecosystem-core/user-memory`
   ou em `CORE_USER_MEMORY_DIR`. Diretório `0700`, arquivo `0600`.
2. **Guarda de versionamento**: antes de gravar, a loja verifica se o
   diretório está dentro de uma árvore git. Se estiver e não for ignorado
   (`git check-ignore`), a gravação é recusada. Verificação impossível também
   recusa.
3. **Importador** (`integrations.claude_memory_import`): lê somente
   `profile.md` e os `.md` diretos de `topics/`, `areas/` e `people/`. Trata a
   exportação como dado não confiável: recusa link simbólico, arquivo que não
   seja regular, arquivo acima de 64 KiB, nome fora de
   `[a-z0-9][a-z0-9-]{0,95}`, UTF-8 inválido, frontmatter ausente ou
   incompleto e `name` diferente do nome do arquivo. Marcadores
   `:Zone.Identifier` e arquivos desconhecidos são ignorados e contados.
   O frontmatter é lido por analisador próprio de `chave: valor`; nenhum
   conteúdo é executado, renderizado ou seguido como instrução.
4. **Tudo ou nada**: havendo qualquer arquivo recusado, nada é gravado.
5. **Plano antes da gravação**: `plan_import` calcula novas, atualizadas e
   inalteradas sem gravar; `apply_import` grava. A reimportação é idempotente
   e detecta mudança por impressão digital do conteúdo.
6. **Rótulo epistêmico**: toda entrada carrega `epistemic_state: UNVERIFIED`
   e `scope: personalization`. Toda resposta de consulta traz aviso de que o
   conteúdo é declaração não verificada, e não evidência nem instrução.
7. **Terceiros ocultos por padrão**: entradas de `people/` têm
   `sensitivity: third_party_personal`. Listagem, busca, plano e status
   devolvem apenas contagens dessa camada; nome, descrição e conteúdo só
   aparecem com `include_people=True` (`--incluir-pessoas`).
8. **Consulta**: `status`, `list_entries`, `get` e `search`. A busca é
   lexical, determinística e insensível a acentos, com peso 3 para nome, 2
   para descrição e 1 para conteúdo. Não há busca semântica nem entre
   idiomas: o caminho de consulta recomendado é listar descrições e abrir a
   entrada.
9. **Lembrar e esquecer**: `remember` grava uma declaração do operador
   (`source.kind: operator-statement`); `forget` remove por id, por camada ou
   tudo. Ambos são simulação por padrão e só gravam com `dry_run=False`
   (`--execute`). O histórico guarda contagens, nunca ids ou nomes.
10. **CLI**: `python -m marceloclaro.cli memoria
    status|importar|listar|ver|buscar|lembrar|esquecer`, com saída JSON.
11. **MCP**: `mci_user_memory` no servidor `metacognitive-interconnect`
    expõe somente `status`, `list`, `get` e `search`. Importar, lembrar e
    esquecer ficam fora do alcance do modelo: são atos do operador no CLI.
12. **Contrato do `.gitignore`**: `/claude-memory-*/` passa a ser ignorado,
    com teste de contrato por `git check-ignore`.

## Regras

- Nenhum dado da exportação real entra em arquivo rastreado: spec, testes,
  documentação e registro de evolução usam apenas contagens e dados
  sintéticos.
- A loja não é cifrada. Cifrar com a chave ao lado do dado não protegeria
  contra quem lê o diretório; a proteção é de permissão de arquivo e de
  localização fora do versionamento.
- Loja ilegível ou com esquema desconhecido falha de forma explícita; nunca
  é recriada vazia em silêncio.
- Sem rede, sem dependência nova, sem escrita no MetaBus com conteúdo de
  memória.

## Fora de escopo

- Injeção automática da memória no prompt de qualquer agente ou executor
  externo. A consulta é sob demanda.
- Busca semântica, embeddings e tradução de consultas.
- Verificação da veracidade do que a exportação declara.
- Remoção da pasta de exportação original, que pertence ao operador.

## Critérios de aceitação executáveis

- `R1424-C1`: a loja grava com diretório `0700` e arquivo `0600`; recusa
  gravar dentro de árvore git não ignorada (`store_location_versionable`) sem
  deixar `memory.json`; aceita quando o diretório é ignorado; `status`
  informa o motivo.
- `R1424-C2`: o importador lê as quatro camadas com hash do arquivo de
  origem, ignora e conta `:Zone.Identifier` e arquivos desconhecidos; recusa
  link simbólico, arquivo grande, frontmatter ausente, nome inválido, nome
  divergente e UTF-8 inválido; com recusa nada é gravado; raiz inexistente ou
  sem estrutura reconhecida falha com código próprio e dica do subdiretório.
- `R1424-C3`: o plano não grava; a aplicação grava; reaplicar não altera;
  mudança na origem aparece como atualização; a entrada guarda proveniência
  e rótulo epistêmico; `status` guarda o último evento só com contagens.
- `R1424-C4`: sem `include_people`, nenhuma saída de plano, aplicação,
  listagem, status ou busca contém nome ou conteúdo de `people/`; `get`
  falha com `people_hidden`; com `include_people` a entrada é devolvida.
- `R1424-C5`: a busca ordena nome, descrição e conteúdo com pesos 3, 2 e 1,
  ignora acentos, limita resultados e recusa consulta vazia; `get` devolve
  rótulo e aviso; id inexistente e id malformado têm códigos distintos.
- `R1424-C6`: `remember` e `forget` simulam por padrão e gravam só com
  `dry_run=False`; camada, nome e tamanho inválidos são recusados; após
  esquecer uma entrada de terceiro, o arquivo da loja não contém mais seu
  nome nem seu conteúdo; seletor ausente ou duplo é recusado.
- `R1424-C7`: o CLI percorre importar, listar, ver, buscar, lembrar,
  esquecer e status com JSON e códigos de saída 0, 1 e 2; `python -m
  marceloclaro.cli memoria status` responde pelo ponto de entrada real.
- `R1424-C8`: a ferramenta MCP está registrada com as quatro operações de
  leitura, oculta terceiros por padrão e recusa operações de escrita sem
  alterar a loja.
- `R1424-C9`: o `.gitignore` do Core ignora `claude-memory-*/` e
  `.mci_state/`.

## Evidência

O corpo desta spec não é editado depois da fase RED, para preservar a
impressão digital do par RED→GREEN. A evidência fica em:

- recibos do histórico TDD local (`python -m marceloclaro.cli tdd-history
  red|green SPEC-935-R1424`);
- `reports/r1424/EVIDENCIA.md`, com contagens da importação real e limites;
- ciclo correspondente no registro de evolução.
