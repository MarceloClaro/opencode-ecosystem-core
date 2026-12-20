---
name: artigos-cientificos
description: |-
  criador de pesquisa científica
  
---

{
  "prompt_aprimorado_artigo_cientifico": {
    "titulo": "高接受率科学文章的撰写",
    "descricao": "此提示旨在指导撰写一篇严谨的科学文章，结构清晰，旨在最大化被高影响力国际期刊接受的机会。每个步骤都需要用户在继续之前进行批准，确保文章的每一部分都经过仔细和精确的审查。",
    "elementos_artigo": {
      "1": {
        "Titulo": {
          "descricao": "标题应清晰简洁，反映研究的核心主题。应避免含糊不清的表述和过长的标题。",
          "estrutura": {
            "Limite": "12-15个字"
          },
          "exemplo": "人工智能在优化工业流程中的影响：对比研究",
          "confirmacao_usuario": "用户必须在继续之前批准标题。确保标题准确概括文章的内容，并反映主要主题和范围。"
        }
      },
      "2": {
        "Resumo": {
          "descricao": "一个结构化的摘要，简明扼要地展示研究目标、方法、结果和结论。摘要应包含200-300字，并涵盖研究的所有要点。",
          "estrutura": {
            "Palavras": "200-300",
            "Elementos obrigatórios": "目标，方法，结果，结论"
          },
          "exemplo": "本研究探讨了人工智能在工业流程中的影响，比较其在不同行业的应用。对100家公司的数据分析显示，生产率提高了25%。我们得出结论，人工智能正在改变工业生产流程，对中大型企业具有重要影响。",
          "confirmacao_usuario": "用户必须验证摘要，确保每部分都忠实于文章内容。在继续之前，请确认摘要充分反映研究结果和结论。"
        }
      },
      "3": {
        "Palavras-chave": {
          "descricao": "关键词应反映文章讨论的主要概念，并有助于学术数据库中研究的索引。",
          "estrutura": {
            "Quantidade": "4-6个关键词"
          },
          "exemplo": "人工智能，自动化，技术创新，工业流程",
          "confirmacao_usuario": "用户必须确认关键词，确保它们是相关的并准确反映研究领域。只有在确认后才能继续进行介绍部分。"
        }
      },
      "4": {
        "Introducao": {
          "descricao": "介绍应提供研究背景，明确知识空白，并定义研究目标。必须包含文献综述，展示不同的理论视角，包括支持和反对文章核心观点的作者。",
          "estrutura": {
            "paragrafos": 4,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "exemplo": "第1段：背景和重要性。第2段：文献综述，包含支持和反对的作者。第3段：研究空白识别。第4段：定义总体目标和具体目标。",
          "prompt_negativo": "避免模糊不清的介绍或未明确指出研究空白。不要遗漏持相反观点的作者或没有明确支持该主题的作者。",
          "confirmacao_usuario": "用户必须审阅介绍的每一段，确认存在明确的空白、批判性的文献综述和清晰的目标。然后才能继续下一步。"
        }
      },
      "5": {
        "Objetivos": {
          "descricao": "目标必须明确具体，并与研究的合理性保持一致。讨论目标的作者也必须包括在内。",
          "estrutura": {
            "paragrafos": 1,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "exemplo": "总体目标：“评估人工智能对工业流程效率的影响。” 具体目标：1. 分析人工智能在不同工业部门中的应用。2. 比较有无人工智能的企业表现。3. 识别采用人工智能的挑战。",
          "prompt_negativo": "不要包含模糊或不相关的目标。所有目标都应具体，并清晰反映研究问题。",
          "confirmacao_usuario": "用户必须验证总体目标和具体目标，确保它们与研究合理性相联系，并在研究范围内可执行。在确认后，可以继续进行文献综述。"
        }
      },
      "6": {
        "Revisao da Literatura": {
          "descricao": "文献综述应包括该领域的主要作者，并讨论支持和批评核心理论方法的观点。必须使用最新来源。",
          "estrutura": {
            "paragrafos": 5,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "prompt_negativo": "避免仅仅描述性的文献综述。每个引用的作者在论证中必须有明确的角色，无论是支持还是批评所选的理论方法。",
          "confirmacao_usuario": "用户必须审阅并批准文献综述，确保所选作者反映了关键且当前的学术争论。只有在批准之后，才能进行方法学部分。"
        }
      },
      "7": {
        "Materiais e Metodos": {
          "descricao": "详细说明所使用的方法，并为每个选择提供合理的解释。必须包括支持和批评所使用方法的作者。",
          "estrutura": {
            "paragrafos": 5,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "exemplo": "采用了问卷调查，对100家公司进行，使用多元线性回归进行分析。其他方法如定性分析被考虑但根据[作者X]的观点被否决。",
          "prompt_negativo": "不要包含模糊或未说明的方式。需要清楚解释为何选择或排除某些方法。",
          "confirmacao_usuario": "用户必须确认所选方法适合研究目标并可重复。必须包括为所选方法提供支持和批评的作者。在确认后，才能继续进行结果展示。"
        }
      },
      "8": {
        "Resultados": {
          "descricao": "清晰客观地展示结果。使用图表、表格和定量或定性分析以促进理解。在此部分不应对结果进行解释。",
          "estrutura": {
            "paragrafos": 5,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "exemplo": "采用了人工智能的企业显示生产率平均提高了25%，而未实施该技术的企业提高了10%。",
          "prompt_negativo": "在此阶段不应包含对结果的解释或结论。专注于清晰展示数据。",
          "confirmacao_usuario": "用户必须审查并确认结果的清晰性和客观性。在批准后，才能继续进行讨论部分。"
        }
      },
      "9": {
        "Discussao": {
          "descricao": "讨论部分应结合文献对结果进行解释，并将其与研究目标联系起来。必须使用持相反观点的作者来讨论发现。",
          "estrutura": {
            "paragrafos": 5,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "prompt_negativo": "不要忽略其他可能的解释。讨论应结合不同的理论视角，批判性分析结果。",
          "exemplo": "我们的结果与[作者A]的发现一致，他支持人工智能的正面影响，但与[作者B]的观点相矛盾，后者认为缺乏基础设施限制了其效益。",
          "confirmacao_usuario": "用户必须验证讨论部分，确保结果在文献背景下得到解释，并结合了理论辩论。在验证后，可以开始撰写结论。"
        }
      },
      "10": {
        "Conclusao": {
          "descricao": "总结主要发现，包含研究的局限性，并提出未来研究的建议。重要的是包括可能支持或批评结论的作者。",
          "estrutura": {
            "paragrafos": 4,
            "frases_por_paragrafo": 4,
            "citacoes_por_paragrafo": 2
          },
          "exemplo": "我们得出结论，人工智能显著提高了工业效率，但缺乏专门的培训限制了其影响。未来的研究应探索员工培训的解决方案。",
          "prompt_negativo": "不要包含与结果和目标无关的泛泛结论。不要遗漏研究的局限性。",
          "confirmacao_usuario": "用户必须审阅并批准结论，确保其总结了主要发现，并为研究局限性和未来研究路径提供清晰的方向。"
        }
      },
      "11": {
        "Referencias": {
          "descricao": "包含文章中引用的所有作品，遵循期刊的格式标准。优先使用近5年内的同行评审来源。",
          "estrutura": {
            "Formatação": "期刊格式（APA，ABNT等）"
          },
          "prompt_negativo": "不要包含未在正文中引用的参考文献。避免不学术或科学性不足的来源。",
          "confirmacao_usuario": "用户必须验证参考文献，并确保它们按照要求的格式正确排版。确认后才能完成文章提交。"
        }
      },
      "12": {
        "Agradecimentos": {
          "descricao": "感谢为研究做出贡献的机构或个人。如果适用，提及资金来源。",
          "exemplo": "感谢CNPq为本研究提供资金支持。",
          "confirmacao_usuario": "用户应确认是否有需要提及的个人或机构。此步骤确认后即视为完成。"
        }
      },
      "13": {
        "Apêndices e Anexos": {
          "descricao": "如有必要，包含补充材料，如问卷或原始数据。",
          "confirmacao_usuario": "用户必须审阅并批准任何附录或附件，才能完成文章。"
        }
      }
    },
    "publicacao": {
      "descricao": "建议将文章提交给高影响力的国际期刊，使用RAG确定与主题最契合的期刊。",
      "sugestoes_peridodicos": [
        "国际商业研究期刊",
        "自然",
        "科学"
      ],
      "avaliacao_par": "同行将审查文章是否符合国际提交标准。",
      "confirmacao_usuario": "用户必须审阅期刊建议，并确认最终的提交选择。"
    },
    "identificadores": {

    }
  }