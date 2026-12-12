"""Testes do núcleo do BWM contra os valores publicados."""

import itertools
import math

import numpy as np
import pytest

from app.bwm import (
    Criterio, ErroBWM, ProblemaBWM, consistencia_entrada, indice_consistencia, normalizar,
    resolver, resolver_linear, resolver_nao_linear,
)


def _crits(*nomes):
    return [Criterio(n) for n in nomes]


@pytest.fixture
def transporte():
    # Rezaei (2015), Exemplo 1: C1 flexibilidade, C2 acessibilidade, C3 custo. B = C3, W = C1.
    return ProblemaBWM(_crits("Flexibilidade", "Acessibilidade", "Custo"), melhor=2, pior=0,
                       a_b=[8, 2, 1], a_w=[1, 5, 8])


@pytest.fixture
def carro():
    # Rezaei (2016): qualidade, preço, conforto, segurança, estilo. B = preço, W = estilo.
    return ProblemaBWM(_crits("Qualidade", "Preço", "Conforto", "Segurança", "Estilo"), melhor=1, pior=4,
                       a_b=[2, 1, 4, 3, 8], a_w=[4, 8, 2, 3, 1])


# --- Replicação do artigo -------------------------------------------------

def test_transporte_pesos_do_artigo(transporte):
    r = resolver_nao_linear(transporte)
    assert r["pesos"] == pytest.approx([0.0714, 0.3387, 0.5899], abs=5e-5)
    assert r["xi"] == pytest.approx(0.2583, abs=5e-5)


def test_transporte_xi_exato(transporte):
    # Com 3 critérios o ótimo espalha o erro por igual: (2 - ξ)(5 - ξ) = 8 + ξ  ->  ξ = 4 - √14
    r = resolver_nao_linear(transporte)
    assert r["xi"] == pytest.approx(4 - math.sqrt(14), abs=1e-6)
    assert not r["multiplos_otimos"]


def test_transporte_cr(transporte):
    r = resolver_nao_linear(transporte)
    assert r["indice_consistencia"] == 4.47
    assert r["taxa_consistencia"] == pytest.approx(0.0578, abs=5e-4)


def test_carro_intervalos_publicados(carro):
    r = resolver_nao_linear(carro)
    assert r["xi"] == pytest.approx(0.1459, abs=5e-5)
    publicados = [[0.2145, 0.2289], [0.4461, 0.4571], [0.1085, 0.1176], [0.1563, 0.1602], [0.0545, 0.0561]]
    for (lo, hi), (plo, phi) in zip(r["intervalos"], publicados):
        assert lo == pytest.approx(plo, abs=5e-4)
        assert hi == pytest.approx(phi, abs=5e-4)
    assert r["multiplos_otimos"]


def test_carro_segunda_versao_xi_1():
    p = ProblemaBWM(_crits("Qualidade", "Preço", "Conforto", "Segurança", "Estilo"), 1, 4,
                    [2, 1, 4, 3, 8], [4, 8, 4, 2, 1])
    r = resolver_nao_linear(p)
    assert r["xi"] == pytest.approx(1.0, abs=1e-6)
    publicados = [[0.1579, 0.2469], [0.4286, 0.4932], [0.1429, 0.1644], [0.1111, 0.1579], [0.0476, 0.0548]]
    for (lo, hi), (plo, phi) in zip(r["intervalos"], publicados):
        assert lo == pytest.approx(plo, abs=5e-5)
        assert hi == pytest.approx(phi, abs=5e-5)


def test_carro_linear_igual_ao_solver_oficial(carro):
    r = resolver_linear(carro)
    assert r["pesos"] == pytest.approx([0.2295, 0.4481, 0.1148, 0.1530, 0.0546], abs=5e-5)
    assert r["xi"] == pytest.approx(0.0109, abs=5e-5)


# --- Propriedades -----------------------------------------------------------

def test_pesos_somam_1_e_estao_no_intervalo(carro):
    r = resolver_nao_linear(carro)
    assert sum(r["pesos"]) == pytest.approx(1)
    for w, (lo, hi) in zip(r["pesos"], r["intervalos"]):
        assert lo - 1e-6 <= w <= hi + 1e-6
    # A solução escolhida tem o erro ótimo.
    assert max(e["erro"] for e in r["erros"]) == pytest.approx(r["xi"], abs=1e-5)


def test_comparacoes_consistentes_dao_xi_zero():
    # a_Bj * a_jW = a_BW para todo j: totalmente consistente.
    p = ProblemaBWM(_crits("A", "B", "C", "D"), 0, 3, [1, 2, 4, 8], [8, 4, 2, 1])
    r = resolver(p)
    assert r["nao_linear"]["xi"] == pytest.approx(0, abs=1e-7)
    assert r["linear"]["xi"] == pytest.approx(0, abs=1e-7)
    assert r["nao_linear"]["pesos"] == pytest.approx([8 / 15, 4 / 15, 2 / 15, 1 / 15], abs=1e-6)
    assert r["consistencia_entrada"]["cr"] == 0
    assert r["consistencia_entrada"]["mais_incoerente"] is None


def test_nao_linear_e_otimo_global_em_grade(transporte):
    # Nenhum vetor de pesos numa grade fina tem erro máximo menor que o ξ* encontrado.
    xi = resolver_nao_linear(transporte)["xi"]
    melhor = math.inf
    for w1, w2 in itertools.product(np.linspace(0.01, 0.98, 120), repeat=2):
        w3 = 1 - w1 - w2
        if w3 <= 0:
            continue
        erro = max(abs(w3 / w1 - 8), abs(w3 / w2 - 2), abs(w2 / w1 - 5))
        melhor = min(melhor, erro)
    assert xi <= melhor + 1e-9


@pytest.mark.parametrize("a_bw,ci", [(1, 0), (2, 0.44), (3, 1.0), (5, 2.30), (9, 5.23)])
def test_indice_consistencia_tabela(a_bw, ci):
    assert indice_consistencia(a_bw) == ci


def test_indice_consistencia_formula_bate_com_tabela():
    for a in range(2, 10):
        valor = ((1 + 2 * a) - math.sqrt((1 + 2 * a) ** 2 - 4 * (a * a - a))) / 2
        assert valor == pytest.approx(indice_consistencia(a), abs=0.006)
    assert 2.30 < indice_consistencia(5.5) < 3.00


def test_consistencia_entrada_aponta_criterio(transporte):
    ce = consistencia_entrada(transporte)
    # Acessibilidade: 2 * 5 = 10, mas a_BW = 8 -> |10 - 8| / (64 - 8)
    assert ce["mais_incoerente"] == "Acessibilidade"
    assert ce["cr"] == pytest.approx(2 / 56)


def test_dois_criterios():
    p = ProblemaBWM(_crits("A", "B"), 0, 1, [1, 3], [3, 1])
    r = resolver(p)
    assert r["nao_linear"]["pesos"] == pytest.approx([0.75, 0.25], abs=1e-6)


# --- Alternativas -------------------------------------------------------------

def test_normalizacao_max_min():
    m = normalizar(np.array([[10, 100.0], [5, 50.0]]), ["max", "min"])
    assert m.tolist() == [[1.0, 0.5], [0.5, 1.0]]


def test_normalizacao_com_zero_e_coluna_constante():
    m = normalizar(np.array([[0, 3.0], [10, 3.0], [5, 3.0]]), ["min", "max"])
    assert m[:, 0].tolist() == [1.0, 0.0, 0.5]
    assert m[:, 1].tolist() == [1.0, 1.0, 1.0]


def test_ranking_e_sensibilidade(transporte):
    transporte.criterios[2].sentido = "min"
    transporte.alternativas = ["Rodoviário", "Ferroviário", "Aéreo"]
    transporte.matriz = [[9, 10, 0.25], [6, 5, 0.10], [3, 6, 1.80]]
    r = resolver(transporte)
    nomes = [x["alternativa"] for x in r["ranking"]]
    assert nomes[0] == "Ferroviário" and nomes[-1] == "Aéreo"
    assert r["ranking"][0]["pontuacao"] == pytest.approx(sum(r["ranking"][0]["contribuicoes"]))
    sens = {s["criterio"]: s for s in r["sensibilidade"]}
    assert len(sens["Custo"]["pontuacoes"]) == 21
    # Com peso 0 no custo, o rodoviário (mais flexível e acessível) passa a liderar.
    assert sens["Custo"]["lider"][0] == "Rodoviário"
    assert sens["Custo"]["lider_muda"]


# --- Validação ------------------------------------------------------------------

@pytest.mark.parametrize("kwargs,trecho", [
    ({"melhor": 0, "pior": 0}, "diferentes"),
    ({"a_b": [8, 2, 2]}, "ele mesmo"),
    ({"a_b": [10, 2, 1]}, "entre 1 e 9"),
    ({"a_w": [1, 5, 7]}, "precisa ser igual"),
])
def test_validacao(kwargs, trecho):
    base = dict(criterios=_crits("F", "A", "C"), melhor=2, pior=0, a_b=[8, 2, 1], a_w=[1, 5, 8])
    base.update(kwargs)
    with pytest.raises(ErroBWM, match=trecho):
        resolver(ProblemaBWM(**base))


def test_validacao_nomes_repetidos():
    with pytest.raises(ErroBWM, match="repetidos"):
        resolver(ProblemaBWM(_crits("A", "a"), 0, 1, [1, 3], [3, 1]))


def test_intervalo_de_estabilidade_confere_com_a_grade():
    from app.exemplos import EXEMPLOS
    from app.schemas import ProblemaIn

    for chave in EXEMPLOS:
        p = ProblemaIn(**EXEMPLOS[chave]).para_problema()
        r = resolver(p)
        lider = r["ranking"][0]["alternativa"]
        for s in r["sensibilidade"]:
            assert s["estavel_de"] - 1e-9 <= s["peso_atual"] <= s["estavel_ate"] + 1e-9
            for t, quem in zip(s["pesos"], s["lider"]):
                if s["estavel_de"] + 1e-6 < t < s["estavel_ate"] - 1e-6:
                    assert quem == lider
                elif t < s["estavel_de"] - 1e-6 or t > s["estavel_ate"] + 1e-6:
                    assert quem != lider
