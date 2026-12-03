# Estado atual do Core — R1430 (03/12/2026)

Retrato documental do checkout de **03/12/2026**, com base de código em
`16a046ca`. Este documento descreve o que existe e o que está apenas
especificado; **não** é certificação de disponibilidade, qualidade científica,
aceite editorial ou validação externa.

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

## Entregas recentes por domínio

Os estados abaixo reproduzem o campo `status` da respectiva spec. “Implementado”
significa que o contrato e o código existem no checkout; não significa que a
suíte completa tenha sido reexecutada nesta revisão documental.

### Ciência local e geoespaço

| Ciclo | Entrega | Estado |
|---|---|---|
| **R1335** | Capacidade persistente de processamento geoespacial no Core | implementado |
| **R1336** | Pipeline de mapa topográfico com DEM Terrarium real | implementado |
| **R1342** | Série NDVI MODIS e recuperação pós-seca em Crateús–CE | implementado |
| **R1344** | Mapas NDVI cartográficos dos pares seco→seguinte | implementado |
| **R1430** | Base persistente do framework científico planetário, geoespacial e astronômico | implementado (engenharia local) |

O pacote `marceloclaro.science` oferece APIs para GeoTIFF, FITS, WCS, SBDB e
corpo orbital, com manifesto de procedência e verificação de hash. A CLI
`python -m marceloclaro.science.cli` exige dependências científicas opcionais
(`astropy`, `rasterio`, entre outras); no `.venv` mínimo do Core ela falha
fechado se essas dependências não estiverem no ambiente usado. O estado correto
é **engenharia local validada**, não framework científico certificado. Ver
[docs/SCIENCE_FRAMEWORK.md](SCIENCE_FRAMEWORK.md).

### Voz, dublagem e memória declarativa

| Ciclo | Entrega | Estado |
|---|---|---|
| **R1370** | Tradução e dublagem de vídeo PT-BR governada | implementado |
| **R1371** | Ponte de voz para OpenCode CLI em WSL2 | implementado |
| **R1374** | Validação operacional de TTS Piper em WSL2 | implementado |
| **R1377** | Integração global da voz Piper no TUI do OpenCode | em progresso |
| **R1378** | Fallback local para modelos OpenCode Go com falha regional | implementado |
| **R1379** | Plugin de voz Piper na API TUI V2 | implementado |
| **R1393** | Smoke do plugin de voz no host OpenCode V2 | implementado |
| **R1395–R1407** | Narração discreta, estilo JARVIS, briefing, robustez, fallback e eventos de ferramenta | implementado |
| **R1410–R1423** | Briefing didático, vínculo sessão-tarefa, dossiê falado, modo aula e explicador local | implementado |
| **R1424** | Memória declarativa do usuário e importação da exportação do Claude | implementado |
| **R1425** | Skill de artigo científico de alto impacto | implementado |
| **R1427–R1429** | Autoinicialização do endpoint LLM, conteúdo no escopo e mitigações de segurança | implementado |

A memória declarativa é **declaração**, não evidência: entradas levam
`epistemic_state: UNVERIFIED` e `scope: personalization`. Fica fora do
repositório, com diretório `0700` e arquivo `0600`. Ver
[docs/MEMORIA_USUARIO.md](MEMORIA_USUARIO.md).

A voz e a dublagem produzem áudio e recibos técnicos; não aprovam naturalidade,
sincronia labial, estética, tradução ou direitos de voz. O modo aula e o
explicador usam fallback local e não substituem revisão humana.

### REA, vídeo e câmeras

| Ciclo | Entrega | Estado |
|---|---|---|
| **R1294** | Restauração isolada do provider nativo Ghidra no REA 6.8.0 | implementado |
| **R1326** | Integração governada do `rea-video` ao primário | contrato no Core; instalação externa pendente |
| **R1329** | Adaptador MediaMTX para fontes RTSP com cofre local | verde |
| **R1331** | Cliente de convite com cofre local e endpoint configurável | verde |
| **R1333** | CLI offline para kit de câmeras MediaMTX | verde |
| **R1386** | Restauração isolada do runtime Playwright MCP | implementado |
| **R1426** | Endurecimento do REA no Core (CLI, Evidence, admissão, descoberta e configuração) | implementado |

`rea-video` expõe `status`, `doctor`, `summary` e `decompose` sob dry-run por
padrão; `--yes` é necessário para processamento real. A instalação do upstream,
modelos e pesos não é automática. Ver [docs/REA_VIDEO.md](REA_VIDEO.md).

### Workbooks RNA/TEA e artigo v16

A linha R1295–R1324 produziu versões auditáveis de workbook em Excel e
exportações locais do artigo v16 (R1318, `completed_locally`). Várias etapas
posteriores continuam `specified` ou `planned`: R1301, R1304–R1306, R1308,
R1310–R1316, R1320, R1322 e R1324. Elas não devem ser apresentadas como
concluídas.

### Artigo geográfico de Crateús

R1345–R1364 especificam o artigo modular sobre NDVI e anos secos, com legendas
ABNT, auditoria de DOI, scanners, suporte espacial e PDF. Essas etapas são
**especificadas**; a existência dos dados e mapas R1342/R1344 não conclui o
artigo nem sua revisão editorial.

## Especificado ou em andamento

| Frente | Estado | Limite atual |
|---|---|---|
| R1275 — catálogo e grants do túnel MCP | proposto | não implementado |
| R1276 — auditoria de atenção e abstenção | especificado | não é mecanismo de verdade |
| R1334 — adaptação do curso geospatial | red | RED registrado; não concluído |
| R1345–R1364 — artigo de Crateús | especificado | dados/mapas existem; artigo e revisão pendentes |
| R1377 — voz no TUI | em progresso | integração local, não validação de qualidade |
| R1404–R1417 — piloto de três domínios | draft | PDF, figuras e satélite ainda em aberto |
| R1327 — Reels de qubit | especificado | não renderizado nesta revisão |

## Limites transversais

- Nenhuma validação científica externa, revisão por pares, PDS4, SPICE,
  efeméride independente, fotometria ou astrometria de precisão foi emitida.
- Nenhum aceite editorial, Qualis, publicação ou upload automático.
- Áudio, vídeo, PDF e render são artefatos técnicos; não são aprovação estética,
  tradução validada ou consentimento de voz.
- Memória do usuário não é fato verificado nem instrução para agentes.
- Configuração de MCP não é disponibilidade; registro de agente não é execução.

## Como reproduzir

```bash
# 1. Inventário e saúde estrutural
.venv/bin/python -m marceloclaro.cli doctor

# 2. Conferir os blocos automáticos dos guias
.venv/bin/python scripts/reconcile_operational_docs.py --check

# 3. Recontar superfícies
.venv/bin/python - <<'PY'
import json
c = json.load(open('opencode.json', encoding='utf-8'))
print(len(c['agent']), len(c['mcp']), len(c['command']))
PY

# 4. Ver o estado documental desta revisão
git log -1 --oneline
```

## Documentos relacionados

- [README principal](../README.md)
- [Índice de documentação](README.md)
- [Manual](../MANUAL.md)
- [Arquitetura](../ARCHITECTURE.md)
- [Progresso](../PROGRESS.md)
- [Framework científico](SCIENCE_FRAMEWORK.md)
- [Memória do usuário](MEMORIA_USUARIO.md)
- [rea-video](REA_VIDEO.md)
- [Dublagem PT-BR](DUBBING_PIPELINE_R1041_R1045.md)
- [Estado anterior R1045](ESTADO_ATUAL_CORE_R1045.md) — histórico
- [Estado anterior R916](ESTADO_ATUAL_CORE_R916.md) — histórico
