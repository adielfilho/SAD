"""Exportação de resultados DEMATEL em CSV (UTF-8 com BOM, separador ';')."""

from __future__ import annotations

import csv
import io
from typing import Any


def _fmt(val: float, *, decimal_comma: bool) -> str:
    formatted = f"{val:.6f}"
    return formatted.replace(".", ",") if decimal_comma else formatted


def export_result_to_csv(
    result: dict[str, Any], *, kind: str = "classic", decimal_comma: bool = False
) -> bytes:
    """Serializa o resultado do DEMATEL em bytes UTF-8 com BOM e separador ';'."""
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";", lineterminator="\n")

    factors: list[str] = result.get("factors", [])
    subsystems: list[str] | None = result.get("subsystem_by_factor")
    r_vals: list[float] = result.get("R", [])
    c_vals: list[float] = result.get("C", [])
    prominence: list[float] = result.get("prominence", [])
    relation: list[float] = result.get("relation", [])
    roles: list[str] = result.get("roles", [])
    quadrants: list[str] = result.get("quadrants", [])
    weights: list[float] = result.get("weights", [])

    writer.writerow(["Modo", "Hierárquico (IDR)" if kind == "hierarchical" else "Clássico"])
    writer.writerow(["s", _fmt(float(result.get("s", 0.0)), decimal_comma=decimal_comma)])
    eps_str = _fmt(float(result.get("epsilon", 0.0)), decimal_comma=decimal_comma)
    writer.writerow(["epsilon", eps_str])
    writer.writerow(["theta", _fmt(float(result.get("theta", 0.0)), decimal_comma=decimal_comma)])
    if result.get("mu") is not None:
        writer.writerow(["mu", _fmt(float(result["mu"]), decimal_comma=decimal_comma)])
    writer.writerow([])

    header = ["Fator"]
    if subsystems:
        header.append("Subsistema")
    header.extend(
        [
            "R (Emite)",
            "C (Recebe)",
            "Proeminência (R+C)",
            "Relação (R-C)",
            "Papel",
            "Quadrante",
            "Peso (Eq. 9)",
        ]
    )
    writer.writerow(header)

    for idx, factor in enumerate(factors):
        row = [factor]
        if subsystems:
            row.append(subsystems[idx])
        row.extend(
            [
                _fmt(float(r_vals[idx]), decimal_comma=decimal_comma),
                _fmt(float(c_vals[idx]), decimal_comma=decimal_comma),
                _fmt(float(prominence[idx]), decimal_comma=decimal_comma),
                _fmt(float(relation[idx]), decimal_comma=decimal_comma),
                roles[idx],
                quadrants[idx],
                _fmt(float(weights[idx]), decimal_comma=decimal_comma),
            ]
        )
        writer.writerow(row)

    t_matrix: list[list[float]] = result.get("T", [])
    if t_matrix:
        writer.writerow([])
        writer.writerow(["Matriz de Influência Total (T)"])
        writer.writerow(["Fator", *factors])
        for idx, factor in enumerate(factors):
            writer.writerow(
                [factor, *[_fmt(float(v), decimal_comma=decimal_comma) for v in t_matrix[idx]]]
            )

    super_matrix: list[list[float]] | None = result.get("super_matrix")
    if super_matrix:
        writer.writerow([])
        writer.writerow(["Super Matriz IDR"])
        writer.writerow(["Fator", *factors])
        for idx, factor in enumerate(factors):
            writer.writerow(
                [
                    factor,
                    *[_fmt(float(v), decimal_comma=decimal_comma) for v in super_matrix[idx]],
                ]
            )

    return ("\ufeff" + buf.getvalue()).encode("utf-8")
