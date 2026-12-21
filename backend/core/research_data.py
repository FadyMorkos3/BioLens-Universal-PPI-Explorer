from __future__ import annotations

import math
import re
from typing import Any

from fastapi import HTTPException


ALIASES = {
    "gene": {"gene", "symbol", "genesymbol", "targetgene"},
    "log2_fold_change": {"log2fc", "log2foldchange", "log2_fold_change", "logfc"},
    "adjusted_p_value": {"padj", "fdr", "adjp", "adjustedpvalue", "adjusted_p_value", "qvalue"},
    "p_value": {"pvalue", "p_value", "pval"},
    "compound": {"compound", "drug", "drugname", "compoundname", "ligand"},
    "target": {"target", "targetgene", "protein", "gene"},
    "docking_score": {"dockingscore", "score", "vinascore", "scorekcalmol", "docking_score"},
    "endpoint": {"endpoint", "property", "measure", "metric"},
    "value": {"value", "result", "prediction", "measurement"},
    "metric": {"metric", "measure", "property"},
    "time": {"time", "timeps", "time_ns", "frame"},
    "source": {"source", "database", "reference"},
}


def _key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().casefold())


def _canonicalize(row: dict[str, Any]) -> dict[str, Any]:
    lookup = {_key(column): column for column in row}
    output = {str(k).strip(): v for k, v in row.items()}
    for canonical, aliases in ALIASES.items():
        for alias in aliases:
            original = lookup.get(_key(alias))
            if original is not None and canonical not in output:
                output[canonical] = row[original]
                break
    return output


def _number(value: Any, field: str, row_number: int, *, required: bool = True) -> float | None:
    if value is None or str(value).strip() == "":
        if required:
            raise HTTPException(422, f"Row {row_number}: {field} is required")
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise HTTPException(422, f"Row {row_number}: {field} must be numeric")
    if not math.isfinite(number):
        raise HTTPException(422, f"Row {row_number}: {field} must be finite")
    return number


def validate_dataset(kind: str, rows: list[dict[str, Any]], metadata: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if kind not in {"expression", "drug_targets", "admet", "docking", "molecular_dynamics"}:
        raise HTTPException(422, "Unsupported research data type")
    if not rows:
        raise HTTPException(422, "The uploaded table has no data rows")
    if len(rows) > 50000:
        raise HTTPException(413, "A research table may contain at most 50,000 rows")
    if any(not isinstance(row, dict) for row in rows):
        raise HTTPException(422, "Research data must be a table of objects")
    normalized = [_canonicalize(row) for row in rows]
    meta = dict(metadata)

    if kind == "expression":
        required = {"gene", "log2_fold_change", "adjusted_p_value"}
        fdr = float(meta.get("fdr_threshold", 0.05))
        fold = float(meta.get("log2fc_threshold", 1.0))
        if not 0 < fdr <= 1 or fold < 0:
            raise HTTPException(422, "Expression thresholds must be FDR in (0, 1] and log2FC ≥ 0")
        for index, row in enumerate(normalized, 2):
            missing = [field for field in required if row.get(field) is None or str(row[field]).strip() == ""]
            if missing:
                raise HTTPException(422, f"Row {index}: missing required expression columns: {', '.join(sorted(missing))}")
            row["gene"] = str(row["gene"]).strip()
            row["log2_fold_change"] = _number(row["log2_fold_change"], "log2 fold change", index)
            row["adjusted_p_value"] = _number(row["adjusted_p_value"], "adjusted p-value", index)
            if not 0 <= row["adjusted_p_value"] <= 1:
                raise HTTPException(422, f"Row {index}: adjusted p-value must be between 0 and 1")
            row["p_value"] = _number(row.get("p_value"), "p-value", index, required=False)
            is_significant = row["adjusted_p_value"] <= fdr
            row["differential_status"] = ("upregulated" if is_significant and row["log2_fold_change"] >= fold else
                "downregulated" if is_significant and row["log2_fold_change"] <= -fold else
                "not significant" if not is_significant else "below fold-change threshold")
        meta.update({"fdr_threshold": fdr, "log2fc_threshold": fold,
            "classification": "Imported log2 fold changes and adjusted p-values classified using the stated thresholds; no differential expression was computed by this app."})

    elif kind == "drug_targets":
        for index, row in enumerate(normalized, 2):
            if not str(row.get("compound", "")).strip() or not str(row.get("target", "")).strip():
                raise HTTPException(422, f"Row {index}: drug/compound and target are required")
            row["compound"] = str(row["compound"]).strip()
            row["target"] = str(row["target"]).strip()
            row["source"] = str(row.get("source", "")).strip()

    elif kind == "admet":
        for index, row in enumerate(normalized, 2):
            if not str(row.get("compound", "")).strip() or not str(row.get("endpoint", "")).strip() or "value" not in row:
                raise HTTPException(422, f"Row {index}: compound, endpoint, and value are required")
            row["compound"] = str(row["compound"]).strip()
            row["endpoint"] = str(row["endpoint"]).strip()

    elif kind == "docking":
        for index, row in enumerate(normalized, 2):
            if not str(row.get("compound", "")).strip() or not str(row.get("target", "")).strip():
                raise HTTPException(422, f"Row {index}: compound and target are required")
            row["compound"] = str(row["compound"]).strip()
            row["target"] = str(row["target"]).strip()
            row["docking_score"] = _number(row.get("docking_score"), "docking score", index, required=False)
            if row["docking_score"] is None and not str(row.get("status", "")).strip():
                raise HTTPException(422, f"Row {index}: provide a docking score or an explicit job status")
            row["status"] = str(row.get("status", "complete" if row["docking_score"] is not None else "unknown")).strip()
            row["score_unit"] = str(row.get("score_unit", "kcal/mol")).strip()

    else:
        for index, row in enumerate(normalized, 2):
            if not str(row.get("metric", "")).strip():
                raise HTTPException(422, f"Row {index}: metric is required")
            row["metric"] = str(row["metric"]).strip()
            row["time"] = _number(row.get("time"), "time", index)
            row["value"] = _number(row.get("value"), "value", index)
            row["unit"] = str(row.get("unit", "")).strip()

    meta["row_count"] = len(normalized)
    meta["values_are_imported"] = True
    return normalized, meta
