"""Testes complementares de casos de borda do núcleo matemático."""

from __future__ import annotations

import numpy as np
import pytest

from app.core.dematel_classic import solve_classic
from app.core.dematel_hierarchical import solve_hierarchical
from app.core.exceptions import DematelCoreError


def test_classic_edge_cases_and_n12() -> None:
    # N = 12 aciona o top-20 em build_paths_series
    rng = np.random.default_rng(7)
    mat = rng.integers(0, 4, size=(12, 12)).astype(float)
    np.fill_diagonal(mat, 0.0)
    res = solve_classic(factors=[f"F{i}" for i in range(12)], matrices=[mat.tolist()])
    assert len(res["paths_series"]) == 20

    # Escala inválida
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["A", "B"], matrices=[[[0, 1], [1, 0]]], scale_max=0)
    assert exc.value.code == "INVALID_SCALE"

    # Epsilon negativo
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["A", "B"], matrices=[[[0, 1], [0, 0]]], epsilon=-0.1)
    assert exc.value.code == "INVALID_EPSILON"

    # Modo theta inválido
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["A", "B"], matrices=[[[0, 1], [0, 0]]], theta_mode="invalid")
    assert exc.value.code == "INVALID_THETA_MODE"

    # Theta manual ausente
    with pytest.raises(DematelCoreError) as exc:
        solve_classic(factors=["A", "B"], matrices=[[[0, 1], [0, 0]]], theta_mode="manual")
    assert exc.value.code == "INVALID_THETA"

    # Quantidade de fatores < 2 e fator vazio
    with pytest.raises(DematelCoreError):
        solve_classic(factors=["A"], matrices=[[[0]]])
    with pytest.raises(DematelCoreError):
        solve_classic(factors=["A", "  "], matrices=[[[0, 1], [0, 0]]])

    # Lista de matrizes vazia e pesos com tamanho incorreto/negativo
    with pytest.raises(DematelCoreError):
        solve_classic(factors=["A", "B"], matrices=[])
    with pytest.raises(DematelCoreError):
        solve_classic(
            factors=["A", "B"],
            matrices=[[[0, 1], [0, 0]]],
            expert_weights=[0.5, 0.5],
        )
    with pytest.raises(DematelCoreError):
        solve_classic(
            factors=["A", "B"],
            matrices=[[[0, 1], [0, 0]]],
            expert_weights=[-1.0],
        )


def test_hierarchical_edge_cases() -> None:
    with pytest.raises(DematelCoreError):
        solve_hierarchical(subsystems=None, X_sup=None)

    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            subsystems=[{"name": "S1", "factors": ["a", "b"], "X": [[0, 1], [0, 0]]}],
            X_sup=[[1]],
        )
    assert exc.value.code == "INVALID_SUBSYSTEM_COUNT"

    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            subsystems=[
                {"name": "", "factors": ["a", "b"], "X": [[0, 1], [0, 0]]},
                {"name": "S2", "factors": ["c", "d"], "X": [[0, 1], [0, 0]]},
            ],
            X_sup=[[1, 1], [1, 1]],
        )
    assert exc.value.code == "EMPTY_SUBSYSTEM_NAME"

    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            subsystems=[
                {"name": "S1", "factors": ["a", "b"], "X": [[0, 1], [0, 0]]},
                {"name": "S1", "factors": ["c", "d"], "X": [[0, 1], [0, 0]]},
            ],
            X_sup=[[1, 1], [1, 1]],
        )
    assert exc.value.code == "DUPLICATE_SUBSYSTEM_NAME"

    with pytest.raises(DematelCoreError) as exc:
        solve_hierarchical(
            rules=[
                {
                    "weight": 0.5,
                    "X_sup": [[1, 1], [1, 1]],
                    "subsystems": [
                        {"name": "S1", "factors": ["a", "b"], "X": [[0, 1], [0, 0]]},
                        {"name": "S2", "factors": ["c", "d"], "X": [[0, 1], [0, 0]]},
                    ],
                },
                {
                    "weight": 0.5,
                    "X_sup": [[1, 1], [1, 1]],
                    "subsystems": [
                        {"name": "S1", "factors": ["a", "x"], "X": [[0, 1], [0, 0]]},
                        {"name": "S2", "factors": ["c", "d"], "X": [[0, 1], [0, 0]]},
                    ],
                },
            ]
        )
    assert exc.value.code == "INCONSISTENT_RULE_FACTORS"
