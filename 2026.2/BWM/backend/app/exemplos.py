"""Exemplos prontos e valores publicados usados na replicação."""

from __future__ import annotations

import copy


def _crit(nome, sentido, bo, ow):
    return {"nome": nome, "sentido": sentido, "melhor_sobre": bo, "sobre_pior": ow}


EXEMPLOS: dict[str, dict] = {
    "transporte_rezaei2015": {
        "titulo": "Escolha do meio de transporte (Rezaei, 2015)",
        "descricao": (
            "Exemplo 1 do artigo base. Os pesos dos critérios são os do artigo. "
            "As alternativas e seus valores são ilustrativos, criados pela equipe para mostrar o ranking."
        ),
        "origem": "artigo",
        "criterios": [
            _crit("Flexibilidade de carga", "max", 8, 1),
            _crit("Acessibilidade", "max", 2, 5),
            _crit("Custo", "min", 1, 8),
        ],
        "melhor": "Custo",
        "pior": "Flexibilidade de carga",
        "alternativas": [
            {"nome": "Rodoviário", "valores": [9, 10, 0.25]},
            {"nome": "Ferroviário", "valores": [6, 5, 0.10]},
            {"nome": "Hidroviário", "valores": [7, 3, 0.06]},
            {"nome": "Aéreo", "valores": [3, 6, 1.80]},
        ],
        "unidades": ["nota 1-10", "nota 1-10", "R$ por t·km"],
    },
    "carro_rezaei2016": {
        "titulo": "Compra de um carro (Rezaei, 2016)",
        "descricao": (
            "Exemplo do carro usado em Rezaei (2016), com 5 critérios. Com 5 critérios o modelo "
            "não linear tem vários ótimos, então o app mostra o intervalo de cada peso. "
            "As alternativas são ilustrativas."
        ),
        "origem": "artigo",
        "criterios": [
            _crit("Qualidade", "max", 2, 4),
            _crit("Preço", "min", 1, 8),
            _crit("Conforto", "max", 4, 2),
            _crit("Segurança", "max", 3, 3),
            _crit("Estilo", "max", 8, 1),
        ],
        "melhor": "Preço",
        "pior": "Estilo",
        "alternativas": [
            {"nome": "Carro A", "valores": [8, 95000, 7, 9, 6]},
            {"nome": "Carro B", "valores": [6, 72000, 6, 7, 8]},
            {"nome": "Carro C", "valores": [9, 130000, 9, 9, 9]},
        ],
        "unidades": ["nota 1-10", "R$", "nota 1-10", "nota 1-10", "nota 1-10"],
    },
    "notebook": {
        "titulo": "Notebook para a faculdade",
        "descricao": "Exemplo do dia a dia criado pela equipe (valores ilustrativos).",
        "origem": "equipe",
        "criterios": [
            _crit("Preço", "min", 1, 7),
            _crit("Desempenho", "max", 2, 4),
            _crit("Bateria", "max", 3, 3),
            _crit("Peso", "min", 5, 2),
            _crit("Tela", "max", 7, 1),
        ],
        "melhor": "Preço",
        "pior": "Tela",
        "alternativas": [
            {"nome": "Notebook A", "valores": [3200, 6, 8, 1.6, 6]},
            {"nome": "Notebook B", "valores": [4200, 8, 10, 1.3, 8]},
            {"nome": "Notebook C", "valores": [2600, 5, 6, 2.0, 5]},
            {"nome": "Notebook D", "valores": [7000, 9, 12, 1.2, 9]},
        ],
        "unidades": ["R$", "nota 1-10", "horas", "kg", "nota 1-10"],
    },
    "apartamento": {
        "titulo": "Apartamento para alugar perto do campus",
        "descricao": "Exemplo do dia a dia criado pela equipe (valores ilustrativos).",
        "origem": "equipe",
        "criterios": [
            _crit("Aluguel", "min", 1, 6),
            _crit("Distância do campus", "min", 3, 2),
            _crit("Tamanho", "max", 6, 1),
            _crit("Segurança do bairro", "max", 2, 4),
        ],
        "melhor": "Aluguel",
        "pior": "Tamanho",
        "alternativas": [
            {"nome": "Boa Viagem", "valores": [1800, 12, 55, 8]},
            {"nome": "Várzea", "valores": [1100, 1.5, 45, 6]},
            {"nome": "Casa Amarela", "valores": [1300, 8, 60, 7]},
            {"nome": "Madalena", "valores": [1500, 5, 50, 7]},
        ],
        "unidades": ["R$/mês", "km", "m²", "nota 1-10"],
    },
}


# Valores publicados (gabarito da replicação).
REFERENCIAS = {
    "transporte_rezaei2015": {
        "fonte": "Rezaei (2015), Omega 53, Exemplo 1",
        "xi": 0.2583,
        "pesos": {"Flexibilidade de carga": 0.0714, "Acessibilidade": 0.3387, "Custo": 0.5899},
        "taxa_consistencia": 0.2583 / 4.47,
    },
    "carro_rezaei2016": {
        "fonte": "Rezaei (2016), Omega 64 (intervalos também reportados em Wu, Liu & Zhou, 2024)",
        "xi": 0.1459,
        "intervalos": {
            "Qualidade": [0.2145, 0.2289],
            "Preço": [0.4461, 0.4571],
            "Conforto": [0.1085, 0.1176],
            "Segurança": [0.1563, 0.1602],
            "Estilo": [0.0545, 0.0561],
        },
        # Saída do BWM-Solver linear oficial (bestworstmethod.com) para os mesmos vetores.
        "linear": {
            "xi": 0.0109,
            "pesos": {"Qualidade": 0.2295, "Preço": 0.4481, "Conforto": 0.1148, "Segurança": 0.1530, "Estilo": 0.0546},
        },
    },
}


def listar() -> list[dict]:
    return [
        {"id": k, "titulo": v["titulo"], "descricao": v["descricao"], "origem": v["origem"]}
        for k, v in EXEMPLOS.items()
    ]


def obter(chave: str) -> dict | None:
    ex = EXEMPLOS.get(chave)
    return copy.deepcopy(ex) if ex else None
