# Estado atual do Core — R1430 (03/12/2026)

Retrato documental do checkout de **03/12/2026**, com base de código em
`f1d4f216`. Descreve o que existe, o que foi verificado e o que não foi; **não** é
certificação de disponibilidade, qualidade científica, aceite editorial ou
validação externa. O registro evolutivo chega ao ciclo **R1435**; seus
identificadores não coincidem com os das specs
([Identificadores](#identificadores-spec-ciclo-e-status)).

## Correções em relação à revisão anterior

A revisão `e9b52cd2` reproduziu o campo `status` do front-matter das specs e
inferiu limites a partir dele. Ao executar os testes e conferir os artefatos,
quatro afirmações se mostraram defasadas ou sem verificação:

| Afirmação anterior | O que a evidência mostra |
|---|---|
| R1275 “proposto, não implementado”; R1276 “especificado”; R1327 “especificado, não renderizado”; R1334 “red, não concluído” | os testes vinculados **passam hoje** (13, 7, 5 e 7), no ambiente de origem e, para R1275, R1276 e R1327, também em checkout isolado; o `status` das specs não foi atualizado. O teste do R1327 confere um MP4 vertical já renderizado em `/tmp/opencode/qubit-reels-r1327`, fora do Git |
| Piloto de três domínios (R1404–R1417): “PDF, figuras e satélite ainda em aberto” | existem em `/tmp/opencode/domain-runtimes/three-domain-pilot/`, **fora do Git**: PDF com figuras e imagens de satélite; `sha256sum --check SHA256SUMS` → 38/38 `OK` em 03/12/2026. As specs seguem `draft` e a revisão humana do PDF completo está pendente (R1417) |
| R1301–R1324: “não devem ser apresentadas como concluídas” | afirmação sem verificação. As specs seguem `specified`/`planned` e há testes, mas eles dependem de `producao_cientifica/` (local, ignorado pelo Git) e só podem ser verificados na máquina de origem |
| CLI de ciência: “falha fechado no `.venv` mínimo” | as dependências são importadas sob demanda: `status` roda; `verify` conclui com `status: failed` (saída 1); `geotiff`, `fits` e `sbdb` retornam `status: error` (saída 2) |

## Identificadores: spec, ciclo e status

- **Spec** (`SPEC-935-R####`) e **ciclo** do registro (`evolution/cycles.json`) têm
  numerações diferentes: R1431 registra a spec R1427; R1432, a R1428; R1433, a
  R1429; R1434 e R1435, a R1430. Cite a spec pelo ID da spec e o ciclo pelo ID do
  registro.
- O campo `status` do front-matter das specs **não é atualizado de forma
  consistente** (por exemplo, `proposed`, `specified` e `red` com testes
  passando). Nas tabelas abaixo, a coluna *Spec* reproduz o campo e a coluna
  *Evidência* cita o que foi observado.

## Superfície observada

| Item | Valor | Como foi conferido |
|---|---:|---|
| Agentes em `opencode.json` | **341** | `len(config["agent"])` |
| Servidores MCP | **27** | `len(config["mcp"])` |
| Comandos declarados | **40** | `len(config["command"])` |
| Checks do `doctor` | **22** | `marceloclaro.doctor.run_doctor()` |
| Specs formais em `specs/` | **792** | `ls specs/SPEC-*.md` |
| Arquivos de teste Python | **756** | `ls tests/test_*.py` |
| Skills em `.opencode/skills` | **71** | `find .opencode/skills -name SKILL.md` |
| Catálogo de agentes | **341** | `ls agents/catalog/*.md` |

Contagens de configuração e de arquivos não comprovam autenticação, execução,
inferência ou validação. O inventário é derivado de fontes locais e pode mudar
com o checkout.

## Diagnóstico estrutural

`doctor` no ambiente do projeto (`.venv/bin/python -m marceloclaro.cli doctor`)
em 03/12/2026:

- **22 checks**, **17 pass**, **5 warn**, **0 fail**.
- Avisos: 12 de 17 CLIs externas ausentes; nenhum provedor LLM disponível;
  LiteRT-LM ausente do inventário; runtime Colibri ausente; `runai` ausente.
- O diagnóstico é estrutural. Ele não autentica CLIs, não baixa modelos e não
  executa inferência.

## Verificação de testes desta revisão

Execuções de 03/12/2026. Os arquivos de resultado ficam em `/tmp` e não são
versionados; o método está descrito abaixo.

| Escopo | Ambiente | Resultado |
|---|---|---|
| R1275, R1276, R1327, R1334 | árvore de trabalho, venv do Core, HOME real | **32 passed** (13 + 7 + 5 + 7) |
| R1334 + R1335 | idem | **15 passed** |
| R1326, R1333, R1378, R1401 | idem | **85 passed** (60 + 5 + 7 + 13) |
| R1294, R1328, R1336, R1342, R1344, R1426 | idem | **103 passed** (10 + 17 + 10 + 13 + 9 + 44) |
| Critérios de R1401 e R1402 | idem | **12 passed** (6 + 6) |
| Critérios de R1407 | idem | **5 passed** |
| R1393 | idem | **2 passed, 3 failed** (ver nota) |
| R1430 | ambiente científico combinado (`astropy`, `rasterio`) | **7 passed**; `verify` → `local_engineering_validated`, três domínios aprovados |
| 83 arquivos Python das specs R1275–R1430 | worktree descartável de `HEAD` com o recorte *sparse* herdado, HOME/XDG descartáveis, venv do Core, 4 em paralelo | **34 arquivos passam** (213 testes, 1 *skipped*); 49 falham (causas abaixo) |
| 64 arquivos de teste que citam os guias (README, MANUAL, ARCHITECTURE…) | árvore de trabalho (recorte *sparse*), venv do Core | 711 passed, 61 failed, 17 *skipped* e 2 erros de coleta, em 17 arquivos; comparados abaixo |

**Nota sobre R1393.** Os três testes que falham comparam, com os arquivos de hoje,
hashes e um PID registrados no momento do smoke (`/proc/848` do serviço capturado
já não existe; os hashes do plugin e dos testes divergem do recibo selado). O
recibo continua válido como registro histórico daquele instante, mas esses testes
não funcionam como gate atual. Não verifiquei qual alteração posterior causou a
divergência.

**Os 49 arquivos que falharam no checkout isolado.** Nenhuma falha foi tratada
como defeito sem reexecução. As causas nos logs: 19 citam `producao_cientifica/`
(≈ 1,3 GB, ignorado pelo Git), 14 citam `projects/` (fora do recorte *sparse* do
worktree), 8 citam o HOME descartável (modelo Piper, provedores nativos do REA) e
R1430 exige módulos científicos ausentes do `.venv`. Dos 49, **16 passam fora do
checkout isolado** (15 no ambiente real do Core, sem alterar o `git status`, e R1430
no ambiente científico); R1393 segue falhando pelo motivo da nota acima; e **32 não
foram reexecutados**: 22 da cadeia RNA/TEA e do artigo v16 (R1292–R1324) e 10 do
artigo de Crateús (R1345–R1364), porque dependem de artefatos locais grandes que os
testes poderiam regenerar.

**Testes ligados aos documentos.** Cada um dos 17 arquivos com falha foi executado em um
checkout **completo** de `HEAD` (sem as edições desta revisão) e, depois, no mesmo checkout
com as edições de documentação sobrepostas: os IDs que falham são **idênticos nos dois lados
(17/17), sem nenhuma regressão**. No checkout completo, `test_r449` (links do README) e
`test_r864` (fixtures versionáveis) passam; no diretório de trabalho elas falham por causa do
recorte *sparse*. Restam 21 falhas e 2 erros de coleta, **já presentes em `HEAD`** e fora do
escopo desta revisão: R448 (o teste proíbe a string `100%` e o README a usa em
`width="100%"` de imagens HTML), R453 (7 arquivos com formatos de token: chave pública de uma
página do YouTube salva, exemplos AWS em um snapshot externo e fixtures `sk-…` sintéticas;
não verifiquei se algum é credencial real), R1056 (módulo `PIL` ausente do venv), R110 (teste
de rapidez do `doctor`, que leva 65–120 s nesta máquina) e R438, R853, R985, R1030–R1033,
R1057, R1082 e R1236 (não investigadas).

**O que isso não prova.** Não é a suíte completa (756 arquivos), não inclui os
testes Node (`.mjs`), não cobre as cadeias RNA/TEA e do artigo de Crateús e não é
validação externa. Passar em checkout isolado não equivale a reprodutibilidade
completa a partir de um clone: o recorte *sparse* e os diretórios locais mudam o
resultado.

**Método.** `git worktree add --detach` de `HEAD`; `HOME`, `XDG_*` e identidade
Git descartáveis; um `pytest` por arquivo, com limite de tempo; depois, um
segundo passe sequencial no ambiente real somente para os arquivos que falharam
por ambiente, conferindo o `git status` antes e depois.

## Entregas recentes por domínio

A coluna *Spec* reproduz o campo `status`. “Implementado” significa que contrato e
código existem; a coluna *Evidência* diz o que foi executado.

### Ciência local e geoespaço

| Ciclo | Entrega | Spec | Evidência |
|---|---|---|---|
| **R1334** | Adaptação do curso *Agentic Coding for Geospatial* | red | 7 passam; status da spec defasado |
| **R1335** | Capacidade persistente de processamento geoespacial | implemented | 8 passam |
| **R1336** | Mapa topográfico com DEM Terrarium real | implemented | 10 passam |
| **R1342** | Série NDVI MODIS e recuperação pós-seca em Crateús–CE | implemented | 13 passam |
| **R1344** | Mapas NDVI cartográficos dos pares seco→seguinte | implemented | 9 passam |
| **R1430** | Base persistente do framework científico | implemented | 7 passam; ciclos R1434 e R1435 |

O pacote `marceloclaro.science` oferece APIs para GeoTIFF, FITS, WCS, SBDB e corpo
orbital. Em 03/12/2026 foi endurecido em dois ciclos do registro (R1434, base
persistente; R1435, fail-closed após revisão independente):

- o manifesto exige os três domínios, sem repetição, JSON estrito (sem `NaN`,
  `Infinity` nem chaves duplicadas) e caminhos sem symlink; os validadores exigem
  campos esperados conhecidos e o relatório agregado só retorna
  `local_engineering_validated` quando os três domínios passam;
- três artefatos reais ficam versionados em `data/science_framework/` (GeoTIFF
  MODIS/Terra, FITS HST/WFPC2 e resposta JPL/SBDB de Ceres), com SHA-256, créditos
  e limites; o `.gitignore` os libera só em `/data/science_framework`, e o
  `.gitattributes` os trata sem conversão de fim de linha para que o hash valha em
  qualquer checkout;
- o WCS é conferido apenas por ida e volta (`inverse_roundtrip_only`), sem
  referência astrométrica independente;
- as dependências científicas são importadas sob demanda: `status` roda no `.venv`
  mínimo; `verify`, `geotiff`, `fits` e `sbdb` exigem `astropy` e `rasterio`.

O estado correto é **engenharia local validada**, não framework científico
certificado. Ver [docs/SCIENCE_FRAMEWORK.md](SCIENCE_FRAMEWORK.md).

### Voz, dublagem e memória declarativa

| Ciclo | Entrega | Spec | Evidência |
|---|---|---|---|
| **R1370** | Tradução e dublagem de vídeo PT-BR governada | implemented | 11 passam (isolado) |
| **R1371** | Ponte de voz para OpenCode CLI em WSL2 | implemented | 12 passam (isolado) |
| **R1374** | Validação operacional de TTS Piper em WSL2 | implemented | sem arquivo de teste; recibo em [RELATORIO_R1374_EXECUCAO.md](../RELATORIO_R1374_EXECUCAO.md) |
| **R1377** | Integração global da voz Piper no TUI | in_progress | 7 + 7 passam (isolado); sucedida pela R1379 |
| **R1378** | Fallback local para modelos OpenCode Go | implemented | 7 passam |
| **R1379** | Plugin de voz Piper na API TUI V2 | implemented | 12 + 6 passam (isolado) |
| **R1393** | Smoke do plugin no host OpenCode V2 | implemented | 3 de 5 falham (ver nota) |
| **R1395–R1407** | Narração, estilo JARVIS, briefing, robustez, endurecimento e eventos de ferramenta | implemented | passam R1395, R1397, R1399, R1401, R1402 e R1407 (unitários e critérios) |
| **R1410–R1423** | Briefing didático, vínculo sessão-tarefa, dossiê falado, modo aula e explicador local | implemented | passam R1410, R1414, R1416, R1420, R1422 e R1423 (isolado) |
| **R1424** | Memória declarativa do usuário e importação da exportação do Claude | implemented | 12 passam (isolado) |
| **R1425** | Skill de artigo científico de alto impacto | implemented | 5 passam (isolado) |
| **R1427–R1429** | Autoinicialização do endpoint LLM, conteúdo no escopo e mitigações de segurança | implemented | 6 + 6 + 6 passam (isolado) |

A memória declarativa é **declaração**, não evidência: entradas levam
`epistemic_state: UNVERIFIED` e `scope: personalization`. Fica fora do
repositório, com diretório `0700` e arquivo `0600`. Ver
[docs/MEMORIA_USUARIO.md](MEMORIA_USUARIO.md).

A voz e a dublagem produzem áudio e recibos técnicos; não aprovam naturalidade,
sincronia labial, estética, tradução ou direitos de voz. O modo aula e o explicador
usam fallback local e não substituem revisão humana.

### REA, vídeo, câmeras e túnel

| Ciclo | Entrega | Spec | Evidência |
|---|---|---|---|
| **R1275** | Catálogo integral e grants locais exatos no túnel MCP | proposed | 13 passam; status da spec defasado |
| **R1276** | Auditoria contrafactual de atenção e abstenção | specified | 7 passam; status da spec defasado |
| **R1294** | Provider nativo Ghidra do REA | implemented | 10 passam (dependem do REA instalado no HOME) |
| **R1326** | Integração governada do `rea-video` ao primário | specified | 60 passam; instalação externa pendente |
| **R1327** | Reels 9:16 explicando o que é qubit | specified | 5 passam: MP4 vertical 1080×1920 (H.264/AAC), legendas PT-BR, hashes dos 6 assets e QA técnico, em `/tmp/opencode/qubit-reels-r1327` (fora do Git); gate técnico, não revisão humana |
| **R1328** | Mitigação isolada das camadas de provedor do REA 6.8.0 | sem campo (“Proposta em 2026-11-24”) | 17 passam (dependem dos artefatos instalados no HOME) |
| **R1329** | Adaptador MediaMTX para fontes RTSP com cofre local | green | 7 passam |
| **R1331** | Cliente de convite com cofre local | green | 5 passam |
| **R1333** | CLI offline para kit de câmeras MediaMTX | green | 5 passam |
| **R1386** | Runtime Playwright MCP isolado | implemented | 4 passam, 1 *skipped* |
| **R1426** | Endurecimento do REA no Core | implemented | 44 passam |

`rea-video` expõe `status`, `doctor`, `summary` e `decompose` sob dry-run por
padrão; `--yes` é necessário para processamento real. A instalação do upstream,
modelos e pesos não é automática. Ver [docs/REA_VIDEO.md](REA_VIDEO.md).

### Workbooks RNA/TEA e artigo v16 (R1282–R1324)

A linha R1282–R1324 produziu versões auditáveis de workbook em Excel e
exportações locais do artigo v16 (R1318, `completed_locally`). Os testes dessas
specs verificam artefatos de `producao_cientifica/` (≈ 1,3 GB, ignorado pelo Git),
então só podem ser executados na máquina de origem e **não foram reexecutados
nesta revisão**. Este documento não afirma conclusão nem pendência dessas etapas:
no front-matter, R1302 e R1303 estão `delivered`; R1301, R1306, R1308,
R1310–R1316, R1320, R1322 e R1324, `specified`; R1304 e R1305, `planned`; e R1318,
`completed_locally`.

### Artigo geográfico de Crateús (R1345–R1364)

Specs `specified` para o artigo modular sobre NDVI e anos secos, com legendas ABNT,
auditoria de DOI, scanners, suporte espacial e PDF. Os dados e mapas R1342 e R1344
passam seus testes; os testes do artigo (10 arquivos) dependem de `projects/` e de
artefatos locais e **não foram reexecutados**. A existência dos dados não conclui o
artigo nem sua revisão editorial.

### Piloto de três domínios (R1404–R1417)

Specs `draft`, sem arquivo de teste no repositório. As evidências ficam em
`/tmp/opencode/domain-runtimes/three-domain-pilot/` (fora do Git): script,
testes locais, PDF com figuras sintéticas e dois painéis de satélite como contexto,
logs e `SHA256SUMS` com 38 entradas, conferido em 03/12/2026 (38/38 `OK`). Os
painéis de satélite são contexto, não medição do piloto, e a revisão humana do PDF
completo continua pendente.

## Executor Claude Code CLI

| Item | Observação em 03/12/2026 |
|---|---|
| Versão | 2.1.336, na instalação gerenciada em `~/.local/share/opencode-core/tools/claude-code/` |
| Autenticação | `claude auth status` → `loggedIn: true`, `authMethod: claude.ai`, feita pelo operador por OAuth |
| Executor do Core | `HarnessRuntime.execute("claude", …)` com um prompt mínimo → `success: true`, modo `cli-read-only` |
| Caminho orquestrado | `network run` sem `--spec` é recusado pelo gate SDD; `ecosystem_text_spec` → `ecosystem_run` **não foi exercitado** |
| Lacuna conhecida | o instalador verificado (`--ignore-scripts --offline`) deixa o `claude` como *stub* na 2.1.336; não corrigido |

Detalhes, procedimento e limites em [Claude Code CLI no Core](CLAUDE_CODE_CLI_CORE.md).

## Limites transversais

- Nenhuma validação científica externa, revisão por pares, PDS4, SPICE,
  efeméride independente, fotometria ou astrometria de precisão foi emitida.
- Nenhum aceite editorial, Qualis, publicação ou upload automático.
- Áudio, vídeo, PDF e render são artefatos técnicos; não são aprovação estética,
  tradução validada ou consentimento de voz.
- Memória do usuário não é fato verificado nem instrução para agentes.
- Configuração de MCP não é disponibilidade; registro de agente não é execução.
- Teste verde é evidência de contrato, não de qualidade científica; e o `status` das
  specs não substitui a execução dos testes.
- Parte da evidência (R1327 e o piloto R1404–R1417) está em `/tmp` desta máquina,
  fora do Git: não é reproduzível a partir de um clone e pode desaparecer com a
  limpeza do diretório.

## Como reproduzir

```bash
# 1. Inventário e saúde estrutural
.venv/bin/python -m marceloclaro.cli doctor

# 2. Conferir os blocos automáticos dos guias e os fluxogramas
.venv/bin/python scripts/reconcile_operational_docs.py --check
.venv/bin/python scripts/sync_readme_flowcharts.py --check

# 3. Testes verificados diretamente nesta revisão (árvore de trabalho)
.venv/bin/python -m pytest tests/test_r1275_tunnel_catalog_local_grants.py \
  tests/test_r1276_metacognitive_attention.py tests/test_r1327_qubit_reels.py \
  tests/test_r1334_agentic_geospatial_adaptation.py -q

# 4. Framework científico (ambiente com astropy e rasterio)
PYTHONPATH=. /tmp/opencode/domain-runtimes/science-unified/.venv/bin/python \
  -m pytest tests/test_r1430_science_framework.py -q
PYTHONPATH=. /tmp/opencode/domain-runtimes/science-unified/.venv/bin/python \
  -m marceloclaro.science.cli verify

# 5. Manifesto do piloto de três domínios (fora do Git)
(cd /tmp/opencode/domain-runtimes/three-domain-pilot && sha256sum --check SHA256SUMS)

# 6. Claude Code CLI
claude auth status
.venv/bin/python -m marceloclaro.cli network status
```

Os itens 4 e 5 usam diretórios de `/tmp` desta máquina; em outro ambiente, use um
virtualenv com as dependências de `requirements-science-framework.txt`.

## Documentos relacionados

- [README principal](../README.md)
- [Índice de documentação](README.md)
- [Manual](../MANUAL.md)
- [Arquitetura](../ARCHITECTURE.md)
- [Progresso](../PROGRESS.md)
- [Framework científico](SCIENCE_FRAMEWORK.md)
- [Claude Code CLI no Core](CLAUDE_CODE_CLI_CORE.md)
- [Memória do usuário](MEMORIA_USUARIO.md)
- [rea-video](REA_VIDEO.md)
- [Dublagem PT-BR](DUBBING_PIPELINE_R1041_R1045.md)
- [Estado anterior R1045](ESTADO_ATUAL_CORE_R1045.md) — histórico
- [Estado anterior R916](ESTADO_ATUAL_CORE_R916.md) — histórico
