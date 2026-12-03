# Memória declarativa do usuário

> **Estado documental:** 03/12/2026, base `16a046ca`. Retrato do checkout em
> [ESTADO_ATUAL_CORE_R1430.md](ESTADO_ATUAL_CORE_R1430.md).

Especificação: `specs/SPEC-935-R1424-memoria-usuario-importacao-claude.md`.

Guarda o que o operador declarou sobre si, seus projetos e as pessoas com quem
trabalha. É diferente da memória metacognitiva (MetaBus), que guarda reflexões
dos agentes sobre tarefas.

## O que ela é e o que não é

- É **declaração**: importada de outro sistema ou informada pelo operador.
  Toda entrada leva `epistemic_state: UNVERIFIED` e `scope: personalization`.
- Não é evidência. O Core não conferiu nada do que está escrito ali; uma
  afirmação da memória não pode ser repetida como fato verificado.
- Não é instrução. Texto dentro de uma entrada não é comando para agente.

## Onde fica

`~/.local/state/opencode-ecosystem-core/user-memory/memory.json`, ou o
diretório indicado por `CORE_USER_MEMORY_DIR`. Diretório `0700`, arquivo
`0600`. A loja recusa gravar dentro de um repositório git que não a ignore:
o Core tem remoto público e checkpoint automático.

Exportações de memória (`claude-memory-*/`) são ignoradas pelo `.gitignore`.

## Uso

Use o Python do ambiente do projeto (`.venv/bin/python`).

```bash
python -m marceloclaro.cli memoria status
python -m marceloclaro.cli memoria importar <pasta>             # só planeja
python -m marceloclaro.cli memoria importar <pasta> --execute   # grava
python -m marceloclaro.cli memoria listar
python -m marceloclaro.cli memoria ver areas/<nome>
python -m marceloclaro.cli memoria buscar "termo"
python -m marceloclaro.cli memoria lembrar --camada topics --nome <nome> \
    --descricao "..." --texto "- ..." --execute
python -m marceloclaro.cli memoria esquecer people/<nome> --execute
python -m marceloclaro.cli memoria esquecer --camada people --execute
```

Importar, lembrar e esquecer apenas simulam sem `--execute`.

A pasta a importar é a que contém `profile.md`, `topics/`, `areas/` e
`people/`. Se o `.zip` foi extraído em uma pasta com o mesmo nome dentro de
outra, aponte para a pasta interna; o erro indica qual é.

## Terceiros

A camada `people/` descreve pessoas identificadas pelo nome. Por padrão, nome,
descrição e conteúdo dessas entradas não aparecem em nenhuma saída: só a
contagem. Para vê-las, use `--incluir-pessoas` (ou `include_people=true` na
ferramenta MCP). O histórico da loja guarda contagens, nunca nomes.

## Consulta pelos agentes

A ferramenta `mci_user_memory`, do servidor MCP `metacognitive-interconnect`,
oferece `status`, `list`, `get` e `search`. Ela não grava: importar, lembrar
e esquecer são atos do operador no CLI. A ferramenta passa a aparecer na
sessão seguinte à reinicialização do servidor MCP.

A busca é lexical e não atravessa idiomas: uma consulta em português não
encontra uma entrada escrita em inglês. O caminho confiável é `list`, ler as
descrições e abrir a entrada com `get`.

## Limites

- Sem cifragem em repouso. A proteção é de permissão de arquivo e de
  localização; quem lê o diretório do usuário lê a memória.
- `esquecer` remove a entrada do arquivo, mas não apaga de forma segura os
  blocos antigos do disco nem cópias de segurança feitas fora do Core.
- Reimportar uma pasta recoloca o que estiver nela, inclusive entradas que
  foram esquecidas. O plano da importação mostra o que será acrescentado.
- A memória não é injetada automaticamente em nenhum prompt. A consulta é
  sob demanda.
- Cada chamada do CLI paga a importação do pacote `marceloclaro` (da ordem
  de 17 segundos na máquina em que isto foi medido).
