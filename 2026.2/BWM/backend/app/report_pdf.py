"""Relatório em PDF do resultado (ReportLab + gráficos do Matplotlib)."""

from __future__ import annotations

import io
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# DejaVu Sans (vem junto com o Matplotlib) tem letras gregas como ξ; a Helvetica padrão não tem.
_FONTES = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(_FONTES, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(_FONTES, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")

AZUL = "#2f5d8a"
LARANJA = "#d9822b"
CINZA = "#6b7280"


def _num(x: float, casas: int = 4) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def _grafico_pesos(res: dict) -> io.BytesIO:
    nomes = res["criterios"]
    nl = res["nao_linear"]["pesos"]
    lin = res["linear"]["pesos"]
    ordem = sorted(range(len(nomes)), key=lambda i: nl[i])
    fig, ax = plt.subplots(figsize=(7.2, 0.55 * len(nomes) + 1.0), dpi=160)
    y = range(len(ordem))
    ax.barh([i + 0.2 for i in y], [nl[i] for i in ordem], height=0.38, color=AZUL, label="Não linear (2015)")
    ax.barh([i - 0.2 for i in y], [lin[i] for i in ordem], height=0.38, color=LARANJA, label="Linear (2016)")
    for i, k in enumerate(ordem):
        lo, hi = res["nao_linear"]["intervalos"][k]
        if hi - lo > 1e-4:
            ax.plot([lo, hi], [i + 0.2, i + 0.2], color="black", lw=1.2)
        ax.text(max(nl[k], hi) + 0.006, i + 0.2, f"{nl[k]*100:.1f}%", va="center", fontsize=7)
    ax.set_yticks(list(y))
    ax.set_yticklabels([nomes[i] for i in ordem], fontsize=8)
    ax.set_xlabel("Peso", fontsize=8)
    ax.tick_params(axis="x", labelsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=7, frameon=False, loc="lower right")
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf


def _grafico_ranking(res: dict) -> io.BytesIO:
    rk = res["ranking"]
    nomes = res["criterios"]
    paleta = ["#2f5d8a", "#d9822b", "#3c9d6b", "#a2479b", "#c8a32b", "#5b8fc7", "#b5534a", "#7a7a7a", "#59a3a3"]
    fig, ax = plt.subplots(figsize=(7.2, 0.5 * len(rk) + 1.1), dpi=160)
    rk_rev = list(reversed(rk))
    esquerda = [0.0] * len(rk_rev)
    for j, c in enumerate(nomes):
        vals = [r["contribuicoes"][j] for r in rk_rev]
        ax.barh(range(len(rk_rev)), vals, left=esquerda, color=paleta[j % len(paleta)], label=c, height=0.6)
        esquerda = [a + b for a, b in zip(esquerda, vals)]
    for i, r in enumerate(rk_rev):
        ax.text(r["pontuacao"] + 0.01, i, f"{r['pontuacao']:.3f}", va="center", fontsize=7)
    ax.set_yticks(range(len(rk_rev)))
    ax.set_yticklabels([f"{r['posicao']}º {r['alternativa']}" for r in rk_rev], fontsize=8)
    ax.set_xlim(0, 1.08)
    ax.set_xlabel("Pontuação (soma das contribuições de cada critério)", fontsize=8)
    ax.tick_params(axis="x", labelsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=6.5, frameon=False, ncol=min(5, len(nomes)), loc="upper center", bbox_to_anchor=(0.5, -0.28))
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _tabela(dados, larguras, cab_cor=AZUL, colunas_texto=1):
    cab = ParagraphStyle("cab", fontName="DejaVu-Bold", fontSize=8, leading=10, textColor=colors.white)
    dados = [[Paragraph(str(x), cab) for x in dados[0]]] + dados[1:]
    t = Table(dados, colWidths=larguras, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(cab_cor)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f9")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d0d7e0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (colunas_texto, 1), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def gerar_pdf(problema: dict, res: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
        title="Relatório BWM", author="SAD 2026.2 - BWM",
    )
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontName="DejaVu-Bold", fontSize=17, alignment=TA_LEFT, textColor=colors.HexColor(AZUL))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="DejaVu-Bold", fontSize=12, textColor=colors.HexColor(AZUL), spaceBefore=10)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontName="DejaVu", fontSize=9.5, leading=13.5)
    small = ParagraphStyle("s", parent=body, fontSize=8, textColor=colors.HexColor(CINZA), leading=11)

    nl, lin, ce = res["nao_linear"], res["linear"], res["consistencia_entrada"]
    nomes = res["criterios"]
    crit_in = {c["nome"]: c for c in problema["criterios"]}
    agora = datetime.now(ZoneInfo("America/Recife")).strftime("%d/%m/%Y %H:%M")
    s = []
    s.append(Paragraph("Relatório de decisão: Best-Worst Method (BWM)", h1))
    s.append(Paragraph(f"{problema.get('titulo') or 'Problema sem título'} · gerado em {agora}", small))
    s.append(Spacer(1, 8))

    if res["ranking"]:
        top = res["ranking"][0]
        s.append(Paragraph(
            f"<b>Melhor opção: {top['alternativa']}</b> (pontuação {_num(top['pontuacao'], 3)}). "
            f"O critério que mais pesou foi <b>{nomes[max(range(len(nomes)), key=lambda i: nl['pesos'][i])]}</b>.",
            body))
    s.append(Paragraph(
        f"Critério mais importante: <b>{res['melhor']}</b>. Menos importante: <b>{res['pior']}</b>. "
        f"Erro máximo ξ* = {_num(nl['xi'])}; taxa de consistência CR = {_num(nl['taxa_consistencia'])} "
        f"({_interpretar_cr(nl['taxa_consistencia'])}).", body))

    s.append(Paragraph("1. Comparações informadas", h2))
    dados = [["Critério", "Sentido", f"{res['melhor']} sobre ele (a<sub>Bj</sub>)", f"Ele sobre {res['pior']} (a<sub>jW</sub>)"]]
    for n in nomes:
        c = crit_in[n]
        dados.append([n, "maior é melhor" if c["sentido"] == "max" else "menor é melhor",
                      _num(c["melhor_sobre"], 0 if float(c["melhor_sobre"]).is_integer() else 2),
                      _num(c["sobre_pior"], 0 if float(c["sobre_pior"]).is_integer() else 2)])
    s.append(_tabela(dados, [5.2 * cm, 3.2 * cm, 4.3 * cm, 4.3 * cm], colunas_texto=2))
    if ce["mais_incoerente"]:
        linha = next(x for x in ce["por_criterio"] if x["criterio"] == ce["mais_incoerente"])
        s.append(Spacer(1, 4))
        s.append(Paragraph(
            f"Ponto a revisar: pelas respostas sobre <b>{linha['criterio']}</b>, o mais importante deveria valer "
            f"{_num(linha['produto'], 1)}× o menos importante, mas foi informado {_num(linha['esperado'], 0)}×. "
            f"CR de entrada (Liang et al., 2020) = {_num(ce['cr'])}.", small))

    s.append(Paragraph("2. Pesos dos critérios", h2))
    s.append(Image(_grafico_pesos(res), width=16.5 * cm, height=16.5 * cm * (0.55 * len(nomes) + 1.0) / 7.2))
    dados = [["Critério", "Peso (não linear)", "Intervalo ótimo", "Peso (linear)"]]
    for j, n in enumerate(nomes):
        lo, hi = nl["intervalos"][j]
        dados.append([n, _num(nl["pesos"][j]), f"[{_num(lo)}; {_num(hi)}]", _num(lin["pesos"][j])])
    s.append(_tabela(dados, [5.6 * cm, 3.4 * cm, 4.6 * cm, 3.4 * cm]))
    s.append(Spacer(1, 3))
    nota = ("Há mais de uma combinação de pesos com o mesmo erro mínimo, por isso cada peso tem um intervalo; "
            "o valor mostrado é a solução ótima mais próxima do centro dos intervalos."
            if nl["multiplos_otimos"] else "A solução ótima é única (intervalo de largura zero).")
    s.append(Paragraph(f"{nota} Modelo linear: ξL = {_num(lin['xi'])}.", small))

    if res["ranking"]:
        bloco = [Paragraph("3. Ranking das alternativas", h2)]
        bloco.append(Image(_grafico_ranking(res), width=16.5 * cm, height=16.5 * cm * (0.5 * len(res['ranking']) + 1.6) / 7.2))
        s.append(KeepTogether(bloco))
        dados = [["Posição", "Alternativa", "Pontuação", "Posição (pesos lineares)"]]
        pos_lin = {r["alternativa"]: r["posicao"] for r in res["ranking_linear"]}
        for r in res["ranking"]:
            dados.append([f"{r['posicao']}º", r["alternativa"], _num(r["pontuacao"]), f"{pos_lin[r['alternativa']]}º"])
        s.append(_tabela(dados, [2.2 * cm, 6.4 * cm, 3.4 * cm, 5.0 * cm], colunas_texto=2))
        s.append(Spacer(1, 3))
        lider = res["ranking"][0]["alternativa"]
        faixas = sorted(res["sensibilidade"], key=lambda x: min(x["peso_atual"] - x["estavel_de"], x["estavel_ate"] - x["peso_atual"]))
        texto_faixas = "; ".join(
            f"{x['criterio']}: de {x['estavel_de']*100:.0f}% a {x['estavel_ate']*100:.0f}% (hoje {x['peso_atual']*100:.0f}%)"
            for x in faixas)
        s.append(Paragraph(
            "Cada valor foi normalizado entre 0 e 1 (1 = melhor valor da coluna) e multiplicado pelo peso do critério.",
            small))
        s.append(Paragraph("Análise de sensibilidade", h2))
        s.append(Paragraph(
            f"Faixa de peso em que <b>{lider}</b> continua em 1º lugar, mudando um critério de cada vez e "
            f"reescalando os outros na mesma proporção (do mais sensível para o menos): {texto_faixas}.", body))

    s.append(Paragraph("Como o BWM funciona", h2))
    s.append(Paragraph(
        "O decisor escolhe o critério mais importante (B) e o menos importante (W) e dá notas de 1 a 9 para "
        "quanto B é preferido a cada critério (a<sub>Bj</sub>) e quanto cada critério é preferido a W (a<sub>jW</sub>). "
        "O modelo procura os pesos em que as razões w<sub>B</sub>/w<sub>j</sub> e w<sub>j</sub>/w<sub>W</sub> fiquem o mais "
        "perto possível dessas notas, minimizando o maior erro ξ. A taxa de consistência CR = ξ*/CI compara esse erro "
        "com o maior erro possível para o mesmo a<sub>BW</sub>: quanto mais perto de 0, mais coerentes as respostas.",
        body))
    s.append(Spacer(1, 6))
    s.append(Paragraph(
        "Referências: Rezaei, J. (2015). Best-worst multi-criteria decision-making method. Omega, 53, 49-57. "
        "doi:10.1016/j.omega.2014.11.009 · Rezaei, J. (2016). Best-worst multi-criteria decision-making method: "
        "Some properties and a linear model. Omega, 64, 126-130. doi:10.1016/j.omega.2015.12.001", small))
    doc.build(s)
    return buf.getvalue()


def _interpretar_cr(cr: float) -> str:
    if cr <= 0.1:
        return "boa consistência"
    if cr <= 0.25:
        return "consistência aceitável"
    return "respostas pouco coerentes; vale revisar"
