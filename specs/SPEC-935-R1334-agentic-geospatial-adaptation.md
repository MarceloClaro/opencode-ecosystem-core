---
spec_id: SPEC-935-R1334
title: Adaptação auditável do curso Agentic Coding for Geospatial ao Core
component: projects.agentic_geospatial_adaptation.pipeline
status: red
test_file: tests/test_r1334_agentic_geospatial_adaptation.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1334-CONVERT:
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_html_to_markdown_strips_noise_and_preserves_structure
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_real_source_markdown_contains_all_six_modules_and_license
    R1334-AUDIT:
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_audit_extracts_license_dois_domains_and_trackers
    R1334-DETERMINISM:
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_conversion_is_deterministic_and_offline
    R1334-DOCS:
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_validate_documents_requires_attribution_and_forbids_overclaim
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_validate_documents_rejects_empty_input
    R1334-CLI:
      - tests/test_r1334_agentic_geospatial_adaptation.py::test_cli_writes_markdown_and_audit
---

# SPEC-935-R1334 — Adaptação auditável do curso Agentic Coding for Geospatial ao Core

## Objetivo

Converter a página canonical do curso em Markdown estruturado, produzir um mapa
curricular em português, mapear os padrões didáticos do curso para mecanismos
reais do OpenCode Ecosystem Core e auditar fontes, licença e atribuição — com
todas as etapas determinísticas, offline e verificáveis por testes.

## Contrato

1. A fonte canonical é `https://courses.spatialthoughts.com/agentic-coding-geospatial.html`,
   conservada em `projects/agentic-geospatial-adaptation/source/course.html` com SHA-256 registrado.
2. `html_to_markdown(html)` remove `script`, `style`, navegação, sumário automático
   (`id="TOC"`), comentários e trechos de analytics; preserva títulos `h1`–`h6`,
   parágrafos, listas, blockquotes, tabelas, links com entidades HTML decodificadas,
   imagens com `alt` e blocos de código com a linguagem declarada na classe CSS.
3. `audit_sources(html)` devolve, de forma determinística: hash da fonte, domínios,
   contagem de URLs, links DOI, URLs `http://` inseguras, detectores de rastreamento,
   menção de licença e trechos de atribuição.
4. `validate_documents(docs)` falha fechado quando falta atribuição obrigatória
   (`Ujaval Gandhi`, `Spatial Thoughts`, `CC BY 4.0`), quando o documento de
   adaptação não contém as seções exigidas ou quando há linguagem de validação
   externa/qualidade garantida.
5. A CLI `python -m agentic_geospatial_adaptation.pipeline --html <arquivo> --out-dir <dir>`
   grava `course.md` e `source_audit.json` sem abrir socket nem instalar pacotes.

## Critérios de aceitação executáveis

- `R1334-CONVERT`: ruído removido; os seis módulos, créditos, referências e licença presentes.
- `R1334-AUDIT`: licença, DOIs, domínios e rastreadores extraídos da fonte real.
- `R1334-DETERMINISM`: duas execuções produzem bytes idênticos sem rede.
- `R1334-DOCS`: documentos exigem atribuição, seções de adaptação e ausência de overclaim.
- `R1334-CLI`: artefatos gravados com código de saída zero.

## Limites e não objetivos

- Não baixar nem executar o pacote de dados do curso, notebooks, skills de terceiros
  ou binários; o ZIP local apenas foi inventariado.
- Não criar nem registrar agentes/skills permanentes no catálogo do Core: a
  adaptação é proposta documental, não ativação de capacidade.
- Não declarar validação externa, aprovação editorial, nota ou equivalência de
  desempenho entre Claude Code e OpenCode.
- Não copiar código de terceiros; a conversão usa apenas a biblioteca padrão Python.
- Os testes são offline e não leem credenciais.

## Verificação

Registrar RED antes da implementação e GREEN depois. Executar
`.venv/bin/python -m pytest tests/test_r1334_agentic_geospatial_adaptation.py -q`,
a CLI sobre a fonte fixada, `.venv/bin/python -m marceloclaro.cli doctor` e
`git diff --check`.
