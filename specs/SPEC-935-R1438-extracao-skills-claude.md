---
spec_id: SPEC-935-R1438
title: Extrair as skills do Claude (.claude) e instalá-las no Core
component: .opencode/skills/ffmpeg-skill
status: implemented
test_file: tests/test_r1438_claude_skills_extraction.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1438-1:
      - tests/test_r1438_claude_skills_extraction.py::test_inventory_record_covers_all_claude_roots
    R1438-2:
      - tests/test_r1438_claude_skills_extraction.py::test_ffmpeg_skill_installed_byte_identical
      - tests/test_r1438_claude_skills_extraction.py::test_origin_manifest_matches_installed_tree
      - tests/test_r1438_claude_skills_extraction.py::test_installed_files_survive_clone
      - tests/test_r1438_claude_skills_extraction.py::test_installed_files_match_pinned_upstream_blobs
    R1438-3:
      - tests/test_r1438_claude_skills_extraction.py::test_mit_license_present_and_pinned
    R1438-4:
      - tests/test_r1438_claude_skills_extraction.py::test_exclusions_declared_and_absent
    R1438-5:
      - tests/test_r1438_claude_skills_extraction.py::test_project_skills_stay_single_source
      - tests/test_r1438_claude_skills_extraction.py::test_no_duplicate_names_across_repo_skill_roots
    R1438-6:
      - tests/test_r1438_claude_skills_extraction.py::test_dispatcher_resolves_all_extracted_skills
      - tests/test_r1438_claude_skills_extraction.py::test_mcp_server_not_activated
---

# SPEC-935-R1438 — Extração das skills do Claude para o Core

**Estado:** implementado e testado localmente; revisão independente pendente.
**Pedido do usuário (2026-12-04):** “busque o .claude e extraia os seus skills
do claude e instale no opencode ecosystem core”.

## Objetivo

Localizar todas as skills mantidas em diretórios `.claude` acessíveis nesta
máquina, decidir o destino de cada uma no Core e instalar no diretório
canônico `.opencode/skills/` as que ainda não pertencem ao repositório, com
proveniência fixada, licença preservada e sem executar código de terceiro.

## Inventário observado (2026-12-04)

| Raiz | Skills | Observação |
|---|---:|---|
| `~/.claude/skills` (usuário) | 1 | `ffmpeg-skill` (kajisho5, MIT) |
| `<repo>/.claude/skills` (projeto) | 10 | `cp-*` e `meia-*` (SPEC-935-R1016), versionadas no Core |
| `~/.claude/plugins` | 0 | cache do diretório de plugins e registro de uso do plugin interno `agents-md`; nenhum plugin instalado |
| `C:\Users\<usuário>\.claude` (via `/mnt/c`) | 0 | `installed_plugins.json` sem plugins; sem `skills/` |
| `~/opencode-ecosystem-core-r1431/.claude/skills` | 10 | cópia byte a byte das dez skills do projeto (`diff -rq` sem diferença) |

A federação do Core (`HarnessRegistry`, SPEC-935-R621) encontrou as mesmas
11 skills no ecossistema `claude`: `claude:skill:user:ffmpeg-skill` e dez
`claude:skill:first_party:*`. O registro auditável está em
`federation/claude-skills-extraction-r1438.json`.

## Decisões

1. **`ffmpeg-skill` → `.opencode/skills/ffmpeg-skill/`.** Era a única skill fora
   do repositório: existia só no perfil global do Claude nesta máquina e não
   acompanharia um clone do Core. A integração já constava como próximo passo
   da SPEC-935-R1064.
2. **As dez skills de projeto permanecem em `.claude/skills/`.** Elas já fazem
   parte do Core (versionadas em git), o OpenCode as descobre nesse diretório e
   a SPEC-935-R1016 e a skill `video-editor-universal` as definem como fonte
   única. Copiá-las para `.opencode/skills/` criaria nomes duplicados e duas
   fontes divergentes; movê-las as retiraria do Claude Code.
3. **Cópia verbatim, não emissão.** O `HarnessEmitter` reescreve o frontmatter
   com caminhos absolutos da máquina e copia todos os arquivos de apoio, sem
   filtro. A instalação segue o precedente `reverse-engineer-anything` (cópia
   verbatim, `LICENSE` e `origin.json`) e preserva o `SKILL.md` byte a byte.
4. **Proveniência fixada.** Os 156 arquivos da cópia local (sem bytecode) têm o
   mesmo SHA-1 de blob git que a árvore `961d47c243606abc968bb2cc215752f06cf73544`
   do commit upstream `1ce2c186bf1dba96132d87274eee46df4f537e0e` (2026-10-31,
   entre as tags `v3.1.1` e `v3.1.2`; o `package.json` declara 3.1.1). A
   comparação usou a API pública do GitHub (`git/trees?recursive=1`) em
   2026-12-04. Os commits vizinhos não coincidem: `v3.1.1` diverge em 4
   arquivos e o commit seguinte (`c005589d`), em 11.
5. **Licença.** A cópia local não tinha `LICENSE`. O arquivo foi obtido do
   mesmo commit upstream e conferido pelo SHA-1 de blob
   `6d76d5f6cce41e74b6cebdbf013faddf3abb1afe` (MIT, “Copyright (c) 2026 kajisho5”).
6. **Exclusões declaradas.** Ficam fora 71 GIFs de `docs/demos/` (13,1 MB), a
   galeria `docs/demos.md` e 18 arquivos de `__pycache__/` (bytecode gerado por
   execução local). O campo `files` do `package.json` upstream também não
   distribui `docs/demos`; `SKILL.md` e `references/` não citam esses caminhos.
7. **Não ativação.** O servidor MCP `mcp/server.py` é copiado como dado e não é
   registrado no `opencode.json`; ativá-lo exige o fluxo `federacao probe/smoke`.
   Nenhum script foi executado na instalação. A cópia global do Claude foi
   preservada.
8. **Fim de linha.** `.gitattributes` marca a árvore como `-text`, como na
   R1430, para que checkouts com `core.autocrlf` não alterem os bytes
   conferidos por hash.

## Critérios de aceitação executáveis

- `R1438-1` — O registro de extração cobre as raízes `.claude` consultadas e as
  11 skills, cada uma com decisão e caminho existente no repositório.
- `R1438-2` — `ffmpeg-skill` está instalada com `SKILL.md` idêntico ao upstream;
  `origin.json` lista exatamente os arquivos instalados, com SHA-256, bytes e
  SHA-1 de blob iguais aos do commit fixado; nenhum arquivo instalado é
  ignorado pelo git sem estar rastreado (o clone recebe a árvore completa).
- `R1438-3` — `LICENSE` MIT presente, com aviso de copyright e blob fixado.
- `R1438-4` — Exclusões declaradas com motivo e ausentes da árvore; tamanho
  total abaixo de 3 MB; `SKILL.md` e `references/` não citam o que foi excluído.
- `R1438-5` — As dez skills de projeto continuam só em `.claude/skills/`; cada um
  dos 11 nomes aparece uma única vez nas raízes de skill do repositório.
- `R1438-6` — O `ReversaSkillDispatcher` resolve as 11 skills dentro do
  repositório; nenhuma entrada MCP do `opencode.json` aponta para a skill.

## Plano de teste

1. Escrever `tests/test_r1438_claude_skills_extraction.py` antes da instalação
   e observar a falha (RED).
2. Instalar, rodar a suíte (GREEN) e as suítes vizinhas R1016, R1029, R1023,
   R621 e R661.
3. Rodar `.venv/bin/python -m marceloclaro.cli doctor` e comparar com a linha
   de base anterior (22 verificações: 17 aprovadas, 5 avisos, 0 falhas).

## Evidência observada (2026-12-04)

- **Instalação:** 86 arquivos em `.opencode/skills/ffmpeg-skill/` (84 da cópia
  do Claude, `LICENSE` e `origin.json`), 2.305.372 bytes. O instalador conferiu
  156/156 arquivos de origem e 85/85 arquivos gravados contra os blobs do
  commit fixado; ele recusa destino existente, links simbólicos e divergência.
  `SKILL.md` tem SHA-256 `f48143ab7ce531ce348d8d2c01a73e401589ce6878ffc049e23c3d13cdd94edb`.
- **RED → GREEN:** a primeira versão da suíte falhou em 9 de 10 testes antes da
  instalação (o teste aprovado verifica a permanência das skills de projeto,
  já verdadeira) e passou em 10 de 10 depois.
- **Defeito encontrado e corrigido:** `.opencode/.gitignore`, gerado pelo
  OpenCode e ignorado por ele mesmo, contém `package.json` sem âncora e
  ignorava `.opencode/skills/ffmpeg-skill/package.json`, que os scripts leem
  para obter a versão (`_contract.py`, `render.py`, `mcp/server.py`). Um clone
  ficaria sem o arquivo. O teste `test_installed_files_survive_clone` reproduziu
  a falha (RED); o arquivo foi incluído no índice com `git add -f`, e a suíte
  passou em **11 de 11** (GREEN). Arquivo rastreado não é afetado por regras de
  ignore; editar `.opencode/.gitignore` não seria duradouro.
- **Robustez ao uso:** rodar os scripts da skill cria `__pycache__/` na pasta.
  Com um `.pyc` de sondagem presente, três testes falharam (RED); a suíte passou
  a desconsiderar bytecode, ignorado pelo `.gitignore` raiz, e a exigir que ele
  continue ignorado. Resultado: 11 de 11 com e sem o `.pyc` (GREEN); a sondagem
  foi removida.
- **Suítes vizinhas** (R1012, R1016, R1023, R1029, R1043, R1049, R1236, R471,
  R621, R661): 212 aprovados, 5 falhas e 2 erros preexistentes, sem relação
  com esta rodada. Duas falhas da R1023 decorrem da referência
  `search-before-reconstruction.md`, ausente do `reverse-engineer-anything`
  v49; duas da R1029, de arquivos ausentes em `pilots/r1026-quantum/`; uma da
  R1236, do MCP `burp` ativo no `opencode.json`. Os 2 erros da R1049 vêm do
  `ffmpeg` local, que retorna código 8 ao gerar a amostra da fixture.
  `test_no_duplicate_skill_name` (R1029), as suítes R1016, R621 e R661 e o
  dispatcher R471 passaram.
- **Doctor:** 22 verificações, 17 aprovadas, 5 avisos (CLIs externas,
  provedores LLM, LiteRT-LM, Colibri, RunAI), 0 falhas: idêntico antes e depois.
- **Federação:** o `HarnessRegistry` lista `claude:skill:user:ffmpeg-skill`
  (`~/.claude`) e a cópia do Core (`.opencode/skills`, origem `first_party`)
  com o mesmo hash de `SKILL.md`; o handoff de ambas fica `ready`.

## Limites

- Os testes leem apenas o repositório: não acessam rede nem `~/.claude`. Os
  SHA-1 de blob upstream foram coletados na instalação; o teste prova
  igualdade com esse registro, não reconsulta o GitHub.
- A descoberta pelo OpenCode é inferida de `skills.paths` (`.opencode/skills`)
  e do carregamento das demais skills desse diretório na sessão corrente; a
  nova skill só aparece em sessão iniciada após a instalação. O endpoint
  `GET /api/skill` do OpenCode v2.2.7 devolveu lista vazia nesta máquina e não
  serve de prova.
- Enquanto a cópia global existir, o OpenCode encontra o mesmo nome em duas
  raízes; qual prevalece depende do runtime. O conteúdo operacional é idêntico.
- Instalar não prova que os 42 scripts funcionam nesta máquina (FFmpeg 6.1+ é
  requisito upstream) nem que a skill melhora edições. A licença MIT registrada
  não é parecer jurídico.
