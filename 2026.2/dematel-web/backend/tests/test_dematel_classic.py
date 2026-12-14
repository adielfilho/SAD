"""Testes TDD do núcleo DEMATEL clássico (contrato da seção 4.1 e validações)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from app.core.dematel_classic import solve_classic
from app.core.exceptions import DematelCoreError

FACTORS_4X4 = [
    "Requisitos claros",
    "Experiência da equipe",
    "Qualidade do código",
    "Satisfação do cliente",
]

Z_4X4 = [
    [0, 3, 2, 3],
    [1, 0, 4, 2],
    [0, 1, 0, 4],
    [2, 0, 1, 0],
]


def test_classic_4x4_golden_values() -> None:
    """Contrato da seção 4.1 (tolerância 1e-3)."""
    res = solve_classic(factors=FACTORS_4X4, matrices=[Z_4X4])

    assert res["s"] == pytest.approx(9.0, abs=1e-3)
    assert res["X"][0][3] == pytest.approx(0.333, abs=1e-3)

    expected_T = np.array(
        [
            [0.222, 0.470, 0.565, 0.763],
            [0.270, 0.162, 0.647, 0.636],
            [0.159, 0.185, 0.186, 0.621],
            [0.289, 0.125, 0.257, 0.239],
        ]
    )
    np.testing.assert_allclose(res["T"], expected_T, atol=1e-3)

    np.testing.assert_allclose(res["R"], [2.020, 1.716, 1.151, 0.910], atol=1e-3)
    np.testing.assert_allclose(res["C"], [0.940, 0.942, 1.656, 2.259], atol=1e-3)
    np.testing.assert_allclose(res["prominence"], [2.960, 2.658, 2.807, 3.169], atol=1e-3)
    np.testing.assert_allclose(res["relation"], [1.080, 0.774, -0.505, -1.349], atol=1e-3)

    assert res["roles"] == ["Causa", "Causa", "Efeito", "Efeito"]
    assert res["theta"] == pytest.approx(0.362, abs=1e-3)
    assert res["mean_prominence"] == pytest.approx(2.90, abs=1e-2)
    assert res["quadrants"] == ["Central", "Motriz", "Independente", "De impacto"]
    np.testing.assert_allclose(res["weights"], [0.255, 0.229, 0.242, 0.273], atol=1e-3)

    # Série de caminhos F1 -> F4 (índice 0 -> 3)
    f1_f4 = next(p for p in res["paths_series"] if p["i"] == 0 and p["j"] == 3)
    assert f1_f4["direct"] == pytest.approx(0.333, abs=1e-3)
    assert f1_f4["x2"] == pytest.approx(0.173, abs=1e-3)
    assert f1_f4["x3"] == pytest.approx(0.125, abs=1e-3)
    assert f1_f4["x4"] == pytest.approx(0.051, abs=1e-3)
    assert f1_f4["cumulative_4"] == pytest.approx(0.682, abs=1e-3)
    assert f1_f4["total"] == pytest.approx(0.763, abs=1e-3)
    assert f1_f4["ratio"] == pytest.approx(0.763 / 0.333, abs=1e-2)


def test_classic_multiple_experts_simple_and_weighted() -> None:
    m1 = [[0, 4], [0, 0]]
    m2 = [[0, 2], [2, 0]]

    res_avg = solve_classic(factors=["F1", "F2"], matrices=[m1, m2])
    np.testing.assert_allclose(res_avg["Z"], [[0.0, 3.0], [1.0, 0.0]], atol=1e-6)

    res_weighted = solve_classic(
        factors=["F1", "F2"],
        matrices=[m1, m2],
        expert_weights=[0.75, 0.25],
    )
    np.testing.assert_allclose(res_weighted["Z"], [[0.0, 3.5], [0.5, 0.0]], atol=1e-6)


def test_classic_theta_modes() -> None:
    res_std = solve_classic(factors=FACTORS_4X4, matrices=[Z_4X4], theta_mode="mean_std")
    T = np.array(res_std["T"])
    assert res_std["theta"] == pytest.approx(float(np.mean(T) + np.std(T)), abs=1e-6)

    res_manual = solve_classic(
        factors=FACTORS_4X4, matrices=[Z_4X4], theta_mode="manual", theta_value=0.5
    )
    assert res_manual["theta"] == pytest.approx(0.5, abs=1e-6)
    assert all(arrow["t"] > 0.5 for arrow in res_manual["arrows"])


def test_normalization_factor_du_li_definition_2() -> None:
    """Valida max(max_row_sum, epsilon + max_column_sum) de Du & Li (2021, Def. 2, p. 3)."""
    # Caso 1: soma de linha dominante (8 > 4 + 1e-5) -> normalization_factor == 8.0
    z_row_dom = [[0, 4, 4], [0, 0, 0], [0, 0, 0]]
    res_row = solve_classic(factors=["A", "B", "C"], matrices=[z_row_dom], epsilon=1e-5)
    assert res_row["normalization_factor"] == pytest.approx(8.0, abs=1e-12)
    assert res_row["s"] == pytest.approx(8.0, abs=1e-12)

    # Caso 2: soma de coluna dominante (4 + 1e-5 <= 8 + 1e-5) -> normalization_factor == 8 + 1e-5
    z_col_dom = [[0, 0, 4], [0, 0, 4], [0, 0, 0]]
    res_col = solve_classic(factors=["A", "B", "C"], matrices=[z_col_dom], epsilon=1e-5)
    assert res_col["normalization_factor"] == pytest.approx(8.0 + 1e-5, abs=1e-12)

    # Caso 3: matriz simétrica [[0, 2], [2, 0]] converge quando epsilon > 0
    res_eps = solve_classic(factors=["A", "B"], matrices=[[[0, 2], [2, 0]]], epsilon=1e-5)
    assert res_eps["normalization_factor"] == pytest.approx(2.0 + 1e-5, abs=1e-12)
    assert res_eps["spectral_radius"] < 1.0


def test_classic_validations() -> None:
    # Matriz toda zero -> s = 0
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F2"], matrices=[[[0, 0], [0, 0]]])
    assert exc.value.code == "MATRIX_ALL_ZERO"

    # Diagonal != 0
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F2"], matrices=[[[1, 2], [0, 0]]])
    assert exc.value.code == "NON_ZERO_DIAGONAL"

    # Matriz não quadrada
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F2"], matrices=[[[0, 2, 1], [1, 0, 2]]])
    assert exc.value.code == "NON_SQUARE_MATRIX"

    # Fora da escala
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F2"], matrices=[[[0, 5], [1, 0]]])
    assert exc.value.code == "OUT_OF_SCALE"

    # NaN
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F2"], matrices=[[[0, math.nan], [1, 0]]])
    assert exc.value.code == "INVALID_NUMBER"

    # Rótulos duplicados
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F1"], matrices=[[[0, 2], [1, 0]]])
    assert exc.value.code == "DUPLICATE_FACTORS"

    # Raio espectral >= 1 (ex.: matriz simétrica [[0, 2], [2, 0]] com s=2 -> X=[[0,1],[1,0]], rho=1)
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["F1", "F2"], matrices=[[[0, 2], [2, 0]]])
    assert exc.value.code == "SPECTRAL_RADIUS_EXCEEDED"

    # Pesos dos especialistas não somam 1
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(
            factors=["F1", "F2"],
            matrices=[[[0, 2], [0, 0]], [[0, 1], [1, 0]]],
            expert_weights=[0.5, 0.3],
        )
    assert exc.value.code == "INVALID_EXPERT_WEIGHTS"
