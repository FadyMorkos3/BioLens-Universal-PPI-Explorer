from __future__ import annotations

from html import escape
import io
import json
import os
from pathlib import Path
import tempfile
import zipfile
from typing import Any


def _matplotlib_cache_dir() -> Path:
    configured = os.getenv("MPLCONFIGDIR")
    if configured:
        return Path(configured)
    default = Path(__file__).resolve().parents[2] / "data" / "matplotlib"
    try:
        default.mkdir(parents=True, exist_ok=True)
        probe = default / ".write-test"
        probe.touch()
        probe.unlink()
        return default
    except OSError:
        # Restricted application directories fall back to the system temporary directory.
        fallback = Path(tempfile.gettempdir()) / "biolens-matplotlib"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


matplotlib_cache = _matplotlib_cache_dir()
os.environ.setdefault("MPLCONFIGDIR", str(matplotlib_cache))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _network_png(results: dict[str, Any]) -> bytes:
    graph = nx.Graph()
    for n in results.get("nodes", []):
        graph.add_node(n["label"], seed=n.get("is_seed", False), community=n.get("community", 0))
    for e in results.get("edges", []):
        graph.add_edge(e["source"], e["target"], confidence=e["confidence"])
    fig, ax = plt.subplots(figsize=(11, 7))
    if graph.number_of_nodes():
        pos = nx.spring_layout(graph, seed=17, weight="confidence")
        communities = nx.get_node_attributes(graph, "community")
        nodes = list(graph.nodes())
        nx.draw_networkx_edges(graph, pos, alpha=.23, ax=ax, edge_color="#8ca3b8")
        nx.draw_networkx_nodes(graph, pos, ax=ax,
            node_color=[communities.get(n, 0) or 0 for n in nodes], cmap=plt.cm.viridis,
            node_size=[420 if graph.nodes[n].get("seed") else 250 for n in nodes],
            edgecolors=["#0f766e" if graph.nodes[n].get("seed") else "#64748b" for n in nodes], linewidths=1.6)
        nx.draw_networkx_labels(graph, pos, ax=ax, font_size=8)
    ax.axis("off")
    fig.tight_layout()
    output = io.BytesIO()
    fig.savefig(output, format="png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output.getvalue()


def _overlap_text(value: Any) -> str:
    if not isinstance(value, list):
        return str(value or "—")
    if value and any(isinstance(item, (list, dict)) for item in value):
        return "Legacy evidence codes (gene symbols unavailable)"
    return ", ".join(str(item) for item in value) or "—"


def report_pdf(analysis: dict[str, Any]) -> bytes:
    result, config = analysis["results"], analysis["config"]
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(letter), rightMargin=36, leftMargin=36, topMargin=34, bottomMargin=34)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=10))
    story = [Paragraph("Universal PPI Explorer — Analysis Report", styles["Title"]), Spacer(1, 12)]
    for label, value in [("Condition", analysis.get("condition") or "Not specified"),
        ("Organism", f"{analysis['organism']} (taxon {config.get('taxon_id')})"),
        ("Created", analysis.get("created_at")),
        ("Submitted genes", ", ".join(analysis.get("genes", []))),
        ("STRING", f"v{result.get('metadata', {}).get('string_version', 'not reported')} · {config.get('network_type')} · score ≥ {config.get('confidence')}"),
        ("Enrichment", json.dumps(result.get("enrichment_metadata", {}), ensure_ascii=False))]:
        story.append(Paragraph(f"<b>{label}:</b> {escape(str(value))}", styles["BodyText"]))
    stats = result.get("network_statistics", {})
    story += [Spacer(1, 10), Paragraph("Network statistics", styles["Heading2"])]
    stats_data = [["Proteins", "Interactions", "Density", "Average degree", "Components", "Communities"],
        [stats.get("proteins", 0), stats.get("interactions", 0), f"{stats.get('density',0):.3f}",
         f"{stats.get('average_degree',0):.2f}", stats.get("connected_components", 0), stats.get("communities", 0)]]
    table = Table(stats_data, repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0,0),(-1,0),colors.HexColor("#10243a")),
        ("TEXTCOLOR", (0,0),(-1,0),colors.white), ("BACKGROUND", (0,1),(-1,1),colors.HexColor("#edf4f6")),
        ("GRID", (0,0),(-1,-1),.4,colors.HexColor("#d6e0e7")), ("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("PADDING",(0,0),(-1,-1),7)]))
    story += [table, Spacer(1, 10), Paragraph("Network visualization", styles["Heading2"]),
              Image(io.BytesIO(_network_png(result)), width=8.6*inch, height=5.25*inch), PageBreak()]
    story.append(Paragraph("Gene ranking and network scoring", styles["Heading2"]))
    story.append(Paragraph(result.get("scoring", {}).get("method", ""), styles["Small"]))
    m = result.get("metrics", [])
    headers = ["Gene", "Seed", "Degree", "Betweenness", "PageRank", "Importance / 100", "Rank", "Community"]
    rows = [headers] + [[r.get("gene"), "Yes" if r.get("is_seed") else "No", r.get("degree"),
        f"{r.get('betweenness_centrality',0):.4f}", f"{r.get('pagerank',0):.4f}",
        f"{r.get('network_importance_score',0):.1f}", f"{r.get('consensus_rank',0):.1f}", r.get("community")] for r in m[:50]]
    ranking = Table(rows, repeatRows=1)
    ranking.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#10243a")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#d6e0e7")),
        ("FONTSIZE",(0,0),(-1,-1),8),("PADDING",(0,0),(-1,-1),5)]))
    story += [ranking, Spacer(1,12), Paragraph("Communities", styles["Heading2"])]
    for c in result.get("communities", []):
        story.append(Paragraph(f"Community {c['community']} · {c['protein_count']} proteins · {c['interaction_count']} edges · {', '.join(c['genes'])}", styles["Small"]))
    story += [Spacer(1, 10), Paragraph("Functional enrichment", styles["Heading2"])]
    e = result.get("enrichment", [])
    e_rows = [["Group", "Term", "Library", "Adjusted p", "Genes"]]
    e_rows += [[r.get("group"), str(r.get("term", ""))[:65], r.get("source"),
        f"{float(r['adjusted_p_value'] if r.get('adjusted_p_value') is not None else 1):.3g}", _overlap_text(r.get("genes", []))[:100]] for r in e[:80]]
    enrichment_table = Table(e_rows, repeatRows=1, colWidths=[1.0*inch,3.0*inch,1.0*inch,1.0*inch,3.2*inch])
    enrichment_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#10243a")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.35,colors.HexColor("#d6e0e7")),
        ("FONTSIZE",(0,0),(-1,-1),7),("PADDING",(0,0),(-1,-1),4)]))
    story.extend([enrichment_table, Spacer(1,12), Paragraph("Interpretation and limitations", styles["Heading2"]),
        Paragraph("Network importance and centrality describe topology within this selected network; they do not establish disease causation. STRING functional associations may be indirect, while the physical network uses STRING's physical interaction category. Disease association evidence is separate and carries Open Targets provenance. Enrichment is exploratory and provider-specific. This tool is for research and education, not clinical decisions.", styles["Small"])])
    datasets = analysis.get("research_datasets", [])
    if datasets:
        story.append(Paragraph("Supporting evidence and provenance", styles["Heading2"]))
        for item in datasets:
            rows = item["rows"]
            story.append(Paragraph(escape(item["name"]), styles["Heading3"]))
            line = f"{item['kind']} | {item['source']} | {len(rows)} rows | {item['created_at']}"
            story.append(Paragraph(escape(line), styles["Small"]))
            if item["kind"] == "expression":
                meta = item["metadata"]
                up = sum(r["differential_status"] == "upregulated" for r in rows)
                down = sum(r["differential_status"] == "downregulated" for r in rows)
                detail = f"Saved FDR cutoff {meta['fdr_threshold']}, absolute log2FC cutoff {meta['log2fc_threshold']}. Up {up}, down {down}."
            elif item["kind"] == "docking":
                valid = [r for r in rows if r.get("docking_score") is not None and r.get("score_unit") == "kcal/mol" and r["status"].lower() in {"complete","completed","success","succeeded","done"}]
                detail = f"{len(valid)} completed scores in kcal/mol across {len(set(r['target'] for r in valid))} targets. Docking estimates alone do not establish binding."
            elif item["kind"] == "molecular_dynamics":
                detail = "Trajectory metrics: " + ", ".join(sorted(set(str(r["metric"]) for r in rows))[:20])[:400]
            else:
                detail = f"{len(set(r.get('compound') or r.get('drug') for r in rows) - {None, ''})} distinct compound names. Evidence is source-dependent."
            story.append(Paragraph(escape(detail), styles["BodyText"]))
        story.append(Paragraph("The JSON export includes the underlying tables. Review source methods and experimental validation before drawing conclusions.",styles["Small"]))
    doc.build(story)
    return output.getvalue()


def export_bundle(analysis: dict[str, Any]) -> bytes:
    result = analysis["results"]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("analysis.json", json.dumps(analysis, indent=2, ensure_ascii=False))
        for key, name in [("metrics", "ranking.csv"), ("edges", "interactions.csv"),
                          ("communities", "communities.csv"), ("mapping", "gene_mapping.csv"),
                          ("enrichment", "functional_enrichment.csv"), ("disease_evidence", "disease_evidence.csv")]:
            rows = result.get(key, [])
            archive.writestr(name, pd.json_normalize(rows).to_csv(index=False) if rows else "")
        graph = nx.Graph()
        for node in result.get("nodes", []):
            graph.add_node(node["label"], **{k: str(v) if v is not None else "" for k,v in node.items() if k != "label"})
        for edge in result.get("edges", []):
            graph.add_edge(edge["source"], edge["target"], **{k: str(v) if v is not None else "" for k,v in edge.items() if k not in {"source", "target"}})
        graph_xml = io.BytesIO()
        nx.write_graphml(graph, graph_xml)
        archive.writestr("network.graphml", graph_xml.getvalue())
        archive.writestr("network.png", _network_png(result))
        archive.writestr("report.pdf", report_pdf(analysis))
    return buffer.getvalue()
