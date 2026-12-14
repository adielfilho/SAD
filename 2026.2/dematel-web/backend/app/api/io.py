"""Rotas de importação CSV/ZIP, exportação CSV/PDF e exemplos prontos."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, File, Form, Response, UploadFile

from app.io.csv_export import export_result_to_csv
from app.io.csv_parser import parse_uploaded_file
from app.io.pdf_report import export_result_to_pdf
from app.schemas import ExportRequest

router = APIRouter(prefix="/api", tags=["Importação, Exportação e Exemplos"])


@router.post("/import/csv")
async def import_csv(
    file: Annotated[UploadFile, File(...)],
    kind: Annotated[Literal["classic", "hierarchical"], Form()] = "classic",
) -> dict[str, Any]:
    raw = await file.read()
    return parse_uploaded_file(raw, filename=file.filename or "", kind=kind)


@router.post("/export/csv")
async def export_csv(payload: ExportRequest) -> Response:
    content = export_result_to_csv(
        payload.result, kind=payload.kind, decimal_comma=payload.decimal_comma
    )
    filename = f"dematel_{payload.kind}.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/export/pdf")
async def export_pdf(payload: ExportRequest) -> Response:
    content = export_result_to_pdf(
        payload.result, kind=payload.kind, title=payload.title
    )
    filename = f"relatorio_dematel_{payload.kind}.pdf"
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/examples")
async def get_examples() -> dict[str, Any]:
    return {
        "classic_4x4": {
            "title": "Fatores de sucesso de um projeto de software (4×4)",
            "source": "Exemplo clássico do seminário (Seção 4.1)",
            "factors": [
                "Requisitos claros",
                "Experiência da equipe",
                "Qualidade do código",
                "Satisfação do cliente",
            ],
            "matrices": [
                [
                    [0, 3, 2, 3],
                    [1, 0, 4, 2],
                    [0, 1, 0, 4],
                    [2, 0, 1, 0],
                ]
            ],
            "scale_max": 4,
            "epsilon": 0.0,
            "theta": {"mode": "mean"},
        },
        "hierarchical_5x5": {
            "title": "Sistema hierárquico 5×5 com super matriz IDR",
            "source": "Du & Li (2021), Exemplos 1–3 (Seção 4.2)",
            "subsystems": [
                {
                    "name": "Subsistema F1",
                    "factors": ["f1", "f2"],
                    "X": [[0, 0], [2, 0]],
                },
                {
                    "name": "Subsistema F2",
                    "factors": ["f3", "f4", "f5"],
                    "X": [[0, 2, 0], [0, 0, 1], [3, 0, 0]],
                },
            ],
            "X_sup": [[3, 4], [1, 2]],
            "scale_max": 4,
            "epsilon": 1e-5,
            "mu": 1.0,
            "theta": {"mode": "mean"},
        },
    }
