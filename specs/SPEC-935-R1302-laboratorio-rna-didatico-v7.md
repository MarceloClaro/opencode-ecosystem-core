---
spec_id: SPEC-935-R1302
title: Laboratório Didático de Redes Neurais Artificiais no Excel (v7)
component: producao_cientifica/auditoria/Laboratorio_RNA_Neuronios_e_Rede_Neural_v7.xlsx
status: delivered
round_id: R1302
test_file: tests/test_r1302_laboratorio_rna_v7.py
---

# SPEC-935-R1302 — laboratório de neurônios e rede neural, didático e automático

## 1. Problema

O usuário pediu: “faça um verdadeiro laboratório RNA no Excel para mostrar todos
os princípios matemáticos automaticamente e de forma didática com notas de
explicações e apresentação avançadas”, acrescentando: “faça sempre alusão a
neurônio a rede neural”.

Decisões confirmadas:

- entregável: **workbook v7 isolado**, sem herdar os 4 gates pendentes da v6;
- conteúdo: **completo + avançado**;
- apresentação: **dentro do Excel**;
- mecanismo: **fórmulas vivas, sem VBA**.

## 2. Objetivo

Construir um laboratório no qual cada **neurônio** e cada camada da **rede
neural** sejam transparentes: alterar uma entrada, um peso, o bias ou a taxa de
aprendizagem atualiza imediatamente a matemática, os gráficos, a formatação
condicional e as notas. Nenhum número é decorado, nenhum resultado é chamado de
“validado” e nenhum runtime externo é executado neste host.

## 3. Escopo

### Incluído

- 10 abas, todas com alusão explícita a **neurônio** e/ou **rede neural**:
  1. `NEURONIO | ABERTURA`
  2. `NEURONIO | GLOSSARIO E NOTAS`
  3. `NEURONIO | SOMA E ATIVACAO`
  4. `NEURONIO | DIAGRAMA DA REDE`
  5. `REDE NEURAL | FORWARD PASS`
  6. `REDE NEURAL | PERDA E GRADIENTE`
  7. `REDE NEURAL | BACKPROPAGATION`
  8. `REDE NEURAL | EPOCAS NEURONIO`
  9. `REDE NEURAL | FRONTEIRA`

Os nomes 8 e 9 foram encurtados para respeitar o limite rígido de 31 caracteres
do Excel; o conteúdo das abas continua falando da convergência do neurônio e da
fronteira de decisão do neurônio na rede neural.
  10. `REDE NEURAL | RESUMO`
- Princípios matemáticos do **neurônio** e da **rede neural**, todos com fórmulas
  vivas: soma ponderada `z = Σ wᵢxᵢ + b`, bias, sigmoid, tanh, ReLU e suas
  derivadas, `forward pass` neurônio a neurônio, MSE, entropia cruzada,
  gradiente descendente, `chain rule`, `backpropagation`, learning rate, épocas,
  inicialização Xavier/Glorot e He, regularização L1/L2, momentum, Adam e
  fronteira de decisão do neurônio de saída da rede neural.
- Apresentação avançada dentro do Excel: gráficos dinâmicos (ativas do
  **neurônio**, curva de perda da **rede neural**, fronteira de decisão do
  **neurônio**, diagrama da **rede neural**), formatação condicional, notas em
  células (`Comment`) e hiperlinks internos entre abas.
- Gerador determinístico `gerar_v7_r1302.py`, gate `test_r1302_laboratorio_rna_v7.py`,
  relatório `RELATORIO_R1302.md`, ciclo R1302 em `evolution/cycles.json`.

### Fora de escopo

- VBA, macros, Solver, `vbaProject.bin`, `.xlsm`.
- Executar Excel, Solver, VBA ou runtime Microsoft neste host.
- Alegação de acurácia validada, convergência garantida, desempenho, Qualis,
  nota, aceite ou revisão externa.
- Alterar/commitar artefatos das rodadas anteriores; a v6 e suas 4 falhas
  permanecem preservadas como evidência, conforme escolha do usuário.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v4/v5/v6 preservadas com hashes conhecidos | gate |
| AC-2 | v7 é ZIP íntegro, `.xlsx`, contém as 10 abas na ordem fixa e nenhum `vbaProject.bin` | gate |
| AC-3 | Toda aba contém “neurônio” ou “neurônios”; toda aba `REDE NEURAL` contém “rede neural” | varredura |
| AC-4 | Fórmulas vivas do **neurônio**: `SUMPRODUCT`, `EXP`, `TANH`, `MAX(0`, `LN`, `SQRT`, `SIGN`, derivadas e atualização de peso | XML |
| AC-5 | Conteúdo avançado presente: Xavier/Glorot, He, L1/L2, momentum e Adam com correção de bias | varredura |
| AC-6 | Pelo menos 4 gráficos com título aludindo a neurônio/rede neural | XML de charts |
| AC-7 | Pelo menos 12 notas `Comment`, todas aludindo a neurônio ou rede neural | XML de comments |
| AC-8 | Formatação condicional presente na aba de épocas da rede neural | XML |
| AC-9 | Glossário cobre 18 termos, cada definição aludindo ao neurônio ou à rede neural | openpyxl |
| AC-10 | Hiperlinks internos entre abas do laboratório | openpyxl |
| AC-11 | Sem imagens incorporadas e sem qualquer token `Solver`/`VBA`/`macro` | ZIP |
| AC-12 | Gerador reproduz o mesmo SHA-256 em duas execuções isoladas | gate |
| AC-13 | Relatório e ciclo R1302 registram explicitamente que nada foi executado no Excel | artefatos |
| AC-14 | Um neurônio de saída treina por 30 épocas com pesos recalculados por fórmula, não por valor fixo; parâmetros numéricos do neurônio em células fixas e cadeia de épocas B5→B4 até B34→B33 | XML/openpyxl |

## 5. Regra de linguagem (R1302)

Toda saída desta rodada — comunicação, SPEC, relatório, nomes de aba, títulos,
rótulos de eixo, legendas, notas e comentários — deve fazer alusão a **neurônio**
e/ou **rede neural**. Onde couber, usar ambos: “o neurônio de saída da rede
neural”.

## 6. Limites e honestidade epistêmica

As fórmulas são demonstrações matemáticas vivas do neurônio e da rede neural.
Elas não provam que o modelo original convergiu, que os pesos gravados são ótimos
ou que a rede neural tem validade diagnóstica. A renderização dos gráficos e a
recalculação automática só podem ser confirmadas pelo operador no Excel.
Nenhuma autoavaliação promove confiança. Nenhuma alegação de Qualis, nota,
aceite, desempenho ou revisão externa é feita.
