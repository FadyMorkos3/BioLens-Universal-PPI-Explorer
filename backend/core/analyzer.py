from __future__ import annotations

import math
import time
from typing import Any

import networkx as nx
import pandas as pd


IMPORTANCE_WEIGHTS = {"degree_centrality": 1 / 3,
                      "betweenness_centrality": 1 / 3, "pagerank": 1 / 3}
MCC_NODE_LIMIT = 120
MCC_CLIQUE_LIMIT = 10000
MCC_TIME_LIMIT_SECONDS = 0.5


def _normalize(series: pd.Series) -> pd.Series:
    low, high = float(series.min()), float(series.max())
    if high == low:
        return pd.Series([0.0 if high == 0 else 100.0] * len(series), index=series.index)
    return (series - low) / (high - low) * 100


def _weighted_pagerank(graph: nx.Graph, alpha: float = 0.85, max_iter: int = 1000,
                       tolerance: float = 1e-8) -> dict[str, float]:
    """Power-iteration PageRank without requiring NetworkX's optional SciPy backend."""
    nodes = list(graph)
    count = len(nodes)
    rank = {node: 1 / count for node in nodes}
    weighted_degree = {node: sum(float(data.get("confidence", 1))
        for _, _, data in graph.edges(node, data=True)) for node in nodes}
    for _ in range(max_iter):
        dangling = sum(rank[node] for node in nodes if weighted_degree[node] == 0) / count
        updated = {node: (1 - alpha) / count + alpha * dangling for node in nodes}
        for source in nodes:
            total = weighted_degree[source]
            if total:
                for target in graph.neighbors(source):
                    weight = float(graph[source][target].get("confidence", 1))
                    updated[target] += alpha * rank[source] * weight / total
        if sum(abs(updated[node] - rank[node]) for node in nodes) < tolerance:
            return updated
        rank = updated
    return rank


def maximal_clique_centrality(graph: nx.Graph, *, node_limit: int = MCC_NODE_LIMIT,
                              clique_limit: int = MCC_CLIQUE_LIMIT,
                              time_limit: float = MCC_TIME_LIMIT_SECONDS) -> tuple[dict[str, int | None], dict[str, Any]]:
    """Exact MCC (sum of (clique_size-1)! over maximal cliques) with strict workload limits.

    Partial values are discarded if enumeration exceeds a limit. MCC can grow very
    quickly; graphs outside these limits report it as unavailable instead of showing
    an incomplete rank or blocking the request indefinitely.
    """
    nodes = list(graph.nodes())
    if len(nodes) > node_limit:
        return {node: None for node in nodes}, {"status": "unavailable", "reason": f"Network has {len(nodes)} nodes; exact MCC is limited to {node_limit} nodes.", "method": "Exact maximal-clique enumeration"}
    if graph.number_of_edges() == 0:
        return {node: 0 for node in nodes}, {"status": "computed", "reason": "No edges; MCC is 0 for every isolated node.", "method": "Exact maximal-clique enumeration"}
    values = {node: 0 for node in nodes}
    started = time.monotonic()
    clique_count = 0
    for clique in nx.find_cliques(graph):
        if clique_count >= clique_limit or time.monotonic() - started > time_limit:
            return {node: None for node in nodes}, {"status": "unavailable", "reason": "Exact clique enumeration exceeded its time or clique-count limit; partial scores were discarded.", "method": "Exact maximal-clique enumeration"}
        clique_count += 1
        if len(clique) < 2:
            continue
        contribution = math.factorial(len(clique) - 1)
        for node in clique:
            values[node] += contribution
    return values, {"status": "computed", "reason": f"Enumerated {clique_count} maximal cliques exactly.", "method": "MCC(v) = Σ (|C|−1)! over maximal cliques C containing v"}


def build_analysis(mapped_rows: list[dict[str, Any]], edges: list[dict[str, Any]]) -> dict[str, Any]:
    graph = nx.Graph()
    by_id = {r["string_id"]: r for r in mapped_rows if r.get("string_id")}
    for row in mapped_rows:
        if row.get("string_id"):
            graph.add_node(row["preferred_name"], string_id=row["string_id"], submitted_as=row["query"], is_seed=True)
    for edge in edges:
        a, b = edge["source"], edge["target"]
        if not graph.has_node(a):
            graph.add_node(a, string_id=edge["source_id"], submitted_as=edge.get("source_submitted_as", ""), is_seed=edge.get("source_is_seed", False))
        if not graph.has_node(b):
            graph.add_node(b, string_id=edge["target_id"], submitted_as=edge.get("target_submitted_as", ""), is_seed=edge.get("target_is_seed", False))
        graph.add_edge(a, b, confidence=float(edge["confidence"]))
    nodes = list(graph.nodes())
    if not nodes:
        return {"nodes": [], "edges": edges, "metrics": [], "communities": [],
                "network_statistics": {"proteins": 0, "interactions": 0, "density": 0,
                    "average_degree": 0, "connected_components": 0, "communities": 0,
                    "clustering_coefficient": 0}}
    degree = dict(graph.degree())
    degree_centrality = nx.degree_centrality(graph)
    closeness_centrality = nx.closeness_centrality(graph, distance=None, wf_improved=True)
    mcc, mcc_metadata = maximal_clique_centrality(graph)
    betweenness = nx.betweenness_centrality(graph, normalized=True, weight=None)
    pagerank = _weighted_pagerank(graph) if graph.number_of_edges() else {node: 0.0 for node in nodes}
    metrics = pd.DataFrame({"gene": nodes, "degree": [degree[n] for n in nodes],
        "degree_centrality": [degree_centrality[n] for n in nodes],
        "closeness_centrality": [closeness_centrality[n] for n in nodes],
        "mcc": [mcc[n] for n in nodes],
        "betweenness_centrality": [betweenness[n] for n in nodes],
        "pagerank": [pagerank[n] for n in nodes],
        "submitted_as": [graph.nodes[n].get("submitted_as", "") for n in nodes],
        "is_seed": [bool(graph.nodes[n].get("is_seed", False)) for n in nodes]})
    for col in IMPORTANCE_WEIGHTS:
        metrics[col + "_normalized"] = _normalize(metrics[col])
    metrics["network_importance_score"] = sum(
        metrics[col + "_normalized"] * weight for col, weight in IMPORTANCE_WEIGHTS.items())
    metrics["consensus_rank"] = metrics[["degree_centrality", "betweenness_centrality", "pagerank"]].rank(
        ascending=False, method="average").mean(axis=1)
    metrics = metrics.sort_values(["consensus_rank", "gene"]).reset_index(drop=True)
    comms = list(nx.community.greedy_modularity_communities(graph, weight="confidence")) if graph.number_of_edges() else [{n} for n in nodes]
    communities = []
    for index, members in enumerate(comms, 1):
        genes = sorted(members)
        sub = graph.subgraph(genes)
        communities.append({"community": index, "genes": genes, "protein_count": len(genes),
            "interaction_count": sub.number_of_edges(), "density": nx.density(sub),
            "average_degree": sum(dict(sub.degree()).values()) / len(genes) if genes else 0})
    community_for = {gene: c["community"] for c in communities for gene in c["genes"]}
    metrics["community"] = metrics.gene.map(community_for)
    nx.set_node_attributes(graph, community_for, "community")
    statistics = {"proteins": graph.number_of_nodes(), "interactions": graph.number_of_edges(),
        "density": nx.density(graph),
        "average_degree": sum(degree.values()) / len(nodes),
        "connected_components": nx.number_connected_components(graph), "communities": len(communities),
        "clustering_coefficient": nx.average_clustering(graph)}
    node_rows = [{"id": graph.nodes[n].get("string_id", n), "label": n,
        "is_seed": graph.nodes[n].get("is_seed", False), "submitted_as": graph.nodes[n].get("submitted_as", ""),
        "community": community_for.get(n)} for n in nodes]
    metrics_rows = metrics.replace({float("nan"): None}).to_dict("records")
    return {"nodes": node_rows, "edges": edges, "metrics": metrics_rows,
            "communities": communities, "network_statistics": statistics,
            "scoring": {"method": "Equal-weight min-max normalized mean (0–100); constant zero metric contributes 0; constant nonzero metric contributes 100.",
                "weights": IMPORTANCE_WEIGHTS,
                "note": "Network importance is a network-topology score, not disease causality. Disease association evidence is reported separately."},
            "mcc_metadata": mcc_metadata}
