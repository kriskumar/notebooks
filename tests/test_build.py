"""Landing-page metadata: guide text, model kind and explainer video per app."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / ".github/scripts/build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def _setup(tmp_path, with_video=True):
    (tmp_path / "apps").mkdir(); (tmp_path / "guides").mkdir(); (tmp_path / "videos").mkdir()
    app = tmp_path / "apps" / "oil.py"
    app.write_text('"""\nOil — Interactive Explorer\n\nSystem dynamics model with inline Euler integration.\n"""\n')
    (tmp_path / "guides" / "oil.json").write_text(json.dumps({
        "title": "How high does oil go?",
        "motivation": "About **20 mb/d** pass the strait. Forecasts assume the barrels are lost.\n\n1. Pipelines.",
        "recipes": [{"name": "a"}, {"name": "b"}]}))
    if with_video:
        (tmp_path / "videos" / "oil.mp4").write_bytes(b"x")
        (tmp_path / "videos" / "oil_chapters.json").write_text('[{"name": "Intro", "start": 0.0}]')
        (tmp_path / "videos" / "oil.jpg").write_bytes(b"x")
    return app


def test_model_meta_reads_guide_kind_and_video(tmp_path):
    app = _setup(tmp_path)
    m = build._model_meta(app, tmp_path / "guides", tmp_path / "videos")
    assert m["kind"] == "System dynamics"
    assert m["title"] == "How high does oil go?"
    assert m["blurb"] == "About 20 mb/d pass the strait. Forecasts assume the barrels are lost."
    assert m["scenarios"] == 2
    assert m["video"] == "videos/oil.mp4"
    assert m["chapters"] == [{"name": "Intro", "start": 0.0}]
    assert m["poster"] == "videos/oil.jpg"


def test_model_meta_without_guide_or_video(tmp_path):
    app = _setup(tmp_path, with_video=False)
    (tmp_path / "guides" / "oil.json").unlink()
    app.write_text('"""\n    BaseStepModel — abstract base class for step-based (non-RL) ABM models.\n"""\n')
    m = build._model_meta(app, tmp_path / "guides", tmp_path / "videos")
    assert m["kind"] == "Agent-based" and m["video"] is None and m["title"] is None and m["scenarios"] == 0


def test_copy_videos(tmp_path):
    _setup(tmp_path)
    out = tmp_path / "_site"
    build._copy_videos(tmp_path / "videos", out)
    assert (out / "videos" / "oil.mp4").exists() and (out / "videos" / "oil_chapters.json").exists()


def test_template_renders_video_card_and_link(tmp_path):
    apps = [{"display_name": "Oil", "html_path": "apps/oil.html", "kind": "System dynamics",
             "title": "How high does oil go?", "blurb": "B", "scenarios": 2,
             "video": "videos/oil.mp4", "poster": "videos/oil.jpg", "chapters": [{"name": "Intro", "start": 0.0}]}]
    build._generate_index(tmp_path, ROOT / "templates/tailwind.html.j2", [], apps)
    html = (tmp_path / "index.html").read_text()
    assert 'src="videos/oil.jpg"' in html
    assert 'href="apps/oil.html"' in html and "videos/oil.mp4" in html and "How high does oil go?" in html
