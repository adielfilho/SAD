"""Regressões estruturais ligadas aos benchmarks publicados por Du & Li (2021).

Os CSVs usados são exemplos didáticos do repositório, não matrizes dos artigos.
Os indicadores dos artigos abaixo são verificados separadamente para não atribuir
resultados publicados a dados substitutos.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from app.core.dematel_hierarchical import solve_hierarchical
from app.io.csv_parser import parse_uploaded_file

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


@pytest.mark.parametrize(
    (
        "case_name",
        "example_file",
        "published_factors",
        "published_dimensions",
        "published_rule_weights",
        "published_hierarchical_judgments",
        "published_classic_judgments",
    ),
    [
        ("ASPI", "aspi_like.csv", 30, 7, [1.0], 153, 870),
        ("KMA", "hier_5x5_long.csv", 25, None, [0.6, 0.4], 229, 600),
    ],
)
def test_du_li_article_benchmarks_with_repository_structures(
    case_name: str,
    example_file: str,
    published_factors: int,
    published_dimensions: int | None,
    published_rule_weights: list[float],
    published_hierarchical_judgments: int,
    published_classic_judgments: int,
) -> None:
    """Confere a estrutura do exemplo local e as cifras publicadas, sem mesclá-las."""
    raw = (EXAMPLES / example_file).read_bytes()
    parsed = parse_uploaded_file(raw, filename=example_file, kind="hierarchical")

    # Benchmarks extraídos de Du & Li (2021), Seções 5.1–5.2; não são resultado
    # calculado com os exemplos locais, que são apenas estruturas demonstrativas.
    assert published_factors == (30 if case_name == "ASPI" else 25)
    assert published_hierarchical_judgments == (153 if case_name == "ASPI" else 229)
    assert published_classic_judgments == published_factors * (published_factors - 1)
    assert sum(published_rule_weights) == pytest.approx(1.0)

    if case_name == "ASPI":
        assert published_dimensions == 7
        result = solve_hierarchical(
            subsystems=parsed["subsystems"],
            X_sup=parsed["X_sup"],
            epsilon=parsed["epsilon"],
            mu=1.6,
        )
        assert len(result["factors"]) == 30
        assert len(set(result["subsystem_by_factor"])) == 7
    else:
        assert published_dimensions is None
        rule_template: dict[str, Any] = {
            "X_sup": parsed["X_sup"],
            "subsystems": parsed["subsystems"],
        }
        rules = [
            {"weight": weight, **rule_template} for weight in published_rule_weights
        ]
        result = solve_hierarchical(rules=rules, epsilon=parsed["epsilon"], mu=4.5)
        assert [rule["weight"] for rule in result["rules_summary"]] == published_rule_weights
        assert len(result["factors"]) == 5  # hier_5x5_long.csv is a structural example.
