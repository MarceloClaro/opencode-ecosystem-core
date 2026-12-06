# Versão do gate das adoções anterior à auditoria cruzada

`adoption_gates_pre_auditoria.py.txt` é o `marceloclaro/adoption_gates.py` **como estava quando os revisores o
leram** (252 linhas). O módulo nasceu e foi auditado antes do primeiro commit, então esta versão não existe no
histórico do git. Ela foi reconstituída do texto lido no início da correção, e **só foi guardada porque o
SHA-256 bate com o registrado nos recibos de GREEN e de mutação anteriores às correções**:

    38d2b7d03d2b2282217fb349d78462a8bb09d9afc901a1806280fdb4414e1780

Para reexecutar as reproduções "antes" da frente 6 contra ela, num diretório temporário com uma cópia do
repositório, copie o arquivo para `marceloclaro/adoption_gates.py` (sem o sufixo `.txt`) e rode
`reports/r1441/auditoria/reproducoes.py`. Os resultados registrados daquela execução estão em
`../reproducoes-antes.json`. Os achados das frentes 1 a 5 se reproduzem com as versões do HEAD dos quatro
módulos corrigidos (`../red_green.py`).

A extensão `.txt` impede que ferramentas importem, formatem ou lintem o arquivo e mudem o hash.
