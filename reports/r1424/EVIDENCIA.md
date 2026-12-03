# R1424 — Evidência da entrega

Spec: `specs/SPEC-935-R1424-memoria-usuario-importacao-claude.md` (status: implemented).

## Verificação

- Testes do contrato: 17 de 17 (12 R1424 + 5 R1425) passando contra a árvore
  atual, em execução comum e nas sondas seladas.
- SpecVerifier: R1424 9/9 e R1425 5/5 em escopo `criteria_only`.
- Par RED→GREEN selado e verificado (R1424: red `tdd-3cbeef` → green
  `tdd-bf213b`; R1425: red `tdd-693d41` → green `tdd-d3f72e`) enquanto a
  árvore estava estável. Depois disso, outra sessão (SPEC-935-R1426)
  continuou editando `tests/`, e o oráculo compartilhado mudou: por isso a
  verificação final de R1425 pelo gate completo registrou
  `red_green_pair_invalid` e foi refeita em escopo `criteria_only`, com a
  causa registrada no MetaBus. Os recibos selados continuam no histórico
  TDD local.

## Importação real (2026-12-03)

| Item | Valor |
|---|---|
| Fonte | pasta `claude-memory-2026-12-03/` (ignorada pelo git desde esta rodada) |
| Entradas novas | 10 (1 perfil, 3 tópicos, 4 áreas, 2 pessoas) |
| Recusadas | 0 |
| Marcadores `:Zone.Identifier` ignorados | 10 |
| Loja | `~/.local/state/opencode-ecosystem-core/user-memory/memory.json` |
| Permissões | diretório `0700`, arquivo `0600` |
| Versionamento | fora de árvore git (`location_reason: outside_git`) |
| Terceiros | ocultos por padrão em todas as saídas; contagem apenas |

Nenhum nome, título ou conteúdo da exportação está em arquivo versionado
deste repositório; a checagem varreu os 19 arquivos criados ou alterados
nesta rodada (um falso positivo: o sobrenome genérico de exemplo que o
próprio prompt do operador usa em "agradecimentos").

## Revisão independente

O agente `security-auditor` revisou a implementação (sem ler a exportação
real nem a loja real; inferência por leitura, sem execução) e apontou:

1. TOCTOU no importador: link simbólico trocado entre varredura e abertura —
   corrigido com checagem de caminho real do descritor aberto.
2. TOCTOU no guarda de versionamento: checagem antes da trava — corrigido
   com revalidação sob a trava e conferência de identidade do diretório
   (dev/ino) antes e depois da escrita.
3. Histórico da loja não validado item a item — corrigido no carregamento.
4. Exceção inesperada virava traceback no CLI — corrigido com erro interno
   em JSON.
5. Gate de idioma com falsos negativos (jamo, bopomofo, extensões CJK) —
   regex ampliada e limite documentado.

## Limites

- A loja não é cifrada; a proteção é de permissão e de localização.
- `esquecer` não apaga blocos antigos do disco de forma segura.
- Reimportar a pasta recoloca o que estiver nela, inclusive entradas
  esquecidas.
- A busca é lexical e não atravessa idiomas (a exportação está em inglês).
