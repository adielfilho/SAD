"""Rotas da API para o método DEMATEL hierárquico (super matriz IDR)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.core.dematel_hierarchical import solve_hierarchical
from app.schemas import HierarchicalSolveRequest

router = APIRouter(prefix="/api/hierarchical", tags=["DEMATEL Hierárquico"])


@router.post("/solve")
async def hierarchical_solve(payload: HierarchicalSolveRequest) -> dict[str, Any]:
    subsystems = (
        [sub.model_dump() for sub in payload.subsystems]
        if payload.subsystems is not None
        else None
    )
    rules = (
        [rule.model_dump() for rule in payload.rules]
        if payload.rules is not None
        else None
    )
    return solve_hierarchical(
        subsystems=subsystems,
        X_sup=payload.X_sup,
        rules=rules,
        scale_max=payload.scale_max,
        epsilon=payload.epsilon,
        mu=payload.mu,
        theta_mode=payload.theta.mode,
        theta_value=payload.theta.value,
    )
