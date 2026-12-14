"""Leitura e escrita de CSV.

Formato de entrada (uma linha por critério; as colunas depois das 5 primeiras são as alternativas):

    criterio,sentido,papel,melhor_sobre,sobre_pior,Rodoviário,Ferroviário
    Flexibilidade de carga,max,pior,8,1,9,5
    Acessibilidade,max,,2,5,9,4
    Custo,min,melhor,1,8,0.25,0.12

- sentido: max (quanto maior melhor) ou min (quanto menor melhor)
- papel: "melhor" para o critério mais importante, "pior" para o menos importante (vazio nos outros)
- melhor_sobre: quanto o critério mais importante é preferido a este (1 a 9)
- sobre_pior: quanto este é preferido ao menos importante (1 a 9)

Aceita vírgula ou ponto e vírgula como separador (o Excel em português salva com ";"
e vírgula decimal), e cabeçalhos em português ou inglês.
"""

from __future__ import annotations

import csv
import io

from .bwm import ErroBWM

COLUNAS = {
    "criterio": {"criterio", "critério", "criterion", "criteria", "nome"},
    "sentido": {"sentido", "tipo", "direction", "type", "objetivo"},
    "papel": {"papel", "role", "melhor/pior"},
    "melhor_sobre": {"melhor_sobre", "melhor_para_outros", "bo", "best_to_others", "a_b", "abj"},
    "sobre_pior": {"sobre_pior", "outros_para_pior", "ow", "others_to_worst", "a_w", "ajw"},
}
SENTIDOS = {
    "max": "max", "maximizar": "max", "benefício": "max", "beneficio": "max", "benefit": "max", "maior": "max",
    "min": "min", "minimizar": "min", "custo": "min", "cost": "min", "menor": "min",
}


def _numero(txt: str, decimal_virgula: bool, onde: str) -> float:
    t = (txt or "").strip()
    if not t:
        raise ErroBWM(f"Valor vazio em {onde}.")
    if decimal_virgula:
        t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        raise ErroBWM(f"Valor '{txt}' em {onde} não é um número.") from None


def ler_csv(conteudo: bytes | str) -> dict:
    """Converte o CSV em um dicionário no formato de ProblemaIn."""
    if isinstance(conteudo, bytes):
        for enc in ("utf-8-sig", "latin-1"):
            try:
                texto = conteudo.decode(enc)
                break
            except UnicodeDecodeError:
                continue
    else:
        texto = conteudo
    linhas = [ln for ln in texto.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if len(linhas) < 3:
        raise ErroBWM("O CSV precisa de um cabeçalho e pelo menos 2 critérios.")
    sep = ";" if linhas[0].count(";") > linhas[0].count(",") else ","
    decimal_virgula = sep == ";"
    rows = list(csv.reader(linhas, delimiter=sep))
    cab = [c.strip() for c in rows[0]]
    cab_norm = [c.lower().replace(" ", "_") for c in cab]

    idx: dict[str, int] = {}
    for chave, apelidos in COLUNAS.items():
        for i, c in enumerate(cab_norm):
            if c in apelidos:
                idx[chave] = i
                break
    for obrig in ("criterio", "melhor_sobre", "sobre_pior"):
        if obrig not in idx:
            raise ErroBWM(
                f"Coluna '{obrig}' não encontrada. Cabeçalho esperado: "
                "criterio,sentido,papel,melhor_sobre,sobre_pior,<alternativas...>"
            )
    usadas = set(idx.values())
    cols_alt = [i for i in range(len(cab)) if i not in usadas and cab[i]]
    alternativas = [cab[i] for i in cols_alt]

    criterios, papeis, valores = [], [], []
    for k, r in enumerate(rows[1:], start=2):
        r = r + [""] * (len(cab) - len(r))
        nome = r[idx["criterio"]].strip()
        if not nome:
            continue
        sentido_txt = r[idx["sentido"]].strip().lower() if "sentido" in idx else "max"
        sentido = SENTIDOS.get(sentido_txt or "max")
        if sentido is None:
            raise ErroBWM(f"Linha {k}: sentido '{sentido_txt}' inválido (use max ou min).")
        criterios.append({
            "nome": nome,
            "sentido": sentido,
            "melhor_sobre": _numero(r[idx["melhor_sobre"]], decimal_virgula, f"linha {k}, melhor_sobre"),
            "sobre_pior": _numero(r[idx["sobre_pior"]], decimal_virgula, f"linha {k}, sobre_pior"),
        })
        papeis.append(r[idx["papel"]].strip().lower() if "papel" in idx else "")
        valores.append([_numero(r[i], decimal_virgula, f"linha {k}, alternativa '{cab[i]}'") for i in cols_alt])

    melhor = next((c["nome"] for c, p in zip(criterios, papeis) if p in ("melhor", "best", "b")), None)
    pior = next((c["nome"] for c, p in zip(criterios, papeis) if p in ("pior", "worst", "w")), None)
    # Sem coluna papel: o melhor tem melhor_sobre = 1 e o pior tem sobre_pior = 1.
    if melhor is None:
        cands = [c for c in criterios if c["melhor_sobre"] == 1]
        melhor = max(cands, key=lambda c: c["sobre_pior"])["nome"] if cands else None
    if pior is None:
        cands = [c for c in criterios if c["sobre_pior"] == 1 and c["nome"] != melhor]
        pior = max(cands, key=lambda c: c["melhor_sobre"])["nome"] if cands else None
    if melhor is None or pior is None:
        raise ErroBWM("Não foi possível identificar o critério mais e o menos importante. Preencha a coluna 'papel'.")

    return {
        "titulo": "Problema importado do CSV",
        "criterios": criterios,
        "melhor": melhor,
        "pior": pior,
        "alternativas": [
            {"nome": a, "valores": [valores[j][i] for j in range(len(criterios))]}
            for i, a in enumerate(alternativas)
        ],
    }


def problema_para_csv(problema: dict) -> str:
    """Gera o CSV de entrada a partir de um problema (para o usuário salvar e reabrir)."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    alts = problema.get("alternativas", [])
    w.writerow(["criterio", "sentido", "papel", "melhor_sobre", "sobre_pior"] + [a["nome"] for a in alts])
    for j, c in enumerate(problema["criterios"]):
        papel = "melhor" if c["nome"] == problema["melhor"] else "pior" if c["nome"] == problema["pior"] else ""
        w.writerow([c["nome"], c["sentido"], papel, _fmt(c["melhor_sobre"]), _fmt(c["sobre_pior"])]
                   + [_fmt(a["valores"][j]) for a in alts])
    return buf.getvalue()


def resultado_para_csv(problema: dict, res: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    nl, lin = res["nao_linear"], res["linear"]
    w.writerow(["# Resultado BWM", problema.get("titulo") or ""])
    w.writerow(["criterio_mais_importante", res["melhor"]])
    w.writerow(["criterio_menos_importante", res["pior"]])
    w.writerow(["xi_nao_linear", f"{nl['xi']:.6f}"])
    w.writerow(["taxa_consistencia", f"{nl['taxa_consistencia']:.6f}"])
    w.writerow(["xi_linear", f"{lin['xi']:.6f}"])
    w.writerow([])
    w.writerow(["criterio", "peso_nao_linear", "intervalo_min", "intervalo_max", "peso_linear"])
    for j, nome in enumerate(res["criterios"]):
        w.writerow([nome, f"{nl['pesos'][j]:.6f}", f"{nl['intervalos'][j][0]:.6f}",
                    f"{nl['intervalos'][j][1]:.6f}", f"{lin['pesos'][j]:.6f}"])
    if res["ranking"]:
        w.writerow([])
        w.writerow(["posicao", "alternativa", "pontuacao"] + [f"contrib_{c}" for c in res["criterios"]])
        for r in res["ranking"]:
            w.writerow([r["posicao"], r["alternativa"], f"{r['pontuacao']:.6f}"]
                       + [f"{x:.6f}" for x in r["contribuicoes"]])
    return buf.getvalue()


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else repr(float(x))
