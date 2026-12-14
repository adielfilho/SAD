"""API do BWM (FastAPI)."""

from __future__ import annotations

import os

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from . import exemplos
from .bwm import ErroBWM, resolver
from .io_csv import ler_csv, problema_para_csv, resultado_para_csv
from .report_pdf import gerar_pdf
from .schemas import ProblemaIn

app = FastAPI(
    title="BWM: Best-Worst Method",
    description=(
        "API do projeto de Sistemas de Apoio à Decisão (CIn-UFPE, 2026.2). Calcula os pesos dos critérios pelo "
        "BWM não linear (Rezaei, 2015) e linear (Rezaei, 2016), a consistência das respostas e o ranking das "
        "alternativas."
    ),
    version="1.0.0",
)

origens = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origens,
    allow_origin_regex=os.getenv("CORS_ORIGIN_REGEX", r"https://.*\.vercel\.app"),
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(ErroBWM)
async def _erro_bwm(_req: Request, exc: ErroBWM):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def _resolver(p: ProblemaIn) -> dict:
    return resolver(p.para_problema())


@app.get("/", include_in_schema=False)
def raiz():
    return {"app": "BWM", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/exemplos")
def listar_exemplos():
    return exemplos.listar()


@app.get("/exemplos/{chave}")
def obter_exemplo(chave: str):
    ex = exemplos.obter(chave)
    if ex is None:
        raise HTTPException(404, "Exemplo não encontrado.")
    return ex


@app.post("/resolver")
def resolver_problema(p: ProblemaIn):
    """Calcula pesos, consistência, ranking e sensibilidade."""
    return _resolver(p)


@app.post("/csv/importar")
async def importar_csv(arquivo: UploadFile = File(...)):
    """Lê um CSV no formato do README e devolve o problema (sem resolver)."""
    conteudo = await arquivo.read()
    if len(conteudo) > 1_000_000:
        raise HTTPException(413, "Arquivo muito grande (máximo 1 MB).")
    dados = ler_csv(conteudo)
    ProblemaIn(**dados).para_problema()  # valida nomes de melhor/pior
    return dados


@app.post("/csv/problema")
def exportar_problema(p: ProblemaIn):
    """CSV com os dados de entrada, para salvar e importar depois."""
    csv_txt = problema_para_csv(p.model_dump())
    return Response(csv_txt.encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="problema_bwm.csv"'})


@app.post("/csv/resultado")
def exportar_resultado(p: ProblemaIn):
    res = _resolver(p)
    csv_txt = resultado_para_csv(p.model_dump(), res)
    return Response(csv_txt.encode("utf-8-sig"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="resultado_bwm.csv"'})


@app.post("/pdf")
def exportar_pdf(p: ProblemaIn):
    res = _resolver(p)
    pdf = gerar_pdf(p.model_dump(), res)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="relatorio_bwm.pdf"'})


@app.get("/replicacao")
def replicacao():
    """Compara os valores calculados com os publicados nos artigos."""
    saida = []
    for chave, ref in exemplos.REFERENCIAS.items():
        ex = exemplos.obter(chave)
        res = _resolver(ProblemaIn(**ex))
        nl = res["nao_linear"]
        linhas = []
        for j, nome in enumerate(res["criterios"]):
            item = {"criterio": nome, "peso_calculado": nl["pesos"][j], "intervalo_calculado": nl["intervalos"][j]}
            if "pesos" in ref:
                item["peso_publicado"] = ref["pesos"][nome]
            if "intervalos" in ref:
                item["intervalo_publicado"] = ref["intervalos"][nome]
            if "linear" in ref:
                item["peso_linear_publicado"] = ref["linear"]["pesos"][nome]
                item["peso_linear_calculado"] = res["linear"]["pesos"][j]
            linhas.append(item)
        saida.append({
            "id": chave,
            "titulo": ex["titulo"],
            "fonte": ref["fonte"],
            "xi_publicado": ref["xi"],
            "xi_calculado": nl["xi"],
            "xi_linear_publicado": ref.get("linear", {}).get("xi"),
            "xi_linear_calculado": res["linear"]["xi"],
            "taxa_consistencia": nl["taxa_consistencia"],
            "criterios": linhas,
        })
    return saida
