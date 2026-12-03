---
spec_id: SPEC-935-R1404
title: Mitigação local dos três domínios científicos
component: domain-runtimes (sandbox local independente de SBN)
status: draft
---

# SPEC-935-R1404 — mitigação local dos três domínios científicos

## Objetivo e critérios verificáveis
Reforçar testes locais separados para Earth observation (CRS/nodata), astronomia (FITS/WCS) e ciência planetária (órbitas heliocêntricas de dois corpos com elementos **sintéticos**). Usar somente o venv científico já existente em `/tmp/opencode/domain-runtimes/science-unified/.venv` e fontes oficiais em consulta somente leitura.

1. Os testes Earth observation existentes 2/2 continuam passando; um novo teste verifica `nodata`, máscara raster e consistência vetorial de CRS.
2. Os testes astronomia existentes 2/2 continuam passando; um novo teste cria FITS/WCS em memória, fixa origem pixel 0 nos dois sentidos, confere `CTYPE/CRVAL/CRPIX/CDELT` e pixel→céu→pixel (TAN sem SIP).
3. O domínio planetário independente, sem código/dados SBN, propaga uma órbita kepleriana elíptica heliocêntrica no **plano orbital**, em `Time` TDB, com `astropy.constants.iau2015.GM_sun` (1.3271244e20 m³/s²); verifica `P=2π√(a³/μ)`, retorno de posição e velocidade em um período, periélio/afélio, energia específica `v²/2−μ/r` e momento específico `x v_y−y v_x` em vários instantes, com tolerâncias explícitas. Entradas inválidas falham claramente.
4. Um teste bloqueia chamadas Python de socket durante a propagação local; a API da órbita explicita `model_only=True` (afirmação sobre o cálculo, **não** certificação da origem dos parâmetros) e não aceita `source_lidvid` real sem etapa distinta de licenciamento, proveniência e validação. Os valores dos testes são sintéticos; a origem de outras entradas não pode ser confirmada pelo modelo. Nunca chamar o resultado de efeméride real validada.
5. O `requirements.lock` combinado mantém SHA-256 e `uv pip check` passa; `/usr/bin/python3` não recebe instalação global ou arquivo `site-packages` novo. O lock unificado não é a união estrita dos ambientes antigos: `whoosh==2.7.4` é exclusivo do smoke geoespacial antigo e está intencionalmente fora do runtime de três domínios, pois nenhuma suíte focal depende dele.
6. O bloqueio de `catch-apis` e `sbn-survey-image-service-aws` permanece até haver licença/permissão por escrito e termos/proveniência dos dados e dump; não executar nem instalar clones, acessar surveys, serviços externos, AWS ou baixar produtos PDS neste ciclo.

## Fluxo TDD e escopo
- **RED:** criar testes em `/tmp/opencode/domain-runtimes/{earth-observation,astronomy,planetary}/test_extended.py` e executar antes da implementação (o planetário deve falhar por módulo ausente). Não alterar os testes originais.
- **GREEN:** implementar somente `/tmp/opencode/domain-runtimes/planetary/orbit.py`, sem instalar dependências. Todas as suítes devem passar em venv combinado.
- **REFACTOR/QA:** conferir SHA-256, `uv pip check`, testes focais repetidos, código-fonte e status dos clones. Revisão jurídica externa não é simulada.
- **Handoff:** documentar comandos por domínio e as evidências que faltam para o usuário escolher entre (a) ciência planetária sintética independente, (b) produto PDS verificado em fase futura e (c) execução SBN com autorização formal.

## Limitações
- Kepler dois corpos no plano orbital não contempla inclinação, perturbações, relatividade, observador, fotometria ou comparações com efemérides JPL; não constitui resultado científico sobre asteroide real.
- Identificadores/DOIs PDS e recomendações de citação não são licença automática do código SBN, autorização do dump nem termo universal dos produtos; acesso a dados reais é fase futura separada.
- Nenhuma modificação no Python gerenciado pelo SO; a forma recomendada de uso é chamar diretamente o `.venv/bin/python`, não depender de injeção global de `PYTHONPATH`.

## Fontes públicas relevantes (somente leitura)
- Política de citação PDS4: https://pds.nasa.gov/datastandards/citing/ — LIDVID e DOI, citações granulares; não equivale a licença de código.
- Catálogo CSS: https://sbn.psi.edu/pds/resource/css.html — descrição, LIDVID e citação do bundle; condições específicas do produto ainda pendentes.
- Evidência existente da lacuna de licenças e dump: `/tmp/opencode/small-bodies/specs/AUDIT-R1385-license-and-data-origin.md`.

## Evidência local e distinção PDS4 (2026-12-01)
- **Identidade:** contrato originalmente redigido como R1402, renomeado para **R1404** ao detectar `SPEC-935-R1402-voice-hardening.md` de outro trabalho. Os nomes dos logs `*-r1402.log` são históricos, não uma reivindicação sobre a spec de voz; esta renomeação não cria um histórico TDD selado para R1404.
- RED anterior preservado em `/tmp/opencode/domain-runtimes/planetary/red-r1402.log` (módulo ausente) e `red-refactor-r1402.log` (ausência de `State.model_only`). Após o ajuste de `orbit.py`, os logs `green-final-r1402.log` de cada domínio registram Earth observation **3/3**, astronomia **3/3**, planetário **4/4** com o venv combinado; são suítes sintéticas, não testes de dados reais nem prova de correção científica externa.
- `uv pip check --python /tmp/opencode/domain-runtimes/science-unified/.venv/bin/python`: 23 pacotes compatíveis. SHA-256 do `requirements.lock`: `3de7a8a80f75e4ad49ba70bf18f7378e86c50b323e2aeeda287cdeb6724f4e5c`. O Python do SO segue sem os três pacotes; os dois clones SBN continuam nos commits de R1385, sem `LICENSE` local e com `git status --porcelain` vazio; **nenhum clone foi executado**. A asserção de ausência de rede no teste planetário cobre apenas `socket`/`urllib` Python durante `propagate`, não é firewall nem prova de ausência de todo acesso de rede.
- Os trechos *PDS4 Concepts* e *Data Provider's Handbook* 1.26.0 fornecidos pelo usuário são **orientação conceitual, não termos para software/dados**. Concepts §§7–8 distingue label XML, produto, coleção, bundle, LID e LIDVID. Handbook §§5.5, 11.1–11.4 distingue DOI de LIDVID e validação de label (XSD/Schematron), conteúdo do objeto, ciência e arquivo; §14.2 exige conferir licença **do produto concreto**, pois nem todo produto NASA é CC0. Um teste de órbita sintética não executa nenhuma dessas quatro validações PDS sobre produto real. O §13.1.2 descreve MD5 para transferência ao PDS: o SHA-256 deste lock é apenas evidência **local** e não substitui checksum/manifesto da entrega PDS; não há entrega aqui.
- **Inconsistência de versão bibliográfica:** em consulta somente leitura de 2026-12-01, o DOI `10.17189/hrqk-7364` resolve no DataCite para *Concepts 1.25.0* (2025; LIDVID `urn:nasa:pds:system_bundle:document_pds4_standards:concepts_1.25.0::1.0`); `10.17189/695t-zr63` resolve para *Handbook 1.25.0* (2025; LIDVID `urn:nasa:pds:system_bundle:document_pds4_standards:dph_1.25.0::1.0`). **Não citar esses DOI como identificação verificada dos excertos 1.26.0**; checar publicação oficial/LIDVID correspondentes antes de citar v1.26. A licença CC0 indicada no registro de cada **documento** não se estende a clones SBN, dumps nem a qualquer produto de survey por inferência. O excerto Concepts apresenta ainda capa em 2026-04-01 e log 1.26.0 em 2026-05-01: data da versão precisa de reconciliação.
- `python3 -m marceloclaro.cli doctor` no Python padrão falhou por ausência de `whoosh`; o diagnóstico repetido com `.venv/bin/python` do repositório mostrou 17 verificações `pass`, cinco `warn` (provedores/runtimes opcionais), zero `fail`, estado geral `degraded`. Não instalar `whoosh` no Python do SO nem adicionar essa dependência ao venv científico somente para o doctor. A spec R1404 é carregada como **draft** com seis critérios narrativos, mas sem critérios executáveis associados ao runner do Core: `SpecVerifier.verify(..., require_red_history=False)` retornou `verified=false`, `0/0`, `criteria_only`, `red_history_valid=false`. Assim, o gate SDD/TDD automático com histórico selado **não passou**; os logs RED/GREEN e a inspeção local são evidência delimitada, não validação externa nem aceite PDS.
