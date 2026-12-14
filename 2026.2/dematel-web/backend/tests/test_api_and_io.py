"""Testes de integração da API FastAPI e de importação/exportação CSV e PDF."""

from __future__ import annotations

import io
import time
import zipfile

import httpx
import numpy as np
import pytest

from app.main import app


@pytest.mark.anyio
async def test_api_classic_solve_and_422_error() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/classic/solve",
            json={
                "factors": ["F1", "F2", "F3", "F4"],
                "matrices": [
                    [
                        [0, 3, 2, 3],
                        [1, 0, 4, 2],
                        [0, 1, 0, 4],
                        [2, 0, 1, 0],
                    ]
                ],
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["s"] == pytest.approx(9.0, abs=1e-3)
        assert data["roles"] == ["Causa", "Causa", "Efeito", "Efeito"]

        # Erro 422 estruturado
        err = await client.post(
            "/api/classic/solve",
            json={"factors": ["F1", "F2"], "matrices": [[[0, 0], [0, 0]]]},
        )
        assert err.status_code == 422
        body = err.json()
        assert body["code"] == "MATRIX_ALL_ZERO"
        assert "message" in body


@pytest.mark.anyio
async def test_api_hierarchical_solve_and_examples() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        ex_res = await client.get("/api/examples")
        assert ex_res.status_code == 200
        examples = ex_res.json()

        hier_payload = examples["hierarchical_5x5"]
        res = await client.post(
            "/api/hierarchical/solve",
            json={
                "subsystems": hier_payload["subsystems"],
                "X_sup": hier_payload["X_sup"],
                "epsilon": hier_payload["epsilon"],
                "mu": hier_payload["mu"],
                "theta": hier_payload["theta"],
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["roles"] == ["Efeito", "Causa", "Efeito", "Efeito", "Efeito"]
        assert len(data["critical_factors"]) >= 1


@pytest.mark.anyio
async def test_api_import_csv_classic_and_hierarchical_and_zip() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Clássico com vírgula decimal, BOM e ;
        csv_classic = (
            "\ufefffator;F1;F2;F3;F4\n"
            "F1;0;3;2;3\n"
            "F2;1;0;4;2\n"
            "F3;0;1;0;4\n"
            "F4;2;0;1;0\n"
        ).encode("utf-8")
        r1 = await client.post(
            "/api/import/csv",
            data={"kind": "classic"},
            files={"file": ("classic.csv", csv_classic, "text/csv")},
        )
        assert r1.status_code == 200
        p1 = r1.json()
        assert p1["factors"] == ["F1", "F2", "F3", "F4"]
        assert p1["matrices"][0][0][1] == 3.0

        # 2. Clássico longo com 2 especialistas
        csv_long = (
            "especialista;de;para;nota\n"
            "E1;F1;F2;3\n"
            "E1;F2;F1;1\n"
            "E2;F1;F2;2\n"
            "E2;F2;F1;2\n"
        ).encode("latin-1")
        r2 = await client.post(
            "/api/import/csv",
            data={"kind": "classic"},
            files={"file": ("long.csv", csv_long, "text/csv")},
        )
        assert r2.status_code == 200
        p2 = r2.json()
        assert len(p2["matrices"]) == 2

        # 3. Hierárquico longo
        csv_hier = (
            b"nivel;subsistema;de;para;nota\n"
            b"superior;;F1;F1;3\n"
            b"superior;;F1;F2;4\n"
            b"superior;;F2;F1;1\n"
            b"superior;;F2;F2;2\n"
            b"interno;F1;f1;f2;0\n"
            b"interno;F1;f2;f1;2\n"
            b"interno;F2;f3;f4;2\n"
            b"interno;F2;f4;f5;1\n"
            b"interno;F2;f5;f3;3\n"
        )
        r3 = await client.post(
            "/api/import/csv",
            data={"kind": "hierarchical"},
            files={"file": ("hier.csv", csv_hier, "text/csv")},
        )
        assert r3.status_code == 200
        p3 = r3.json()
        assert p3["X_sup"] == [[3.0, 4.0], [1.0, 2.0]]
        assert len(p3["subsystems"]) == 2

        # 4. Hierárquico via ZIP
        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, "w") as zf:
            zf.writestr("X_sup.csv", "sub;F1;F2\nF1;3;4\nF2;1;2\n")
            zf.writestr("F1.csv", "fator;f1;f2\nf1;0;0\nf2;2;0\n")
            zf.writestr("F2.csv", "fator;f3;f4;f5\nf3;0;2;0\nf4;0;0;1\nf5;3;0;0\n")
        r4 = await client.post(
            "/api/import/csv",
            data={"kind": "hierarchical"},
            files={"file": ("hier.zip", zip_buf.getvalue(), "application/zip")},
        )
        assert r4.status_code == 200
        p4 = r4.json()
        assert p4["subsystems"][1]["factors"] == ["f3", "f4", "f5"]

        # 5. Erro com linha e coluna em português
        bad_csv = b"fator;F1;F2\nF1;0;abc\nF2;1;0\n"
        r5 = await client.post(
            "/api/import/csv",
            data={"kind": "classic"},
            files={"file": ("bad.csv", bad_csv, "text/csv")},
        )
        assert r5.status_code == 422
        assert "linha 2, coluna 3" in r5.json()["message"].lower()


@pytest.mark.anyio
async def test_api_export_csv_and_pdf() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        solve_res = await client.post(
            "/api/classic/solve",
            json={
                "factors": ["F1", "F2", "F3", "F4"],
                "matrices": [[[0, 3, 2, 3], [1, 0, 4, 2], [0, 1, 0, 4], [2, 0, 1, 0]]],
            },
        )
        result_json = solve_res.json()

        csv_res = await client.post(
            "/api/export/csv",
            json={"result": result_json, "kind": "classic", "decimal_comma": True},
        )
        assert csv_res.status_code == 200
        assert csv_res.content.startswith(b"\xef\xbb\xbf")
        assert b"Proemin" in csv_res.content

        pdf_res = await client.post(
            "/api/export/pdf",
            json={"result": result_json, "kind": "classic", "title": "Teste PDF"},
        )
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF-")


@pytest.mark.anyio
async def test_classic_n100_performance_under_2s() -> None:
    """Critério de aceite da Fase 6: N=100 responde em menos de 2 s."""
    rng = np.random.default_rng(42)
    mat = rng.integers(0, 5, size=(100, 100)).astype(float)
    np.fill_diagonal(mat, 0.0)
    factors = [f"F{i + 1}" for i in range(100)]

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        t0 = time.perf_counter()
        res = await client.post(
            "/api/classic/solve",
            json={"factors": factors, "matrices": [mat.tolist()]},
        )
        elapsed = time.perf_counter() - t0

    assert res.status_code == 200
    assert elapsed < 2.0
