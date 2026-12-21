from __future__ import annotations

import io
import json
import re
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st


STRING_BASE = "https://version-12-5.string-db.org/api"
CALLER = "universal_ppi_analysis_tool"
TIMEOUT = 45
SPECIES = {
    "Homo sapiens (Human)": 9606,
    "Mus musculus (Mouse)": 10090,
    "Rattus norvegicus (Rat)": 10116,
    "Danio rerio (Zebrafish)": 7955,
    "Drosophila melanogaster (Fruit fly)": 7227,
    "Caenorhabditis elegans (Nematode)": 6239,
    "Saccharomyces cerevisiae (Yeast)": 4932,
    "Escherichia coli K-12": 511145,
}


@dataclass
class AnalysisConfig:
    condition: str
    species_name: str
    taxon_id: int
    confidence: float
    network_type: str
    expand_partners: bool
    partners_per_gene: int
    enrichment_sources: list[str]


def parse_genes(text: str, files: list[Any] | None = None) -> tuple[list[str], list[str]]:
    """Parse gene symbols from free text and user-uploaded TXT/CSV files."""
    values: list[str] = re.split(r"[,;\s]+", (text or "").strip())
    for uploaded in files or []:
        name = uploaded.name.lower()
        try:
            content = uploaded.getvalue().decode("utf-8-sig")
            if name.endswith(".csv"):
                frame = pd.read_csv(io.StringIO(content), header=None, dtype=str)
                for value in frame.fillna("").values.flatten().tolist():
                    values.extend(re.split(r"[,;\s]+", str(value).strip()))
            else:
                values.extend(re.split(r"[,;\s]+", content))
        except Exception as exc:
            st.error(f"Could not read {uploaded.name}: {exc}")
    genes: list[str] = []
    duplicates: list[str] = []
    seen: set[str] = set()
    for value in values:
        gene = str(value).strip().strip('"\'')
        if not gene or gene.lower() in {"gene", "genes", "symbol", "symbols", "gene_symbol", "gene_symbols"}:
            continue
        key = gene.casefold()
        if key in seen:
            duplicates.append(gene)
            continue
        seen.add(key)
        genes.append(gene)
    return genes, duplicates


def string_post(method: str, params: dict[str, Any]) -> pd.DataFrame:
    response = requests.post(
        f"{STRING_BASE}/tsv/{method}", data=params, timeout=TIMEOUT,
        headers={"User-Agent": CALLER},
    )
    if response.status_code == 404:
        return pd.DataFrame()
    response.raise_for_status()
    if not response.text.strip():
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(response.text), sep="\t")


def map_genes(genes: list[str], taxon_id: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Map identifiers while preserving every query and surfacing ambiguity."""
    raw = string_post("get_string_ids", {
        "identifiers": "\r".join(genes), "species": taxon_id,
        "echo_query": 1, "limit": 5, "caller_identity": CALLER,
    })
    cols = ["queryItem", "queryIndex", "stringId", "preferredName", "annotation"]
    if raw.empty:
        return pd.DataFrame(columns=cols + ["status"]), pd.DataFrame()
    raw = raw.rename(columns={"queryItem": "queryItem", "queryIndex": "queryIndex"})
    records = []
    for original in genes:
        matches = raw[raw["queryItem"].astype(str).str.casefold() == original.casefold()].copy()
        if matches.empty:
            records.append({"queryItem": original, "queryIndex": None, "stringId": None,
                            "preferredName": None, "annotation": None, "status": "Unrecognized"})
            continue
        exact = matches[matches["preferredName"].astype(str).str.casefold() == original.casefold()]
        if len(matches) == 1:
            chosen = matches.iloc[0]
            status = "Mapped"
        elif len(exact) == 1:
            chosen = exact.iloc[0]
            status = "Mapped (exact-name match; alternatives listed)"
        else:
            chosen = None
            status = "Ambiguous — review candidates"
        records.append({
            "queryItem": original,
            "queryIndex": None if chosen is None else chosen.get("queryIndex"),
            "stringId": None if chosen is None else chosen.get("stringId"),
            "preferredName": None if chosen is None else chosen.get("preferredName"),
            "annotation": None if chosen is None else chosen.get("annotation"),
            "status": status,
        })
    return pd.DataFrame(records), raw


def get_edges(mapping: pd.DataFrame, config: AnalysisConfig) -> pd.DataFrame:
    mapped = mapping[mapping.stringId.notna()]
    ids = mapped.stringId.astype(str).tolist()
    if not ids:
        return pd.DataFrame()
    params = {
        "identifiers": "\r".join(ids), "species": config.taxon_id,
        "required_score": round(config.confidence * 1000),
        "network_type": config.network_type, "caller_identity": CALLER,
    }
    if config.expand_partners:
        params["limit"] = config.partners_per_gene
        raw = string_post("interaction_partners", params)
    else:
        raw = string_post("network", params)
    if raw.empty:
        return pd.DataFrame(columns=["protein_A", "protein_B", "confidence", "evidence_experimental"])
    raw = raw.rename(columns={
        "stringId_A": "id_A", "stringId_B": "id_B",
        "preferredName_A": "name_A", "preferredName_B": "name_B",
        "score": "score", "escore": "evidence_experimental",
    })
    required = {"id_A", "id_B", "name_A", "name_B", "score"}
    if not required.issubset(raw.columns):
        raise ValueError(f"Unexpected STRING response fields: {', '.join(raw.columns)}")
    if config.expand_partners:
        seed_ids = set(ids)
        raw = raw[raw.id_A.astype(str).isin(seed_ids) | raw.id_B.astype(str).isin(seed_ids)].copy()
    edges = raw.rename(columns={"name_A": "protein_A", "name_B": "protein_B"}).copy()
    edges["confidence"] = pd.to_numeric(edges.score, errors="coerce") / 1000
    edges = edges.dropna(subset=["confidence"])
    edges = edges[edges.confidence >= config.confidence]
    edges = edges[edges.protein_A != edges.protein_B]
    edges[["protein_A", "protein_B"]] = pd.DataFrame(
        [sorted(pair) for pair in zip(edges.protein_A, edges.protein_B)], index=edges.index
    )
    edges = edges.sort_values("confidence", ascending=False).drop_duplicates(["protein_A", "protein_B"])
    return edges.reset_index(drop=True)


def analyze_network(mapping: pd.DataFrame, edges: pd.DataFrame) -> tuple[nx.Graph, pd.DataFrame, pd.DataFrame]:
    graph = nx.Graph()
    seeds = mapping[mapping.stringId.notna()]
    for row in seeds.itertuples(index=False):
        graph.add_node(str(row.preferredName), submitted_as=str(row.queryItem), is_seed=True)
    if not edges.empty:
        for row in edges.itertuples(index=False):
            attrs = {"confidence": float(row.confidence)}
            experimental = getattr(row, "evidence_experimental", None)
            if experimental is not None and pd.notna(experimental):
                attrs["evidence_experimental"] = float(experimental)
            graph.add_edge(str(row.protein_A), str(row.protein_B), **attrs)
            if row.protein_A not in seeds.preferredName.astype(str).values:
                graph.nodes[str(row.protein_A)].update(submitted_as="", is_seed=False)
            if row.protein_B not in seeds.preferredName.astype(str).values:
                graph.nodes[str(row.protein_B)].update(submitted_as="", is_seed=False)
    if not graph.number_of_nodes():
        return graph, pd.DataFrame(), pd.DataFrame()
    degree = dict(graph.degree())
    degree_c = nx.degree_centrality(graph)
    between = nx.betweenness_centrality(graph, weight=None, normalized=True)
    pagerank = nx.pagerank(graph, weight="confidence") if graph.number_of_edges() else {n: 0.0 for n in graph}
    metrics = pd.DataFrame({"Gene": list(graph.nodes()), "Degree": [degree[n] for n in graph],
        "Degree_Centrality": [degree_c[n] for n in graph],
        "Betweenness_Centrality": [between[n] for n in graph], "PageRank": [pagerank[n] for n in graph],
        "Submitted_Gene": [graph.nodes[n].get("submitted_as", "") for n in graph],
        "Is_Seed": [graph.nodes[n].get("is_seed", False) for n in graph]})
    rank_cols = ["Degree_Centrality", "Betweenness_Centrality", "PageRank"]
    metrics["Consensus_Rank"] = metrics[rank_cols].rank(ascending=False, method="average").mean(axis=1)
    metrics = metrics.sort_values(["Consensus_Rank", "Gene"]).reset_index(drop=True)
    communities = list(nx.community.greedy_modularity_communities(graph, weight="confidence")) if graph.number_of_edges() else [{n} for n in graph]
    clusters = pd.DataFrame([(gene, i) for i, group in enumerate(communities, 1) for gene in sorted(group)],
                            columns=["Gene", "Cluster"])
    return graph, metrics, clusters


def run_enrichment(genes: list[str], organism: str, sources: list[str]) -> tuple[pd.DataFrame, str | None]:
    response = requests.post("https://biit.cs.ut.ee/gprofiler/api/gost/profile/",
        json={"organism": organism, "query": genes, "sources": sources,
              "all_results": True, "user_threshold": 0.05}, timeout=TIMEOUT)
    response.raise_for_status()
    results = response.json().get("result", [])
    return pd.DataFrame(results), response.json().get("meta", {}).get("version")


def make_figure(graph: nx.Graph, metrics: pd.DataFrame, clusters: pd.DataFrame) -> go.Figure:
    pos = nx.spring_layout(graph, seed=23, weight="confidence")
    cluster_map = clusters.set_index("Gene").Cluster.to_dict() if not clusters.empty else {}
    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    for a, b in graph.edges():
        edge_x += [pos[a][0], pos[b][0], None]
        edge_y += [pos[a][1], pos[b][1], None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line={"width": 1, "color": "#b8c4d3"}, hoverinfo="skip"))
    ordered = metrics.set_index("Gene")
    nodes = list(graph.nodes())
    fig.add_trace(go.Scatter(x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers+text",
        text=nodes, textposition="top center", customdata=[[graph.degree(n), cluster_map.get(n, ""), graph.nodes[n].get("is_seed", False)] for n in nodes],
        hovertemplate="%{text}<br>Degree: %{customdata[0]}<br>Community: %{customdata[1]}<br>Submitted: %{customdata[2]}<extra></extra>",
        marker={"size": [14 + min(graph.degree(n), 20) for n in nodes], "color": [cluster_map.get(n, 0) for n in nodes],
                "colorscale": "Viridis", "showscale": True, "line": {"width": 1, "color": "white"}}))
    fig.update_layout(height=650, showlegend=False, margin={"l": 10, "r": 10, "t": 20, "b": 10},
                      xaxis={"visible": False}, yaxis={"visible": False}, plot_bgcolor="white")
    return fig


def package_results(config: AnalysisConfig, genes: list[str], duplicates: list[str], mapping: pd.DataFrame,
                    mapping_candidates: pd.DataFrame, edges: pd.DataFrame, metrics: pd.DataFrame,
                    clusters: pd.DataFrame, enrichment: pd.DataFrame, graph: nx.Graph,
                    network_figure: go.Figure, enrichment_version: str | None) -> bytes:
    buffer = io.BytesIO()
    metadata = {"config": asdict(config), "submitted_genes": genes, "duplicate_genes": duplicates,
                "created_utc": datetime.now(timezone.utc).isoformat(),
                "string_api": STRING_BASE, "gprofiler_data_version": enrichment_version,
                "protein_count": graph.number_of_nodes(), "interaction_count": graph.number_of_edges()}
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, frame in [("gene_mapping.csv", mapping), ("mapping_candidates.csv", mapping_candidates),
                            ("interactions.csv", edges), ("centrality_ranking.csv", metrics),
                            ("communities.csv", clusters), ("functional_enrichment.csv", enrichment)]:
            archive.writestr(name, frame.to_csv(index=False))
        archive.writestr("analysis_metadata.json", json.dumps(metadata, indent=2))
        report = [
            "# Universal PPI analysis report", "",
            f"- Condition: {config.condition or 'Not specified'}",
            f"- Organism: {config.species_name} (NCBI taxon {config.taxon_id})",
            f"- STRING network type: {config.network_type}",
            f"- Minimum STRING combined score: {config.confidence:.2f}",
            f"- Enrichment sources: {', '.join(config.enrichment_sources) or 'none'}; "
            f"g:Profiler data version: {enrichment_version or 'not available'}",
            f"- Submitted genes: {len(genes)}; mapped: {int(mapping.stringId.notna().sum())}; "
            f"unmapped or ambiguous: {int(mapping.stringId.isna().sum())}",
            f"- Network proteins: {graph.number_of_nodes()}; interactions: {graph.number_of_edges()}",
            f"- Partner expansion: {config.expand_partners} (limit {config.partners_per_gene} per submitted gene)",
            "", "## Interpretation", "",
            "Centrality ranks describe position within this selected network and do not demonstrate disease causation. "
            "STRING functional associations may include indirect associations; consult edge evidence fields. "
            "Enrichment is exploratory and depends on the selected library and service data version.",
        ]
        archive.writestr("analysis_report.md", "\n".join(report))
        archive.writestr("network_interactive.html", network_figure.to_html(include_plotlyjs="cdn", full_html=True))
        graph_file = io.BytesIO()
        nx.write_graphml(graph, graph_file)
        archive.writestr("network.graphml", graph_file.getvalue())
    return buffer.getvalue()


def render() -> None:
    st.set_page_config(page_title="Universal PPI Explorer", page_icon="🧬", layout="wide")
    st.markdown("""
    <style>
      .block-container {padding-top: 2rem; max-width: 1450px}
      [data-testid="stMetric"] {background:#f5f8fc;padding:14px;border-radius:12px;border:1px solid #e5ebf3}
      h1 {letter-spacing:-.03em}
    </style>
    """, unsafe_allow_html=True)
    st.title("🧬 Universal PPI Explorer")
    st.caption("Explore protein association networks for any gene set and supported organism. Research and education use only; results do not establish disease causation.")

    with st.sidebar:
        st.header("Analysis setup")
        condition = st.text_input("Disease or biological condition", placeholder="e.g., Parkinson’s disease")
        species_name = st.selectbox("Organism", list(SPECIES) + ["Other (NCBI taxon ID)"])
        taxon_id = st.number_input("NCBI taxon ID" if species_name == "Other (NCBI taxon ID)" else "Species taxon ID",
            min_value=1, value=9606 if species_name == "Other (NCBI taxon ID)" else SPECIES[species_name], step=1,
            disabled=species_name != "Other (NCBI taxon ID)")
        confidence = st.slider("Minimum STRING confidence", 0.0, 1.0, 0.7, 0.05,
                               help="STRING's 0–1000 score is displayed here on a 0–1 scale.")
        network_type = st.selectbox("Network type", ["functional", "physical"],
             help="Functional associations include indirect evidence. Physical networks focus on physical protein interactions.")
        expand = st.checkbox("Add interaction partners")
        partners = st.slider("Partners per submitted gene", 1, 50, 10, disabled=not expand)
        sources = st.multiselect("Enrichment libraries", ["GO:BP", "GO:MF", "GO:CC", "KEGG", "REAC", "WP", "CORUM", "HP"],
                                  default=["GO:BP"])
    left, right = st.columns([2, 1])
    with left:
        gene_text = st.text_area("Gene symbols or identifiers", height=170,
            placeholder="Paste any number of genes separated by commas, spaces, or new lines")
        uploads = st.file_uploader("Upload gene list (.txt or .csv)", type=["txt", "csv"], accept_multiple_files=True)
    with right:
        st.markdown("#### Input tips")
        st.write("Paste symbols, UniProt IDs, or other identifiers recognized by STRING. CSV files can contain a header or a single column. Duplicate entries are reported and analyzed once.")
        st.info("Disease-to-gene suggestions are not enabled yet. Disease text labels this analysis; it does not generate or assume associated genes.")

    genes, duplicates = parse_genes(gene_text, uploads)
    if duplicates:
        st.warning(f"Found {len(duplicates)} duplicate entries; each unique identifier will be submitted once. Duplicates: {', '.join(duplicates[:20])}")
    st.caption(f"{len(genes)} unique submitted gene(s)")
    run = st.button("Run PPI analysis", type="primary", disabled=not genes, use_container_width=True)
    if not run:
        st.markdown("---")
        st.markdown("**Workflow:** identifier mapping → STRING network → centrality and consensus → communities → functional enrichment → export")
        return
    config = AnalysisConfig(condition=condition.strip(), species_name=species_name,
        taxon_id=int(taxon_id), confidence=confidence, network_type=network_type,
        expand_partners=expand, partners_per_gene=partners, enrichment_sources=sources)
    try:
        with st.status("Mapping genes and retrieving current database results…", expanded=True) as status:
            st.write(f"Mapping {len(genes)} identifiers with STRING for taxon {config.taxon_id}.")
            mapping, candidates = map_genes(genes, config.taxon_id)
            if mapping.stringId.notna().sum() == 0:
                status.update(label="No submitted gene was mapped", state="error")
                st.error("STRING did not map any submitted identifiers for this species. Check the selected organism and gene list. No analysis was run.")
                st.dataframe(mapping, use_container_width=True)
                return
            st.write("Fetching network edges and calculating topology statistics.")
            edges = get_edges(mapping, config)
            graph, metrics, clusters = analyze_network(mapping, edges)
            enrichment = pd.DataFrame()
            enrichment_version = None
            if sources:
                st.write("Running enrichment with g:Profiler.")
                seeds = mapping.loc[mapping.stringId.notna(), "preferredName"].astype(str).unique().tolist()
                try:
                    organism_id = "hsapiens" if config.taxon_id == 9606 else None
                    if organism_id is None:
                        # g:Profiler organism identifiers differ from NCBI taxon IDs; resolve through its public registry.
                        org_response = requests.get("https://biit.cs.ut.ee/gprofiler/api/util/organisms_list/", timeout=TIMEOUT)
                        org_response.raise_for_status()
                        orgs = org_response.json()
                        organism_id = next((x.get("id") for x in orgs if str(x.get("tax_id")) == str(config.taxon_id)), None)
                    if organism_id:
                        enrichment, enrichment_version = run_enrichment(seeds, organism_id, sources)
                    else:
                        enrichment = pd.DataFrame()
                        st.warning("This taxon is not available in g:Profiler's organism list; enrichment was skipped.")
                except Exception as exc:
                    st.warning(f"Enrichment could not be retrieved: {exc}. Network and centrality results are available.")
            status.update(label="Analysis complete", state="complete", expanded=False)
    except requests.RequestException as exc:
        st.error(f"A database request failed: {exc}. Verify internet access and try again. Submitted genes and selected settings are retained above.")
        return
    except Exception as exc:
        st.error(f"Analysis could not be completed: {exc}")
        return

    st.subheader("Analysis overview")
    st.write(f"**Condition:** {config.condition or 'Not specified'} · **Organism:** {config.species_name} (taxon {config.taxon_id}) · **Network:** {config.network_type} · **Confidence ≥ {config.confidence:.2f}**")
    mapped_count = int(mapping.stringId.notna().sum())
    missing_count = len(mapping) - mapped_count
    a, b, c, d = st.columns(4)
    a.metric("Submitted", len(genes)); b.metric("Mapped", mapped_count); c.metric("Proteins", graph.number_of_nodes()); d.metric("Interactions", graph.number_of_edges())
    if missing_count:
        st.warning(f"{missing_count} input(s) were not uniquely mapped. Review their status below; these are not silently discarded.")

    tabs = st.tabs(["Network", "Gene mapping", "Centrality", "Communities", "Enrichment", "Export"])
    with tabs[0]:
        if graph.number_of_edges():
            st.plotly_chart(make_figure(graph, metrics, clusters), use_container_width=True)
        else:
            st.info("No interactions met the selected threshold. Mapped proteins are retained as isolated network nodes.")
        if config.network_type == "functional":
            st.caption("STRING functional associations can include indirect links supported by genomic context, coexpression, databases, experiments, and text mining. They are not all experimentally confirmed physical interactions.")
        elif "evidence_experimental" in edges and not edges.empty:
            st.caption("The experimental evidence score is available per edge below; a physical network still represents database-supported interactions and should be interpreted with its evidence fields.")
        st.dataframe(edges, use_container_width=True, hide_index=True)
    with tabs[1]:
        st.dataframe(mapping, use_container_width=True, hide_index=True)
        if not candidates.empty:
            with st.expander("STRING mapping candidates (up to five per input)"):
                st.dataframe(candidates, use_container_width=True, hide_index=True)
    with tabs[2]:
        if not metrics.empty:
            st.plotly_chart(px.bar(metrics.sort_values("Degree"), x="Degree", y="Gene", orientation="h", color="Is_Seed", title="Network degree by protein"), use_container_width=True)
            st.dataframe(metrics, use_container_width=True, hide_index=True)
    with tabs[3]:
        st.metric("Communities detected", clusters.Cluster.nunique() if not clusters.empty else 0)
        st.dataframe(clusters, use_container_width=True, hide_index=True)
    with tabs[4]:
        st.caption(f"Source: g:Profiler · organism-specific over-representation · sources: {', '.join(sources) or 'none selected'} · service data version: {enrichment_version or 'not returned'}")
        if enrichment.empty:
            st.info("No enrichment results are available. Check the selected libraries, organism support, and submitted mapped genes.")
        else:
            st.dataframe(enrichment, use_container_width=True, hide_index=True)
    with tabs[5]:
        figure = make_figure(graph, metrics, clusters) if graph.number_of_nodes() else go.Figure()
        bundle = package_results(config, genes, duplicates, mapping, candidates, edges, metrics, clusters,
                                 enrichment, graph, figure, enrichment_version)
        st.download_button("Download complete results (ZIP)", data=bundle, file_name="ppi_analysis_results.zip", mime="application/zip", type="primary")
        st.download_button("Download interactions (CSV)", data=edges.to_csv(index=False), file_name="ppi_interactions.csv", mime="text/csv")
        st.download_button("Download centrality table (CSV)", data=metrics.to_csv(index=False), file_name="ppi_centrality.csv", mime="text/csv")
        st.download_button("Download communities (CSV)", data=clusters.to_csv(index=False), file_name="ppi_communities.csv", mime="text/csv")
        st.caption("The ZIP contains mapping and candidate tables, interactions, rankings, communities, enrichment results, a GraphML network, and analysis metadata.")


if __name__ == "__main__":
    render()
