from __future__ import annotations

import io
import json
import os
import re
import uuid
import csv
from urllib.parse import quote
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.core.analyzer import build_analysis
from backend.core import auth, database, reports
from backend.core.gene_sets import compare_gene_sets
from backend.core.research_data import validate_dataset
from backend.schemas import (AnalysisRequest, CompareRequest, DiseaseSearchRequest,
    DrugInteractionRequest, GeneSetIntersectionRequest, MapRequest,
    ResearchDataImportRequest, UpdateAnalysisRequest)
from backend.services import providers

app = FastAPI(title="Universal PPI Explorer API", version="1.0.0",
              description="Universal, evidence-aware protein association network analysis API")
CORS_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"] + [
    origin.strip().rstrip("/") for origin in os.getenv("PPI_CORS_ORIGINS", "").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS,
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
database.init_db()

SPECIES = [
    {"name": "Homo sapiens", "common_name": "Human", "taxon_id": 9606, "gprofiler_id": "hsapiens"},
    {"name": "Mus musculus", "common_name": "Mouse", "taxon_id": 10090, "gprofiler_id": "mmusculus"},
    {"name": "Rattus norvegicus", "common_name": "Rat", "taxon_id": 10116, "gprofiler_id": "rnorvegicus"},
    {"name": "Danio rerio", "common_name": "Zebrafish", "taxon_id": 7955, "gprofiler_id": "drerio"},
    {"name": "Drosophila melanogaster", "common_name": "Fruit fly", "taxon_id": 7227, "gprofiler_id": "dmelanogaster"},
    {"name": "Caenorhabditis elegans", "common_name": "Nematode", "taxon_id": 6239, "gprofiler_id": "celegans"},
    {"name": "Saccharomyces cerevisiae", "common_name": "Yeast", "taxon_id": 4932, "gprofiler_id": "scerevisiae"},
    {"name": "Escherichia coli K-12", "common_name": "E. coli", "taxon_id": 511145, "gprofiler_id": None},
]


def _unique(values: list[str]) -> tuple[list[str], list[str]]:
    clean, seen, duplicates = [], set(), []
    for raw in values:
        gene = str(raw).strip()
        if not gene:
            continue
        if gene.casefold() in seen:
            duplicates.append(gene)
        else:
            seen.add(gene.casefold())
            clean.append(gene)
    return clean, duplicates


def _gprofiler_id(taxon_id: int) -> str | None:
    known = next((s["gprofiler_id"] for s in SPECIES if s["taxon_id"] == taxon_id), None)
    return known or providers.gprofiler_organism(taxon_id)


def _run_enrichment(genes: list[str], organism: str, taxon_id: int,
                    provider: str, sources: list[str], communities: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not sources or not genes:
        return [], {"provider": provider, "sources": sources, "version": None}
    if provider == "enrichr":
        groups = [("All submitted genes", genes)] + [
            (f"Community {c['community']}", c["genes"]) for c in communities if c["genes"]]
        rows, provider_meta = [], None
        for label, group in groups:
            result, provider_meta = providers.run_enrichr(group, sources, organism)
            rows.extend([{**r, "group": label} for r in result])
        return rows, provider_meta or {"provider": "Enrichr", "sources": sources}
    gpid = _gprofiler_id(taxon_id)
    if not gpid:
        return [], {"provider": "g:Profiler", "sources": sources, "warning": "Taxon not listed in g:Profiler; enrichment skipped."}
    groups = [("All submitted genes", genes)] + [
        (f"Community {c['community']}", c["genes"]) for c in communities if c["genes"]]
    rows, provider_meta = [], None
    for label, group in groups:
        result, provider_meta = providers.run_gprofiler(group, gpid, sources)
        rows.extend([{**r, "group": label} for r in result])
    return rows, provider_meta or {"provider": "g:Profiler", "sources": sources}


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": app.title, "database": "connected", "string_version": providers.STRING_VERSION}


@app.get("/api/meta")
def metadata() -> dict[str, Any]:
    return {"species": SPECIES, "network_types": ["functional", "physical"],
        "enrichment_providers": {"gprofiler": {"name": "g:Profiler", "sources": ["GO:BP", "GO:MF", "GO:CC", "KEGG", "REAC", "WP", "CORUM", "HP"]},
            "enrichr": {"name": "Enrichr", "sources": ["GO_Biological_Process_2023", "GO_Molecular_Function_2023", "GO_Cellular_Component_2023", "KEGG_2021_Human", "Reactome_2022"]}},
        "scoring": {"weights": {"Degree Centrality": 1/3, "Betweenness": 1/3, "PageRank": 1/3}}}


@app.get("/api/session")
def current_session(user: dict[str, str] = Depends(auth.current_user)) -> dict[str, str]:
    return {"id": user["id"], "display_name": user["display_name"]}


@app.post("/api/map")
def map_genes(request: MapRequest, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    genes, duplicates = _unique(request.genes)
    try:
        result = providers.map_identifiers(genes, request.taxon_id)
    except requests.RequestException as exc:
        raise HTTPException(502, f"STRING mapping service request failed: {exc}")
    result["duplicates"] = duplicates
    return result


@app.post("/api/gene-sets/intersection")
def gene_set_intersection(request: GeneSetIntersectionRequest,
                          user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    result = compare_gene_sets(request.left_genes, request.right_genes)
    return {**result, "left_name": request.left_name.strip() or "Gene set A",
        "right_name": request.right_name.strip() or "Gene set B"}


@app.get("/api/analysis/{analysis_id}/research-data")
def research_data_list(analysis_id: str, user: dict[str, str] = Depends(auth.current_user)) -> list[dict[str, Any]]:
    if not database.get_analysis(analysis_id, user["id"]):
        raise HTTPException(404, "Analysis not found")
    return database.list_research_datasets(analysis_id, user["id"])


@app.post("/api/analysis/{analysis_id}/research-data")
def research_data_import(analysis_id: str, request: ResearchDataImportRequest,
                         user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    if not database.get_analysis(analysis_id, user["id"]):
        raise HTTPException(404, "Analysis not found")
    meta = {**request.metadata, "fdr_threshold": request.fdr_threshold,
            "log2fc_threshold": request.log2fc_threshold}
    rows, meta = validate_dataset(request.kind, request.rows, meta)
    record = {"id": str(uuid.uuid4()), "analysis_id": analysis_id, "kind": request.kind,
        "name": request.name.strip(), "source": request.source.strip() or "User import",
        "created_at": datetime.now(timezone.utc).isoformat(), "metadata": meta, "rows": rows}
    database.save_research_dataset(record, user["id"])
    return record


@app.post("/api/analysis/{analysis_id}/drug-targets/search")
def search_drug_targets(analysis_id: str, request: DrugInteractionRequest,
                        user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    analysis = database.get_analysis(analysis_id, user["id"])
    if not analysis:
        raise HTTPException(404, "Analysis not found")
    metrics = analysis.get("results", {}).get("metrics", [])
    available = {str(value).casefold(): str(value) for row in metrics
        for value in (row.get("gene"), row.get("submitted_as")) if value}
    selected = list(dict.fromkeys(available.get(gene.casefold()) for gene in request.genes if gene.casefold() in available))
    if len(selected) != len(request.genes):
        raise HTTPException(422, "Choose genes that belong to this saved analysis")
    try:
        result = providers.dgidb_interactions(selected)
    except requests.RequestException as exc:
        raise HTTPException(502, f"DGIdb is unavailable: {exc}")
    except RuntimeError as exc:
        raise HTTPException(502, str(exc))
    if not result["rows"]:
        return {"rows": [], "source": result["source"], "unmatched_genes": result["unmatched_genes"],
            "message": "DGIdb returned no drug–gene interaction records for the selected genes."}
    record = {"id": str(uuid.uuid4()), "analysis_id": analysis_id, "kind": "drug_targets",
        "name": f"DGIdb interactions · {', '.join(selected[:5])}{'…' if len(selected)>5 else ''}",
        "source": "DGIdb GraphQL", "created_at": datetime.now(timezone.utc).isoformat(),
        "metadata": {"provider": "DGIdb GraphQL", "provider_version": None,
            "genes_queried": selected, "values_are_imported": False,
            "interpretation": "Aggregated known interaction claims. Source and publication fields are retained; not a treatment recommendation."},
        "rows": result["rows"]}
    database.save_research_dataset(record, user["id"])
    return {**record, "unmatched_genes": result["unmatched_genes"]}


@app.get("/api/research-data/{dataset_id}/csv")
def research_data_csv(dataset_id: str, user: dict[str, str] = Depends(auth.current_user)) -> Response:
    record = database.get_research_dataset(dataset_id, user["id"])
    if not record:
        raise HTTPException(404, "Research data not found")
    output = io.StringIO(newline="")
    keys = list(dict.fromkeys(key for row in record["rows"] for key in row))
    writer = csv.DictWriter(output, fieldnames=keys, extrasaction="ignore")
    writer.writeheader()
    for row in record["rows"]:
        safe_row = {}
        for key in keys:
            value = row.get(key)
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "@", "\t", "\r")):
                value = "'" + value
            safe_row[key] = value
        writer.writerow(safe_row)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", record["name"]).strip("._") or record["kind"]
    return Response(output.getvalue(), media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.csv"'})


@app.delete("/api/research-data/{dataset_id}")
def research_data_delete(dataset_id: str, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, str]:
    if not database.delete_research_dataset(dataset_id, user["id"]):
        raise HTTPException(404, "Research data not found")
    return {"status": "deleted"}


@app.post("/api/disease/search")
def disease_search(request: DiseaseSearchRequest, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    try:
        return providers.search_diseases(request.condition.strip())
    except requests.RequestException as exc:
        raise HTTPException(502, f"Open Targets is unavailable: {exc}")
    except RuntimeError as exc:
        raise HTTPException(502, str(exc))


@app.post("/api/analyze")
def analyze(request: AnalysisRequest, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    genes, duplicates = _unique(request.genes)
    if not genes:
        raise HTTPException(422, "Provide at least one gene identifier")
    try:
        mapped = providers.map_identifiers(genes, request.taxon_id)
        rows = mapped["genes"]
        for row in rows:
            selected = request.mapping_choices.get(row["query"])
            if selected:
                candidate = next((c for c in row["candidates"] if c["string_id"] == selected), None)
                if not candidate:
                    raise HTTPException(422, f"Selected mapping for {row['query']} is not one of the returned STRING candidates")
                row["string_id"] = candidate["string_id"]
                row["preferred_name"] = candidate["preferred_name"]
                row["status"] = "mapped_user_selected"
        mapped_rows = [r for r in rows if r.get("string_id")]
        if not mapped_rows:
            raise HTTPException(422, "STRING did not map any submitted genes for this organism. Review the gene identifiers and species.")
        edges = providers.retrieve_network(mapped_rows, request.taxon_id, request.confidence,
            request.network_type, request.expand_partners, request.partners_per_gene)
        result = build_analysis(mapped_rows, edges)
        mapped_names = list(dict.fromkeys(r["preferred_name"] for r in mapped_rows))
        warnings = []
        enrichment, enrich_meta = [], {"provider": request.enrichment_provider, "sources": request.enrichment_sources, "version": None}
        try:
            enrichment, enrich_meta = _run_enrichment(mapped_names, request.organism, request.taxon_id,
                request.enrichment_provider, request.enrichment_sources, result["communities"])
            if enrich_meta.get("warning"):
                warnings.append(enrich_meta["warning"])
        except (requests.RequestException, ValueError, RuntimeError) as exc:
            warnings.append(f"Functional enrichment unavailable: {exc}")
        evidence = []
        disease_name = None
        if request.disease_id:
            try:
                evidence = providers.disease_evidence(request.disease_id, mapped_names)
                evidence.sort(key=lambda x: x["score"], reverse=True)
            except (requests.RequestException, RuntimeError) as exc:
                warnings.append(f"Open Targets evidence unavailable: {exc}")
        else:
            # Explicit disease label remains descriptive when it has not been resolved by the user.
            warnings.append("Disease association scoring is not attached: choose an Open Targets disease result to obtain evidence scores.")
        result.update({"mapping": rows, "mapping_candidates": [r for r in rows if r["candidates"]],
            "duplicates": duplicates, "enrichment": enrichment, "enrichment_metadata": enrich_meta,
            "disease_evidence": evidence, "warnings": warnings,
            "disease_association_source": "Open Targets Platform" if request.disease_id else None,
            "metadata": {"string_version": providers.STRING_VERSION,
                "network_source": "STRING", "analysis_timestamp_utc": datetime.now(timezone.utc).isoformat(),
                "gprofiler_data_version": enrich_meta.get("version")}})
        created = datetime.now(timezone.utc).isoformat()
        config = request.model_dump()
        record = {"id": str(uuid.uuid4()), "title": f"{request.condition.strip() or 'PPI analysis'} · {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}",
            "condition": request.condition.strip(), "created_at": created, "organism": request.organism,
            "genes": genes, "duplicates": duplicates, "config": config, "results": result}
        database.save_analysis(record, user["id"])
        return record
    except HTTPException:
        raise
    except requests.RequestException as exc:
        raise HTTPException(502, f"A biological data service request failed: {exc}")
    except Exception as exc:
        raise HTTPException(500, f"Analysis failed: {exc}")


@app.get("/api/history")
def history(user: dict[str, str] = Depends(auth.current_user)) -> list[dict[str, Any]]:
    return database.list_analyses(user["id"])


@app.get("/api/analysis/{analysis_id}")
def get_analysis(analysis_id: str, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    record = database.get_analysis(analysis_id, user["id"])
    if not record:
        raise HTTPException(404, "Analysis not found")
    return record


def _format_profile_identifiers(profile: dict[str, Any]) -> dict[str, Any]:
    def unique_text(value: Any) -> str:
        if value is None:
            return ""
        if isinstance(value, list):
            values = [str(item).strip() for item in value if str(item).strip()]
            return ", ".join(dict.fromkeys(values))
        if isinstance(value, dict):
            values: list[str] = []
            for nested in value.values():
                text = unique_text(nested)
                if text:
                    values.extend(item.strip() for item in text.split(", ") if item.strip())
            return ", ".join(dict.fromkeys(values))
        return str(value).strip()

    for hit in profile.get("hits", []):
        if not isinstance(hit, dict):
            continue
        ensembl = hit.get("ensembl")
        if isinstance(ensembl, dict):
            ensembl["gene"] = unique_text(ensembl.get("gene"))
        hit["entrezgene"] = unique_text(hit.get("entrezgene"))
        uniprot = hit.get("uniprot")
        if isinstance(uniprot, dict):
            hit["uniprot"] = {
                "Swiss_Prot": unique_text(uniprot.get("Swiss_Prot")),
                "TrEMBL": unique_text(uniprot.get("TrEMBL")),
            }
        elif uniprot is not None:
            hit["uniprot"] = {"Swiss_Prot": unique_text(uniprot), "TrEMBL": ""}
    return profile


@app.get("/api/analysis/{analysis_id}/gene/{symbol}")
def gene_details(analysis_id: str, symbol: str, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    record = database.get_analysis(analysis_id, user["id"])
    if not record:
        raise HTTPException(404, "Analysis not found")
    result = record["results"]
    row = next((r for r in result["mapping"] if r.get("preferred_name", "").casefold() == symbol.casefold()
        or r.get("query", "").casefold() == symbol.casefold()), None)
    network_node = next((n for n in result.get("nodes", []) if n["label"].casefold() == symbol.casefold()), None)
    if not network_node:
        raise HTTPException(404, "Gene is not in this analysis network")
    try:
        profile = providers.gene_profile(symbol, int(record["config"].get("taxon_id", 9606)))
    except requests.RequestException as exc:
        profile = {"warning": f"MyGene.info unavailable: {exc}", "hits": []}
    profile = _format_profile_identifiers(profile)
    annotations = []
    if row and row.get("string_id"):
        try:
            annotations = providers.string_annotations([row["string_id"]], int(record["config"].get("taxon_id", 9606)))
        except requests.RequestException as exc:
            profile["annotation_warning"] = f"STRING annotations unavailable: {exc}"
    interactions = [e for e in result.get("edges", []) if e["source"].casefold() == symbol.casefold() or e["target"].casefold() == symbol.casefold()]
    metric = next((m for m in result["metrics"] if m["gene"].casefold() == symbol.casefold()), None)
    evidence = next((e for e in result.get("disease_evidence", []) if e["gene"].casefold() == symbol.casefold()), None)
    return {"gene": symbol, "mapping": row, "network_node": network_node, "metrics": metric,
        "profile": profile, "annotations": annotations, "interactions": interactions,
        "disease_evidence": evidence, "sources": ["STRING", "MyGene.info", "Open Targets Platform"]}


@app.post("/api/analysis/{analysis_id}/compare")
def compare_genes(analysis_id: str, request: CompareRequest, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, Any]:
    record = database.get_analysis(analysis_id, user["id"])
    if not record:
        raise HTTPException(404, "Analysis not found")
    wanted = {g.casefold() for g in request.genes}
    rows = [m for m in record["results"]["metrics"] if m["gene"].casefold() in wanted or m.get("submitted_as", "").casefold() in wanted]
    return {"analysis_id": analysis_id, "genes": rows, "requested": request.genes,
        "not_found": [g for g in request.genes if not any(g.casefold() in {m["gene"].casefold(), m.get("submitted_as", "").casefold()} for m in rows)]}


def _analysis_or_404(analysis_id: str, user_id: str) -> dict[str, Any]:
    record = database.get_analysis(analysis_id, user_id)
    if not record:
        raise HTTPException(404, "Analysis not found")
    return record


@app.get("/api/analysis/{analysis_id}/export/{kind}")
def export_analysis(analysis_id: str, kind: str, user: dict[str, str] = Depends(auth.current_user)) -> Response:
    record = _analysis_or_404(analysis_id, user["id"])
    if kind in {"json", "pdf", "zip"}:
        record["research_datasets"] = database.list_research_datasets(analysis_id, user["id"])
    result = record["results"]
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", record["condition"] or "ppi_analysis").strip("_") or "ppi_analysis"
    if kind == "json":
        return Response(json.dumps(record, indent=2, ensure_ascii=False), media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe}.json"'})
    if kind == "pdf":
        return Response(reports.report_pdf(record), media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{safe}_report.pdf"'})
    if kind == "zip":
        return Response(reports.export_bundle(record), media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{safe}_results.zip"'})
    if kind in {"ranking", "interactions", "communities", "enrichment", "mapping", "disease_evidence"}:
        key = {"ranking": "metrics", "interactions": "edges", "communities": "communities",
               "enrichment": "enrichment", "mapping": "mapping", "disease_evidence": "disease_evidence"}[kind]
        rows = result.get(key, [])
        csv = pd.json_normalize(rows).to_csv(index=False) if rows else ""
        return Response(csv, media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{safe}_{kind}.csv"'})
    if kind == "graphml":
        from backend.core.reports import export_bundle
        import zipfile
        with zipfile.ZipFile(io.BytesIO(export_bundle(record))) as archive:
            graphml = archive.read("network.graphml")
        return Response(graphml, media_type="application/graphml+xml",
            headers={"Content-Disposition": f'attachment; filename="{safe}.graphml"'})
    if kind == "png":
        from backend.core.reports import _network_png
        return Response(_network_png(result), media_type="image/png",
            headers={"Content-Disposition": f'attachment; filename="{safe}_network.png"'})
    raise HTTPException(404, "Supported exports: csv tables, json, graphml, png, pdf, zip")


@app.patch("/api/analysis/{analysis_id}")
def update_analysis(analysis_id: str, request: UpdateAnalysisRequest,
                    user: dict[str, str] = Depends(auth.current_user)) -> dict[str, str]:
    if not database.update_analysis(analysis_id, user["id"], request.condition.strip()):
        raise HTTPException(404, "Analysis not found")
    return {"status": "updated", "id": analysis_id, "condition": request.condition.strip()}


@app.delete("/api/analysis/{analysis_id}")
def delete_analysis(analysis_id: str, user: dict[str, str] = Depends(auth.current_user)) -> dict[str, str]:
    if not database.delete_analysis(analysis_id, user["id"]):
        raise HTTPException(404, "Analysis not found")
    return {"status": "deleted", "id": analysis_id}


@app.get("/api/structures/receptor")
def fetch_receptor(pdb_id: str) -> Response:
    pdb_id = pdb_id.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{4}", pdb_id):
        raise HTTPException(422, "Enter a valid four-character PDB ID.")
    try:
        response = requests.get(
            f"https://files.rcsb.org/download/{pdb_id}.pdb",
            timeout=30,
            headers={"User-Agent": "BioLens/1.0"},
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(502, f"RCSB structure retrieval failed: {exc}") from exc
    if "ATOM  " not in response.text:
        raise HTTPException(404, f"RCSB returned no atomic coordinates for PDB ID {pdb_id}.")
    return Response(
        response.text,
        media_type="chemical/x-pdb",
        headers={"Content-Disposition": f'inline; filename="{pdb_id}.pdb"'},
    )


@app.get("/api/structures/ligand")
def fetch_ligand(query: str, kind: str = "cid") -> Response:
    query = query.strip()
    kind = kind.strip().lower()
    if not query:
        raise HTTPException(422, "Enter a PubChem CID, name, or SMILES value.")
    if kind not in {"cid", "name", "smiles"}:
        raise HTTPException(422, "Ligand lookup type must be cid, name, or smiles.")
    if kind == "cid":
        if not re.fullmatch(r"[0-9]+", query):
            raise HTTPException(422, "PubChem CID must contain digits only.")
        identifier = f"cid/{quote(query, safe='')}"
    else:
        identifier = f"{kind}/{quote(query, safe='')}"
    try:
        response = requests.get(
            f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/{identifier}/record/SDF",
            params={"record_type": "3d"},
            timeout=45,
            headers={"User-Agent": "BioLens/1.0"},
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HTTPException(502, f"PubChem ligand retrieval failed: {exc}") from exc
    if "M  END" not in response.text:
        raise HTTPException(404, "PubChem returned no 3D SDF coordinates for that ligand.")
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", query).strip("-")[:80] or "ligand"
    return Response(
        response.text,
        media_type="chemical/x-mdl-sdfile",
        headers={"Content-Disposition": f'inline; filename="{safe_name}.sdf"'},
    )


# Serve the built Vite frontend from the same origin so the session cookie works
# without cross-site configuration. Registered last so every /api route wins.
FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"

if (FRONTEND_DIST / "index.html").is_file():
    if (FRONTEND_DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.api_route("/api/{unknown_path:path}", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"],
                   include_in_schema=False)
    def unknown_api_route(unknown_path: str) -> None:
        raise HTTPException(404, "Not Found")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend(full_path: str) -> FileResponse:
        if full_path == "api":
            raise HTTPException(404, "Not Found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(FRONTEND_DIST):
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache"})
