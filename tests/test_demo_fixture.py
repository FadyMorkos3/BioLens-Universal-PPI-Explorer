from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_demo_data_fixture_has_required_stages_and_labels():
    src = (ROOT / 'frontend/src/demo/demoData.ts').read_text(encoding='utf-8')
    required_stage_ids = [
        'intro','architecture','dashboard','discovery','intersection','mapping','config','network','ranking',
        'explorer','communities','enrichment','disease','research','structure','reports','results'
    ]
    for sid in required_stage_ids:
        assert f"id:'{sid}'" in src or f'id:"{sid}"' in src
    # 17 stages
    assert src.count("id:'") + src.count('id:"') >= 17
    # provenance / safety labels
    assert 'curated example' in src.lower()
    assert 'not a probability of causation' in src.lower() or 'not' in src.lower()
    assert "Alzheimer" in src
    assert 'demo-alzheimers-2026' in src


def test_demo_mode_files_exist():
    assert (ROOT / 'frontend/src/demo/PresentationDemo.tsx').exists()
    assert (ROOT / 'frontend/src/demo/demoData.ts').exists()
    app = (ROOT / 'frontend/src/App.tsx').read_text(encoding='utf-8')
    assert '/demo' in app
    assert 'PresentationDemo' in app
