# BioLens: Universal PPI Explorer

BioLens is a research application for exploring protein-protein association networks and their supporting evidence. The platform combines a React and TypeScript interface, a FastAPI backend, NetworkX-based graph analysis, and session-scoped storage for analyses and imported research data.

## Overview

The application enables researchers to:

- submit or upload gene lists and map identifiers to STRING proteins;
- build functional or physical networks for a selected organism;
- calculate network centrality measures, community structure, and a 0-100 network importance score;
- compare two gene lists and review enrichment;
- view disease-association evidence and gene profiles;
- import external expression, drug-target, ADMET, docking, and molecular-dynamics results;
- view molecular poses and export analysis reports and data.

The former Streamlit interface remains available at `app.py`. The primary application is the React frontend with the FastAPI API.

## Installation

### Prerequisites

- Python 3.11 or newer
- Node.js 22 or newer with npm
- Windows PowerShell for the provided launcher
- Internet access for live biological data providers

### Local setup

Run these commands from the repository root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci --prefix frontend
```

Copy `.env.example` to `.env` and configure database settings when PostgreSQL is required. A local SQLite database is used by default.

Start the API and frontend together:

```powershell
.\start.ps1
```

Open `http://127.0.0.1:5173`. The API runs on `http://127.0.0.1:8000`, and logs are written to `.runtime/`.

To run the servers in visible terminals:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
node .\frontend\node_modules\vite\bin\vite.js --config .\frontend\vite.config.ts --host 127.0.0.1
```

Optional local docking requires the [AutoDock Vina 1.2.7 Windows executable](https://github.com/forlilab/AutoDock-Vina/releases/tag/v1.2.7) at `.runtime/vina.exe`. The molecular viewer works without Vina.

## Data sources

BioLens retrieves or accepts data from the following sources:

- **STRING 12.5:** identifier mapping and functional or physical protein-association networks.
- **Open Targets Platform:** disease and target-association evidence.
- **g:Profiler:** gene enrichment, organism-aware annotations, and community-level enrichment.
- **Enrichr:** alternative enrichment provider.
- **MyGene.info:** gene annotations and profiles.
- **DGIdb:** drug-target interaction searches.
- **User imports:** differential expression, ADMET/BBB, docking, and molecular-dynamics tables.
- **Local SQLite or Supabase/PostgreSQL:** saved analyses and session-scoped research data.

Provider responses are external evidence, not computed experimental results. Internet availability and provider changes can affect live output.

## Usage

1. Open the workbench and select **New analysis**.
2. Enter a condition and one or more gene identifiers. Paste a list or upload a TXT/CSV file.
3. Select the organism and review STRING mapping candidates.
4. Choose functional or physical network mode, confidence threshold, and optional partner expansion.
5. Run the analysis.
6. Explore the network, rankings, communities, enrichment, disease evidence, gene profiles, and gene comparison views.
7. Import research data or run the local docking helper when appropriate.
8. Export the analysis as PDF, CSV, JSON, GraphML, PNG, or ZIP.

No account or login is required. The API creates an anonymous browser session, and saved analyses are scoped to that session cookie. Clearing or expiring the cookie makes the associated saved work inaccessible.

## Results summary

The implemented analysis pipeline includes:

- degree, degree centrality, closeness, betweenness, confidence-weighted PageRank, and maximal-clique centrality;
- a Network Importance Score calculated from normalized degree centrality, betweenness, and PageRank at equal weight;
- greedy modularity communities and graph-level statistics;
- case-insensitive two-list gene comparison with overlap percentages and Jaccard similarity;
- session-scoped imports and reports with source metadata;
- PDF, CSV, JSON, GraphML, PNG, and ZIP exports.

Automated backend tests cover session isolation, database migrations, graph metrics, gene-set comparison, research imports, and exports. The TypeScript frontend build has also been checked. Previous local delivery testing generated four poses for the 1IEP example, with the best local Vina score reported as -8.663 kcal/mol. These are software and docking-tool checks, not biological or clinical validation.

The repository's previous verification details are in [DELIVERY.md](DELIVERY.md). Live provider access was not established in the automated checks. Provider availability and original notebook parity remain outside the verified scope.

## Folder structure

```text
BioLens-Universal-PPI-Explorer/
├── backend/
│   ├── core/                 # Database, authentication, graph analysis, reports, and imports
│   ├── services/             # STRING, Open Targets, g:Profiler, Enrichr, and DGIdb clients
│   ├── main.py               # FastAPI routes and application entry point
│   └── schemas.py            # API request and response models
├── frontend/
│   ├── src/                  # React, TypeScript, API client, pages, styles, and 3D viewer
│   ├── public/               # Static assets and local 3Dmol resources
│   └── package.json          # Frontend dependencies and build scripts
├── data/                     # Local SQLite database location
├── explanation/              # Project paper, guide, and presentation sources/output
├── supabase/
│   ├── migrations/           # PostgreSQL schema migrations
│   └── README.md             # Supabase setup notes
├── tests/                    # Backend pytest suite
├── app.py                    # Legacy Streamlit interface
├── run_vina.py               # Optional local AutoDock Vina command-line helper
├── start.ps1                 # Local Windows launcher
├── requirements.txt          # Python dependencies
├── pyproject.toml            # Python project metadata
├── .env.example              # Server-side environment variable template
├── DELIVERY.md               # Delivery, verification, and limitations record
└── README.md
```

## Testing

Run the backend test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Build the frontend:

```powershell
npm --prefix frontend run build
```

## Scientific interpretation

STRING's functional network can include indirect associations such as text mining or coexpression. The physical network mode requests physical interaction records. Open Targets scores summarize target-disease association evidence; they are not probabilities or proof of causation. Enrichment depends on provider libraries and correction methods.

Network rankings describe the selected graph and may change with identifier mapping, organism, confidence threshold, or partner expansion. Results support research and education only and must not be interpreted as clinical decisions or experimentally validated findings.
