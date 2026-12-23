# BioLens Presentation Demo Mode

## Purpose
A guided, defense-ready walkthrough of BioLens using **saved, clearly labeled demonstration data**. The demo works without live external API calls.

## Start the demo
1. Start the app (local):
   - Backend: `.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000`
   - Frontend: `npm.cmd --prefix frontend run dev`
2. Open BioLens.
3. Click **Presentation Demo** (landing page hero/nav, or workspace dashboard/top bar).
4. Or open directly: `/demo`.

## Presenting
- Use **Previous / Next** or keyboard **Left / Right** arrows.
- Use the **stage menu** to jump to any stage.
- Open **Presenter notes** for: what to say, what to point at, why it matters, likely professor question, concise answer, and scientific limitation.
- Use **Fullscreen** for projector display.
- Use **Open this feature in BioLens** to show the real workspace view for the stage.
- Use **Reset Demo** to return to stage 1 and reset local demo state.
- Use **Exit Demo** to return to the normal workspace.

## Demo data (labeled)
- Saved analysis fixture: `frontend/src/demo/demoData.ts` (`demo-alzheimers-2026`).
- Theme: Alzheimer’s disease (curated/labeled example gene list).
- Includes saved network/metrics/enrichment/disease-evidence example rows with provenance labels.
- Gene intersection demo preloads a labeled illustrative pair of lists.
- 3D viewer stage uses the included local structure asset (`frontend/public/mol/1iep-poses.pdbqt`) as a molecular visualization/software-testing demo.

## Safety / scientific labeling rules
- Demo values are labeled as saved/curated/illustrative examples.
- Do not present demo rows as newly verified live scientific results.
- Association scores are **not** probabilities of causation.
- Enrichment is statistical over-representation, not proof of causation.
- 3D viewer is visualization only; browser does not run docking/MD simulations.

## Limitations
- External live services (STRING/Open Targets/g:Profiler/Enrichr/DGIdb/PubChem/RCSB) may be unavailable; demo mode does not depend on them.
- Research Data page may be empty unless real imported records exist in the current workspace DB; the demo stage includes labeled example record types/provenance.
- Frontend automated UI navigation tests are not configured (no frontend test runner in project); backend/fixture tests and frontend build were verified.
