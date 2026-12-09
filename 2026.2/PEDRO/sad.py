"""Metodos multicritério de apoio à decisão: TOPSIS e VIKOR.

Implementação própria, só com a biblioteca padrão, com todos os passos
intermediários expostos para conferência.

Referências:
  Hwang, C.-L. e Yoon, K. (1981). Multiple Attribute Decision Making: Methods
  and Applications. Springer-Verlag, Berlim.
  Opricovic, S. e Tzeng, G.-H. (2004). Compromise solution by MCDM methods: a
  comparative analysis of VIKOR and TOPSIS. European Journal of Operational
  Research, 156(2), 445-455.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Criterio:
    """Critério de decisão. `custo=True` significa que menor é melhor."""

    nome: str
    peso: float
    custo: bool = False


@dataclass
class ResultadoTopsis:
    alternativas: list[str]
    criterios: list[Criterio]
    normalizada: list[list[float]] = field(default_factory=list)
    ponderada: list[list[float]] = field(default_factory=list)
    ideal: list[float] = field(default_factory=list)
    anti_ideal: list[float] = field(default_factory=list)
    distancia_positiva: list[float] = field(default_factory=list)
    distancia_negativa: list[float] = field(default_factory=list)
    coeficiente: list[float] = field(default_factory=list)
    ranking: list[str] = field(default_factory=list)

    def posicao(self, alternativa: str) -> int:
        return self.ranking.index(alternativa) + 1


@dataclass
class ResultadoVikor:
    alternativas: list[str]
    criterios: list[Criterio]
    v: float
    melhor: list[float] = field(default_factory=list)
    pior: list[float] = field(default_factory=list)
    normalizada: list[list[float]] = field(default_factory=list)
    S: list[float] = field(default_factory=list)
    R: list[float] = field(default_factory=list)
    Q: list[float] = field(default_factory=list)
    ranking: list[str] = field(default_factory=list)
    limiar: float = 0.0
    condicao_vantagem: bool = False
    condicao_estabilidade: bool = False
    solucao_compromisso: list[str] = field(default_factory=list)

    def posicao(self, alternativa: str) -> int:
        return self.ranking.index(alternativa) + 1


def _valida(alternativas, criterios, matriz) -> None:
    if not alternativas:
        raise ValueError("informe ao menos uma alternativa")
    if not criterios:
        raise ValueError("informe ao menos um critério")
    total = sum(c.peso for c in criterios)
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"os pesos somam {total:.6f}, mas devem somar 1")
    for a in alternativas:
        if a not in matriz or len(matriz[a]) != len(criterios):
            raise ValueError(f"a alternativa {a} não tem um valor por critério")


def topsis(alternativas, criterios, matriz) -> ResultadoTopsis:
    """TOPSIS: escolhe a alternativa mais perto do ideal e mais longe do anti-ideal."""
    _valida(alternativas, criterios, matriz)
    n = len(criterios)
    normalizada = [[0.0] * n for _ in alternativas]
    for j in range(n):
        norma = math.sqrt(sum(matriz[a][j] ** 2 for a in alternativas))
        if norma == 0:
            raise ValueError(f"a coluna {j + 1} tem soma zero; a normalização é indefinida")
        for i, a in enumerate(alternativas):
            normalizada[i][j] = matriz[a][j] / norma

    ponderada = [[normalizada[i][j] * criterios[j].peso for j in range(n)]
                 for i in range(len(alternativas))]

    ideal, anti_ideal = [], []
    for j, c in enumerate(criterios):
        coluna = [ponderada[i][j] for i in range(len(alternativas))]
        ideal.append(min(coluna) if c.custo else max(coluna))
        anti_ideal.append(max(coluna) if c.custo else min(coluna))

    d_pos = [math.sqrt(sum((ponderada[i][j] - ideal[j]) ** 2 for j in range(n)))
             for i in range(len(alternativas))]
    d_neg = [math.sqrt(sum((ponderada[i][j] - anti_ideal[j]) ** 2 for j in range(n)))
             for i in range(len(alternativas))]
    coeficiente = [0.0 if d_pos[i] + d_neg[i] == 0 else d_neg[i] / (d_pos[i] + d_neg[i])
                   for i in range(len(alternativas))]
    ordem = sorted(range(len(alternativas)), key=lambda i: -coeficiente[i])
    return ResultadoTopsis(list(alternativas), list(criterios), normalizada, ponderada,
                           ideal, anti_ideal, d_pos, d_neg, coeficiente,
                           [alternativas[i] for i in ordem])


def vikor(alternativas, criterios, matriz, v: float = 0.5) -> ResultadoVikor:
    """VIKOR: solução de compromisso com as duas condições de aceitabilidade."""
    if not 0.0 <= v <= 1.0:
        raise ValueError("v deve estar entre 0 e 1")
    _valida(alternativas, criterios, matriz)
    n = len(criterios)

    melhor, pior = [], []
    for j, c in enumerate(criterios):
        coluna = [matriz[a][j] for a in alternativas]
        melhor.append(min(coluna) if c.custo else max(coluna))
        pior.append(max(coluna) if c.custo else min(coluna))

    normalizada = [[0.0] * n for _ in alternativas]
    for i, a in enumerate(alternativas):
        for j in range(n):
            amplitude = melhor[j] - pior[j]
            normalizada[i][j] = 0.0 if amplitude == 0 else (melhor[j] - matriz[a][j]) / amplitude

    S = [sum(criterios[j].peso * normalizada[i][j] for j in range(n))
         for i in range(len(alternativas))]
    R = [max(criterios[j].peso * normalizada[i][j] for j in range(n))
         for i in range(len(alternativas))]

    s_min, s_max = min(S), max(S)
    r_min, r_max = min(R), max(R)
    Q = []
    for i in range(len(alternativas)):
        parte_s = 0.0 if s_max == s_min else (S[i] - s_min) / (s_max - s_min)
        parte_r = 0.0 if r_max == r_min else (R[i] - r_min) / (r_max - r_min)
        Q.append(v * parte_s + (1 - v) * parte_r)

    ordem = sorted(range(len(alternativas)), key=lambda i: Q[i])
    m = len(alternativas)
    primeiro = ordem[0]
    segundo = ordem[1] if m > 1 else ordem[0]
    limiar = 1.0 / (m - 1) if m > 1 else 0.0
    c1 = m > 1 and (Q[segundo] - Q[primeiro]) >= limiar
    c2 = R[primeiro] == r_min or S[primeiro] == s_min

    if m == 1:
        compromisso = [alternativas[primeiro]]
    elif c1 and c2:
        compromisso = [alternativas[primeiro]]
    elif c1:
        compromisso = [alternativas[primeiro], alternativas[segundo]]
    else:
        compromisso = [alternativas[i] for i in ordem if Q[i] - Q[primeiro] <= limiar]

    return ResultadoVikor(list(alternativas), list(criterios), v, melhor, pior, normalizada,
                          S, R, Q, [alternativas[i] for i in ordem], limiar, c1, c2, compromisso)


# Exemplo numérico: escolha de fornecedor de nuvem para um laboratório.
ALTERNATIVAS = ["Nuvem A", "Nuvem B", "Nuvem C", "Nuvem D"]
CRITERIOS = [
    Criterio("Custo mensal (R$ mil)", 0.30, custo=True),
    Criterio("Disponibilidade (%)", 0.30),
    Criterio("Tempo de resposta (ms)", 0.20, custo=True),
    Criterio("Qualidade do suporte (0-10)", 0.20),
]
MATRIZ = {
    "Nuvem A": [12.0, 99.5, 180.0, 8.0],
    "Nuvem B": [10.5, 99.0, 220.0, 7.0],
    "Nuvem C": [14.0, 99.9, 150.0, 9.0],
    "Nuvem D": [11.0, 99.2, 200.0, 6.0],
}
V = 0.5


def _tabela(cabecalho, linhas) -> str:
    largura = [max(len(str(c)), *(len(l[i]) for l in linhas)) for i, c in enumerate(cabecalho)]
    topo = " | ".join(str(c).ljust(largura[i]) for i, c in enumerate(cabecalho))
    separador = "-+-".join("-" * w for w in largura)
    corpo = "\n".join(" | ".join(str(x).ljust(largura[i]) for i, x in enumerate(l))
                      for l in linhas)
    return f"{topo}\n{separador}\n{corpo}\n"


def main() -> int:
    t = topsis(ALTERNATIVAS, CRITERIOS, MATRIZ)
    k = vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, v=V)
    nomes = [c.nome for c in CRITERIOS]

    print("Matriz de decisão\n")
    print(_tabela(["Alternativa"] + nomes,
                  [[a] + [f"{MATRIZ[a][j]:.1f}" for j in range(len(CRITERIOS))]
                   for a in ALTERNATIVAS]))

    print("TOPSIS\n")
    print("1. Matriz normalizada (soma dos quadrados de cada coluna = 1)")
    print(_tabela(["Alternativa"] + nomes,
                  [[a] + [f"{x:.4f}" for x in t.normalizada[i]]
                   for i, a in enumerate(ALTERNATIVAS)]))
    print("2. Matriz ponderada")
    print(_tabela(["Alternativa"] + nomes,
                  [[a] + [f"{x:.4f}" for x in t.ponderada[i]]
                   for i, a in enumerate(ALTERNATIVAS)]))
    print("3. Ideal positivo :", [f"{x:.4f}" for x in t.ideal])
    print("   Anti-ideal     :", [f"{x:.4f}" for x in t.anti_ideal])
    print("\n4. Distâncias, coeficiente de proximidade e posição")
    print(_tabela(["Alternativa", "D+", "D-", "CC", "Posição"],
                  [[a, f"{t.distancia_positiva[i]:.4f}", f"{t.distancia_negativa[i]:.4f}",
                    f"{t.coeficiente[i]:.4f}", str(t.posicao(a))]
                   for i, a in enumerate(ALTERNATIVAS)]))
    print("Ranking TOPSIS:", " > ".join(t.ranking))

    print(f"\nVIKOR (v = {V})\n")
    print("Melhor por critério :", [f"{x:.1f}" for x in k.melhor])
    print("Pior por critério   :", [f"{x:.1f}" for x in k.pior])
    print("\n1. Matriz normalizada (distância ao melhor; 0 = melhor)")
    print(_tabela(["Alternativa"] + nomes,
                  [[a] + [f"{x:.4f}" for x in k.normalizada[i]]
                   for i, a in enumerate(ALTERNATIVAS)]))
    print("2. S, R, Q e posição")
    print(_tabela(["Alternativa", "S", "R", "Q", "Posição"],
                  [[a, f"{k.S[i]:.4f}", f"{k.R[i]:.4f}", f"{k.Q[i]:.4f}", str(k.posicao(a))]
                   for i, a in enumerate(ALTERNATIVAS)]))
    print("Ranking VIKOR:", " < ".join(k.ranking))
    print(f"Condição de vantagem (C1): {k.condicao_vantagem} | limiar {k.limiar:.4f}")
    print(f"Condição de estabilidade (C2): {k.condicao_estabilidade}")
    print("Solução de compromisso:", ", ".join(k.solucao_compromisso))

    resumo = {
        "topsis": {"coeficiente": dict(zip(ALTERNATIVAS, t.coeficiente)), "ranking": t.ranking},
        "vikor": {"S": dict(zip(ALTERNATIVAS, k.S)), "R": dict(zip(ALTERNATIVAS, k.R)),
                  "Q": dict(zip(ALTERNATIVAS, k.Q)), "ranking": k.ranking,
                  "solucao_compromisso": k.solucao_compromisso},
    }
    print("\nJSON:\n" + json.dumps(resumo, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
