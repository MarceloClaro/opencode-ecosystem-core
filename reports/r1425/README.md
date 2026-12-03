# R1425 — Prompts em chinês com saída em PT-BR: o que a medição mostra

Especificação: `specs/SPEC-935-R1425-skill-artigo-alto-impacto.md`.
Medição de 2026-12-03, reproduzível por `reports/r1425/medir_tokens.py`.

## Pergunta do operador

Escrever prompts, hooks e skills em chinês, para reduzir caracteres e aumentar
a densidade de informação, mantendo a saída obrigatoriamente em português do
Brasil: é possível, e reduz o gasto de tokens?

## Resposta

É possível. A economia existe, mas é menor do que a redução de caracteres
sugere, vale só para tokens de **entrada** e depende do tokenizador de cada
modelo. Em um dos tokenizadores medidos o chinês custa **mais**.

## Medição

Amostra paralela: o trecho do prompt-mestre que vai do início ao fim das nove
fases (1.508 caracteres em chinês) e a tradução fiel do mesmo trecho
(`amostra_ptbr.txt`, 4.640 caracteres).

| Medida | Chinês | PT-BR | Diferença do chinês |
|---|---:|---:|---:|
| Caracteres | 1.508 | 4.640 | -67,5% |
| Bytes UTF-8 | 3.736 | 4.843 | -22,9% |
| Tokens DeepSeek-V3 | 873 | 1.343 | -35,0% |
| Tokens GLM-4 | 887 | 1.346 | -34,1% |
| Tokens Qwen3 | 939 | 1.395 | -32,7% |
| Tokens Llama-3.2 | 1.120 | 1.404 | -20,2% |
| Tokens OpenAI o200k_base | 1.061 | 1.172 | -9,5% |
| Tokens OpenAI cl100k_base | 1.457 | 1.407 | +3,6% |

Prompt-mestre inteiro (13.057 caracteres em chinês): de 7.039 tokens
(DeepSeek-V3) a 11.987 tokens (cl100k_base). O equivalente em português,
estimado pela razão da amostra, ficaria entre 9.349 e 11.576 tokens. A
economia por carga da skill vai de cerca de 885 tokens (o200k_base) a cerca
de 3.790 tokens (DeepSeek-V3). Dados completos em `medicao.json`.

## Onde os tokens realmente estão

Medido no mesmo dia, com o200k_base como aproximação:

| Carregado em toda sessão | Itens | Tokens aproximados |
|---|---:|---:|
| Descrições de skills | 82 | 6.846 |
| Descrições de agentes no `opencode.json` | 341 | 7.963 |
| `AGENTS.md` | 1 | 1.132 |
| **Total medido** | | **15.941** |

Esse custo fixo ocorre antes de qualquer pergunta e não inclui o prompt do
sistema nem os esquemas das ferramentas dos 27 servidores MCP configurados.
Ele é de 4 a 18 vezes a economia de escrever o prompt-mestre em chinês, que
só se aplica quando a skill é carregada. Encurtar descrições e reduzir o
catálogo exposto rende mais do que trocar o idioma do corpo dos prompts.

## O que não foi medido

- O tokenizador do Claude: não há tokenizador local e a CLI não estava
  autenticada.
- A obediência à regra de saída em PT-BR nos modelos locais: Ollama e
  LiteRT-LM não estavam em execução. Modelos pequenos tendem a responder no
  idioma da instrução; isso é hipótese a testar, não resultado.
- A qualidade da resposta com instrução em chinês contra instrução em
  português.
- O efeito de cache de prompt sobre o custo: depende do provedor.
- Variação entre tradutores: há uma amostra e uma tradução.

## Restrições do Core verificadas

1. **Roteamento.** `transformer/embedder.py` tokeniza com
   `[a-zA-Zà-úÀ-Ú0-9]+`. Uma frase em chinês com siglas latinas vira apenas as
   siglas: de um texto como "撰写高影响力科学论文 PT-BR Qualis A1" sobram
   `pt`, `br`, `qualis` e `a1`. Nome, descrição e capacidades em chinês ficam
   invisíveis ao roteador por atenção.
2. **Auditoria.** As regras do Core preveem revisão humana. Regra que o
   operador precisa conferir tem de existir em português.
3. **Hooks são código.** A linguagem de programação não muda; só o texto que
   o hook injeta no contexto poderia mudar, e as mensagens ao usuário
   continuam em português.

## Recomendação: forma híbrida

| Fica em português | Pode ficar em chinês |
|---|---|
| Nome, descrição, capacidades e palavras de gatilho | Corpo procedimental longo de prompts e skills |
| Regras de segurança, governança e limites | Listas de regras por seção, exemplos de estrutura |
| Mensagens ao usuário e textos de erro | |
| Identificadores, caminhos, comandos, termos normativos (ABNT, Qualis, `[VERIFICAR]`) | |

Condições para a forma híbrida funcionar:

- usar o chinês onde o tokenizador o favorece (DeepSeek, GLM, Qwen); em
  modelos com cl100k_base não há ganho;
- manter proveniência com hash do corpo, como em
  `references/PROVENIENCIA.json` desta skill;
- conferir a saída com um gate determinístico: instrução não garante
  obediência (`scripts/verificar_saida_ptbr.py`);
- medir antes de converter outras skills: o ganho é por skill carregada, e o
  custo de auditoria é permanente.

## Reprodução

```bash
python3 -m venv /tmp/tok && /tmp/tok/bin/pip install tiktoken tokenizers
/tmp/tok/bin/python reports/r1425/medir_tokens.py \
    --hf Qwen3=/caminho/Qwen3-0.6B/tokenizer.json \
    --hf DeepSeek-V3=/caminho/DeepSeek-V3/tokenizer.json
```

Os `tokenizer.json` usados vieram de `Qwen/Qwen3-0.6B`,
`deepseek-ai/DeepSeek-V3`, `zai-org/glm-4-9b-chat-hf` e
`unsloth/Llama-3.2-1B-Instruct` no Hugging Face. As bibliotecas foram
instaladas em ambiente descartável, fora do ambiente do Core.
