"""Núcleo matemático puro (NumPy) para o método DEMATEL clássico (Si et al., 2018)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from app.core.exceptions import DematelCoreError

MAX_FACTORS = 100
MIN_FACTORS = 2


def validate_factor_labels(factors: Sequence[str], field: str = "factors") -> list[str]:
    """Valida quantidade, não vacuidade e unicidade dos rótulos de fatores."""
    n = len(factors)
    if n < MIN_FACTORS or n > MAX_FACTORS:
        raise DematelCoreError(
            code="INVALID_FACTOR_COUNT",
            message=(
                f"A quantidade de fatores deve estar entre {MIN_FACTORS} e {MAX_FACTORS} "
                f"(recebido: {n})."
            ),
            field=field,
        )

    cleaned: list[str] = []
    seen: set[str] = set()
    for idx, raw in enumerate(factors):
        label = str(raw).strip()
        if not label:
            raise DematelCoreError(
                code="EMPTY_FACTOR_LABEL",
                message=f"O fator na posição {idx + 1} está vazio.",
                field=field,
            )
        if label in seen:
            raise DematelCoreError(
                code="DUPLICATE_FACTORS",
                message=f"Rótulo de fator duplicado: '{label}'.",
                field=field,
            )
        seen.add(label)
        cleaned.append(label)
    return cleaned


def validate_square_matrix(
    matrix: Sequence[Sequence[float]] | np.ndarray,
    expected_n: int,
    *,
    scale_max: float | None = 4.0,
    require_zero_diagonal: bool = True,
    field: str = "matrices",
) -> np.ndarray:
    """Valida formato quadrado, finitude, diagonal nula e faixa de valores."""
    if len(matrix) != expected_n:
        raise DematelCoreError(
            code="NON_SQUARE_MATRIX",
            message=(
                f"A matriz deve ter {expected_n} linhas (recebido: {len(matrix)})."
            ),
            field=field,
        )

    for r_idx, row in enumerate(matrix):
        if len(row) != expected_n:
            raise DematelCoreError(
                code="NON_SQUARE_MATRIX",
                message=(
                    f"A linha {r_idx + 1} da matriz deve ter {expected_n} colunas "
                    f"(recebido: {len(row)})."
                ),
                field=field,
            )

    try:
        arr = np.asarray(matrix, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise DematelCoreError(
            code="INVALID_NUMBER",
            message="A matriz contém valores não numéricos.",
            field=field,
        ) from exc

    if arr.shape != (expected_n, expected_n):
        raise DematelCoreError(
            code="NON_SQUARE_MATRIX",
            message="A matriz deve ser quadrada.",
            field=field,
        )

    if not np.all(np.isfinite(arr)):
        raise DematelCoreError(
            code="INVALID_NUMBER",
            message="A matriz contém valores NaN ou infinitos.",
            field=field,
        )

    if np.any(arr < 0.0) or (scale_max is not None and np.any(arr > scale_max)):
        limit_msg = f"entre 0 e {scale_max:g}" if scale_max is not None else ">= 0"
        raise DematelCoreError(
            code="OUT_OF_SCALE",
            message=f"Todas as notas da matriz devem estar {limit_msg}.",
            field=field,
        )

    if require_zero_diagonal and np.any(np.abs(np.diag(arr)) > 1e-9):
        raise DematelCoreError(
            code="NON_ZERO_DIAGONAL",
            message="A diagonal principal da matriz de influência direta deve ser zero.",
            field=field,
        )

    return arr


def aggregate_expert_matrices(
    matrices: Sequence[Sequence[Sequence[float]] | np.ndarray],
    n: int,
    *,
    expert_weights: Sequence[float] | None = None,
    scale_max: float = 4.0,
) -> np.ndarray:
    """Agrega matrizes de múltiplos especialistas por média simples ou ponderada."""
    if not matrices:
        raise DematelCoreError(
            code="EMPTY_MATRICES",
            message="Informe ao menos uma matriz de influência direta.",
            field="matrices",
        )

    parsed = [
        validate_square_matrix(
            mat,
            n,
            scale_max=scale_max,
            require_zero_diagonal=True,
            field=f"matrices[{idx}]",
        )
        for idx, mat in enumerate(matrices)
    ]

    if expert_weights is None:
        return np.mean(np.stack(parsed, axis=0), axis=0)

    if len(expert_weights) != len(parsed):
        raise DematelCoreError(
            code="INVALID_EXPERT_WEIGHTS",
            message=(
                "A quantidade de pesos deve ser igual à quantidade de matrizes "
                f"({len(parsed)})."
            ),
            field="expert_weights",
        )

    weights_arr = np.asarray(expert_weights, dtype=np.float64)
    if not np.all(np.isfinite(weights_arr)) or np.any(weights_arr < 0.0):
        raise DematelCoreError(
            code="INVALID_EXPERT_WEIGHTS",
            message="Os pesos dos especialistas devem ser números não negativos.",
            field="expert_weights",
        )

    if not math_is_close(float(weights_arr.sum()), 1.0, tol=1e-6):
        raise DematelCoreError(
            code="INVALID_EXPERT_WEIGHTS",
            message=(
                f"Os pesos dos especialistas devem somar 1,0 (soma atual: {weights_arr.sum():.6f})."
            ),
            field="expert_weights",
        )

    stacked = np.stack(parsed, axis=0)
    return np.tensordot(weights_arr, stacked, axes=(0, 0))


def math_is_close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(a - b) <= tol


def normalize_and_solve_total_relation(
    z_matrix: np.ndarray,
    *,
    epsilon: float = 0.0,
    field: str = "matrices",
) -> tuple[np.ndarray, float, np.ndarray, float]:
    """Passos 2–3: normalização (Du & Li Def. 2 / Si et al. Eq. 2–3) e T = X(I-X)^-1."""
    if epsilon < 0.0 or not np.isfinite(epsilon):
        raise DematelCoreError(
            code="INVALID_EPSILON",
            message="O parâmetro epsilon deve ser finito e não negativo.",
            field="epsilon",
        )

    row_sums = z_matrix.sum(axis=1)
    col_sums = z_matrix.sum(axis=0)
    max_row_sum = float(np.max(row_sums))
    max_column_sum = float(np.max(col_sums))
    if max(max_row_sum, max_column_sum) <= 0.0:
        raise DematelCoreError(
            code="MATRIX_ALL_ZERO",
            message=(
                "A matriz agregada Z é totalmente nula (fator de normalização = 0); "
                "não há influência para analisar."
            ),
            field=field,
        )

    normalization_factor = max(max_row_sum, epsilon + max_column_sum)
    x_matrix = z_matrix / normalization_factor

    eigvals = np.linalg.eigvals(x_matrix)
    spectral_radius = float(np.max(np.abs(eigvals)))
    if spectral_radius >= 1.0 - 1e-12:
        raise DematelCoreError(
            code="SPECTRAL_RADIUS_EXCEEDED",
            message=(
                f"A matriz normalizada X não converge: raio espectral ρ(X) = {spectral_radius:.6f} "
                "≥ 1. A série X + X² + ... não converge; revise as notas ou use epsilon > 0."
            ),
            field=field,
        )

    n = x_matrix.shape[0]
    identity = np.eye(n, dtype=np.float64)
    # T = X (I - X)^-1  <=>  (I - X)^T T^T = X^T
    try:
        t_matrix = np.linalg.solve((identity - x_matrix).T, x_matrix.T).T
    except np.linalg.LinAlgError as exc:
        raise DematelCoreError(
            code="SINGULAR_MATRIX",
            message="Não foi possível resolver (I - X) para obter a matriz de influência total T.",
            field=field,
        ) from exc

    return x_matrix, normalization_factor, t_matrix, spectral_radius


def compute_theta(
    t_matrix: np.ndarray,
    theta_mode: str = "mean",
    theta_value: float | None = None,
) -> float:
    """Calcula o limiar θ de filtragem de setas do IRM."""
    if theta_mode == "mean":
        return float(np.mean(t_matrix))
    if theta_mode == "mean_std":
        return float(np.mean(t_matrix) + np.std(t_matrix))
    if theta_mode == "manual":
        if theta_value is None or not np.isfinite(theta_value):
            raise DematelCoreError(
                code="INVALID_THETA",
                message="Informe um valor numérico finito para θ no modo manual.",
                field="theta.value",
            )
        return float(theta_value)
    raise DematelCoreError(
        code="INVALID_THETA_MODE",
        message=f"Modo de θ inválido: '{theta_mode}'. Use 'mean', 'mean_std' ou 'manual'.",
        field="theta.mode",
    )


def summarize_total_relation(
    t_matrix: np.ndarray,
    *,
    theta_mode: str = "mean",
    theta_value: float | None = None,
) -> dict[str, Any]:
    """Executa Passo 4, quadrantes, pesos (Eq. 9) e setas do IRM sobre T."""
    r_vec = t_matrix.sum(axis=1)
    c_vec = t_matrix.sum(axis=0)
    prominence = r_vec + c_vec
    relation = r_vec - c_vec

    roles: list[str] = []
    for rel in relation:
        if rel > 1e-12:
            roles.append("Causa")
        elif rel < -1e-12:
            roles.append("Efeito")
        else:
            roles.append("Neutro")

    mean_prominence = float(np.mean(prominence))
    quadrants: list[str] = []
    for prom, rel in zip(prominence, relation, strict=True):
        high_prom = prom >= mean_prominence - 1e-12
        is_cause = rel > 1e-12
        if high_prom and is_cause:
            quadrants.append("Central")
        elif not high_prom and is_cause:
            quadrants.append("Motriz")
        elif not high_prom and not is_cause:
            quadrants.append("Independente")
        else:
            quadrants.append("De impacto")

    prom_sum = float(np.sum(prominence))
    if prom_sum > 0.0:
        weights = (prominence / prom_sum).tolist()
    else:
        n = len(prominence)
        weights = [1.0 / n] * n

    theta = compute_theta(t_matrix, theta_mode=theta_mode, theta_value=theta_value)

    n = t_matrix.shape[0]
    arrows: list[dict[str, Any]] = []
    for i in range(n):
        for j in range(n):
            val = float(t_matrix[i, j])
            if val > theta:
                arrows.append({"i": i, "j": j, "t": val})
    arrows.sort(key=lambda item: (-item["t"], item["i"], item["j"]))

    return {
        "T": t_matrix.tolist(),
        "R": r_vec.tolist(),
        "C": c_vec.tolist(),
        "prominence": prominence.tolist(),
        "relation": relation.tolist(),
        "roles": roles,
        "mean_prominence": mean_prominence,
        "quadrants": quadrants,
        "weights": weights,
        "theta": theta,
        "theta_mode": theta_mode,
        "arrows": arrows,
    }


def build_paths_series(x_matrix: np.ndarray, t_matrix: np.ndarray) -> list[dict[str, Any]]:
    """Calcula a decomposição direta × indireta (X, X², X³, X⁴ até T) para pares relevantes."""
    n = x_matrix.shape[0]
    x2 = x_matrix @ x_matrix
    x3 = x2 @ x_matrix
    x4 = x3 @ x_matrix
    cum4 = x_matrix + x2 + x3 + x4

    if n <= 10:
        pairs = [(i, j) for i in range(n) for j in range(n) if i != j]
    else:
        candidates = [
            (float(t_matrix[i, j]), i, j)
            for i in range(n)
            for j in range(n)
            if i != j
        ]
        candidates.sort(key=lambda item: -item[0])
        pairs = [(i, j) for _, i, j in candidates[:20]]

    series: list[dict[str, Any]] = []
    for i, j in pairs:
        direct = float(x_matrix[i, j])
        total = float(t_matrix[i, j])
        series.append(
            {
                "i": i,
                "j": j,
                "direct": direct,
                "x2": float(x2[i, j]),
                "x3": float(x3[i, j]),
                "x4": float(x4[i, j]),
                "cumulative_4": float(cum4[i, j]),
                "total": total,
                "ratio": float(total / direct) if direct > 1e-12 else None,
            }
        )
    return series


def solve_classic(
    *,
    factors: Sequence[str],
    matrices: Sequence[Sequence[Sequence[float]] | np.ndarray],
    expert_weights: Sequence[float] | None = None,
    scale_max: float = 4.0,
    epsilon: float = 0.0,
    theta_mode: str = "mean",
    theta_value: float | None = None,
    include_paths_series: bool = True,
) -> dict[str, Any]:
    """Executa o método DEMATEL clássico completo (Si et al., 2018)."""
    if scale_max <= 0.0 or not np.isfinite(scale_max):
        raise DematelCoreError(
            code="INVALID_SCALE",
            message="O valor máximo da escala deve ser positivo.",
            field="scale_max",
        )

    cleaned_factors = validate_factor_labels(factors, field="factors")
    n = len(cleaned_factors)

    z_matrix = aggregate_expert_matrices(
        matrices,
        n,
        expert_weights=expert_weights,
        scale_max=scale_max,
    )
    x_matrix, normalization_factor, t_matrix, spectral_radius = (
        normalize_and_solve_total_relation(z_matrix, epsilon=epsilon)
    )
    summary = summarize_total_relation(
        t_matrix, theta_mode=theta_mode, theta_value=theta_value
    )

    result: dict[str, Any] = {
        "factors": cleaned_factors,
        "Z": z_matrix.tolist(),
        "X": x_matrix.tolist(),
        "s": normalization_factor,
        "normalization_factor": normalization_factor,
        "spectral_radius": spectral_radius,
        "epsilon": float(epsilon),
        **summary,
        "judgments": {
            "needed": n * (n - 1),
            "classic_equivalent": n * (n - 1),
            "ratio": 1.0,
        },
    }
    if include_paths_series:
        result["paths_series"] = build_paths_series(x_matrix, t_matrix)
    return result
