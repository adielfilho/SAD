"""Testes do núcleo em Python. Execução na raiz do projeto:

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import importlib.util
import math
import sys
import unittest
from pathlib import Path

_CAMINHO = Path(__file__).resolve().parent.parent / "sad.py"
_ESPEC = importlib.util.spec_from_file_location("sad", _CAMINHO)
sad = importlib.util.module_from_spec(_ESPEC)
sys.modules["sad"] = sad
_ESPEC.loader.exec_module(sad)

ALTERNATIVAS = sad.ALTERNATIVAS
CRITERIOS = sad.CRITERIOS
MATRIZ = sad.MATRIZ
V = sad.V
Criterio = sad.Criterio
topsis = sad.topsis
vikor = sad.vikor


class TesteTopsis(unittest.TestCase):
    def setUp(self):
        self.r = topsis(ALTERNATIVAS, CRITERIOS, MATRIZ)

    def test_normalizacao(self):
        for j in range(len(CRITERIOS)):
            self.assertAlmostEqual(sum(l[j] ** 2 for l in self.r.normalizada), 1.0, places=12)

    def test_ponderada(self):
        for i in range(len(ALTERNATIVAS)):
            for j, c in enumerate(CRITERIOS):
                self.assertAlmostEqual(self.r.ponderada[i][j],
                                       self.r.normalizada[i][j] * c.peso, places=12)

    def test_ideal_respeita_criterio_de_custo(self):
        for j, c in enumerate(CRITERIOS):
            coluna = [l[j] for l in self.r.ponderada]
            self.assertAlmostEqual(self.r.ideal[j], min(coluna) if c.custo else max(coluna), places=12)
            self.assertAlmostEqual(self.r.anti_ideal[j], max(coluna) if c.custo else min(coluna), places=12)

    def test_coeficiente_no_intervalo(self):
        for valor in self.r.coeficiente:
            self.assertGreaterEqual(valor, 0.0)
            self.assertLessEqual(valor, 1.0)

    def test_valores_do_exemplo(self):
        esperado = {"Nuvem A": 0.6012285650216341, "Nuvem B": 0.5023167399947299,
                    "Nuvem C": 0.5522013486685025, "Nuvem D": 0.4490040975950405}
        for a, valor in zip(ALTERNATIVAS, self.r.coeficiente):
            self.assertAlmostEqual(valor, esperado[a], places=9)

    def test_ranking_do_exemplo(self):
        self.assertEqual(self.r.ranking, ["Nuvem A", "Nuvem C", "Nuvem B", "Nuvem D"])


class TesteVikor(unittest.TestCase):
    def setUp(self):
        self.r = vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, v=V)

    def test_normalizacao_vai_de_zero_a_um(self):
        for j in range(len(CRITERIOS)):
            coluna = [l[j] for l in self.r.normalizada]
            self.assertAlmostEqual(min(coluna), 0.0, places=12)
            self.assertAlmostEqual(max(coluna), 1.0, places=12)

    def test_S_e_R(self):
        for i in range(len(ALTERNATIVAS)):
            self.assertAlmostEqual(self.r.S[i], sum(CRITERIOS[j].peso * self.r.normalizada[i][j]
                                                    for j in range(len(CRITERIOS))), places=12)
            self.assertAlmostEqual(self.r.R[i], max(CRITERIOS[j].peso * self.r.normalizada[i][j]
                                                    for j in range(len(CRITERIOS))), places=12)

    def test_valores_do_exemplo(self):
        s = {"Nuvem A": 0.4142857142857153, "Nuvem B": 0.6333333333333333,
             "Nuvem C": 0.3, "Nuvem D": 0.6190476190476185}
        r = {"Nuvem A": 0.1333333333333344, "Nuvem B": 0.3,
             "Nuvem C": 0.3, "Nuvem D": 0.23333333333333278}
        q = {"Nuvem A": 0.17142857142857298, "Nuvem B": 1.0,
             "Nuvem C": 0.5, "Nuvem D": 0.7785714285714249}
        for i, a in enumerate(ALTERNATIVAS):
            self.assertAlmostEqual(self.r.S[i], s[a], places=9)
            self.assertAlmostEqual(self.r.R[i], r[a], places=9)
            self.assertAlmostEqual(self.r.Q[i], q[a], places=9)

    def test_ranking_e_compromisso(self):
        self.assertEqual(self.r.ranking, ["Nuvem A", "Nuvem C", "Nuvem D", "Nuvem B"])
        self.assertFalse(self.r.condicao_vantagem)
        self.assertTrue(self.r.condicao_estabilidade)
        self.assertEqual(self.r.solucao_compromisso, ["Nuvem A", "Nuvem C"])
        self.assertAlmostEqual(self.r.limiar, 1 / 3, places=12)

    def test_Q_minimo_positivo_quando_S_e_R_discordam(self):
        self.assertEqual(ALTERNATIVAS[self.r.S.index(min(self.r.S))], "Nuvem C")
        self.assertEqual(ALTERNATIVAS[self.r.R.index(min(self.r.R))], "Nuvem A")
        self.assertGreater(min(self.r.Q), 0.0)

    def test_Q_zero_quando_a_mesma_alternativa_minimiza_S_e_R(self):
        criterios = [Criterio("a", 0.5), Criterio("b", 0.5)]
        matriz = {"x": [10.0, 10.0], "y": [5.0, 5.0], "z": [1.0, 1.0]}
        r = vikor(["x", "y", "z"], criterios, matriz)
        self.assertEqual(r.ranking[0], "x")
        self.assertAlmostEqual(r.Q[0], 0.0, places=12)
        self.assertAlmostEqual(r.Q[2], 1.0, places=12)
        self.assertEqual(r.solucao_compromisso, ["x"])

    def test_v_extremos(self):
        self.assertEqual(vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, v=1.0).ranking[0], "Nuvem C")
        self.assertEqual(vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, v=0.0).ranking[0], "Nuvem A")


class TesteValidacoes(unittest.TestCase):
    def test_pesos_invalidos(self):
        criterios = [Criterio("a", 0.5), Criterio("b", 0.4)]
        with self.assertRaises(ValueError):
            topsis(["x"], criterios, {"x": [1.0, 2.0]})
        with self.assertRaises(ValueError):
            vikor(["x"], criterios, {"x": [1.0, 2.0]})

    def test_v_fora_do_intervalo(self):
        with self.assertRaises(ValueError):
            vikor(ALTERNATIVAS, CRITERIOS, MATRIZ, v=1.5)

    def test_matriz_desalinhada(self):
        with self.assertRaises(ValueError):
            topsis(["x"], [Criterio("a", 1.0)], {"x": [1.0, 2.0]})

    def test_alternativa_unica(self):
        r = vikor(["x"], [Criterio("a", 1.0)], {"x": [1.0]})
        self.assertEqual(r.solucao_compromisso, ["x"])
        self.assertEqual(r.Q, [0.0])

    def test_coluna_constante(self):
        criterios = [Criterio("a", 0.5), Criterio("b", 0.5)]
        r = vikor(["x", "y"], criterios, {"x": [1.0, 5.0], "y": [1.0, 7.0]})
        self.assertEqual(r.normalizada[0][0], 0.0)
        self.assertTrue(all(math.isfinite(valor) for valor in r.Q))

    def test_topsis_recusa_coluna_zero(self):
        with self.assertRaises(ValueError):
            topsis(["x", "y"], [Criterio("a", 1.0)], {"x": [0.0], "y": [0.0]})


if __name__ == "__main__":
    unittest.main(verbosity=2)
