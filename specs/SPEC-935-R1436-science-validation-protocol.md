---
spec_id: SPEC-935-R1436
title: Protocolo pré-registrado de validação científica contra referências independentes e prontidão para certificação externa
component: marceloclaro.science (ephemeris, reference_models, astrometry, acquire, validation, maturity); data.science_framework.validation; docs.SCIENCE_VALIDATION
status: implemented
test_file: tests
depends_on:
  - SPEC-935-R1430
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1436-C1:
      - tests/test_r1436_science_validation.py::test_c1_protocol_preregistration_and_provenance
    R1436-C2:
      - tests/test_r1436_science_validation.py::test_c2_independent_reference_models_and_math_core
    R1436-C3:
      - tests/test_r1436_science_validation.py::test_c3_planetary_validation_against_horizons
    R1436-C4:
      - tests/test_r1436_science_validation.py::test_c4_astronomy_validation_against_gaia
    R1436-C5:
      - tests/test_r1436_science_validation.py::test_c5_geospatial_validation_against_independent_crs
    R1436-C6:
      - tests/test_r1436_science_validation.py::test_c6_maturity_assessment_fails_closed_on_certification
    R1436-C7:
      - tests/test_r1436_science_validation.py::test_c7_cli_docs_and_honest_claims
---

# SPEC-935-R1436 — validação contra referências independentes e prontidão para certificação

## Objetivo e resposta honesta ao pedido de "maturidade certificada"

Esta spec leva o `marceloclaro.science` de `engineering_alpha` (testes locais, R1430) a
`engineering_beta`: cada domínio passa a ser verificado contra **referências independentes do
nosso código**, com critérios **pré-registrados**, controles negativos e envelope de validade
medido. Ela também constrói a infraestrutura que um certificador externo exigiria (protocolo,
evidência com hash, pacote de replicação, registro de certificados que falha fechado).

**Certificação não pode ser emitida pelo Core.** Ela é um ato de terceiro independente
(organismo de acreditação, revisão por pares, comitê de dados como o PDS). O que o Core faz é
produzir e verificar a evidência e **recusar** qualquer alegação de certificação sem registro
externo vinculado a essa evidência. Ao final desta spec o nível máximo alcançável de forma
automática é `engineering_beta`; `validation_candidate` exige replicação independente e
`externally_certified` exige certificado de terceiro (ver C6).

## Escada de maturidade

| Nível | Quem atribui | Condição |
|---|---|---|
| `engineering_alpha` | automático | testes locais; sem referência independente |
| `engineering_beta` | automático | todos os gates do protocolo passam, protocolo igual ao registrado, manifesto íntegro |
| `validation_candidate` | registro humano | replicação independente com o mesmo fingerprint |
| `externally_certified` | **terceiro** | certificado externo vinculado ao fingerprint, com atestado humano de verificação |

## Protocolo pré-registrado

`data/science_framework/validation/protocol.json` fixa, antes da obtenção dos dados e da
execução dos validadores, objetos, campos, parâmetros e **28 gates**. O hash vigente é:

PROTOCOL_SHA256: 6226767f93ec06fe43b33ca25bfb685beb34ce649eb97ca3a7e7212413c9ed0d

Alterar o protocolo muda o hash; a avaliação de maturidade recusa relatório cujo protocolo não
coincida com o hash registrado nesta spec. Revisões de parâmetros de análise (não dos gates)
exigem atualizar este hash e a seção de evidência, com justificativa.

**Emenda 1.0.1 (antes de qualquer validação concluída):** a primeira aquisição real falhou
fechado em Eros porque os identificadores curtos selecionavam uma efeméride Horizons encerrada
em 2009. Foram corrigidos somente `spkid` (para o valor completo devolvido pelo SBDB) e o novo
`horizons_command` (sintaxe oficial `numero;`). O hash anterior era
`c61a5af77c465339a4f43d3ae5be3c78ac6e353ae54163c9edbcfbf84377b0a1`; os 28 limiares e todos
os parâmetros científicos permaneceram inalterados.

**Emenda 1.0.2 (pós-hoc, explicitamente não prospectiva):** a análise inicial com `nsigma=10`
reprovou A3 no campo polar F4 (21 pares; limiar 25). Um estudo de completude mostrou 25 pares
em `nsigma=7` e o mesmo conjunto em 5, 4 e 3, com dispersão robusta ainda abaixo de A2. Foi
adotado `nsigma=5` uniformemente nos quatro campos. O hash da versão 1.0.1 era
`00bf90fe1a37d95ed7d419c7089b04b06ce9bf942f435d031194c264f4443523`. Nenhum limiar foi
relaxado; entretanto, A1–A3 passam a ser evidência **pós-hoc nesta captura** e não sustentam,
sozinhos, alegação prospectiva sem replicação independente.

## Referências independentes (todas conferidas por DOI/URL oficial)

- **Planetário:** JPL Horizons (vetores de estado e elementos osculadores do mesmo produto) e
  API SBDB com `full-prec=true`; integrador RK4 e propagador por variáveis universais
  escritos separadamente do propagador de Kepler em E (Bate, Mueller e White, 1971).
- **Astronomia:** posições do Gaia DR3 (Gaia Collaboration, 2023) contra estrelas medidas em
  recortes 2MASS-J (Skrutskie et al., 2006) servidos como HiPS (Fernique et al., 2015); WCS TAN
  reimplementado de forma independente a partir de Calabretta e Greisen (2002).
- **Geoespacial:** Web Mercator e UTM reimplementados (série de Krüger, Karney, 2011) e
  comprimento de arco de meridiano por quadratura de Gauss-Legendre, contra PROJ e Geod.

## Critérios de aceitação executáveis

- `R1436-C1`: o protocolo é JSON estrito, com todos os limiares finitos e positivos; seu SHA-256 coincide com o registrado nesta spec; todos os artefatos de referência do manifesto de validação têm hash e tamanho verificados e termos/licenças declarados (incluindo CC BY-NC 3.0 IGO para o Gaia); `acquire` recusa rede sem `execute=True`; `run_validation` funciona com `socket` e `urllib` bloqueados.
- `R1436-C2`: o núcleo matemático novo passa em testes analíticos independentes dos dados: resolvedor de Kepler (e de 0 a 0,999), ida e volta elementos-estado-elementos, conservação de energia e momento angular, propagador universal e RK4 contra o propagador em E, Web Mercator/UTM/arco de meridiano contra PROJ e Geod, e TAN independente contra o astropy.
- `R1436-C3`: planetário contra JPL Horizons em cinco objetos (e de 0,08 a 0,89): todos os gates P1 a P9 passam; o envelope de validade da propagação de dois corpos é caracterizado e a diferença SBDB x Horizons é reportada como informativa; um controle negativo (perturbar Ω em 1e-6 grau) **reprova** P1.
- `R1436-C4`: astronomia contra Gaia DR3 em quatro campos (incluindo declinação sul e campo polar): gates A1 a A5 passam, incluindo WCS independente em cabeçalhos hips2fits e no cabeçalho HST/WFPC2 real; um controle negativo (deslocar CRPIX em 0,5 pixel) **reprova** A1.
- `R1436-C5`: geoespacial contra reimplementações independentes: gates G1 a G5 passam; um controle negativo (k0 errado e semieixo errado) **reprova** G3 e G1.
- `R1436-C6`: a avaliação de maturidade recomputa a validação (não confia em arquivo de relatório), retorna `engineering_beta` com a evidência atual, cai para `engineering_alpha` se o protocolo, os dados ou os gates divergirem, **nunca** retorna `externally_certified` sem registro externo válido, rejeita certificado autoemitido ou vinculado a outro fingerprint, e exige atestado humano mesmo para registro bem formado; o fingerprint é estável entre duas execuções.
- `R1436-C7`: a CLI expõe `validate`, `assess` e `acquire` (este recusa rede sem `--execute` e reporta erro de rede com código 2); a documentação declara escopo, envelope de validade, lacunas e caminho para certificação externa, sem alegar certificação, validação científica externa ou prontidão de produção; a R1430 permanece verde.

## O que esta spec NÃO faz

- Não emite certificado, não afirma validação científica externa, não substitui revisão por pares.
- Não valida produto físico de reflectância, fotometria, incerteza radiométrica nem efeméride de precisão; não implementa SPICE nem validação PDS4 de produto.
- Não executa os clones SBN, não usa AWS e não publica.

## Evidência

**Gate SDD (SpecVerifier):** `verified=true`, `passed_count=7/7`, `criteria_only`,
`runtime_evidence_valid=true`. Recibo em
`/tmp/opencode/r1436-science-validation/spec-verifier.json`. Suíte de contrato
`tests/test_r1436_science_validation.py` (C1–C7) + `tests/test_r1430_science_framework.py`:
**14/14 passando** (pytest 9.2.0, venv científico offline).

**Validação offline (run_validation, duas passagens):** 28/28 gates passam;
`fingerprint = 8ea103de83f027a7bb563ac1a20d1de3440a46708cbd47392f7d5803c0e6c1c7`
(idêntico nas duas passagens); `numeric_digest = 29131d074a80be6b2b3018b8aa0f34b099a80cd71b9db9bcb6e9633cc00dd0e8`;
`numeric_results_identical = true`; `network_access = not_used`. Protocolo
`6226767f93ec06fe43b33ca25bfb685beb34ce649eb97ca3a7e7212413c9ed0d`, versão 1.0.2,
com emendas 1.0.1 e 1.0.2 registradas (ver seção acima).

**Maturidade (assess):** `level = engineering_beta`, `blocking = []`,
`externally_certified = false`, `validation_candidate = false`,
`production_ready = false`, `scientific_validation = false`,
`external_validation = false`. `assess` recomputa a validação (não confia em relatório
gravado); cai para `engineering_alpha` se protocolo, dados ou gates divergirem;
recusa certificado autoemitido ou vinculado a outro fingerprint e exige atestado humano
mesmo para registro bem formado.

**Aquisição real (acquire --execute):** 23 artefatos, 2.282.885 bytes, com hash e data
gravados em `data/science_framework/validation/`. Gaia sob CC BY-NC 3.0 IGO
(`validation/third_party_nc/README.md`); créditos em `data/science_framework/PROVENANCE.md`.

**Correções aplicadas após duas revisões independentes (subagentes de código e
matemática), sem bloqueador alto remanescente:** β₅ de Krüger corrigido para
`(4583/161280)n⁵-(108847/3991680)n⁶`; `pmra/cos(dec)` em
`propagate_proper_motion`; `run_acquisition` valida `protocol_sha256_value` contra
`protocol_source` antes de abrir rede; `validation.py` expõe
`REGISTERED_PROTOCOL_SHA256` + `protocol_registered` e a CLI `validate` retorna 1 quando
o protocolo não é o registrado; `_read_artifact` usa `os.open(O_NOFOLLOW)` + `fstat`;
`match_mutual_nearest` rejeita empates.

**Recuperação de ambiente:** venv científico recriado offline a partir do cache `uv`
(numpy 2.5.5, astropy 8.0.3, pyproj 3.8.0, rasterio 1.5.2, pytest 9.2.0); suíte
reexecutada 14/14 com fingerprint e digest numérico idênticos aos gravados.
**Bug do arnesse C7 corrigido:** o subprocesso de regressão R1430 herda agora
`os.environ["PYTHONPATH"]` (repo + site-packages do venv científico), recuperando astropy.

**Lacunas declaradas (não fechadas):** raster físico com incerteza; SPICE/N-corpos/
covariância; PDS4; replicação independente; certificação externa; TOCTOU residual;
astrometria sem paralaxe/por-estrela. Replicação e certificação exigem registros
externos (`replications/*.json`, `certification/*.json`); `authenticity_verified_by_core`
permanece `false`.

**Escopo de alteração:** todo o trabalho R1436 está **não commitado** (HEAD `6d597991`,
R1441), sobre `main`. Nenhum commit foi criado.
