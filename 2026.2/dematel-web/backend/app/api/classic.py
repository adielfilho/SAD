"""Rotas da API para o método DEMATEL clássico."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.core.dematel_classic import solve_classic
from app.schemas import ClassicSolveRequest

router = APIRouter(prefix="/api/classic", tags=["DEMATEL Clássico"])


@router.post("/solve")
async def classic_solve(payload: ClassicSolveRequest) -> dict[str, Any]:
    return solve_classic(
        factors=payload.factors,
        matrices=payload.matrices,
        expert_weights=payload.expert_weights,
        scale_max=payload.scale_max,
        epsilon=payload.epsilon,
        theta_mode=payload.theta.mode,
        theta_value=payload.theta.value,
    )
