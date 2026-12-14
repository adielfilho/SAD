"""Implementação do Best-Worst Method (BWM).

Referências
-----------
- Rezaei, J. (2015). Best-worst multi-criteria decision-making method.
  Omega, 53, 49-57. https://doi.org/10.1016/j.omega.2014.11.009
- Rezaei, J. (2016). Best-worst multi-criteria decision-making method: Some
  properties and a linear model. Omega, 64, 126-130.
  https://doi.org/10.1016/j.omega.2015.12.001
- Liang, F., Brunelli, M., Rezaei, J. (2020). Consistency issues in the best
  worst method: Measurements and thresholds. Omega, 96, 102175.

Modelo não linear (Rezaei, 2015)
--------------------------------
    min ξ
    s.a. |w_B / w_j - a_Bj| <= ξ   para todo j
         |w_j / w_W - a_jW| <= ξ   para todo j
         Σ w_j = 1,  w_j >= 0

O modelo não é convexo, mas para um ξ fixo as restrições ficam lineares
(basta multiplicar pelo denominador, que é positivo):

    -ξ w_j <= w_B - a_Bj w_j <= ξ w_j

Então "existe w com erro máximo <= ξ?" é um problema de programação linear,
e a viabilidade cresce com ξ. Uma busca binária em ξ encontra o ótimo global
ξ* com a precisão desejada, sem depender de chute inicial (diferente de um
otimizador local como SLSQP).

Quando há mais de 3 critérios e as comparações não são totalmente
consistentes, o ótimo pode não ser único (Rezaei, 2016). Por isso também
calculamos o intervalo [mín, máx] de cada peso dentro do conjunto ótimo.

Modelo linear (Rezaei, 2016)
----------------------------
    min ξL
    s.a. |w_B - a_Bj w_j| <= ξL,  |w_j - a_jW w_W| <= ξL
         Σ w_j = 1,  w_j >= 0

Solução única, resolvida diretamente como PL.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import linprog

# Índice de consistência (Rezaei, 2015, Tabela 5): maior ξ possível para cada a_BW.
CI_TABELA = {1: 0.00, 2: 0.44, 3: 1.00, 4: 1.63, 5: 2.30, 6: 3.00, 7: 3.73, 8: 4.47, 9: 5.23}

TOL_XI = 1e-7  # folga relativa em ξ* ao montar o conjunto ótimo (evita PL degenerada)


class ErroBWM(ValueError):
    """Erro de entrada com mensagem pronta para mostrar ao usuário."""


@dataclass
class Criterio:
    nome: str
    sentido: str = "max"  # "max" = quanto maior melhor; "min" = quanto menor melhor


@dataclass
class ProblemaBWM:
    criterios: list[Criterio]
    melhor: int  # índice do melhor critério
    pior: int  # índice do pior critério
    a_b: list[float]  # melhor-para-outros (a_Bj)
    a_w: list[float]  # outros-para-pior (a_jW)
    alternativas: list[str] = field(default_factory=list)
    matriz: list[list[float]] = field(default_factory=list)  # alternativas x critérios


# ---------------------------------------------------------------------------
# Validação
# ---------------------------------------------------------------------------

def validar(p: ProblemaBWM) -> None:
    n = len(p.criterios)
    if n < 2:
        raise ErroBWM("Cadastre pelo menos 2 critérios.")
    nomes = [c.nome.strip() for c in p.criterios]
    if any(not x for x in nomes):
        raise ErroBWM("Todo critério precisa de um nome.")
    if len(set(x.lower() for x in nomes)) != n:
        raise ErroBWM("Há critérios com nomes repetidos.")
    if not (0 <= p.melhor < n and 0 <= p.pior < n):
        raise ErroBWM("Escolha o critério mais importante e o menos importante.")
    if p.melhor == p.pior:
        raise ErroBWM("O critério mais importante e o menos importante precisam ser diferentes.")
    if len(p.a_b) != n or len(p.a_w) != n:
        raise ErroBWM("Os vetores de comparação precisam ter um valor para cada critério.")
    for nome, vetor in (("melhor-para-outros", p.a_b), ("outros-para-pior", p.a_w)):
        for c, v in zip(p.criterios, vetor):
            if v is None or not math.isfinite(v) or v < 1 or v > 9:
                raise ErroBWM(f"Comparação {nome} de '{c.nome}' deve estar entre 1 e 9 (recebido: {v}).")
    if abs(p.a_b[p.melhor] - 1) > 1e-12:
        raise ErroBWM("O critério mais importante comparado com ele mesmo deve valer 1.")
    if abs(p.a_w[p.pior] - 1) > 1e-12:
        raise ErroBWM("O critério menos importante comparado com ele mesmo deve valer 1.")
    if abs(p.a_b[p.pior] - p.a_w[p.melhor]) > 1e-12:
        raise ErroBWM(
            "A comparação entre o mais importante e o menos importante aparece nos dois vetores "
            f"e precisa ser igual ({p.a_b[p.pior]} ≠ {p.a_w[p.melhor]})."
        )
    for c in p.criterios:
        if c.sentido not in ("max", "min"):
            raise ErroBWM(f"Sentido do critério '{c.nome}' deve ser 'max' ou 'min'.")
    if p.matriz:
        if len(p.matriz) != len(p.alternativas):
            raise ErroBWM("Cada alternativa precisa de uma linha de valores.")
        if len(set(a.strip().lower() for a in p.alternativas)) != len(p.alternativas):
            raise ErroBWM("Há alternativas com nomes repetidos.")
        for a, linha in zip(p.alternativas, p.matriz):
            if len(linha) != n:
                raise ErroBWM(f"A alternativa '{a}' precisa de um valor para cada critério.")
            for v in linha:
                if v is None or not math.isfinite(v):
                    raise ErroBWM(f"A alternativa '{a}' tem um valor vazio ou inválido.")


# ---------------------------------------------------------------------------
# Restrições lineares
# ---------------------------------------------------------------------------

def _linhas_razao(p: ProblemaBWM) -> list[tuple[np.ndarray, np.ndarray]]:
    """Para cada comparação devolve (numerador - a*denominador, denominador) como vetores.

    Comparação melhor-para-outros j:  w_B / w_j ≈ a_Bj  ->  (e_B - a_Bj e_j, e_j)
    Comparação outros-para-pior j:    w_j / w_W ≈ a_jW  ->  (e_j - a_jW e_W, e_W)
    Comparações triviais (j = B no primeiro, j = W no segundo) são ignoradas.
    """
    n = len(p.criterios)
    eye = np.eye(n)
    linhas = []
    for j in range(n):
        if j != p.melhor:
            linhas.append((eye[p.melhor] - p.a_b[j] * eye[j], eye[j]))
    for j in range(n):
        if j != p.pior:
            linhas.append((eye[j] - p.a_w[j] * eye[p.pior], eye[p.pior]))
    return linhas


def _restricoes_nao_linear(p: ProblemaBWM, xi: float) -> tuple[np.ndarray, np.ndarray]:
    """A_ub w <= b_ub equivalente a |razão - a| <= xi para todas as comparações."""
    linhas = []
    for dif, den in _linhas_razao(p):
        linhas.append(dif - xi * den)  # dif <= xi*den
        linhas.append(-dif - xi * den)  # -dif <= xi*den
    a_ub = np.array(linhas)
    return a_ub, np.zeros(len(linhas))


def _viavel(p: ProblemaBWM, xi: float) -> bool:
    n = len(p.criterios)
    a_ub, b_ub = _restricoes_nao_linear(p, xi)
    r = linprog(
        np.zeros(n), A_ub=a_ub, b_ub=b_ub, A_eq=np.ones((1, n)), b_eq=[1.0],
        bounds=[(0, 1)] * n, method="highs",
    )
    return r.status == 0


# ---------------------------------------------------------------------------
# Modelo não linear (Rezaei, 2015)
# ---------------------------------------------------------------------------

def resolver_nao_linear(p: ProblemaBWM) -> dict:
    n = len(p.criterios)
    lo, hi = 0.0, max(max(p.a_b), max(p.a_w))  # com pesos iguais o erro é <= a_max - 1
    if _viavel(p, 0.0):
        hi = 0.0
    else:
        for _ in range(80):
            mid = (lo + hi) / 2
            if _viavel(p, mid):
                hi = mid
            else:
                lo = mid
            if hi - lo < 1e-11:
                break
    xi = hi
    a_eq, b_eq = np.ones((1, n)), [1.0]
    bounds = [(0, 1)] * n

    # Intervalo de cada peso no conjunto de soluções ótimas (Rezaei, 2016).
    # Perto de ξ* o conjunto ótimo pode ser um único ponto e o solver pode
    # oscilar entre viável/inviável; a folga cresce até todos os PLs fecharem.
    folga = TOL_XI
    for _ in range(6):
        a_ub, b_ub = _restricoes_nao_linear(p, xi + folga * max(1.0, xi))
        inf, sup, ok = [], [], True
        for j in range(n):
            c = np.zeros(n)
            c[j] = 1
            r_min = linprog(c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
            r_max = linprog(-c, A_ub=a_ub, b_ub=b_ub, A_eq=a_eq, b_eq=b_eq, bounds=bounds, method="highs")
            if r_min.status != 0 or r_max.status != 0:
                ok = False
                break
            inf.append(float(r_min.x[j]))
            sup.append(float(r_max.x[j]))
        if ok:
            break
        folga *= 10
    else:  # pragma: no cover - não deveria acontecer
        raise ErroBWM("Não foi possível resolver o modelo. Revise as comparações.")
    inf, sup = np.array(inf), np.array(sup)
    centro = (inf + sup) / 2

    # Peso representativo: a solução ótima mais próxima (norma L1) do centro dos intervalos.
    # Variáveis [w (n), d (n)] com d >= |w - centro|.
    eye = np.eye(n)
    zeros = np.zeros_like(a_ub)
    a_ub2 = np.vstack([
        np.hstack([a_ub, zeros]),
        np.hstack([eye, -eye]),
        np.hstack([-eye, -eye]),
    ])
    b_ub2 = np.concatenate([b_ub, centro, -centro])
    r = linprog(
        np.concatenate([np.zeros(n), np.ones(n)]), A_ub=a_ub2, b_ub=b_ub2,
        A_eq=np.hstack([np.ones((1, n)), np.zeros((1, n))]), b_eq=[1.0],
        bounds=[(0, 1)] * n + [(0, None)] * n, method="highs",
    )
    w = np.clip(r.x[:n], 0, None)
    w = w / w.sum()
    a_bw = p.a_b[p.pior]
    return {
        "pesos": w.tolist(),
        "xi": float(xi),
        "intervalos": [[float(a), float(b)] for a, b in zip(inf, sup)],
        "multiplos_otimos": bool(np.max(sup - inf) > 1e-4),
        "indice_consistencia": indice_consistencia(a_bw),
        "taxa_consistencia": taxa_consistencia(xi, a_bw),
        "erros": _erros(p, w),
    }


# ---------------------------------------------------------------------------
# Modelo linear (Rezaei, 2016)
# ---------------------------------------------------------------------------

def resolver_linear(p: ProblemaBWM) -> dict:
    n = len(p.criterios)
    # Variáveis [w_1..w_n, ξL]
    linhas, b = [], []
    for dif, _den in _linhas_razao(p):
        linhas.append(np.concatenate([dif, [-1.0]]))
        linhas.append(np.concatenate([-dif, [-1.0]]))
        b += [0.0, 0.0]
    c = np.zeros(n + 1)
    c[-1] = 1
    r = linprog(
        c, A_ub=np.array(linhas), b_ub=b,
        A_eq=np.concatenate([np.ones(n), [0.0]]).reshape(1, -1), b_eq=[1.0],
        bounds=[(0, 1)] * n + [(0, None)], method="highs",
    )
    w = np.clip(r.x[:n], 0, None)
    w = w / w.sum()
    return {"pesos": w.tolist(), "xi": float(r.x[-1]), "erros": _erros(p, w)}


# ---------------------------------------------------------------------------
# Consistência
# ---------------------------------------------------------------------------

def indice_consistencia(a_bw: float) -> float:
    """CI de Rezaei (2015). Valores tabelados para a_BW inteiro; fórmula fechada para os demais.

    O CI é o maior ξ possível, raiz de ξ² - (1 + 2a)ξ + (a² - a) = 0.
    """
    if float(a_bw).is_integer() and int(a_bw) in CI_TABELA:
        return CI_TABELA[int(a_bw)]
    a = float(a_bw)
    return ((1 + 2 * a) - math.sqrt((1 + 2 * a) ** 2 - 4 * (a * a - a))) / 2


def taxa_consistencia(xi: float, a_bw: float) -> float:
    ci = indice_consistencia(a_bw)
    return 0.0 if ci == 0 else xi / ci


def consistencia_entrada(p: ProblemaBWM) -> dict:
    """CR baseado só nas respostas (Liang, Brunelli & Rezaei, 2020).

    Para cada critério j, a resposta coerente seria a_Bj * a_jW = a_BW.
    CR_j = |a_Bj * a_jW - a_BW| / (a_BW² - a_BW). Também aponta o critério
    em que a incoerência é maior, para o usuário saber o que revisar.
    """
    a_bw = p.a_b[p.pior]
    por_criterio = []
    for j, c in enumerate(p.criterios):
        produto = p.a_b[j] * p.a_w[j]
        cr_j = 0.0 if a_bw <= 1 else abs(produto - a_bw) / (a_bw * a_bw - a_bw)
        por_criterio.append({
            "criterio": c.nome,
            "melhor_sobre_j": p.a_b[j],
            "j_sobre_pior": p.a_w[j],
            "produto": produto,
            "esperado": a_bw,
            "cr": cr_j,
        })
    pior = max(por_criterio, key=lambda x: x["cr"])
    return {
        "cr": pior["cr"],
        "por_criterio": por_criterio,
        "mais_incoerente": pior["criterio"] if pior["cr"] > 0 else None,
    }


def _erros(p: ProblemaBWM, w: np.ndarray) -> list[dict]:
    """Compara cada razão obtida com o valor informado pelo decisor."""
    out = []
    nomes = [c.nome for c in p.criterios]
    for j in range(len(w)):
        if j != p.melhor:
            obtido = w[p.melhor] / w[j] if w[j] > 0 else math.inf
            out.append({
                "tipo": "melhor_para_outros", "de": nomes[p.melhor], "para": nomes[j],
                "informado": p.a_b[j], "obtido": float(obtido), "erro": float(abs(obtido - p.a_b[j])),
            })
    for j in range(len(w)):
        if j != p.pior:
            obtido = w[j] / w[p.pior] if w[p.pior] > 0 else math.inf
            out.append({
                "tipo": "outros_para_pior", "de": nomes[j], "para": nomes[p.pior],
                "informado": p.a_w[j], "obtido": float(obtido), "erro": float(abs(obtido - p.a_w[j])),
            })
    return out


# ---------------------------------------------------------------------------
# Avaliação das alternativas (soma ponderada dos desempenhos normalizados)
# ---------------------------------------------------------------------------

def normalizar(matriz: np.ndarray, sentidos: list[str]) -> np.ndarray:
    """Normalização linear para [0, 1] em que 1 é sempre o melhor valor.

    - "max": x / max(x)       - "min": min(x) / x
    Se uma coluna tiver valor <= 0, usa min-max: (x - min) / (max - min).
    Coluna constante vira 1 (não diferencia as alternativas).
    """
    m = np.asarray(matriz, dtype=float)
    out = np.zeros_like(m)
    for j, s in enumerate(sentidos):
        col = m[:, j]
        lo, hi = col.min(), col.max()
        if np.isclose(hi, lo):
            out[:, j] = 1.0
        elif lo > 0:
            out[:, j] = col / hi if s == "max" else lo / col
        else:
            out[:, j] = (col - lo) / (hi - lo) if s == "max" else (hi - col) / (hi - lo)
    return out


def ranquear(p: ProblemaBWM, pesos: list[float]) -> list[dict]:
    if not p.matriz:
        return []
    norm = normalizar(np.array(p.matriz), [c.sentido for c in p.criterios])
    w = np.array(pesos)
    scores = norm @ w
    ordem = np.argsort(-scores, kind="stable")
    ranking = []
    for pos, i in enumerate(ordem, start=1):
        ranking.append({
            "posicao": pos,
            "alternativa": p.alternativas[i],
            "pontuacao": float(scores[i]),
            "contribuicoes": [float(x) for x in norm[i] * w],
            "normalizados": [float(x) for x in norm[i]],
        })
    return ranking


def sensibilidade(p: ProblemaBWM, pesos: list[float], pontos: int = 21) -> list[dict]:
    """Varia o peso de cada critério de 0 a 1, reescalando os outros na mesma proporção.

    Mostra a pontuação de cada alternativa em cada cenário e o primeiro peso em que o
    1º lugar muda (se mudar).
    """
    if not p.matriz:
        return []
    norm = normalizar(np.array(p.matriz), [c.sentido for c in p.criterios])
    w0 = np.array(pesos)
    lider_atual = int(np.argmax(norm @ w0))
    out = []
    grade = np.linspace(0, 1, pontos)
    for j, c in enumerate(p.criterios):
        resto = 1 - w0[j]

        def pesos_com(t: float) -> np.ndarray:
            w = w0 * ((1 - t) / resto) if resto > 1e-12 else np.full_like(w0, (1 - t) / (len(w0) - 1))
            w[j] = t
            return w

        series, lideres = [], []
        for t in grade:
            s = norm @ pesos_com(t)
            series.append([float(x) for x in s])
            lideres.append(int(np.argmax(s)))
        # A pontuação de cada alternativa é uma reta em t: s_i(t) = a_i + b_i t.
        # O intervalo de estabilidade é onde a reta do líder atual fica acima de todas as outras.
        s0, s1 = norm @ pesos_com(0.0), norm @ pesos_com(1.0)
        a, b = s0, s1 - s0
        lo, hi = 0.0, 1.0
        for i in range(len(a)):
            if i == lider_atual:
                continue
            da, db = a[lider_atual] - a[i], b[lider_atual] - b[i]  # líder - i >= 0  <=>  da + db t >= 0
            if abs(db) < 1e-12:
                if da < -1e-12:
                    lo, hi = 1.0, 0.0
                continue
            t_cruz = -da / db
            if db > 0:
                lo = max(lo, t_cruz)
            else:
                hi = min(hi, t_cruz)
        out.append({
            "criterio": c.nome,
            "peso_atual": float(w0[j]),
            "pesos": [float(x) for x in grade],
            "pontuacoes": series,  # [ponto][alternativa]
            "lider": [p.alternativas[i] for i in lideres],
            "lider_muda": any(i != lider_atual for i in lideres),
            "estavel_de": float(max(0.0, lo)),
            "estavel_ate": float(min(1.0, hi)),
        })
    return out


# ---------------------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------------------

def resolver(p: ProblemaBWM) -> dict:
    validar(p)
    nl = resolver_nao_linear(p)
    lin = resolver_linear(p)
    return {
        "criterios": [c.nome for c in p.criterios],
        "alternativas": list(p.alternativas),
        "melhor": p.criterios[p.melhor].nome,
        "pior": p.criterios[p.pior].nome,
        "nao_linear": nl,
        "linear": lin,
        "consistencia_entrada": consistencia_entrada(p),
        "ranking": ranquear(p, nl["pesos"]),
        "ranking_linear": ranquear(p, lin["pesos"]),
        "sensibilidade": sensibilidade(p, nl["pesos"]),
    }
