"""Schemas Pydantic v2 para entrada, saída e erros da API DEMATEL."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ThetaConfig(BaseModel):
    mode: Literal["mean", "mean_std", "manual"] = "mean"
    value: float | None = None


class ClassicSolveRequest(BaseModel):
    factors: list[str]
    matrices: list[list[list[float]]]
    expert_weights: list[float] | None = None
    scale_max: float = Field(default=4.0, gt=0)
    epsilon: float = Field(default=0.0, ge=0)
    theta: ThetaConfig = Field(default_factory=ThetaConfig)


class SubsystemNode(BaseModel):
    name: str
    factors: list[str] | None = None
    X: list[list[float]] | None = None
    subsystems: list[SubsystemNode] | None = None
    X_sup: list[list[float]] | None = None


SubsystemNode.model_rebuild()


class RuleInput(BaseModel):
    weight: float = Field(ge=0)
    X_sup: list[list[float]]
    subsystems: list[SubsystemNode]


class HierarchicalSolveRequest(BaseModel):
    subsystems: list[SubsystemNode] | None = None
    X_sup: list[list[float]] | None = None
    rules: list[RuleInput] | None = None
    scale_max: float = Field(default=4.0, gt=0)
    epsilon: float = Field(default=1e-5, ge=0)
    mu: float | None = None
    theta: ThetaConfig = Field(default_factory=ThetaConfig)


class ExportRequest(BaseModel):
    result: dict[str, Any]
    kind: Literal["classic", "hierarchical"] = "classic"
    title: str | None = None
    decimal_comma: bool = False
