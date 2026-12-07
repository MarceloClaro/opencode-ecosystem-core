# Validação científica contra referências externas independentes do código — R1436

> **Estado:** 04/12/2026, protocolo 1.0.2, framework 0.2.0. O nível automático
> alcançado é `engineering_beta`. Isto **não é certificação**, revisão por
> pares, validação científica externa ou prontidão para produção.

## 1. O que foi pré-registrado e o que foi emendado

O arquivo `data/science_framework/validation/protocol.json` fixa objetos,
campos, parâmetros e 28 verificações agrupadas em 20 gates. O SHA-256 vigente é:

```text
6226767f93ec06fe43b33ca25bfb685beb34ce649eb97ca3a7e7212413c9ed0d
```

O hash também está registrado na SPEC-935-R1436 e no código de avaliação. Um
protocolo diferente derruba a avaliação para `engineering_alpha`. O registro no
repositório fornece rastreabilidade local, mas não é um carimbo público
independente; para isso seria necessário depositar o hash em um repositório
externo com data confiável.

Duas emendas foram preservadas no próprio protocolo, sem apagar a história:

1. **1.0.1 — identificadores, antes de uma validação concluída.** A aquisição
   falhou fechado em Eros porque o identificador curto selecionava uma
   efeméride encerrada em 2009. Foram usados os SPK-IDs completos do SBDB e a
   sintaxe Horizons `numero;`. Nenhum limiar mudou.
2. **1.0.2 — completude, pós-hoc.** Com S/N 10, F4 teve 21 pares e reprovou A3
   (mínimo 25). S/N 7 produziu 25 pares; S/N 5, 4 e 3 mantiveram os mesmos 25.
   S/N 5 foi adotado uniformemente, sem alterar A1–A3. Portanto, **A1–A3 são
   evidência pós-hoc nesta captura**, não uma confirmação inteiramente
   prospectiva. Uma replicação independente deve repetir a seleção sem novo
   ajuste.

## 2. Como executar sem rede

```bash
python -m marceloclaro.science.cli validate \
  --output data/science_framework/validation/report.json
python -m marceloclaro.science.cli assess \
  --output data/science_framework/validation/assessment.json
```

Os dois comandos leem somente arquivos locais. `validate` executa os domínios
duas vezes, confere todos os hashes e exige fingerprint e valores idênticos.
`assess` **recomputa** a validação; não confia no relatório JSON gravado. Os
testes também rodam com `socket` e `urllib` bloqueados. O relatório declara
`protocol_registered`; `validate` retorna código 1 se todas as checagens passarem
sob um protocolo diferente do registrado, evitando apresentar uma raiz alternativa
como evidência aceita.

A aquisição é um comando separado e exige consentimento explícito:

```bash
python -m marceloclaro.science.cli acquire --execute --root /caminho/novo
```

Sem `--execute`, a saída é erro e código 2. A aquisição aceita somente HTTPS
para JPL, ESA e CDS, não envia credenciais ou dados pessoais, recusa
sobrescrita e grava URL, data, tamanho e SHA-256. A captura atual contém 23
artefatos e 2.282.885 bytes, obtidos em 04/12/2026.

## 3. Resultados medidos

Relatório: `data/science_framework/validation/report.json`.

- **28/28 checagens do protocolo aprovadas**, agrupadas em 20 gates e incluindo
  R1; isso não equivale a 28 confirmações científicas independentes.
- Fingerprint: `8ea103de83f027a7bb563ac1a20d1de3440a46708cbd47392f7d5803c0e6c1c7`.
- Duas execuções produziram o mesmo fingerprint e o mesmo resumo SHA-256 dos
  valores numéricos.
- `assess`: `engineering_beta`, `blocking=[]`, `externally_certified=false`,
  `production_ready=false`, `scientific_validation=false`.

### 3.1 Planetário — JPL Horizons e SBDB

Cinco objetos cobrem excentricidades de 0,07969 (Ceres) a 0,88967 (Phaethon).
Vetores e elementos vêm do mesmo produto Horizons, heliocêntrico, eclíptico
J2000, JD TDB, au e au/dia. O parâmetro gravitacional usado na propagação é
\(n^2a^3\), calculado dos próprios elementos Horizons.

| Gate | Pior valor medido | Limiar |
|---|---:|---:|
| P1, posição na época | 2,146e-15 au | 1e-11 au |
| P2, velocidade relativa na época | 1,422e-15 | 1e-9 |
| P3, variáveis universais × Kepler | 2,360e-15 au | 1e-10 au |
| P4, RK4 × Kepler | 3,589e-13 au | 1e-8 au |
| P5, deriva de energia/momento angular | 3,109e-15 | 1e-12 |
| P7, inversão: \(a\), \(e\), ângulos | 2,887e-15; 6,245e-16; 5,684e-13° | 1e-10; 1e-10; 1e-9° |
| P8, dispersão de GM; GM × IAU 2015 | 1,832e-15; 3,110e-10 | 1e-9; 1e-6 |
| P9, SBDB: período/movimento; q/ad | 1,555e-10; 4,465e-16 | 1e-8; 1e-12 |

P6 também passou: cinco objetos, \(e_{max}=0,88967\ge0,8\) e
\(e_{min}=0,07969\le0,1\). P7 compara apenas grandezas da mesma órbita e avança
\(M(t)=M_0+n(t-t_0)\); elementos osculantes de datas diferentes não são
tratados como constantes.

**O envelope de validade de dois corpos frente ao Horizons.** Para cada requisito
de posição, a tabela dá o maior deslocamento testado no qual ambos os sentidos
(+/-) satisfazem o requisito. Zero significa que nem +/-30 dias bastam. Isto é
caracterização, não gate:

| Objeto | 1e-6 au | 1e-5 au | 1e-4 au | 1e-3 au |
|---|---:|---:|---:|---:|
| Ceres | 0 d | 30 d | 90 d | 360 d |
| Vesta | 0 d | 30 d | 180 d | 360 d |
| Eros | 0 d | 30 d | 180 d | 360 d |
| Icarus | 0 d | 30 d | 180 d | 360 d |
| Phaethon | 0 d | 30 d | 180 d | 360 d |

A diferença SBDB × Horizons na época ficou entre 7,1e-10 e 2,7e-8 au e é apenas
informativa: são soluções orbitais JPL distintas. Não se deve usar essa
comparação como se fosse erro de arredondamento.

### 3.2 Astronomia — Gaia DR3 contra estrelas em recortes 2MASS-J

Quatro campos incluem declinação sul e um campo polar. O Gaia DR3 (época 2016,0)
foi propagado linearmente para a época de análise 1999,5, com movimento próprio
total limitado a 30 mas/ano. Como o Gaia publica \(\mu_{\alpha*}=\dot\alpha\cos\delta\),
a ascensão reta usa \(\Delta\alpha=\mu_{\alpha*}\Delta t/\cos\delta\); uma revisão
independente corrigiu a omissão inicial desse divisor. A correspondência exige
vizinho mais próximo mútuo em até 2″, rejeita empates e não ajusta o WCS pelos
resíduos.

| Campo | Detectadas | Pares | Mediana RA*cos(Dec), Dec (″) | Dispersão robusta RA, Dec (″) |
|---|---:|---:|---:|---:|
| F1 | 174 | 96 | -0,033; -0,031 | 0,154; 0,121 |
| F2 | 100 | 75 | -0,005; -0,077 | 0,183; 0,101 |
| F3 | 125 | 77 | -0,005; +0,034 | 0,144; 0,122 |
| F4 polar | 56 | 25 | -0,0001; -0,119 | 0,115; 0,147 |

A1 exige offsets medianos <=0,25″; A2, dispersão <=0,5″; A3, ao menos 25 pares
por campo; A5, quatro campos. Todos passam no protocolo 1.0.2, com a ressalva
pós-hoc já declarada.

O WCS TAN foi reimplementado por geometria vetorial e comparado ao astropy em
uma grade de 21×21 pontos para os quatro recortes e para o HST/WFPC2 real. A4
passou com pior diferença pixel-céu de 7,106e-14° e pior ida/volta céu-pixel de
3,223e-9 px. Isso valida a convenção matemática TAN nesses cabeçalhos, não toda
a família FITS-WCS nem distorções SIP.

### 3.3 Geoespacial — PROJ/Geod e modelos reimplementados

Foram usados 2.000 pontos determinísticos (semente 20261204), latitudes de -80°
a 84°, e 50 pares de arco de meridiano.

| Gate | Pior erro | Limiar |
|---|---:|---:|
| G1, Web Mercator direta | 3,353e-8 m | 1e-6 m |
| G2, Web Mercator inversa | 2,842e-14° | 1e-8° |
| G3, UTM pela série de Krüger | 7,469e-9 m | 1e-3 m |
| G4, UTM inversa | 1,137e-13° | 1e-8° |
| G5, arco por Gauss-Legendre | 3,725e-9 m | 1e-6 m |

Uma checagem Fourier em alta precisão, independente de PROJ, verificou os
coeficientes \(\alpha_j\) dentro de aproximadamente 3e-17 rad. A revisão
matemática identificou um erro em \(\beta_5\) que os limiares G3/G4 não
detectavam; após a correção para \(4583/161280\,n^5-108847/3991680\,n^6\), a
composição das séries direta/inversa caiu de 2,49e-15 para 8,29e-17 rad (cerca
de 0,53 nm no raio retificante, somente nessa checagem pontual). Esse valor não
é o erro global: o pior G4 na amostra de 2.000 pontos é 1,137e-13°. A
implementação permanece truncada, com
termos explícitos até \(n^5\) e alguns termos \(n^6\); esses números não são
prova formal completa da série em todas as latitudes/longitudes.

### 3.4 Classe de cada evidência

- **Referência externa ao código:** P1/P2 usam Horizons; A1–A3 comparam imagem
  2MASS e catálogo Gaia; G1–G5 comparam implementações próprias a PROJ/Geod.
  Os produtos JPL são da mesma instituição e não constituem replicação
  institucional independente.
- **Algoritmo cruzado:** P3 e P4 comparam propagadores distintos; A4 compara a
  convenção TAN própria ao astropy nos mesmos cabeçalhos.
- **Consistência interna/identidade:** P5 mede invariantes, P7 é sobretudo
  ida-e-volta da mesma órbita (mais a inversão Horizons na época), e P9 confere
  identidades dos campos SBDB. Eles detectam erros de implementação, não
  validam a física externa.
- **Determinismo local:** R1 executa `compute()` duas vezes no mesmo processo e
  com as mesmas entradas. Não é execução em outra máquina nem replicação
  independente; essa é exigência separada para `validation_candidate`.

## 4. Controles negativos

A suíte não testa somente o caminho feliz:

- perturbar o nó de Ceres em 1e-6° reprova P1; trocar nó e argumento do
  periélio produz erro >1e-3 au;
- deslocar CRPIX em 0,5 px reprova A1, e um erro origem-0/origem-1 de 1 px é
  igualmente denunciado;
- `k0=0,9995` reprova a comparação UTM em metros; raio esférico errado reprova
  Web Mercator;
- protocolo com hash divergente, artefato adulterado, gate relaxado ou dados
  ausentes derruba a maturidade para `engineering_alpha`.

## 5. Escada de maturidade e certificação externa

| Nível | Condição |
|---|---|
| `engineering_alpha` | piso estático; testes locais sem evidência independente |
| `engineering_beta` | protocolo registrado, manifesto íntegro e 28/28 checagens recomputadas |
| `validation_candidate` | replicação independente vinculada ao mesmo fingerprint |
| `externally_certified` | registro de terceiro, escopo dos três domínios, HTTPS, validade e atestado humano |

Registros ficam em `validation/replications/*.json` e
`validation/certification/*.json`. A avaliação rejeita certificado autoemitido,
escopo parcial, expiração, URL insegura, fingerprint divergente e ausência de
atestado humano. Um certificado não “lava” dados adulterados: qualquer mudança
altera o fingerprint ou bloqueia a evidência.

Mesmo quando um registro bem formado permite o rótulo `externally_certified`,
`authenticity_verified_by_core` permanece falso. O Core não verifica
criptograficamente o emissor nem substitui o portal oficial. **Não há nenhum
certificado ou registro de replicação incluído nesta rodada.** O caminho para
certificação externa exige uma entidade independente, revisão humana e vínculo
público ao protocolo e ao fingerprint.

## 6. Procedência, créditos e licenças

- **JPL Horizons/SBDB:** NASA/JPL Solar System Dynamics. As URLs completas das
  requisições estão no manifesto. O Core não relicencia esses dados.
- **2MASS:** The Two Micron All Sky Survey é uma parceria da University of
  Massachusetts e do Infrared Processing and Analysis Center/Caltech, com apoio
  da NASA e da National Science Foundation. Reconhecimento 2MASS obrigatório.
- **HiPS/hips2fits:** CDS, CNRS/Unistra; HiPS `CDS/P/2MASS/J`.
- **Gaia DR3:** ESA/Gaia/DPAC. Os CSVs estão em `third_party_nc/` e são
  **CC BY-NC 3.0 IGO**, com atribuição e restrição de uso não comercial. Essa
  licença não é substituída pela licença do repositório e exige revisão antes
  de qualquer redistribuição ou uso comercial.

Referências bibliográficas conferidas por DOI: Karney (2011),
10.1007/s00190-011-0445-3; Calabretta & Greisen (2002),
10.1051/0004-6361:20021327; Gaia Collaboration (2023),
10.1051/0004-6361/202243940; Skrutskie et al. (2006), 10.1086/498708;
Fernique et al. (2015), 10.1051/0004-6361/201526075; Prša et al. (2016),
10.3847/0004-6256/152/2/41; Park et al. (2021), 10.3847/1538-3881/abd414.

## 7. Lacunas

1. Não há validação de reflectância física, fotometria, incerteza radiométrica
   ou raster geoespacial com covariância; o MODIS RGB da R1430 continua sendo
   somente uma imagem georreferenciada.
2. A astrometria usa centroides e época média 1999,5; não inclui paralaxe,
   covariância Gaia, deblending completo ou incerteza por estrela. A propagação
   de movimento próprio é linear e agora inclui \(1/\cos\delta\), mas continua
   mal condicionada muito próximo dos polos e deve ser substituída por vetor
   unitário nesses casos. A dispersão MAD pode ser zero em conjuntos degenerados;
   A2 não tem piso, portanto esse caso não deve ser lido como precisão perfeita.
   Os resultados subarcsegundo não são uma solução astrométrica de precisão.
3. Não há SPICE, integração N-corpos, covariância orbital, ajuste observacional,
   validação PDS4 ou efeméride de precisão. O envelope de dois corpos é curto e
   limitado aos cinco objetos e instantes testados.
4. A emenda S/N foi pós-hoc; faz falta replicação independente em nova captura
   e em outro ambiente, sem alterar parâmetros depois de ver o resultado.
5. Hashes comprovam integridade dos bytes locais, não autenticidade da origem.
   A leitura dos mesmos bytes usados no hash reduz TOCTOU, mas não há assinatura
   digital dos serviços nem notarização pública do protocolo.
6. Não há certificação externa, revisão por pares ou declaração de produção
   pronta. O nível `engineering_beta` descreve somente a evidência local aqui
   enumerada.
