from __future__ import annotations

import json
import sqlite3

import networkx as nx
import pytest
from fastapi.testclient import TestClient

from backend.core import auth, database
from backend.core.gene_sets import compare_gene_sets
from backend.core.research_data import validate_dataset
from backend.core.analyzer import build_analysis, maximal_clique_centrality
from backend import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.sqlite3")
    database.init_db()
    return TestClient(main.app)


def test_database_query_adapter_supports_postgres_placeholders(monkeypatch):
    query = "SELECT id FROM analyses WHERE id=? AND user_id=?"
    monkeypatch.setenv("DATABASE_URL", "postgresql://example/database")
    assert database._adapt_query(query) == "SELECT id FROM analyses WHERE id=%s AND user_id=%s"

    monkeypatch.delenv("DATABASE_URL")
    assert database._adapt_query(query) == query


def test_postgres_schema_initialization_uses_postgres_compatible_ddl(monkeypatch):
    statements = []

    class Connection:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def execute(self, query, _params=()):
            statements.append(query)

    monkeypatch.setenv("DATABASE_URL", "postgresql://example/database")
    monkeypatch.setattr(database, "connect", Connection)
    database.init_db()

    assert any("CREATE TABLE IF NOT EXISTS research_datasets" in query for query in statements)
    assert any("ADD COLUMN IF NOT EXISTS user_id" in query for query in statements)
    assert all("PRAGMA" not in query and "COLLATE NOCASE" not in query for query in statements)


def guest_session(client: TestClient):
    return client.get("/api/session")


def test_anonymous_sessions_are_persistent_isolated_and_require_no_login(client):
    response = guest_session(client)
    assert response.status_code == 200
    assert response.json()["display_name"] == "Guest researcher"
    assert "httponly" in response.headers["set-cookie"].lower()
    assert "samesite=lax" in response.headers["set-cookie"].lower()
    session_cookies = client.cookies
    restarted_client = TestClient(main.app, cookies=session_cookies)
    assert restarted_client.get("/api/session").json()["id"] == response.json()["id"]
    assert client.get("/api/history").status_code == 200

    other = TestClient(main.app)
    other_session = guest_session(other)
    assert other_session.json()["id"] != response.json()["id"]
    assert other.get("/api/history").json() == []
    assert client.post("/api/auth/login", json={}).status_code == 404
    assert client.post("/api/auth/register", json={}).status_code == 404


def test_analysis_is_user_scoped_and_update_delete_are_owner_only(client, monkeypatch):
    assert guest_session(client).status_code == 200

    monkeypatch.setattr(main.providers, "map_identifiers", lambda genes, taxon: {"genes": [
        {"query": "TP53", "status": "mapped", "string_id": "9606.mock1", "preferred_name": "TP53",
         "candidates": [{"string_id": "9606.mock1", "preferred_name": "TP53", "annotation": "test fixture"}]}]})
    monkeypatch.setattr(main.providers, "retrieve_network", lambda *args: [])
    monkeypatch.setattr(main, "_run_enrichment", lambda *args: ([], {"provider": "g:Profiler", "sources": ["GO:BP"], "version": "fixture"}))

    created = client.post("/api/analyze", json={"condition": "test fixture", "genes": ["TP53"]})
    assert created.status_code == 200, created.text
    analysis_id = created.json()["id"]
    assert client.get("/api/history").json()[0]["id"] == analysis_id

    restarted = TestClient(main.app, cookies=client.cookies)
    assert restarted.get(f"/api/analysis/{analysis_id}").status_code == 200
    assert restarted.get("/api/history").json()[0]["id"] == analysis_id

    bob = TestClient(main.app)
    assert guest_session(bob).status_code == 200
    assert bob.get("/api/history").json() == []
    assert bob.get(f"/api/analysis/{analysis_id}").status_code == 404
    assert bob.patch(f"/api/analysis/{analysis_id}", json={"condition": "stolen"}).status_code == 404
    assert bob.delete(f"/api/analysis/{analysis_id}").status_code == 404

    assert client.patch(f"/api/analysis/{analysis_id}", json={"condition": "updated study"}).status_code == 200
    assert client.get(f"/api/analysis/{analysis_id}").json()["condition"] == "updated study"
    assert client.delete(f"/api/analysis/{analysis_id}").status_code == 200
    assert client.get("/api/history").json() == []


def test_additive_migration_preserves_and_assigns_legacy_analyses(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    legacy_db = tmp_path / "legacy.sqlite3"
    monkeypatch.setattr(database, "DB_PATH", legacy_db)
    with sqlite3.connect(legacy_db) as db:
        db.execute("""CREATE TABLE analyses (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, condition TEXT NOT NULL,
            created_at TEXT NOT NULL, organism TEXT NOT NULL, genes_json TEXT NOT NULL,
            config_json TEXT NOT NULL, results_json TEXT NOT NULL)""")
        db.execute("INSERT INTO analyses VALUES(?,?,?,?,?,?,?,?)", (
            "legacy-1", "Old analysis", "old condition", "2026-01-01", "Homo sapiens",
            json.dumps(["TP53"]), "{}", "{}"))

    database.init_db()
    client = TestClient(main.app)
    session = guest_session(client)
    assert session.status_code == 200
    rows = client.get("/api/history").json()
    assert [row["id"] for row in rows] == ["legacy-1"]
    owner = database.get_user_by_id(session.json()["id"])
    assert owner and database.get_analysis("legacy-1", owner["id"])["genes"] == ["TP53"]


def test_health_metadata_and_scientific_endpoints_are_public(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["database"] == "connected"
    assert str(database.DB_PATH) not in health.text
    assert len(client.get("/api/meta").json()["species"]) >= 7
    assert client.get("/api/history").status_code == 200
    assert client.post("/api/gene-sets/intersection", json={
        "left_genes": ["TP53"], "right_genes": ["EGFR"]}).status_code == 200


def test_gene_set_intersection_is_case_insensitive_and_reports_correct_denominators(client):
    assert guest_session(client).status_code == 200
    response = client.post("/api/gene-sets/intersection", json={
        "left_name": "ALS", "right_name": "Cohort",
        "left_genes": ["AKT1", "TP53", "MAPK1", "tp53", ""],
        "right_genes": ["TP53", "EGFR", "akt1"]})
    assert response.status_code == 200
    data = response.json()
    assert data["intersection"] == ["AKT1", "TP53"]
    assert data["left_only"] == ["MAPK1"]
    assert data["right_only"] == ["EGFR"]
    assert data["union_count"] == 4
    assert data["jaccard_similarity"] == 0.5
    assert data["left_overlap_percent"] == pytest.approx(200 / 3)
    assert data["right_overlap_percent"] == pytest.approx(200 / 3)
    assert data["duplicates"] == {"left": 1, "right": 0}


def test_empty_gene_set_comparison_is_safe():
    data = compare_gene_sets([], [])
    assert data["intersection"] == []
    assert data["jaccard_similarity"] == 0


def test_gene_profile_identifier_values_are_normalized_for_the_ui():
    profile = main._format_profile_identifiers({
        "hits": [{
            "entrezgene": [7124, "7124"],
            "ensembl": {"gene": ["ENSG00000141510", "ENSG00000141510"]},
            "uniprot": {"Swiss_Prot": ["P01375", "P01375"], "TrEMBL": "A0A000"},
        }]
    })
    hit = profile["hits"][0]
    assert hit["entrezgene"] == "7124"
    assert hit["ensembl"]["gene"] == "ENSG00000141510"
    assert hit["uniprot"]["Swiss_Prot"] == "P01375"
    assert hit["uniprot"]["TrEMBL"] == "A0A000"


def test_exact_maximal_clique_centrality_and_workload_limit():
    graph = nx.Graph([("A", "B"), ("B", "C"), ("C", "A"), ("A", "D")])
    values, metadata = maximal_clique_centrality(graph)
    assert values == {"A": 3, "B": 2, "C": 2, "D": 1}
    assert metadata["status"] == "computed"
    skipped, skipped_meta = maximal_clique_centrality(graph, node_limit=3)
    assert set(skipped.values()) == {None}
    assert skipped_meta["status"] == "unavailable"


def test_network_analysis_includes_closeness_clustering_and_mcc():
    result = build_analysis([
        {"query": gene, "string_id": f"9606.{gene}", "preferred_name": gene}
        for gene in ["A", "B", "C", "D"]], [
        {"source": "A", "target": "B", "confidence": 0.8},
        {"source": "B", "target": "C", "confidence": 0.9},
        {"source": "C", "target": "A", "confidence": 0.7},
        {"source": "A", "target": "D", "confidence": 0.6}])
    assert result["network_statistics"]["clustering_coefficient"] == pytest.approx(0.5833333333)
    assert result["mcc_metadata"]["status"] == "computed"
    assert result["metrics"][0]["closeness_centrality"] is not None
    assert result["metrics"][0]["mcc"] is not None


def test_research_import_classifies_only_on_fdr_and_fold_change_thresholds():
    rows, metadata = validate_dataset("expression", [
        {"gene": "A", "log2FoldChange": 1.2, "padj": 0.01},
        {"gene": "B", "log2FC": -1.4, "FDR": 0.02},
        {"gene": "C", "log2FC": 2.1, "FDR": 0.2},
        {"gene": "D", "log2FC": 0.2, "FDR": 0.01}], {"fdr_threshold": 0.05, "log2fc_threshold": 1})
    assert [row["differential_status"] for row in rows] == [
        "upregulated", "downregulated", "not significant", "below fold-change threshold"]
    assert "no differential expression was computed" in metadata["classification"]


def test_research_data_persists_and_is_scoped_to_analysis_owner(client, monkeypatch):
    assert guest_session(client).status_code == 200
    monkeypatch.setattr(main.providers, "map_identifiers", lambda genes, taxon: {"genes": [
        {"query": "TP53", "status": "mapped", "string_id": "9606.mock1", "preferred_name": "TP53",
         "candidates": [{"string_id": "9606.mock1", "preferred_name": "TP53", "annotation": "test fixture"}]}]})
    monkeypatch.setattr(main.providers, "retrieve_network", lambda *args: [])
    monkeypatch.setattr(main, "_run_enrichment", lambda *args: ([], {"provider": "g:Profiler", "sources": [], "version": None}))
    analysis = client.post("/api/analyze", json={"genes": ["TP53"]}).json()
    imported = client.post(f"/api/analysis/{analysis['id']}/research-data", json={
        "kind": "docking", "name": "External docking run", "source": "AutoDock Vina 1.2",
        "rows": [{"drug": "=HYPERLINK(1)", "target": "TP53", "vina_score": -7.2, "pdb_id": "1ABC"}]})
    assert imported.status_code == 200, imported.text
    dataset = imported.json()
    assert dataset["rows"][0]["docking_score"] == -7.2
    assert client.get(f"/api/analysis/{analysis['id']}/research-data").json()[0]["id"] == dataset["id"]
    import io, zipfile, json
    base = f"/api/analysis/{analysis['id']}/export/"
    assert client.get(base+"json").json()["research_datasets"][0]["id"] == dataset["id"]
    assert client.get(base+"pdf").content.startswith(b"%PDF")
    with zipfile.ZipFile(io.BytesIO(client.get(base+"zip").content)) as archive:
        assert json.loads(archive.read("analysis.json"))["research_datasets"][0]["id"] == dataset["id"]
        assert archive.read("report.pdf").startswith(b"%PDF")
    exported = client.get(f"/api/research-data/{dataset['id']}/csv")
    assert exported.status_code == 200
    assert "'=HYPERLINK(1)" in exported.text and "-7.2" in exported.text

    other = TestClient(main.app)
    assert guest_session(other).status_code == 200
    assert other.get(f"/api/analysis/{analysis['id']}/research-data").status_code == 404
    assert other.get(f"/api/research-data/{dataset['id']}/csv").status_code == 404


def test_dgidb_search_uses_saved_analysis_genes_and_stores_provenance(client, monkeypatch):
    assert guest_session(client).status_code == 200
    monkeypatch.setattr(main.providers, "map_identifiers", lambda genes, taxon: {"genes": [
        {"query": "TP53", "status": "mapped", "string_id": "9606.mock1", "preferred_name": "TP53",
         "candidates": [{"string_id": "9606.mock1", "preferred_name": "TP53", "annotation": "test fixture"}]}]})
    monkeypatch.setattr(main.providers, "retrieve_network", lambda *args: [])
    monkeypatch.setattr(main, "_run_enrichment", lambda *args: ([], {"provider": "g:Profiler", "sources": [], "version": None}))
    analysis = client.post("/api/analyze", json={"genes": ["TP53"]}).json()
    monkeypatch.setattr(main.providers, "dgidb_interactions", lambda genes: {
        "source": "DGIdb GraphQL", "unmatched_genes": [], "rows": [{"gene": "TP53", "drug": "drug fixture",
            "interaction_types": [{"type": "inhibitor"}], "source": "curated source", "publications": ["12345"]}]})
    response = client.post(f"/api/analysis/{analysis['id']}/drug-targets/search", json={"genes": ["TP53"]})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["source"] == "DGIdb GraphQL"
    assert data["rows"][0]["publications"] == ["12345"]
    assert data["metadata"]["values_are_imported"] is False
    assert client.get(f"/api/analysis/{analysis['id']}/research-data").json()[0]["id"] == data["id"]
    invalid = client.post(f"/api/analysis/{analysis['id']}/drug-targets/search", json={"genes": ["UNKNOWN"]})
    assert invalid.status_code == 422
