"""Núcleo matemático puro (NumPy) para o DEMATEL hierárquico / IDR (Du & Li, 2021)."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from app.core.dematel_classic import (
    MAX_FACTORS,
    math_is_close,
    normalize_and_solve_total_relation,
    summarize_total_relation,
    validate_factor_labels,
    validate_square_matrix,
)
from app.core.exceptions import DematelCoreError


def _natural_sort_key(label: str) -> tuple[tuple[int, int | str], ...]:
    """Chave de ordenação natural para ordenar f1..f25 em ordem crescente numérica."""
    parts = re.split(r"(\d+)", label.strip())
    key: list[tuple[int, int | str]] = []
    for part in parts:
        if not part:
            continue
        if part.isdigit():
            key.append((0, int(part)))
        else:
            key.append((1, part.casefold()))
    key.append((1, label))
    return tuple(key)


@dataclass
class _NodeSolution:
    factors: list[str]
    subsystem_by_factor: list[str]
    effective_matrix: np.ndarray
    z: np.ndarray
    t_matrix: np.ndarray
    x_norm: np.ndarray
    s: float
    spectral_radius: float
    deltas: dict[str, float]
    z_by_subsystem: dict[str, list[float]]
    judgments_needed: int
    depth: int


def _solve_subsystem_node(
    node: Mapping[str, Any],
    *,
    scale_max: float,
    epsilon: float,
    field_prefix: str,
) -> _NodeSolution:
    name = str(node.get("name", "")).strip()
    if not name:
        raise DematelCoreError(
            code="EMPTY_SUBSYSTEM_NAME",
            message="Todo subsistema deve possuir um nome não vazio.",
            field=f"{field_prefix}.name",
        )

    nested = node.get("subsystems")
    if nested is not None:
        return _solve_composite_node(
            name=name,
            subsystems=nested,
            x_sup=node.get("X_sup"),
            scale_max=scale_max,
            epsilon=epsilon,
            field_prefix=field_prefix,
        )

    raw_factors = node.get("factors")
    raw_x = node.get("X")
    if raw_factors is None or raw_x is None:
        raise DematelCoreError(
            code="INVALID_SUBSYSTEM",
            message=(
                f"O subsistema '{name}' deve informar 'factors' e 'X' "
                "(ou 'subsystems' e 'X_sup' para múltiplos níveis)."
            ),
            field=field_prefix,
        )

    factors = validate_factor_labels(raw_factors, field=f"{field_prefix}.factors")
    n_q = len(factors)
    x_mat = validate_square_matrix(
        raw_x,
        n_q,
        scale_max=scale_max,
        require_zero_diagonal=True,
        field=f"{field_prefix}.X",
    )

    x_norm, s, t_mat, spectral_radius = normalize_and_solve_total_relation(
        x_mat, epsilon=epsilon, field=f"{field_prefix}.X"
    )
    r_vec = t_mat.sum(axis=1)
    c_vec = t_mat.sum(axis=0)
    z_vec = r_vec + c_vec

    return _NodeSolution(
        factors=factors,
        subsystem_by_factor=[name] * n_q,
        effective_matrix=x_mat,
        z=z_vec,
        t_matrix=t_mat,
        x_norm=x_norm,
        s=s,
        spectral_radius=spectral_radius,
        deltas={},
        z_by_subsystem={name: z_vec.tolist()},
        judgments_needed=n_q * (n_q - 1),
        depth=1,
    )


def _solve_composite_node(
    *,
    name: str,
    subsystems: Sequence[Mapping[str, Any]],
    x_sup: Sequence[Sequence[float]] | np.ndarray | None,
    scale_max: float,
    epsilon: float,
    field_prefix: str,
) -> _NodeSolution:
    p = len(subsystems)
    if p < 2:
        raise DematelCoreError(
            code="INVALID_SUBSYSTEM_COUNT",
            message=(
                f"O nível '{name}' deve conter pelo menos 2 subsistemas (recebido: {p})."
            ),
            field=f"{field_prefix}.subsystems",
        )

    if x_sup is None:
        raise DematelCoreError(
            code="MISSING_X_SUP",
            message=f"Informe a matriz superior X_sup ({p}×{p}) para '{name}'.",
            field=f"{field_prefix}.X_sup",
        )

    x_sup_arr = validate_square_matrix(
        x_sup,
        p,
        scale_max=scale_max,
        require_zero_diagonal=False,
        field=f"{field_prefix}.X_sup",
    )

    child_names: list[str] = []
    seen_names: set[str] = set()
    children: list[_NodeSolution] = []
    for q_idx, sub in enumerate(subsystems):
        child = _solve_subsystem_node(
            sub,
            scale_max=scale_max,
            epsilon=epsilon,
            field_prefix=f"{field_prefix}.subsystems[{q_idx}]",
        )
        c_name = str(sub.get("name", "")).strip()
        if c_name in seen_names:
            raise DematelCoreError(
                code="DUPLICATE_SUBSYSTEM_NAME",
                message=f"Nome de subsistema duplicado: '{c_name}'.",
                field=f"{field_prefix}.subsystems[{q_idx}].name",
            )
        seen_names.add(c_name)
        child_names.append(c_name)
        children.append(child)

    all_factors: list[str] = []
    subsystem_by_factor: list[str] = []
    deltas: dict[str, float] = {}
    z_by_subsystem: dict[str, list[float]] = {}
    for child in children:
        all_factors.extend(child.factors)
        subsystem_by_factor.extend(child.subsystem_by_factor)
        deltas.update(child.deltas)
        z_by_subsystem.update(child.z_by_subsystem)

    validate_factor_labels(all_factors, field=f"{field_prefix}.factors")
    n_total = len(all_factors)
    if n_total > MAX_FACTORS:
        raise DematelCoreError(
            code="INVALID_FACTOR_COUNT",
            message=(
                f"O total de fatores ({n_total}) excede o limite de {MAX_FACTORS}."
            ),
            field=f"{field_prefix}.subsystems",
        )

    # Monta a super matriz IDR N_total x N_total por blocos
    super_matrix = np.zeros((n_total, n_total), dtype=np.float64)
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for child in children:
        size = len(child.factors)
        offsets.append((cursor, cursor + size))
        cursor += size

    for q_idx, child_q in enumerate(children):
        r0, r1 = offsets[q_idx]
        sum_xq = float(np.sum(child_q.effective_matrix))
        if sum_xq <= 0.0:
            raise DematelCoreError(
                code="MATRIX_ALL_ZERO",
                message=(
                    f"A matriz interna do subsistema '{child_names[q_idx]}' tem soma zero; "
                    "δ_q é indefinido."
                ),
                field=f"{field_prefix}.subsystems[{q_idx}].X",
            )

        delta_q = float(x_sup_arr[q_idx, q_idx]) / sum_xq
        deltas[child_names[q_idx]] = delta_q
        super_matrix[r0:r1, r0:r1] = delta_q * child_q.effective_matrix

        sum_zq = float(np.sum(child_q.z))
        for qp_idx, child_qp in enumerate(children):
            if q_idx == qp_idx:
                continue
            c0, c1 = offsets[qp_idx]
            sum_zqp = float(np.sum(child_qp.z))
            denom = sum_zq * sum_zqp
            if denom <= 0.0:
                raise DematelCoreError(
                    code="ZERO_INTERNAL_PROMINENCE",
                    message=(
                        f"Proeminência interna nula entre '{child_names[q_idx]}' e "
                        f"'{child_names[qp_idx]}'."
                    ),
                    field=f"{field_prefix}.X_sup",
                )
            block = (np.outer(child_q.z, child_qp.z) / denom) * float(
                x_sup_arr[q_idx, qp_idx]
            )
            super_matrix[r0:r1, c0:c1] = block

    x_norm, s, t_mat, spectral_radius = normalize_and_solve_total_relation(
        super_matrix, epsilon=epsilon, field=f"{field_prefix}.super_matrix"
    )
    z_self = t_mat.sum(axis=1) + t_mat.sum(axis=0)
    judgments_needed = p * p + sum(child.judgments_needed for child in children)
    depth = 1 + max(child.depth for child in children)

    return _NodeSolution(
        factors=all_factors,
        subsystem_by_factor=subsystem_by_factor,
        effective_matrix=super_matrix,
        z=z_self,
        t_matrix=t_mat,
        x_norm=x_norm,
        s=s,
        spectral_radius=spectral_radius,
        deltas=deltas,
        z_by_subsystem=z_by_subsystem,
        judgments_needed=judgments_needed,
        depth=depth,
    )


def solve_hierarchical(
    *,
    subsystems: Sequence[Mapping[str, Any]] | None = None,
    X_sup: Sequence[Sequence[float]] | np.ndarray | None = None,
    rules: Sequence[Mapping[str, Any]] | None = None,
    scale_max: float = 4.0,
    epsilon: float = 1e-5,
    mu: float | None = None,
    theta_mode: str = "mean",
    theta_value: float | None = None,
) -> dict[str, Any]:
    """Executa o DEMATEL hierárquico (super matriz IDR, múltiplas regras e L>=2 níveis)."""
    if scale_max <= 0.0 or not np.isfinite(scale_max):
        raise DematelCoreError(
            code="INVALID_SCALE",
            message="O valor máximo da escala deve ser positivo.",
            field="scale_max",
        )

    if mu is not None and not np.isfinite(mu):
        raise DematelCoreError(
            code="INVALID_MU",
            message="O limiar μ de fatores críticos deve ser um número finito.",
            field="mu",
        )

    if rules is not None and len(rules) > 0:
        normalized_rules = list(rules)
    elif subsystems is not None and X_sup is not None:
        normalized_rules = [{"weight": 1.0, "X_sup": X_sup, "subsystems": subsystems}]
    else:
        raise DematelCoreError(
            code="MISSING_HIERARCHICAL_INPUT",
            message="Informe 'subsystems' e 'X_sup', ou uma lista não vazia em 'rules'.",
            field="subsystems",
        )

    weights_arr = np.asarray([float(r.get("weight", 0.0)) for r in normalized_rules], dtype=float)
    if not np.all(np.isfinite(weights_arr)) or np.any(weights_arr < 0.0):
        raise DematelCoreError(
            code="INVALID_RULE_WEIGHTS",
            message="Os pesos das regras de influência devem ser finitos e não negativos.",
            field="rules",
        )
    if not math_is_close(float(weights_arr.sum()), 1.0, tol=1e-6):
        raise DematelCoreError(
            code="INVALID_RULE_WEIGHTS",
            message=(
                f"Os pesos das regras devem somar 1,0 (soma atual: {weights_arr.sum():.6f})."
            ),
            field="rules",
        )

    rule_solutions: list[_NodeSolution] = []
    for idx, rule in enumerate(normalized_rules):
        r_subs = rule.get("subsystems")
        r_xsup = rule.get("X_sup")
        if r_subs is None or r_xsup is None:
            raise DematelCoreError(
                code="INVALID_RULE",
                message=f"A regra {idx + 1} deve conter 'subsystems' e 'X_sup'.",
                field=f"rules[{idx}]",
            )
        sol = _solve_composite_node(
            name="Sistema",
            subsystems=r_subs,
            x_sup=r_xsup,
            scale_max=scale_max,
            epsilon=epsilon,
            field_prefix=f"rules[{idx}]" if rules else "root",
        )
        rule_solutions.append(sol)

    ref_factors = rule_solutions[0].factors
    ref_set = set(ref_factors)
    for idx, sol in enumerate(rule_solutions[1:], start=1):
        sol_set = set(sol.factors)
        if sol_set != ref_set or len(sol.factors) != len(ref_factors):
            missing = sorted(ref_set - sol_set, key=_natural_sort_key)
            extra = sorted(sol_set - ref_set, key=_natural_sort_key)
            raise DematelCoreError(
                code="INCONSISTENT_RULE_FACTORS",
                message=(
                    f"A regra {idx + 1} deve possuir exatamente o mesmo conjunto de fatores "
                    f"da primeira regra (faltando: {missing or 'nenhum'}; "
                    f"extras: {extra or 'nenhum'})."
                ),
                field=f"rules[{idx}].subsystems",
            )

    if len(rule_solutions) == 1:
        canonical_factors = list(ref_factors)
    else:
        canonical_factors = sorted(ref_factors, key=_natural_sort_key)

    n_total = len(canonical_factors)
    t_combined = np.zeros((n_total, n_total), dtype=np.float64)
    aligned_t_by_rule: list[np.ndarray] = []
    for w_h, sol in zip(weights_arr, rule_solutions, strict=True):
        index_map = {factor: pos for pos, factor in enumerate(sol.factors)}
        perm = [index_map[factor] for factor in canonical_factors]
        t_aligned = sol.t_matrix[np.ix_(perm, perm)]
        aligned_t_by_rule.append(t_aligned)
        t_combined += float(w_h) * t_aligned

    summary = summarize_total_relation(
        t_combined, theta_mode=theta_mode, theta_value=theta_value
    )

    classic_equivalent = n_total * (n_total - 1)
    needed_judgments = sum(sol.judgments_needed for sol in rule_solutions)
    max_depth = max(sol.depth for sol in rule_solutions)

    warnings: list[str] = []

    primary = rule_solutions[0]
    primary_sub_map = dict(zip(primary.factors, primary.subsystem_by_factor, strict=True))
    canonical_subsystems = [primary_sub_map[factor] for factor in canonical_factors]

    critical_factors: list[dict[str, Any]] | None = None
    if mu is not None:
        critical_factors = [
            {
                "index": idx,
                "factor": factor,
                "subsystem": sub_name,
                "prominence": float(prom),
            }
            for idx, (factor, sub_name, prom) in enumerate(
                zip(
                    canonical_factors,
                    canonical_subsystems,
                    summary["prominence"],
                    strict=True,
                )
            )
            if prom >= float(mu) - 1e-12
        ]

    result: dict[str, Any] = {
        "factors": canonical_factors,
        "subsystem_by_factor": canonical_subsystems,
        "deltas": primary.deltas,
        "z_by_subsystem": primary.z_by_subsystem,
        "super_matrix": primary.effective_matrix.tolist(),
        "X": primary.x_norm.tolist(),
        "s": primary.s,
        "normalization_factor": primary.s,
        "spectral_radius": primary.spectral_radius,
        "epsilon": float(epsilon),
        **summary,
        "mu": float(mu) if mu is not None else None,
        "critical_factors": critical_factors,
        "depth": max_depth,
        "warnings": warnings,
        "judgments": {
            "needed": needed_judgments,
            "classic_equivalent": classic_equivalent,
            "ratio": float(needed_judgments / classic_equivalent),
        },
    }

    if len(rule_solutions) > 1:
        result["rules_summary"] = [
            {
                "rule_index": idx,
                "weight": float(w_h),
                "factors": sol.factors,
                "deltas": sol.deltas,
                "super_matrix": sol.effective_matrix.tolist(),
                "T": t_aligned.tolist(),
            }
            for idx, (w_h, sol, t_aligned) in enumerate(
                zip(weights_arr, rule_solutions, aligned_t_by_rule, strict=True)
            )
        ]

    return result
