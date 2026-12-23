import type { Analysis } from '../types'

export type DemoStage = {
  id: string
  title: string
  short: string
  route?: string
  say: string
  point: string
  why: string
  question: string
  answer: string
  limitation: string
}

export const DEMO_ANALYSIS: Analysis = {
  id: 'demo-alzheimers-2026',
  title: "Alzheimer's disease demo analysis (curated example)",
  condition: "Alzheimer's disease (demo)",
  organism: 'Homo sapiens',
  genes: ['APP', 'PSEN1', 'PSEN2', 'APOE', 'MAPT', 'BACE1', 'CLU', 'SORL1', 'TREM2', 'SNCA'],
  config: { confidence: 0.7, network_type: 'functional', add_interactors: 0, species: 9606 },
  created_at: '2026-12-23T07:00:00Z',
  results: {
    nodes: [
      { id: 'APP', label: 'APP', is_seed: true, submitted_as: 'APP', community: 0 },
      { id: 'PSEN1', label: 'PSEN1', is_seed: true, submitted_as: 'PSEN1', community: 0 },
      { id: 'PSEN2', label: 'PSEN2', is_seed: true, submitted_as: 'PSEN2', community: 0 },
      { id: 'APOE', label: 'APOE', is_seed: true, submitted_as: 'APOE', community: 0 },
      { id: 'MAPT', label: 'MAPT', is_seed: true, submitted_as: 'MAPT', community: 1 },
      { id: 'BACE1', label: 'BACE1', is_seed: true, submitted_as: 'BACE1', community: 0 },
      { id: 'CLU', label: 'CLU', is_seed: true, submitted_as: 'CLU', community: 1 },
      { id: 'SORL1', label: 'SORL1', is_seed: true, submitted_as: 'SORL1', community: 1 },
      { id: 'TREM2', label: 'TREM2', is_seed: true, submitted_as: 'TREM2', community: 1 },
      { id: 'SNCA', label: 'SNCA', is_seed: true, submitted_as: 'SNCA', community: 1 },
    ],
    network_statistics: { proteins: 10, interactions: 18, density: 0.4, average_degree: 3.6, connected_components: 1, communities: 2 },
    mapping: [
      { query: 'APP', status: 'mapped', string_id: '9606.ENSP00000284981', preferred_name: 'APP', candidates: [] },
      { query: 'PSEN1', status: 'mapped', string_id: '9606.ENSP00000326366', preferred_name: 'PSEN1', candidates: [] },
      { query: 'PSEN2', status: 'mapped', string_id: '9606.ENSP00000355747', preferred_name: 'PSEN2', candidates: [] },
      { query: 'APOE', status: 'mapped', string_id: '9606.ENSP00000252486', preferred_name: 'APOE', candidates: [] },
      { query: 'MAPT', status: 'mapped', string_id: '9606.ENSP00000303214', preferred_name: 'MAPT', candidates: [] },
      { query: 'BACE1', status: 'mapped', string_id: '9606.ENSP00000318585', preferred_name: 'BACE1', candidates: [] },
      { query: 'CLU', status: 'mapped', string_id: '9606.ENSP00000315130', preferred_name: 'CLU', candidates: [] },
      { query: 'SORL1', status: 'mapped', string_id: '9606.ENSP00000260197', preferred_name: 'SORL1', candidates: [] },
      { query: 'TREM2', status: 'mapped', string_id: '9606.ENSP00000362205', preferred_name: 'TREM2', candidates: [] },
      { query: 'SNCA', status: 'mapped', string_id: '9606.ENSP00000338345', preferred_name: 'SNCA', candidates: [] },
      { query: 'AP0E', status: 'unmapped', string_id: null, preferred_name: null, candidates: [] },
      { query: 'PSN1', status: 'ambiguous', string_id: null, preferred_name: null, candidates: [{ string_id: '9606.ENSP00000326366', preferred_name: 'PSEN1', annotation: 'Presenilin-1' }] },
    ],
    metrics: [
      { gene: 'APP', degree: 7, degree_centrality: 0.78, closeness_centrality: 0.82, betweenness_centrality: 0.31, mcc: 5, pagerank: 0.17, submitted_as: 'APP', is_seed: true, degree_centrality_normalized: 1, betweenness_centrality_normalized: 1, pagerank_normalized: 1, network_importance_score: 1, consensus_rank: 1, community: 0 },
      { gene: 'PSEN1', degree: 5, degree_centrality: 0.56, closeness_centrality: 0.69, betweenness_centrality: 0.14, mcc: 4, pagerank: 0.12, submitted_as: 'PSEN1', is_seed: true, degree_centrality_normalized: 0.67, betweenness_centrality_normalized: 0.45, pagerank_normalized: 0.62, network_importance_score: 0.58, consensus_rank: 2, community: 0 },
      { gene: 'APOE', degree: 4, degree_centrality: 0.44, closeness_centrality: 0.64, betweenness_centrality: 0.10, mcc: 3, pagerank: 0.11, submitted_as: 'APOE', is_seed: true, degree_centrality_normalized: 0.50, betweenness_centrality_normalized: 0.32, pagerank_normalized: 0.54, network_importance_score: 0.45, consensus_rank: 3, community: 0 },
      { gene: 'BACE1', degree: 4, degree_centrality: 0.44, closeness_centrality: 0.62, betweenness_centrality: 0.08, mcc: 3, pagerank: 0.10, submitted_as: 'BACE1', is_seed: true, degree_centrality_normalized: 0.50, betweenness_centrality_normalized: 0.26, pagerank_normalized: 0.46, network_importance_score: 0.41, consensus_rank: 4, community: 0 },
      { gene: 'PSEN2', degree: 3, degree_centrality: 0.33, closeness_centrality: 0.58, betweenness_centrality: 0.03, mcc: 2, pagerank: 0.09, submitted_as: 'PSEN2', is_seed: true, degree_centrality_normalized: 0.33, betweenness_centrality_normalized: 0.10, pagerank_normalized: 0.38, network_importance_score: 0.27, consensus_rank: 5, community: 0 },
      { gene: 'MAPT', degree: 3, degree_centrality: 0.33, closeness_centrality: 0.56, betweenness_centrality: 0.02, mcc: 2, pagerank: 0.09, submitted_as: 'MAPT', is_seed: true, degree_centrality_normalized: 0.33, betweenness_centrality_normalized: 0.06, pagerank_normalized: 0.38, network_importance_score: 0.26, consensus_rank: 6, community: 1 },
      { gene: 'CLU', degree: 3, degree_centrality: 0.33, closeness_centrality: 0.55, betweenness_centrality: 0.02, mcc: 2, pagerank: 0.08, submitted_as: 'CLU', is_seed: true, degree_centrality_normalized: 0.33, betweenness_centrality_normalized: 0.06, pagerank_normalized: 0.31, network_importance_score: 0.24, consensus_rank: 7, community: 1 },
      { gene: 'SORL1', degree: 2, degree_centrality: 0.22, closeness_centrality: 0.52, betweenness_centrality: 0.01, mcc: 1, pagerank: 0.08, submitted_as: 'SORL1', is_seed: true, degree_centrality_normalized: 0.17, betweenness_centrality_normalized: 0.03, pagerank_normalized: 0.31, network_importance_score: 0.17, consensus_rank: 8, community: 1 },
      { gene: 'TREM2', degree: 2, degree_centrality: 0.22, closeness_centrality: 0.50, betweenness_centrality: 0.01, mcc: 1, pagerank: 0.08, submitted_as: 'TREM2', is_seed: true, degree_centrality_normalized: 0.17, betweenness_centrality_normalized: 0.03, pagerank_normalized: 0.31, network_importance_score: 0.17, consensus_rank: 9, community: 1 },
      { gene: 'SNCA', degree: 3, degree_centrality: 0.33, closeness_centrality: 0.54, betweenness_centrality: 0.02, mcc: 1, pagerank: 0.08, submitted_as: 'SNCA', is_seed: true, degree_centrality_normalized: 0.33, betweenness_centrality_normalized: 0.06, pagerank_normalized: 0.31, network_importance_score: 0.24, consensus_rank: 10, community: 1 },
    ],
    edges: [
      { source: 'APP', target: 'PSEN1', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000326366', confidence: 0.99, source_is_seed: true, target_is_seed: true },
      { source: 'APP', target: 'PSEN2', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000355747', confidence: 0.97, source_is_seed: true, target_is_seed: true },
      { source: 'APP', target: 'BACE1', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000318585', confidence: 0.99, source_is_seed: true, target_is_seed: true },
      { source: 'APP', target: 'APOE', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000252486', confidence: 0.95, source_is_seed: true, target_is_seed: true },
      { source: 'APP', target: 'MAPT', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000303214', confidence: 0.92, source_is_seed: true, target_is_seed: true },
      { source: 'APP', target: 'CLU', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000315130', confidence: 0.84, source_is_seed: true, target_is_seed: true },
      { source: 'APP', target: 'SORL1', source_id: '9606.ENSP00000284981', target_id: '9606.ENSP00000260197', confidence: 0.91, source_is_seed: true, target_is_seed: true },
      { source: 'PSEN1', target: 'PSEN2', source_id: '9606.ENSP00000326366', target_id: '9606.ENSP00000355747', confidence: 0.99, source_is_seed: true, target_is_seed: true },
      { source: 'PSEN1', target: 'BACE1', source_id: '9606.ENSP00000326366', target_id: '9606.ENSP00000318585', confidence: 0.93, source_is_seed: true, target_is_seed: true },
      { source: 'PSEN1', target: 'APOE', source_id: '9606.ENSP00000326366', target_id: '9606.ENSP00000252486', confidence: 0.84, source_is_seed: true, target_is_seed: true },
      { source: 'PSEN1', target: 'MAPT', source_id: '9606.ENSP00000326366', target_id: '9606.ENSP00000303214', confidence: 0.82, source_is_seed: true, target_is_seed: true },
      { source: 'PSEN2', target: 'BACE1', source_id: '9606.ENSP00000355747', target_id: '9606.ENSP00000318585', confidence: 0.88, source_is_seed: true, target_is_seed: true },
      { source: 'APOE', target: 'CLU', source_id: '9606.ENSP00000252486', target_id: '9606.ENSP00000315130', confidence: 0.96, source_is_seed: true, target_is_seed: true },
      { source: 'APOE', target: 'TREM2', source_id: '9606.ENSP00000252486', target_id: '9606.ENSP00000362205', confidence: 0.91, source_is_seed: true, target_is_seed: true },
      { source: 'TREM2', target: 'CLU', source_id: '9606.ENSP00000362205', target_id: '9606.ENSP00000315130', confidence: 0.73, source_is_seed: true, target_is_seed: true },
      { source: 'SNCA', target: 'MAPT', source_id: '9606.ENSP00000338345', target_id: '9606.ENSP00000303214', confidence: 0.86, source_is_seed: true, target_is_seed: true },
      { source: 'SNCA', target: 'APOE', source_id: '9606.ENSP00000338345', target_id: '9606.ENSP00000252486', confidence: 0.79, source_is_seed: true, target_is_seed: true },
      { source: 'SNCA', target: 'BACE1', source_id: '9606.ENSP00000338345', target_id: '9606.ENSP00000318585', confidence: 0.71, source_is_seed: true, target_is_seed: true },
    ],
    communities: [
      { community: 0, genes: ['APP', 'PSEN1', 'PSEN2', 'BACE1', 'APOE'], protein_count: 5, interaction_count: 9, density: 0.9, average_degree: 3.6 },
      { community: 1, genes: ['MAPT', 'SNCA', 'CLU', 'SORL1', 'TREM2'], protein_count: 5, interaction_count: 4, density: 0.4, average_degree: 1.6 },
    ],
    enrichment: [
      { group: 'GO:BP', term: 'amyloid-beta metabolic process', term_id: 'GO:0042982', source: 'GO:BP', p_value: 0.0000012, adjusted_p_value: 0.00041, intersection_size: 5, query_size: 10, genes: ['APP', 'PSEN1', 'PSEN2', 'BACE1', 'APOE'], description: 'Saved example enrichment row (labeled demo data).' },
      { group: 'GO:CC', term: 'early endosome', term_id: 'GO:0005769', source: 'GO:CC', p_value: 0.00021, adjusted_p_value: 0.0068, intersection_size: 4, query_size: 10, genes: ['APP', 'BACE1', 'SORL1', 'APOE'], description: 'Saved example enrichment row (labeled demo data).' },
      { group: 'KEGG', term: 'Alzheimer disease', term_id: 'hsa05010', source: 'KEGG', p_value: 0.0000003, adjusted_p_value: 0.00009, intersection_size: 6, query_size: 10, genes: ['APP', 'PSEN1', 'PSEN2', 'BACE1', 'APOE', 'MAPT'], description: 'Saved example enrichment row (labeled demo data).' },
    ],
    enrichment_metadata: { provider: 'g:Profiler (saved demo example)', version: 'demo fixture', sources: ['GO:BP','GO:MF','GO:CC','KEGG','REAC'], correction: 'g:SCS (example metadata)' },
    disease_association_source: 'Open Targets (saved demo example)',
    disease_evidence: [
      { gene: 'APOE', target_id: 'ENSG00000130203', score: 0.89, score_percent: 89, datasource_scores: [{id:'genetic_association',score:0.7},{id:'literature',score:0.4}], source: 'Open Targets (saved demo example)', evidence_count: 12, sources: ['GWAS','Literature'] } as any,
      { gene: 'APP', target_id: 'ENSG00000142192', score: 0.86, score_percent: 86, datasource_scores: [{id:'genetic_association',score:0.8}], source: 'Open Targets (saved demo example)', evidence_count: 10, sources: ['Genetics','Literature'] } as any,
      { gene: 'PSEN1', target_id: 'ENSG00000080815', score: 0.84, score_percent: 84, datasource_scores: [{id:'genetic_association',score:0.82}], source: 'Open Targets (saved demo example)', evidence_count: 9, sources: ['Genetics'] } as any,
    ],
    warnings: ['Demo mode: saved labeled example outputs. Not newly verified live scientific results.'],
    metadata: { string_version: '12.0 (demo fixture)', analysis_timestamp_utc: '2026-12-23T07:05:00Z', gprofiler_data_version: 'demo fixture' },
    scoring: { method: 'Network Importance Score (normalized centrality average)', weights: { degree_centrality_normalized: 1/3, betweenness_centrality_normalized: 1/3, pagerank_normalized: 1/3 }, note: 'MCC is reported separately and is not part of NIS.' },
    mcc_metadata: { status: 'computed', reason: 'Demo fixture', method: 'Maximal clique centrality' },
  },
}

export const DEMO_GENE_SET_LEFT = ['APP', 'PSEN1', 'PSEN2', 'BACE1', 'APOE', 'MAPT']
export const DEMO_GENE_SET_RIGHT = ['APOE', 'CLU', 'TREM2', 'SORL1', 'APP', 'TYROBP']

export const DEMO_GENE_SET_RESULT = {
  left_name: 'Alzheimer GWAS list (illustrative)',
  right_name: 'Microglia-related list (illustrative)',
  left_count: 6,
  right_count: 6,
  overlap_count: 2,
  overlap_percent_left: 33.33,
  overlap_percent_right: 33.33,
  jaccard_index: 0.2,
  overlap: ['APOE', 'APP'],
  left_only: ['BACE1', 'MAPT', 'PSEN1', 'PSEN2'],
  right_only: ['CLU', 'SORL1', 'TREM2', 'TYROBP'],
}

export const DEMO_STAGES: DemoStage[] = [
  { id:'intro', title:'Project introduction', short:'What BioLens is', say:'Introduce BioLens as a web platform that turns gene lists into evidence-aware protein interaction networks.', point:'Point to the problem, objective, and how evidence is organized.', why:'Sets context before showing features.', question:'What problem does BioLens solve?', answer:'It helps researchers move from a gene list to an organized network/evidence view without manually stitching multiple databases.', limitation:'BioLens organizes evidence; it does not by itself prove biological causation.' },
  { id:'architecture', title:'System architecture', short:'Frontend to data sources', say:'Walk through the architecture: React frontend, FastAPI backend, NetworkX analysis, storage, and external biological resources.', point:'Click each component in the diagram.', why:'Shows engineering design and separation of concerns.', question:'Why separate frontend and backend?', answer:'The UI handles interaction/visualization while the backend handles validation, analysis, and external API integration.', limitation:'External resources depend on network availability and third-party uptime.' },
  { id:'dashboard', title:'Dashboard', short:'Saved demo workspace', say:'Show the dashboard and explain that this is a saved, clearly labeled demonstration analysis.', point:'Point to history, workspace navigation, and available features.', why:'Orients the audience in the real product.', question:'Is this a live analysis?', answer:'This is a saved demonstration analysis preloaded for reliability during the defense.', limitation:'Saved demo outputs are examples for presentation, not new live database pulls.' },
  { id:'discovery', title:'Disease context and gene discovery', short:"Alzheimer's disease theme", say:"Use Alzheimer's disease as the theme and show a curated gene list with Open Targets as the disease-association source.", point:'Point to the curated list and provenance labels.', why:'Connects the software to a realistic research question.', question:'Where do disease genes come from?', answer:'BioLens can query Open Targets for disease-associated targets; this demo uses a curated/labeled example list for reliability.', limitation:'Association scores are not probabilities of causation and curated lists can be incomplete.' },
  { id:'intersection', title:'Gene intersection', short:'Compare two lists', say:'Demonstrate how two gene lists are compared using overlap, unique sets, Jaccard similarity, and a Venn-style view.', point:'Point to shared genes and the arithmetic example.', why:'Gene-list comparison is a common early analysis step.', question:'What does Jaccard similarity mean?', answer:'It is overlap divided by union. Here 2 shared genes / 10 total unique genes = 0.20 (20%).', limitation:'Overlap is descriptive and depends on input list quality and naming.' },
  { id:'mapping', title:'Identifier mapping', short:'Resolve gene IDs', say:'Show mapping results including mapped, unmapped, duplicate, and ambiguous identifiers.', point:'Point to APP/PSEN1 mapped rows and the AP0E/PSN1 example issues.', why:'Correct identifier mapping prevents wrong network inputs.', question:'Why can mapping fail?', answer:'Typos, outdated symbols, wrong organism, or ambiguous names can prevent a confident match.', limitation:'Automated mapping should be reviewed before scientific conclusions.' },
  { id:'config', title:'Network configuration', short:'Analysis settings', say:'Explain the saved settings: functional network, confidence 0.70, Homo sapiens, seed proteins only.', point:'Point to network type, confidence threshold, and partner expansion toggle.', why:'Settings control what edges are included.', question:'Why use a confidence threshold?', answer:'It filters weaker associations and makes the network easier to interpret; too high can hide real edges.', limitation:'Threshold choice affects network size and metrics.' },
  { id:'network', title:'Protein interaction network', short:'Cytoscape visualization', say:'Inspect the saved network graph. Nodes are proteins/genes; edges are STRING-supported associations with confidence weights.', point:'Zoom, search, and click a node.', why:'Visual structure reveals connectivity patterns.', question:'Functional vs physical association?', answer:'Physical means direct/complex contact evidence; functional means proteins may participate in related processes, including indirect links.', limitation:'An edge is evidence of association, not proof of disease mechanism.' },
  { id:'ranking', title:'Hub ranking', short:'Centrality and NIS', say:'Explain hub metrics and the Network Importance Score formula using normalized components.', point:'Point to APP row and the formula.', why:'Prioritizes candidates for follow-up.', question:'How is Network Importance calculated?', answer:'NIS = (Normalized Degree + Normalized Betweenness + Normalized PageRank) / 3. MCC is shown separately.', limitation:'Centrality indicates network position, not biological importance in every context.' },
  { id:'explorer', title:'Gene Explorer', short:'Gene-level details', say:'Open a gene profile to show annotations, identifiers, and network measures.', point:'Select APP or APOE.', why:'Connects network statistics to biological identity.', question:'What can you learn here?', answer:'A gene’s identifiers, annotation/source links, and its role in the constructed network.', limitation:'Profiles summarize available records; missing fields do not mean no biology exists.' },
  { id:'communities', title:'Communities', short:'Graph modules', say:'Show detected communities and their relationship to node colors in the graph.', point:'Point to community table and graph colors.', why:'Communities can suggest functional modules.', question:'What is a community?', answer:'A group of nodes more connected to each other than to the rest of the network.', limitation:'Community detection is algorithm-dependent and exploratory.' },
  { id:'enrichment', title:'Functional enrichment', short:'Statistical over-representation', say:'Show saved enrichment results with GO/KEGG/Reactome context and adjusted p-values.', point:'Point to term, source, adjusted p-value, and gene overlap.', why:'Helps interpret biological themes in a gene set.', question:'Does enrichment prove disease causation?', answer:'No. It shows statistical over-representation of terms; biological interpretation still requires evidence.', limitation:'Results depend on background set, gene list, and source databases.' },
  { id:'disease', title:'Disease evidence', short:'Open Targets association', say:'Show disease association rows and explain source evidence and score.', point:'Point to score and evidence count.', why:'Separates network centrality from disease evidence.', question:'Is association score a probability?', answer:'No. It is an evidence summary score from Open Targets sources, not a probability of causation.', limitation:'Disease association and network importance answer different questions.' },
  { id:'research', title:'Research Data', short:'Integrated study records', say:'Show the Research Data workspace for drug-target, expression, ADMET/BBB, docking, and MD records.', point:'Point to source/provenance labels.', why:'Keeps supporting study data connected to the network analysis.', question:'Which values are computed by BioLens?', answer:'Network metrics are computed by BioLens; docking/MD/ADMET rows can be imported; drug-target evidence can be retrieved from sources when available.', limitation:'Imported values must include provenance; do not fabricate clinical conclusions.' },
  { id:'structure', title:'3D structure viewer', short:'Molecular visualization', say:'Show the 3D viewer with the included 1IEP demonstration structure.', point:'Rotate/zoom the structure and switch representation.', why:'Makes structure review available inside BioLens.', question:'Does BioLens run simulations here?', answer:'No. This is a molecular visualization/viewer. The 1IEP file is a software-testing/demo structure.', limitation:'Viewer does not perform docking or molecular dynamics simulations in the browser.' },
  { id:'reports', title:'Reports and exports', short:'Shareable outputs', say:'Show export options and the sample report contents.', point:'Point to PDF/CSV/JSON/GraphML/PNG/ZIP.', why:'Supports reproducible handoff and reporting.', question:'What can be exported?', answer:'Tables, graph files, summaries, and a report package depending on the selected format.', limitation:'Exports reflect the selected analysis and its recorded provenance.' },
  { id:'results', title:'Results and limitations', short:'Honest close', say:'Close with demonstrated features, saved example outputs, checks, limitations, and future work.', point:'Point to completed vs proposed items.', why:'Transparent reporting is scientifically appropriate.', question:'What remains future work?', answer:'Live validation on new datasets, broader benchmarking, and expanded clinical/drug workflows are proposed, not completed.', limitation:'This demo proves software workflow; it is not a clinical validation study.' },
]