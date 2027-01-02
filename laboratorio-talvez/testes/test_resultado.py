"""R16 da SPEC-1072: o resultado da máquina real, explicado para adolescentes e para doutorado."""
import html
import math
import re
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
import maquina_real as mr  # noqa: E402

MOEDA = {"0": .5, "1": .5}


def abas(contagem, ideal, **k):
    pagina = mr.tela_do_resultado(contagem, ideal, "Baihua", **k)
    limpa = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<style>.*?</style>", "", t))))
    jovem, doutor = pagina.split('<section class="doutor">')
    return limpa(jovem), limpa(doutor), pagina


def test_r16_contas_conferidas_a_mao():
    a = mr.analisa({"0": 110, "1": 90}, MOEDA)
    assert a["total"] == 200
    assert a["distancia"] == pytest.approx(.05)
    assert a["iguais"] == 190
    assert a["fidelidade"] == pytest.approx((math.sqrt(.55 * .5) + math.sqrt(.45 * .5)) ** 2)
    assert a["fora"] == 0
    # Wilson 95% de 110 em 200, pela fórmula publicada
    z, n, p = 1.959964, 200, .55
    meio, raio = (p + z*z/(2*n))/(1 + z*z/n), z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/(1 + z*z/n)
    assert a["linhas"][0]["ic"] == pytest.approx((meio - raio, meio + raio), abs=1e-6)


def test_r16_valor_p_bate_com_a_conta_exata_da_binomial():
    a = mr.analisa({"0": 115, "1": 85}, MOEDA)
    exato = sum(math.comb(200, k) for k in range(201) if abs(k - 100) >= 15) / 2**200
    assert a["p"] == pytest.approx(exato, abs=.01)


def test_r16_mesma_entrada_mesma_resposta():
    assert mr.analisa({"0": 110, "1": 90}, MOEDA) == mr.analisa({"1": 90, "0": 110}, MOEDA)


def test_r16_diferenca_pequena_nao_vira_ruido():
    jovem, doutor, _ = abas({"0": 106, "1": 94}, MOEDA)
    assert "cabe na sorte" in jovem and "Apareceu ruído" not in jovem
    assert "não prova que a máquina esteja sem ruído" in doutor


def test_r16_resposta_certa_sempre_igual_e_ruido_aparece():
    jovem, doutor, _ = abas({"1": 190, "0": 10}, {"1": 1.0})
    assert "Apareceu ruído" in jovem and "190 de 200" in jovem
    assert "10 respostas nunca deveriam sair" in jovem
    assert "uma máquina perfeita acertaria todas as 200" in jovem


def test_r16_maquina_perfeita_sem_erro():
    jovem, _, _ = abas({"1": 200}, {"1": 1.0})
    assert "200 de 200" in jovem and "Apareceu ruído" not in jovem and "nunca deveriam" not in jovem


def test_r16_distribuicao_uniforme_avisa_que_esconde_ruido():
    oito = {format(i, "03b"): 1/8 for i in range(8)}
    jovem, doutor, _ = abas({k: 25 for k in oito}, oito)
    assert "o ruído consegue se esconder" in jovem
    assert "despolarizante" in doutor
    jovem, doutor, _ = abas({"1": 200}, {"1": 1.0})
    assert "se esconder" not in jovem and "despolarizante" not in doutor


def test_r16_uma_so_resposta_errada_no_singular():
    jovem, _, _ = abas({"1": 199, "0": 1}, {"1": 1.0})
    assert "1 resposta nunca deveria sair" in jovem


def test_r16_duas_abas_e_linguagem_de_cada_uma():
    jovem, doutor, pagina = abas({"0": 120, "1": 80}, MOEDA, profundidade=3, duplas=0)
    assert "Para adolescentes" in jovem and "Para doutorado" in jovem
    assert pagina.count('type="radio"') == 2
    for dificil in ("Hellinger", "Wilson", "Monte Carlo", "TVD", "multinomial"):
        assert dificil not in jovem, dificil
        assert dificil in doutor, dificil
    for pedaco in ("IC 95%", "Limites desta análise", "base Z", "sem mitigação", "profundidade 3"):
        assert pedaco in doutor, pedaco


def test_r16_numero_em_portugues_e_nome_sem_codigo():
    _, doutor, pagina = abas({"0": 110, "1": 90}, MOEDA)
    assert "0,050" in doutor and not re.search(r"\d\.\d{2}", doutor)
    assert "<script" not in mr.tela_do_resultado({"0": 1}, {"0": 1.0}, "<script>x</script>")


def test_r16_grafico_mostra_todas_as_respostas_com_legenda():
    _, _, pagina = abas({"00": 90, "11": 95, "01": 15}, {"00": .5, "11": .5})
    for k in ("00", "01", "11"):
        assert f'data-resposta="{k}"' in pagina
    assert "Máquina real" in pagina and "Teoria" in pagina


def test_r16_resposta_impossivel_vence_a_sorte():
    """Distância pequena, mas saiu algo com probabilidade zero: é ruído, e o texto não pode dizer que ficou abaixo."""
    a = mr.analisa({"00": 100, "11": 99, "01": 1}, {"00": .5, "11": .5})
    assert a["distancia"] < a["limite"] and a["ruido"]
    jovem, doutor, _ = abas({"00": 100, "11": 99, "01": 1}, {"00": .5, "11": .5})
    assert "Apareceu ruído" in jovem and "ficou abaixo" not in jovem and "1 resposta nunca deveria sair" in jovem
    assert "Não se rejeita" not in doutor and "rejeitada" in doutor


def test_r16_fora_da_sorte_sem_resposta_impossivel_fala_em_provavel():
    jovem, _, _ = abas({"0": 121, "1": 79}, MOEDA)
    assert "Sinal de ruído" in jovem and "O mais provável" in jovem and "se esconder" not in jovem
