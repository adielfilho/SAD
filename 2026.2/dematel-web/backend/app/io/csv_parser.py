"""Importação e validação de arquivos CSV/ZIP para DEMATEL clássico e hierárquico."""

from __future__ import annotations

import csv
import io
import zipfile
from collections import OrderedDict
from typing import Any

from app.core.dematel_classic import MAX_FACTORS
from app.core.exceptions import DematelCoreError

MAX_UPLOAD_BYTES = 1_048_576  # 1 MB


def _decode_bytes(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DematelCoreError(
        code="INVALID_ENCODING",
        message="Não foi possível decodificar o arquivo (use UTF-8 ou Latin-1).",
        field="file",
    )


def _detect_delimiter(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            semi = stripped.count(";")
            comma = stripped.count(",")
            if semi > 0 and semi >= comma:
                return ";"
            if comma > 0:
                return ","
            break
    return ";"


def _parse_float(raw: str, line_no: int, col_no: int) -> float:
    cleaned = raw.strip().replace(",", ".")
    if not cleaned:
        raise DematelCoreError(
            code="CSV_EMPTY_CELL",
            message=f"Célula vazia na linha {line_no}, coluna {col_no}.",
            field="file",
        )
    try:
        val = float(cleaned)
    except ValueError as exc:
        raise DematelCoreError(
            code="CSV_INVALID_NUMBER",
            message=(
                f"Valor numérico inválido na linha {line_no}, coluna {col_no}: '{raw.strip()}'."
            ),
            field="file",
        ) from exc
    return val


def _read_rows(text: str) -> list[list[str]]:
    delimiter = _detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [[cell.strip() for cell in row] for row in reader if any(c.strip() for c in row)]
    if not rows:
        raise DematelCoreError(
            code="EMPTY_FILE",
            message="O arquivo CSV está vazio.",
            field="file",
        )
    return rows


def _parse_square_csv_rows(
    rows: list[list[str]], *, label_prefix: str = ""
) -> tuple[list[str], list[list[float]]]:
    if len(rows) < 3:
        raise DematelCoreError(
            code="CSV_TOO_FEW_ROWS",
            message=f"{label_prefix}A matriz CSV precisa de cabeçalho e pelo menos 2 fatores.",
            field="file",
        )

    header = rows[0]
    if len(header) < 3:
        raise DematelCoreError(
            code="CSV_TOO_FEW_COLUMNS",
            message=f"{label_prefix}O cabeçalho CSV precisa da coluna de rótulos e >= 2 fatores.",
            field="file",
        )

    col_labels = [lbl.strip() for lbl in header[1:]]
    n = len(col_labels)
    if n > MAX_FACTORS:
        raise DematelCoreError(
            code="INVALID_FACTOR_COUNT",
            message=f"{label_prefix}Quantidade máxima de {MAX_FACTORS} fatores excedida.",
            field="file",
        )

    if len(rows) - 1 != n:
        raise DematelCoreError(
            code="NON_SQUARE_MATRIX",
            message=(
                f"{label_prefix}A matriz tem {n} colunas no cabeçalho, mas {len(rows) - 1} "
                "linhas de dados."
            ),
            field="file",
        )

    matrix: list[list[float]] = []
    for r_idx, row in enumerate(rows[1:], start=2):
        if len(row) != n + 1:
            raise DematelCoreError(
                code="NON_SQUARE_MATRIX",
                message=(
                    f"{label_prefix}Linha {r_idx} possui {len(row)} colunas "
                    f"(esperado: {n + 1})."
                ),
                field="file",
            )
        row_label = row[0].strip()
        expected_label = col_labels[r_idx - 2]
        if row_label != expected_label:
            raise DematelCoreError(
                code="CSV_LABEL_MISMATCH",
                message=(
                    f"{label_prefix}Linha {r_idx}, coluna 1: rótulo '{row_label}' difere do "
                    f"cabeçalho '{expected_label}'."
                ),
                field="file",
            )
        parsed_row = [
            _parse_float(cell, line_no=r_idx, col_no=c_idx)
            for c_idx, cell in enumerate(row[1:], start=2)
        ]
        matrix.append(parsed_row)

    return col_labels, matrix


def _is_classic_long_header(header: list[str]) -> bool:
    normalized = [h.lower().strip() for h in header]
    if len(normalized) == 4 and normalized[0] in {"especialista", "expert"}:
        return True
    if len(normalized) == 4 and normalized[1] in {"de", "from", "origem"}:
        return True
    return False


def _parse_classic_long(rows: list[list[str]]) -> dict[str, Any]:
    experts: OrderedDict[str, dict[tuple[str, str], float]] = OrderedDict()
    factors_order: OrderedDict[str, None] = OrderedDict()

    for line_no, row in enumerate(rows[1:], start=2):
        if len(row) < 4:
            raise DematelCoreError(
                code="CSV_INVALID_ROW",
                message=(
                    f"Linha {line_no}: formato longo requer 4 colunas "
                    "(especialista;de;para;nota)."
                ),
                field="file",
            )
        exp, src, dst, score_raw = row[0], row[1], row[2], row[3]
        if not exp or not src or not dst:
            raise DematelCoreError(
                code="CSV_EMPTY_CELL",
                message=f"Linha {line_no}: especialista, origem e destino não podem ser vazios.",
                field="file",
            )
        score = _parse_float(score_raw, line_no=line_no, col_no=4)
        factors_order.setdefault(src, None)
        factors_order.setdefault(dst, None)
        experts.setdefault(exp, {})[(src, dst)] = score

    factors = list(factors_order.keys())
    n = len(factors)
    if n < 2 or n > MAX_FACTORS:
        raise DematelCoreError(
            code="INVALID_FACTOR_COUNT",
            message=f"Número de fatores encontrados ({n}) deve estar entre 2 e {MAX_FACTORS}.",
            field="file",
        )

    matrices: list[list[list[float]]] = []
    missing_filled = 0
    for pairs in experts.values():
        mat = [[0.0 for _ in range(n)] for _ in range(n)]
        for i, src in enumerate(factors):
            for j, dst in enumerate(factors):
                if (src, dst) in pairs:
                    mat[i][j] = pairs[(src, dst)]
                elif i != j:
                    missing_filled += 1
        matrices.append(mat)

    warnings: list[str] = []
    if missing_filled > 0:
        warnings.append(
            f"{missing_filled} pares fora da diagonal não informados no CSV longo "
            "foram preenchidos com 0."
        )
    if len(matrices) > 1:
        warnings.append(
            f"Importadas {len(matrices)} matrizes de especialistas: {', '.join(experts.keys())}."
        )

    return {
        "kind": "classic",
        "factors": factors,
        "matrices": matrices,
        "expert_names": list(experts.keys()),
        "warnings": warnings,
    }


def _parse_hierarchical_long(rows: list[list[str]]) -> dict[str, Any]:
    header = [h.lower().strip() for h in rows[0]]
    has_rule_col = len(header) >= 6 and header[0] in {"regra", "rule"}
    expected_cols = 6 if has_rule_col else 5
    if len(header) < expected_cols:
        raise DematelCoreError(
            code="CSV_INVALID_HEADER",
            message=(
                "CSV hierárquico longo deve ter colunas "
                "'nivel;subsistema;de;para;nota' (ou com coluna inicial 'regra')."
            ),
            field="file",
        )

    rules_data: OrderedDict[str, dict[str, Any]] = OrderedDict()
    for line_no, row in enumerate(rows[1:], start=2):
        if len(row) < expected_cols:
            raise DematelCoreError(
                code="CSV_INVALID_ROW",
                message=f"Linha {line_no}: esperado {expected_cols} colunas.",
                field="file",
            )
        offset = 1 if has_rule_col else 0
        rule_name = row[0] if has_rule_col else "regra_1"
        level_raw = row[offset].lower()
        sub_name = row[offset + 1]
        src = row[offset + 2]
        dst = row[offset + 3]
        score = _parse_float(row[offset + 4], line_no=line_no, col_no=offset + 5)

        bucket = rules_data.setdefault(
            rule_name,
            {
                "sub_order": OrderedDict(),
                "sup_pairs": {},
                "sub_factors": OrderedDict(),
                "sub_pairs": {},
            },
        )
        if level_raw in {"superior", "super", "macro", "1"}:
            bucket["sub_order"].setdefault(src, None)
            bucket["sub_order"].setdefault(dst, None)
            bucket["sup_pairs"][(src, dst)] = score
        elif level_raw in {"interno", "local", "fatores", "2"}:
            if not sub_name:
                raise DematelCoreError(
                    code="CSV_EMPTY_CELL",
                    message=f"Linha {line_no}, coluna {offset + 2}: informe o nome do subsistema.",
                    field="file",
                )
            bucket["sub_order"].setdefault(sub_name, None)
            bucket["sub_factors"].setdefault(sub_name, OrderedDict())
            bucket["sub_factors"][sub_name].setdefault(src, None)
            bucket["sub_factors"][sub_name].setdefault(dst, None)
            bucket["sub_pairs"].setdefault(sub_name, {})[(src, dst)] = score
        else:
            raise DematelCoreError(
                code="CSV_INVALID_LEVEL",
                message=(
                    f"Linha {line_no}, coluna {offset + 1}: nível inválido '{row[offset]}'. "
                    "Use 'superior' ou 'interno'."
                ),
                field="file",
            )

    built_rules: list[dict[str, Any]] = []
    warnings: list[str] = []
    for _r_name, bucket in rules_data.items():
        sub_names = list(bucket["sub_order"].keys())
        p = len(sub_names)
        if p < 2:
            raise DematelCoreError(
                code="INVALID_SUBSYSTEM_COUNT",
                message="O CSV hierárquico precisa definir pelo menos 2 subsistemas.",
                field="file",
            )
        x_sup = [[0.0 for _ in range(p)] for _ in range(p)]
        for i, s_src in enumerate(sub_names):
            for j, s_dst in enumerate(sub_names):
                x_sup[i][j] = bucket["sup_pairs"].get((s_src, s_dst), 0.0)

        subsystems: list[dict[str, Any]] = []
        for s_name in sub_names:
            f_dict = bucket["sub_factors"].get(s_name)
            if not f_dict or len(f_dict) < 2:
                raise DematelCoreError(
                    code="INVALID_SUBSYSTEM",
                    message=f"O subsistema '{s_name}' precisa de pelo menos 2 fatores internos.",
                    field="file",
                )
            factors = list(f_dict.keys())
            n_q = len(factors)
            pairs = bucket["sub_pairs"].get(s_name, {})
            x_q = [[0.0 for _ in range(n_q)] for _ in range(n_q)]
            for i, f_src in enumerate(factors):
                for j, f_dst in enumerate(factors):
                    x_q[i][j] = pairs.get((f_src, f_dst), 0.0)
            subsystems.append({"name": s_name, "factors": factors, "X": x_q})

        built_rules.append(
            {"weight": 1.0 / len(rules_data), "X_sup": x_sup, "subsystems": subsystems}
        )

    if len(built_rules) == 1:
        return {
            "kind": "hierarchical",
            "subsystems": built_rules[0]["subsystems"],
            "X_sup": built_rules[0]["X_sup"],
            "epsilon": 1e-5,
            "warnings": warnings,
        }

    warnings.append(
        f"Importadas {len(built_rules)} regras com pesos uniformes ({1.0 / len(built_rules):.3f})."
    )
    return {
        "kind": "hierarchical",
        "rules": built_rules,
        "epsilon": 1e-5,
        "warnings": warnings,
    }


def _parse_zip_archive(raw: bytes, kind: str) -> dict[str, Any]:
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile as exc:
        raise DematelCoreError(
            code="INVALID_ZIP",
            message="Arquivo ZIP inválido ou corrompido.",
            field="file",
        ) from exc

    csv_entries = [
        info
        for info in zf.infolist()
        if not info.is_dir()
        and info.filename.lower().endswith(".csv")
        and not info.filename.startswith("__MACOSX")
    ]
    if not csv_entries:
        raise DematelCoreError(
            code="EMPTY_ZIP",
            message="O arquivo ZIP não contém arquivos .csv.",
            field="file",
        )

    if kind == "classic":
        matrices: list[list[list[float]]] = []
        ref_factors: list[str] | None = None
        expert_names: list[str] = []
        for entry in sorted(csv_entries, key=lambda item: item.filename):
            rows = _read_rows(_decode_bytes(zf.read(entry)))
            factors, mat = _parse_square_csv_rows(
                rows, label_prefix=f"[{entry.filename}] "
            )
            if ref_factors is None:
                ref_factors = factors
            elif factors != ref_factors:
                raise DematelCoreError(
                    code="INCONSISTENT_FACTORS",
                    message=(
                        f"[{entry.filename}] Os fatores diferem do primeiro arquivo do ZIP."
                    ),
                    field="file",
                )
            matrices.append(mat)
            expert_names.append(entry.filename.rsplit("/", 1)[-1].removesuffix(".csv"))

        return {
            "kind": "classic",
            "factors": ref_factors,
            "matrices": matrices,
            "expert_names": expert_names,
            "warnings": [f"Importadas {len(matrices)} matrizes do arquivo ZIP."],
        }

    # Hierárquico via ZIP: busca X_sup.csv / superior.csv e matrizes dos subsistemas
    parsed_tables: dict[str, tuple[list[str], list[list[float]]]] = {}
    sup_key: str | None = None
    for entry in csv_entries:
        base = entry.filename.rsplit("/", 1)[-1].removesuffix(".csv")
        rows = _read_rows(_decode_bytes(zf.read(entry)))
        labels, mat = _parse_square_csv_rows(rows, label_prefix=f"[{entry.filename}] ")
        parsed_tables[base] = (labels, mat)
        if base.lower() in {"x_sup", "superior", "sup"}:
            sup_key = base

    if sup_key is None:
        raise DematelCoreError(
            code="MISSING_X_SUP",
            message=(
                "O ZIP hierárquico deve conter 'X_sup.csv' (ou 'superior.csv') "
                "com os nomes dos subsistemas."
            ),
            field="file",
        )

    sub_names, x_sup = parsed_tables[sup_key]
    lower_map = {k.lower(): k for k in parsed_tables}
    subsystems: list[dict[str, Any]] = []
    for sub_name in sub_names:
        match_key = sub_name if sub_name in parsed_tables else lower_map.get(sub_name.lower())
        if match_key is None:
            raise DematelCoreError(
                code="MISSING_SUBSYSTEM_CSV",
                message=f"Falta o arquivo '{sub_name}.csv' no ZIP para o subsistema '{sub_name}'.",
                field="file",
            )
        factors, x_q = parsed_tables[match_key]
        subsystems.append({"name": sub_name, "factors": factors, "X": x_q})

    return {
        "kind": "hierarchical",
        "subsystems": subsystems,
        "X_sup": x_sup,
        "epsilon": 1e-5,
        "warnings": [],
    }


def parse_uploaded_file(
    raw: bytes, *, filename: str = "", kind: str = "classic"
) -> dict[str, Any]:
    """Faz o parsing de CSV ou ZIP para payload pronto do /solve correspondente."""
    if len(raw) == 0:
        raise DematelCoreError(
            code="EMPTY_FILE",
            message="O arquivo enviado está vazio.",
            field="file",
        )
    if len(raw) > MAX_UPLOAD_BYTES:
        raise DematelCoreError(
            code="FILE_TOO_LARGE",
            message="O arquivo excede o limite máximo de 1 MB.",
            field="file",
        )

    is_zip = filename.lower().endswith(".zip") or raw.startswith(b"PK\x03\x04")
    if is_zip:
        return _parse_zip_archive(raw, kind=kind)

    text = _decode_bytes(raw)
    rows = _read_rows(text)

    if kind == "classic":
        if _is_classic_long_header(rows[0]):
            return _parse_classic_long(rows)
        factors, matrix = _parse_square_csv_rows(rows)
        return {
            "kind": "classic",
            "factors": factors,
            "matrices": [matrix],
            "warnings": [],
        }

    if kind == "hierarchical":
        return _parse_hierarchical_long(rows)

    raise DematelCoreError(
        code="INVALID_IMPORT_KIND",
        message="Parâmetro 'kind' deve ser 'classic' ou 'hierarchical'.",
        field="kind",
    )
