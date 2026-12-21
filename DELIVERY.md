# Universal PPI Explorer — local delivery

## Start from the project directory

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Open http://127.0.0.1:5173/ or /structures or /#als. The local setup uses the existing Python virtual environment and frontend node_modules. The API listens on loopback port 8000. Changes to Python require restarting the API.

## Architecture and data

React + TypeScript via Vite, FastAPI/Python, SQLite for local development or PostgreSQL through psycopg when `DATABASE_URL` is configured. Existing table structure is retained. The app requires no account: the API creates an anonymous researcher identity and an expiring HttpOnly session cookie, with analyses and research datasets scoped to that browser session. Clearing or expiring the cookie makes saved session data inaccessible. JSON and ZIP include saved research tables and PDF includes their provenance and summaries. Treat exports as potentially sensitive. Local molecular viewer inputs are transient. Command-line results stay in the selected folder until imported.

## Methods and files

- frontend/src/App.tsx and styles.css — navigation, dark landing page, privacy disclosures, threshold comparison of six selected scores from https://github.com/shahdhossam000/als-bbb-drug-repurposing . The case study is limited to two drugs and three targets.
- frontend/src/pages.tsx and Structures.tsx — imported expression preview, BBB probability filter, pose viewer, local command configuration, compound ranking, threshold counts, heatmap, job list and MD series separated by metric and unit. Expression preview uses adjusted p ≤ cutoff and absolute log2 fold change ≥ cutoff with directional sign. It does not refit expression models. BBB filtering uses imported unitless probabilities only. Ranking retains the minimum completed kcal/mol score per pair. Compare only like protocols. No missing value is a zero. Matrix preview limited to 30 by 30, ranking to 50. Display bonds are inferred.
- frontend/public/mol — 3Dmol 3.0.0 library and license, locally generated 1IEP tutorial poses. WebGL required.
- run_vina.py — local Windows CLI, one prepared receptor and one or more prepared ligands per run. Vina 1.2.7 from https://github.com/forlilab/AutoDock-Vina/releases/tag/v1.2.7 installed under .runtime/vina.exe, local SHA256 E0C4B2715E0C1A74F6E92D0F3BE0328AC97542EAFBC111E6B1EFAD897A73CCE5. The binary and tutorial inputs are local runtime dependencies. Files are not embedded in a distributable installer.
- backend/main.py, backend/core/reports.py, tests/test_app.py — session-scoped evidence exports, PDF summary and export assertions.

## Reproduce the software check

Use a fresh output directory each time. Tutorial files come from the Vina v1.2.7 example/basic_docking/solution directory. This low-effort check tests execution only.

```powershell
.\.venv\Scripts\python.exe run_vina.py .runtime/1iep_receptor.pdbqt .runtime/1iep_ligand.pdbqt --center 15.190 53.903 16.917 --size 20 20 20 --exhaustiveness 1 --out .runtime/recheck-vina
.\.venv\Scripts\python.exe -m pytest -q
Set-Location frontend
node node_modules/typescript/bin/tsc -b
node node_modules/vite/bin/vite.js build
```

Run metadata, input hashes, status and parameters are in run.json, with one log and pose file per successful job and scores.csv for Research data import. Provide receptor-specific box parameters for other systems. The viewer does not prepare receptors, assign protonation states or launch server jobs.

## Verification and outstanding work

12 automated tests passed including authentication, isolation, migrations, graph metrics, comparison, research imports and PDF/ZIP/JSON export. One Starlette test-client deprecation warning. TypeScript and production build passed with a JS chunk-size warning. API responded after restart. 1IEP test generated four poses with best score -8.663 kcal/mol. Browser verified 40 atoms per pose after fixing ENDROOT parsing and confirmed the ALS cutoff updates. No clinical inference follows from these values.

Live provider access for STRING, Open Targets, g:Profiler and DGIdb was not established in these checks. Tests include mocked network responses. Provider access needs internet and service availability. Full browser regression, mobile testing, live cohort retrieval, full pharmacokinetic prediction, new MD simulations, automatic pocket and interaction annotation, direct browser job execution and original notebook figure restoration remain unverified or unavailable. No original notebook was supplied. Use external validated expression, ADMET and trajectory results. No public deployment.
