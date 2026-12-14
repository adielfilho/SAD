"""Geração de relatório PDF (ReportLab + Matplotlib Agg) com gráficos IRM e proeminência."""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any

import matplotlib
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

matplotlib.use("Agg")


def _render_irm_png(result: dict[str, Any]) -> bytes:
    factors: list[str] = result.get("factors", [])
    prominence: list[float] = result.get("prominence", [])
    relation: list[float] = result.get("relation", [])
    arrows: list[dict[str, Any]] = result.get("arrows", [])
    mean_prom = float(result.get("mean_prominence", 0.0))

    fig = Figure(figsize=(6.4, 4.2), dpi=150)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    ax.axhline(0.0, color="#64748b", linestyle="--", linewidth=0.9)
    ax.axvline(mean_prom, color="#94a3b8", linestyle=":", linewidth=0.9)

    max_t = max((a["t"] for a in arrows), default=1.0) or 1.0
    for arrow in arrows[:30]:
        i, j, t_val = arrow["i"], arrow["j"], arrow["t"]
        if i == j:
            continue
        lw = 0.7 + 1.5 * (t_val / max_t)
        ax.annotate(
            "",
            xy=(prominence[j], relation[j]),
            xytext=(prominence[i], relation[i]),
            arrowprops={
                "arrowstyle": "->",
                "color": "#94a3b8",
                "alpha": 0.55,
                "lw": lw,
                "shrinkA": 7,
                "shrinkB": 7,
                "connectionstyle": "arc3,rad=0.08",
            },
        )

    # Paleta segura para daltonismo + marcadores distintos (círculo = Causa, triângulo = Efeito)
    for idx, name in enumerate(factors):
        is_cause = relation[idx] > 1e-12
        color = "#0072B2" if is_cause else "#D55E00"
        marker = "o" if is_cause else "^"
        ax.scatter(
            prominence[idx],
            relation[idx],
            c=color,
            marker=marker,
            s=65,
            zorder=4,
            edgecolors="#0f172a",
            linewidths=0.6,
        )
        short = name if len(name) <= 18 else f"{name[:16]}…"
        ax.annotate(
            short,
            (prominence[idx], relation[idx]),
            textcoords="offset points",
            xytext=(5, 5),
            fontsize=7.5,
            color="#0f172a",
        )

    ax.set_title("IRM — Mapa de Relações de Influência", fontsize=10, fontweight="bold")
    ax.set_xlabel("Proeminência (R + C)", fontsize=9)
    ax.set_ylabel("Relação (R - C)", fontsize=9)
    ax.grid(True, linestyle=":", alpha=0.35)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    return buf.getvalue()


def _render_prominence_png(result: dict[str, Any]) -> bytes:
    factors: list[str] = result.get("factors", [])
    prominence: list[float] = result.get("prominence", [])
    relation: list[float] = result.get("relation", [])

    order = sorted(range(len(factors)), key=lambda i: prominence[i], reverse=True)[:15]
    labels = [factors[i][:22] for i in reversed(order)]
    vals = [prominence[i] for i in reversed(order)]
    bar_colors = ["#0072B2" if relation[i] > 1e-12 else "#D55E00" for i in reversed(order)]

    fig = Figure(figsize=(6.4, max(2.8, 0.32 * len(labels) + 1.0)), dpi=150)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)

    ax.barh(labels, vals, color=bar_colors, edgecolor="#1e293b", linewidth=0.4)
    ax.set_title("Proeminência (R + C) — Azul: Causa | Laranja: Efeito", fontsize=9.5)
    ax.set_xlabel("R + C", fontsize=8.5)
    ax.tick_params(axis="both", labelsize=7.5)
    ax.grid(axis="x", linestyle=":", alpha=0.4)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    return buf.getvalue()


def export_result_to_pdf(
    result: dict[str, Any], *, kind: str = "classic", title: str | None = None
) -> bytes:
    """Gera relatório PDF completo em bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DematelTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "DematelH2",
        parent=styles["Heading2"],
        fontSize=11.5,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "DematelBody",
        parent=styles["Normal"],
        fontSize=9,
        leading=12.5,
        textColor=colors.HexColor("#334155"),
    )

    mode_label = "DEMATEL Hierárquico (IDR)" if kind == "hierarchical" else "DEMATEL Clássico"
    report_title = title or f"Relatório de Análise — {mode_label}"

    story: list[Any] = [
        Paragraph(report_title, title_style),
        Paragraph(
            f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')} · "
            f"s = {float(result.get('s', 0.0)):.4f} · "
            f"ε = {float(result.get('epsilon', 0.0)):g} · "
            f"θ = {float(result.get('theta', 0.0)):.4f}"
            + (f" · μ = {float(result['mu']):.4f}" if result.get("mu") is not None else ""),
            body_style,
        ),
        Spacer(1, 0.25 * cm),
    ]

    judgments = result.get("judgments")
    if judgments:
        story.append(
            Paragraph(
                f"Esforço de julgamento: {judgments['needed']} comparações "
                f"(equivalente clássico: {judgments['classic_equivalent']}, "
                f"razão: {judgments['ratio'] * 100:.1f}%).",
                body_style,
            )
        )

    for warn in result.get("warnings", []):
        story.append(Spacer(1, 0.12 * cm))
        story.append(Paragraph(f"<b>Aviso:</b> {warn}", body_style))

    story.append(
        Paragraph("1. Síntese dos Fatores (R, C, Proeminência, Relação e Pesos)", h2_style)
    )

    factors: list[str] = result.get("factors", [])
    r_vals: list[float] = result.get("R", [])
    c_vals: list[float] = result.get("C", [])
    prominence: list[float] = result.get("prominence", [])
    relation: list[float] = result.get("relation", [])
    roles: list[str] = result.get("roles", [])
    quadrants: list[str] = result.get("quadrants", [])
    weights: list[float] = result.get("weights", [])

    rows: list[list[str]] = [["Fator", "R", "C", "R+C", "R-C", "Papel", "Quadrante", "Peso"]]
    for idx, factor in enumerate(factors):
        rows.append(
            [
                factor[:24],
                f"{r_vals[idx]:.3f}",
                f"{c_vals[idx]:.3f}",
                f"{prominence[idx]:.3f}",
                f"{relation[idx]:+.3f}",
                roles[idx],
                quadrants[idx],
                f"{weights[idx]:.3f}",
            ]
        )

    table = Table(rows, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 1), (4, -1), "RIGHT"),
                ("ALIGN", (7, 1), (7, -1), "RIGHT"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 0.3 * cm))

    story.append(Paragraph("2. Mapa de Relações de Influência (IRM)", h2_style))
    irm_img = Image(io.BytesIO(_render_irm_png(result)), width=16.5 * cm, height=10.8 * cm)
    story.append(irm_img)
    story.append(Spacer(1, 0.25 * cm))

    story.append(Paragraph("3. Ranking de Proeminência (R + C)", h2_style))
    prom_png = _render_prominence_png(result)
    bar_h = min(14.0, max(5.5, 0.65 * min(len(factors), 15) + 2.0))
    story.append(Image(io.BytesIO(prom_png), width=16.5 * cm, height=bar_h * cm))

    t_matrix: list[list[float]] = result.get("T", [])
    if t_matrix and len(factors) <= 10:
        story.append(Spacer(1, 0.25 * cm))
        story.append(Paragraph("4. Matriz de Influência Total (T)", h2_style))
        short_names = [f[:10] for f in factors]
        t_rows = [["", *short_names]]
        for idx, name in enumerate(short_names):
            t_rows.append([name, *[f"{val:.3f}" for val in t_matrix[idx]]])
        t_table = Table(t_rows, repeatRows=1)
        t_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
                ]
            )
        )
        story.append(t_table)
    elif t_matrix:
        story.append(Spacer(1, 0.2 * cm))
        story.append(
            Paragraph(
                f"Nota: A matriz T completa ({len(factors)}×{len(factors)}) foi omitida do PDF "
                "para manter a legibilidade; utilize a exportação CSV para obter todas as células.",
                body_style,
            )
        )

    doc.build(story)
    return buf.getvalue()
