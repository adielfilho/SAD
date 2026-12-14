"""Testes TDD do núcleo DEMATEL hierárquico (contrato da seção 4.2, regras e multi-nível)."""

from __future__ import annotations

import numpy as np
import pytest

from app.core.dematel_hierarchical import solve_hierarchical
from app.core.exceptions import DematelCoreError

SUBSYSTEMS_5X5 = [
    {
        "name": "F1",
        "factors": ["f1", "f2"],
        "X": [[0, 0], [2, 0]],
    },
    {
        "name": "F2",
        "factors": ["f3", "f4", "f5"],
        "X": [[0, 2, 0], [0, 0, 1], [3, 0, 0]],
    },
]
X_SUP_5X5 = [[3, 4], [1, 2]]


def test_hierarchical_5x5_golden_values() -> None:
    """Contrato da seção 4.2 (Du & Li, Exemplos 1–3; tolerância 1e-3)."""
    res = solve_hierarchical(
        subsystems=SUBSYSTEMS_5X5,
        X_sup=X_SUP_5X5,
        epsilon=1e-5,
    )

    assert res["deltas"]["F1"] == pytest.approx(1.5, abs=1e-3)
    assert res["deltas"]["F2"] == pytest.approx(1.0 / 3.0, abs=1e-3)

    np.testing.assert_allclose(res["z_by_subsystem"]["F1"], [1.0, 1.0], atol=1e-3)
    np.testing.assert_allclose(
        res["z_by_subsystem"]["F2"], [3.4285, 3.1428, 3.4285], atol=1e-3
    )

    expected_super = np.array(
        [
            [0.0000, 0.0000, 0.6857, 0.6286, 0.6857],
            [3.0000, 0.0000, 0.6857, 0.6286, 0.6857],
            [0.1714, 0.1714, 0.0000, 0.6667, 0.0000],
            [0.1571, 0.1571, 0.0000, 0.0000, 0.3333],
            [0.1714, 0.1714, 1.0000, 0.0000, 0.0000],
        ]
    )
    super_mat = np.array(res["super_matrix"])
    np.testing.assert_allclose(super_mat, expected_super, atol=1e-3)

    # Blocos fora da diagonal somam exatamente x_{qq'}
    assert super_mat[0:2, 2:5].sum() == pytest.approx(4.0, abs=1e-6)
    assert super_mat[2:5, 0:2].sum() == pytest.approx(1.0, abs=1e-6)

    # Valores finais reproduzidos pela equipe (não publicados no artigo, seção 4.2)
    np.testing.assert_allclose(
        res["prominence"], [1.381, 1.598, 1.017, 0.826, 0.917], atol=1e-3
    )
    np.testing.assert_allclose(
        res["relation"], [-0.336, 1.274, -0.420, -0.391, -0.126], atol=1e-3
    )
    assert res["theta"] == pytest.approx(0.115, abs=1e-3)
    assert res["roles"] == ["Efeito", "Causa", "Efeito", "Efeito", "Efeito"]

    # Economia de julgamentos: 2^2 + (2*1 + 3*2) = 12 vs 5*4 = 20
    assert res["judgments"]["needed"] == 12
    assert res["judgments"]["classic_equivalent"] == 20
    assert res["judgments"]["ratio"] == pytest.approx(0.6, abs=1e-6)
    assert res["depth"] == 2
    assert res["warnings"] == []


def test_hierarchical_critical_factors_mu() -> None:
    """μ filtra fatores por proeminência (R+C), distinto de θ."""
    res = solve_hierarchical(
        subsystems=SUBSYSTEMS_5X5,
        X_sup=X_SUP_5X5,
        epsilon=1e-5,
        mu=1.0,
    )
    crit_names = [item["factor"] for item in res["critical_factors"]]
    assert crit_names == ["f1", "f2", "f3"]


def test_hierarchical_multiple_rules_horizontal() -> None:
    """Def. 7 (Du & Li): T = Σ w_h * T_h com H >= 1 regras."""
    rule1 = {"weight": 0.6, "X_sup": [[3, 4], [1, 2]], "subsystems": SUBSYSTEMS_5X5}
    rule2 = {"weight": 0.4, "X_sup": [[2, 1], [3, 2]], "subsystems": SUBSYSTEMS_5X5}

    r1_only = solve_hierarchical(subsystems=SUBSYSTEMS_5X5, X_sup=rule1["X_sup"], epsilon=1e-5)
    r2_only = solve_hierarchical(subsystems=SUBSYSTEMS_5X5, X_sup=rule2["X_sup"], epsilon=1e-5)
    combined = solve_hierarchical(rules=[rule1, rule2], epsilon=1e-5)

    expected_T = 0.6 * np.array(r1_only["T"]) + 0.4 * np.array(r2_only["T"])
    np.testing.assert_allclose(combined["T"], expected_T, atol=1e-6)
    assert combined["judgments"]["needed"] == 24


def test_hierarchical_multiple_rules_reordered_factors() -> None:
    """Regras com ordens distintas de fatores são alinhadas (Du & Li, pp. 9 e 14)."""
    rule1 = {"weight": 0.6, "X_sup": [[3, 4], [1, 2]], "subsystems": SUBSYSTEMS_5X5}
    rule2_reordered = {
        "weight": 0.4,
        "X_sup": [[2, 1], [3, 2]],
        "subsystems": [
            {"name": "G2", "factors": ["f3", "f4", "f5"], "X": [[0, 2, 0], [0, 0, 1], [3, 0, 0]]},
            {"name": "G1", "factors": ["f1", "f2"], "X": [[0, 0], [2, 0]]},
        ],
    }

    r1_only = solve_hierarchical(subsystems=SUBSYSTEMS_5X5, X_sup=rule1["X_sup"], epsilon=1e-5)
    r2_only = solve_hierarchical(
        subsystems=rule2_reordered["subsystems"], X_sup=rule2_reordered["X_sup"], epsilon=1e-5
    )
    combined = solve_hierarchical(rules=[rule1, rule2_reordered], epsilon=1e-5)

    assert combined["factors"] == ["f1", "f2", "f3", "f4", "f5"]
    perm2 = [r2_only["factors"].index(f) for f in combined["factors"]]
    t2_aligned = np.array(r2_only["T"])[np.ix_(perm2, perm2)]
    expected_T = 0.6 * np.array(r1_only["T"]) + 0.4 * t2_aligned
    np.testing.assert_allclose(combined["T"], expected_T, atol=1e-6)


def test_hierarchical_multilevel_recursive() -> None:
    """Suporte recursivo L >= 3 conforme Algoritmo 2 de Du & Li (2021, Seção 4.4)."""
    tree_subsystems = [
        {
            "name": "Macro A",
            "X_sup": [[2, 3], [1, 2]],
            "subsystems": [
                {"name": "A1", "factors": ["a1", "a2"], "X": [[0, 2], [1, 0]]},
                {"name": "A2", "factors": ["a3", "a4"], "X": [[0, 1], [3, 0]]},
            ],
        },
        {
            "name": "Macro B",
            "factors": ["b1", "b2"],
            "X": [[0, 3], [1, 0]],
        },
    ]
    res = solve_hierarchical(subsystems=tree_subsystems, X_sup=[[3, 2], [1, 2]], epsilon=1e-5)

    assert res["factors"] == ["a1", "a2", "a3", "a4", "b1", "b2"]
    assert res["depth"] == 3
    assert len(res["T"]) == 6
    assert res["warnings"] == []


def test_hierarchical_validations() -> None:
    # Subsistema totalmente zero -> δ_q indefinido
    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            subsystems=[
                {"name": "F1", "factors": ["f1", "f2"], "X": [[0, 0], [0, 0]]},
                {"name": "F2", "factors": ["f3", "f4"], "X": [[0, 1], [2, 0]]},
            ],
            X_sup=[[2, 1], [1, 2]],
        )
    assert exc.value.code == "MATRIX_ALL_ZERO"

    # Dimensão incompatível de X_sup
    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            subsystems=SUBSYSTEMS_5X5,
            X_sup=[[3, 4, 1], [1, 2, 0], [0, 1, 2]],
        )
    assert exc.value.code == "NON_SQUARE_MATRIX"

    # Rótulos duplicados entre subsistemas
    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            subsystems=[
                {"name": "F1", "factors": ["f1", "f2"], "X": [[0, 2], [1, 0]]},
                {"name": "F2", "factors": ["f2", "f3"], "X": [[0, 1], [2, 0]]},
            ],
            X_sup=[[2, 1], [1, 2]],
        )
    assert exc.value.code == "DUPLICATE_FACTORS"
