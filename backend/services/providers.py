from __future__ import annotations

import hashlib
import json
import time
from threading import Lock
from typing import Any

import pandas as pd
import requests

STRING_BASE = "https://version-12-5.string-db.org/api"
STRING_VERSION = "12.5"
STRING_CALLER = "universal_ppi_explorer"
OT_GRAPHQL = "https://api.platform.opentargets.org/graphql"
GP_BASE = "https://biit.cs.ut.ee/gprofiler/api"
MYGENE_BASE = "https://mygene.info/v3"
DGIDB_GRAPHQL = "https://dgidb.org/api/graphql"
TIMEOUT = 35
_cache: dict[str, tuple[float, Any]] = {}
_cache_lock = Lock()


def _cached(key: str, ttl: int, loader):
    now = time.time()
    with _cache_lock:
        item = _cache.get(key)
        if item and item[0] > now:
            return item[1]
    value = loader()
    with _cache_lock:
        _cache[key] = (now + ttl, value)
        if len(_cache) > 512:
            for old_key, (expiry, _) in list(_cache.items()):
                if expiry <= now:
                    _cache.pop(old_key, None)
    return value


def _cache_key(*args: Any) -> str:
    data = json.dumps(args, sort_keys=True, default=str).encode()
    return hashlib.sha256(data).hexdigest()


def _post_string(method: str, params: dict[str, Any]) -> pd.DataFrame:
    def load() -> list[dict[str, Any]]:
        response = requests.post(f"{STRING_BASE}/tsv/{method}", data=params,
            timeout=TIMEOUT, headers={"User-Agent": STRING_CALLER})
        if response.status_code == 404:
            return []
        response.raise_for_status()
        if not response.text.strip():
            return []
        return pd.read_csv(__import__("io").StringIO(response.text), sep="\t").to_dict("records")
    result = _cached("string:" + _cache_key(method, params), 1800, load)
    return pd.DataFrame(result)


def map_identifiers(genes: list[str], taxon_id: int) -> dict[str, Any]:
    raw = _post_string("get_string_ids", {"identifiers": "\r".join(genes), "species": taxon_id,
        "echo_query": 1, "limit": 5, "caller_identity": STRING_CALLER})
    rows = []
    for gene in genes:
        matches = raw[raw.queryItem.astype(str).str.casefold() == gene.casefold()].copy() if not raw.empty and "queryItem" in raw else pd.DataFrame()
        if matches.empty:
            rows.append({"query": gene, "status": "unrecognized", "string_id": None,
                         "preferred_name": None, "candidates": []})
            continue
        candidates = [{"string_id": str(r.get("stringId", "")),
                       "preferred_name": str(r.get("preferredName", "")),
                       "annotation": str(r.get("annotation", ""))} for r in matches.to_dict("records")]
        exact = [c for c in candidates if c["preferred_name"].casefold() == gene.casefold()]
        if len(candidates) == 1:
            chosen, status = candidates[0], "mapped"
        elif len(exact) == 1:
            chosen, status = exact[0], "mapped_exact_with_alternatives"
        else:
            chosen, status = None, "ambiguous"
        rows.append({"query": gene, "status": status,
                     "string_id": chosen["string_id"] if chosen else None,
                     "preferred_name": chosen["preferred_name"] if chosen else None,
                     "candidates": candidates})
    return {"genes": rows, "string_version": STRING_VERSION}


def retrieve_network(mapped_rows: list[dict[str, Any]], taxon_id: int, confidence: float,
                     network_type: str, expand: bool, partners_per_gene: int) -> list[dict[str, Any]]:
    ids = list(dict.fromkeys(r["string_id"] for r in mapped_rows if r.get("string_id")))
    if not ids:
        return []
    method = "interaction_partners" if expand else "network"
    params: dict[str, Any] = {"identifiers": "\r".join(ids), "species": taxon_id,
        "required_score": round(confidence * 1000), "network_type": network_type,
        "caller_identity": STRING_CALLER}
    if expand:
        params["limit"] = partners_per_gene
    raw = _post_string(method, params)
    if raw.empty:
        return []
    raw = raw.rename(columns={"stringId_A": "id_A", "stringId_B": "id_B",
        "preferredName_A": "name_A", "preferredName_B": "name_B", "score": "combined_score",
        "escore": "experimental_score", "dscore": "database_score", "tscore": "textmining_score"})
    needed = {"id_A", "id_B", "name_A", "name_B", "combined_score"}
    if not needed.issubset(raw.columns):
        raise RuntimeError("STRING returned an unexpected network table")
    if expand:
        wanted = set(ids)
        raw = raw[raw.id_A.astype(str).isin(wanted) | raw.id_B.astype(str).isin(wanted)]
    seeds = {r["string_id"] for r in mapped_rows if r.get("string_id")}
    query_by_id = {r["string_id"]: r["query"] for r in mapped_rows if r.get("string_id")}
    edges = []
    for row in raw.to_dict("records"):
        a, b = str(row["id_A"]), str(row["id_B"])
        score = _score(row["combined_score"])
        if score < confidence or a == b:
            continue
        edges.append({"source": str(row["name_A"]), "target": str(row["name_B"]),
            "source_id": a, "target_id": b, "confidence": score,
            "experimental_score": _number(row.get("experimental_score")),
            "database_score": _number(row.get("database_score")),
            "textmining_score": _number(row.get("textmining_score")),
            "source_is_seed": a in seeds, "target_is_seed": b in seeds,
            "source_submitted_as": query_by_id.get(a, ""), "target_submitted_as": query_by_id.get(b, "")})
    edges.sort(key=lambda x: x["confidence"], reverse=True)
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for edge in edges:
        key = tuple(sorted([edge["source_id"], edge["target_id"]]))
        unique.setdefault(key, edge)
    return list(unique.values())


def _number(value: Any) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return _score(value)
    except (TypeError, ValueError):
        return None


def _score(value: Any) -> float:
    """STRING v12.5 reports scores on 0–1; older responses use 0–1000."""
    score = float(value)
    return score / 1000 if score > 1 else score


def _graphql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    def load() -> dict[str, Any]:
        response = requests.post(OT_GRAPHQL, json={"query": query, "variables": variables}, timeout=TIMEOUT)
        response.raise_for_status()
        body = response.json()
        if body.get("errors"):
            raise RuntimeError("Open Targets query failed: " + "; ".join(e.get("message", "unknown error") for e in body["errors"]))
        return body.get("data", {})
    return _cached("opentargets:" + _cache_key(query, variables), 3600, load)


def search_diseases(term: str) -> dict[str, Any]:
    query = """query Search($queryString: String!, $page: Page!) {
      search(queryString: $queryString, entityNames: [disease], page: $page) {
        total hits { id name entity }
      }
    }"""
    data = _graphql(query, {"queryString": term, "page": {"index": 0, "size": 10}})
    rows = data.get("search", {}).get("hits", [])
    diseases = [r for r in rows if r.get("id") and r.get("name")]
    suggestions = []
    for disease in diseases[:3]:
        assoc_query = """query Targets($id: String!, $page: Page!) {
          disease(efoId: $id) { id name associatedTargets(page: $page) {
            count rows { target { id approvedSymbol approvedName } score datasourceScores { id score } }
          } }
        }"""
        result = _graphql(assoc_query, {"id": disease["id"], "page": {"index": 0, "size": 100}})
        entity = result.get("disease") or {}
        for assoc in entity.get("associatedTargets", {}).get("rows", []):
            target = assoc.get("target") or {}
            if not target.get("approvedSymbol"):
                continue
            suggestions.append({"disease_id": disease["id"], "disease_name": disease["name"],
                "gene": target["approvedSymbol"], "target_id": target.get("id"),
                "target_name": target.get("approvedName"), "association_score": float(assoc.get("score", 0)),
                "datasource_scores": assoc.get("datasourceScores", []), "source": "Open Targets Platform"})
    return {"diseases": diseases, "gene_suggestions": suggestions,
            "source": "Open Targets Platform (GraphQL API)", "api_version": "26.12 (current endpoint)"}


def disease_evidence(disease_id: str, genes: list[str]) -> list[dict[str, Any]]:
    query = """query Targets($id: String!, $page: Page!) {
      disease(efoId: $id) { id name associatedTargets(page: $page) {
        rows { target { id approvedSymbol approvedName } score datasourceScores { id score } }
      } }
    }"""
    body = _graphql(query, {"id": disease_id, "page": {"index": 0, "size": 1000}})
    rows = (body.get("disease") or {}).get("associatedTargets", {}).get("rows", [])
    wanted = {g.casefold() for g in genes}
    return [{"gene": (r.get("target") or {}).get("approvedSymbol"),
             "target_id": (r.get("target") or {}).get("id"), "score": float(r.get("score", 0)),
             "score_percent": round(float(r.get("score", 0)) * 100, 2),
             "datasource_scores": r.get("datasourceScores", []), "source": "Open Targets Platform"}
            for r in rows if (r.get("target") or {}).get("approvedSymbol", "").casefold() in wanted]


def run_gprofiler(genes: list[str], organism: str, sources: list[str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not genes or not sources:
        return [], {"provider": "g:Profiler", "version": None, "sources": sources}
    response = requests.post(f"{GP_BASE}/gost/profile/", json={"organism": organism, "query": genes,
        "sources": sources, "all_results": True, "user_threshold": 0.05}, timeout=TIMEOUT)
    response.raise_for_status()
    data = response.json()
    query_metadata = data.get("meta", {}).get("genes_metadata", {}).get("query", {})
    genes_by_query: dict[str, dict[str, str]] = {}
    for query_name, query in query_metadata.items():
        mapping = query.get("mapping", {})
        genes_by_query[query_name] = {str(ensg): str(symbol)
            for symbol, ensgs in mapping.items() for ensg in ensgs}
    results = []
    for row in data.get("result", []):
        query_name = row.get("query")
        ensgs = query_metadata.get(query_name, {}).get("ensgs", [])
        evidence = row.get("intersections", [])
        overlap_genes = [genes_by_query.get(query_name, {}).get(str(ensg), str(ensg))
            for ensg, codes in zip(ensgs, evidence) if codes]
        results.append({"term": row.get("name"), "term_id": row.get("native"),
            "source": row.get("source"), "p_value": row.get("p_value"),
            "adjusted_p_value": row.get("p_value"),
            "intersection_size": row.get("intersection_size"), "query_size": row.get("query_size"),
            "genes": overlap_genes, "description": row.get("description")})
    version = data.get("meta", {}).get("version")
    return results, {"provider": "g:Profiler", "version": version, "sources": sources,
        "correction": "g:Profiler significance threshold (user_threshold=0.05); reported p_value per result"}


def run_enrichr(genes: list[str], sources: list[str], organism: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if organism != "Homo sapiens":
        raise ValueError("Enrichr provider is available here for Homo sapiens only; choose g:Profiler for this organism.")
    all_results = []
    base = "https://maayanlab.cloud/Enrichr"
    for lib in sources:
        added = requests.post(f"{base}/addList", files={"list": (None, "\n".join(genes)),
            "description": (None, "Universal PPI Explorer")}, timeout=TIMEOUT)
        added.raise_for_status()
        list_id = added.json()["userListId"]
        enriched = requests.get(f"{base}/enrich", params={"userListId": list_id,
            "backgroundType": lib}, timeout=TIMEOUT)
        enriched.raise_for_status()
        for item in enriched.json().get(lib, []):
            # Enrichr array: rank, term, p, z, combined, genes, adjusted p, old p, old adjusted p.
            all_results.append({"term": item[1], "term_id": item[0], "source": lib,
                "p_value": item[2], "adjusted_p_value": item[6], "combined_score": item[4],
                "intersection_size": len(item[5]), "genes": item[5], "description": ""})
    return all_results, {"provider": "Enrichr", "version": None, "sources": sources,
        "correction": "Enrichr adjusted p-value"}


def gene_profile(symbol: str, taxon_id: int) -> dict[str, Any]:
    query = {"q": f"symbol:{symbol}", "species": taxon_id, "size": 5,
             "fields": "symbol,name,entrezgene,ensembl.gene,uniprot,summary,taxid"}
    def load():
        response = requests.get(f"{MYGENE_BASE}/query", params=query, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    hits = _cached("mygene:" + _cache_key(query), 86400, load)
    if isinstance(hits, dict):
        hits = hits.get("hits", [])
    return {"query": symbol, "hits": hits, "source": "MyGene.info"}


def dgidb_interactions(genes: list[str]) -> dict[str, Any]:
    """Retrieve known drug–gene claims and provenance from DGIdb GraphQL."""
    names = list(dict.fromkeys(str(gene).strip() for gene in genes if str(gene).strip()))[:25]
    if not names:
        return {"rows": [], "source": "DGIdb GraphQL", "unmatched_genes": []}
    query = """{ genes(names: %s) { nodes { name conceptId longName interactions {
      drug { name conceptId }
      interactionScore
      interactionTypes { type directionality }
      interactionAttributes { name value }
      publications { pmid }
      sources { sourceDbName }
    } } } }""" % json.dumps(names)

    def load() -> dict[str, Any]:
        response = requests.post(DGIDB_GRAPHQL, json={"query": query}, timeout=TIMEOUT,
            headers={"Accept": "application/json", "Content-Type": "application/json",
                "User-Agent": "UniversalPPIExplorer/1.0 (research integration)"})
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            message = str(payload["errors"][0].get("message", "DGIdb query failed"))
            raise RuntimeError(f"DGIdb GraphQL error: {message}")
        genes_data = (payload.get("data", {}).get("genes") or {}).get("nodes") or []
        rows: list[dict[str, Any]] = []
        matched: set[str] = set()
        for gene in genes_data:
            symbol = str(gene.get("name") or "").strip()
            if not symbol:
                continue
            matched.add(symbol.casefold())
            for interaction in gene.get("interactions") or []:
                drug = interaction.get("drug") or {}
                if not drug.get("name"):
                    continue
                rows.append({
                    "gene": symbol,
                    "gene_id": gene.get("conceptId"),
                    "gene_name": gene.get("longName"),
                    "drug": drug["name"],
                    "drug_id": drug.get("conceptId"),
                    "interaction_score": interaction.get("interactionScore"),
                    "interaction_types": [item for item in (interaction.get("interactionTypes") or []) if item],
                    "interaction_attributes": [item for item in (interaction.get("interactionAttributes") or []) if item],
                    "publications": [str(item["pmid"]) for item in (interaction.get("publications") or []) if item and item.get("pmid")],
                    "source": "; ".join(sorted({str(item["sourceDbName"]) for item in (interaction.get("sources") or []) if item and item.get("sourceDbName")})),
                })
        rows.sort(key=lambda row: (row["gene"].casefold(), row["drug"].casefold(), row["source"].casefold()))
        return {"rows": rows, "source": "DGIdb GraphQL", "unmatched_genes": [name for name in names if name.casefold() not in matched]}

    return _cached(_cache_key("dgidb", names), 3600, load)


def string_annotations(string_ids: list[str], taxon_id: int) -> list[dict[str, Any]]:
    if not string_ids:
        return []
    return _post_string("functional_annotation", {"identifiers": "\r".join(string_ids),
        "species": taxon_id, "caller_identity": STRING_CALLER}).to_dict("records")


def gprofiler_organism(taxon_id: int) -> str | None:
    def load():
        response = requests.get(f"{GP_BASE}/util/organisms_list/", timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    orgs = _cached("gprofiler:organisms", 86400, load)
    return next((o.get("id") for o in orgs if str(o.get("tax_id")) == str(taxon_id)), None)
