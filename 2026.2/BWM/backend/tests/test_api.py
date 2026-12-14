"""Testes da API, do CSV e do PDF."""

import csv
import io

import pytest
from fastapi.testclient import TestClient

from app.exemplos import EXEMPLOS
from app.io_csv import ler_csv, problema_para_csv
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_lista_e_obtem_exemplos():
    lista = client.get("/exemplos").json()
    assert {e["id"] for e in lista} == set(EXEMPLOS)
    assert client.get("/exemplos/notebook").json()["melhor"] == "Preço"
    assert client.get("/exemplos/nao-existe").status_code == 404


@pytest.mark.parametrize("chave", list(EXEMPLOS))
def test_todos_os_exemplos_resolvem(chave):
    r = client.post("/resolver", json=EXEMPLOS[chave])
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert sum(corpo["nao_linear"]["pesos"]) == pytest.approx(1)
    assert len(corpo["ranking"]) == len(EXEMPLOS[chave]["alternativas"])


def test_erro_vem_em_portugues():
    ex = dict(EXEMPLOS["transporte_rezaei2015"])
    ex["pior"] = "Não existe"
    r = client.post("/resolver", json=ex)
    assert r.status_code == 422
    assert "não está na lista" in r.json()["detail"]


def test_replicacao():
    rep = {x["id"]: x for x in client.get("/replicacao").json()}
    t = rep["transporte_rezaei2015"]
    assert t["xi_calculado"] == pytest.approx(t["xi_publicado"], abs=5e-5)
    for c in t["criterios"]:
        assert c["peso_calculado"] == pytest.approx(c["peso_publicado"], abs=5e-5)
    car = rep["carro_rezaei2016"]
    for c in car["criterios"]:
        assert c["peso_linear_calculado"] == pytest.approx(c["peso_linear_publicado"], abs=5e-5)


def test_csv_ida_e_volta():
    ex = EXEMPLOS["apartamento"]
    texto = problema_para_csv(ex)
    lido = ler_csv(texto)
    assert lido["melhor"] == ex["melhor"] and lido["pior"] == ex["pior"]
    assert lido["criterios"] == ex["criterios"]
    assert [a["nome"] for a in lido["alternativas"]] == [a["nome"] for a in ex["alternativas"]]
    assert lido["alternativas"][1]["valores"] == ex["alternativas"][1]["valores"]


def test_csv_excel_brasileiro_sem_coluna_papel():
    texto = (
        "Critério;Sentido;melhor_sobre;sobre_pior;Opção 1;Opção 2\n"
        "Preço;min;1;6;1.500,50;2.000\n"
        "Qualidade;max;3;2;7;9\n"
        "Design;max;6;1;5;8\n"
    )
    lido = ler_csv(texto.encode("latin-1"))
    assert lido["melhor"] == "Preço" and lido["pior"] == "Design"
    assert lido["alternativas"][0]["valores"][0] == 1500.5


def test_importar_csv_pela_api():
    texto = problema_para_csv(EXEMPLOS["notebook"])
    r = client.post("/csv/importar", files={"arquivo": ("p.csv", texto.encode(), "text/csv")})
    assert r.status_code == 200, r.text
    assert len(r.json()["alternativas"]) == 4


def test_importar_csv_invalido():
    r = client.post("/csv/importar", files={"arquivo": ("p.csv", b"a,b\n1,2\n3,4\n", "text/csv")})
    assert r.status_code == 422
    assert "Coluna" in r.json()["detail"]


def test_exportar_resultado_csv():
    r = client.post("/csv/resultado", json=EXEMPLOS["transporte_rezaei2015"])
    assert r.status_code == 200
    linhas = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    cab = linhas.index(["criterio", "peso_nao_linear", "intervalo_min", "intervalo_max", "peso_linear"])
    pesos = {linhas[cab + k][0]: float(linhas[cab + k][1]) for k in (1, 2, 3)}
    assert pesos["Custo"] == pytest.approx(0.5899, abs=5e-5)


def test_exportar_pdf():
    r = client.post("/pdf", json=EXEMPLOS["carro_rezaei2016"])
    assert r.status_code == 200
    assert r.content[:5] == b"%PDF-"
    assert len(r.content) > 20_000
