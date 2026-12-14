"""Modelos de entrada e saída da API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .bwm import Criterio, ErroBWM, ProblemaBWM


class CriterioIn(BaseModel):
    nome: str = Field(..., examples=["Custo"])
    sentido: Literal["max", "min"] = Field("max", description="max: quanto maior melhor; min: quanto menor melhor")
    melhor_sobre: float = Field(..., ge=1, le=9, description="Quanto o critério MAIS importante é preferido a este (a_Bj)")
    sobre_pior: float = Field(..., ge=1, le=9, description="Quanto este critério é preferido ao MENOS importante (a_jW)")


class AlternativaIn(BaseModel):
    nome: str
    valores: list[float] = Field(..., description="Um valor por critério, na mesma ordem dos critérios")


class ProblemaIn(BaseModel):
    titulo: str = ""
    descricao: str = ""
    criterios: list[CriterioIn]
    melhor: str = Field(..., description="Nome do critério mais importante")
    pior: str = Field(..., description="Nome do critério menos importante")
    alternativas: list[AlternativaIn] = []

    model_config = {
        "json_schema_extra": {
            "examples": [{
                "titulo": "Escolha do meio de transporte (Rezaei, 2015)",
                "criterios": [
                    {"nome": "Flexibilidade de carga", "sentido": "max", "melhor_sobre": 8, "sobre_pior": 1},
                    {"nome": "Acessibilidade", "sentido": "max", "melhor_sobre": 2, "sobre_pior": 5},
                    {"nome": "Custo", "sentido": "min", "melhor_sobre": 1, "sobre_pior": 8},
                ],
                "melhor": "Custo",
                "pior": "Flexibilidade de carga",
                "alternativas": [],
            }]
        }
    }

    def para_problema(self) -> ProblemaBWM:
        nomes = [c.nome.strip() for c in self.criterios]
        try:
            melhor = nomes.index(self.melhor.strip())
        except ValueError:
            raise ErroBWM(f"Critério mais importante '{self.melhor}' não está na lista de critérios.") from None
        try:
            pior = nomes.index(self.pior.strip())
        except ValueError:
            raise ErroBWM(f"Critério menos importante '{self.pior}' não está na lista de critérios.") from None
        return ProblemaBWM(
            criterios=[Criterio(n, c.sentido) for n, c in zip(nomes, self.criterios)],
            melhor=melhor,
            pior=pior,
            a_b=[c.melhor_sobre for c in self.criterios],
            a_w=[c.sobre_pior for c in self.criterios],
            alternativas=[a.nome.strip() for a in self.alternativas],
            matriz=[a.valores for a in self.alternativas],
        )
