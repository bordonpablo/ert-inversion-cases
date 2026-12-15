"""M4: build the static website in docs/ (GitHub Pages) from the run outputs. No notebooks, plain HTML."""
import argparse
import json
import shutil
from html import escape

from src.utils.config import ROOT, load_config, run_dir

CSS = """body{font-family:system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#222}
img{max-width:100%;border:1px solid #ddd}table{border-collapse:collapse}td,th{padding:.25rem .8rem;
border-bottom:1px solid #ddd;text-align:left}a{color:#0b5cad}.card{padding:1rem;border:1px solid #ddd;
border-radius:6px;margin:.6rem 0}"""


def table(d):
    rows = "".join(f"<tr><th>{escape(str(k))}</th><td>{escape(str(v))}</td></tr>" for k, v in d.items())
    return f"<table>{rows}</table>"


def read_json(p):
    return json.loads(p.read_text()) if p.exists() else None


def build_case(cfg):
    site = cfg["site"]
    slug = site["name"].lower().replace(" ", "_")
    dst = ROOT / "docs" / slug
    dst.mkdir(parents=True, exist_ok=True)
    figs = [("m00_load", "pseudosection_raw.png", "Observed data"),
            ("m02_invert", "model_pygimli.png", "Inverted model (pyGIMLi)"),
            ("m02_invert", "data_fit.png", "Data fit (observed vs. calculated)"),
            ("m03_compare", "comparison.png", "Comparison with Res2DInv")]
    body = [f"<p><a href='../index.html'>&larr; all cases</a></p><h1>{escape(site['title'])}</h1>",
            f"<p>{escape(site['description'])}</p>"]
    for mod, name, caption in figs:
        src = run_dir(cfg, mod) / name
        if src.exists():
            shutil.copy(src, dst / name)
            body.append(f"<h2>{caption}</h2><img src='{name}' alt='{caption}'>")
    for title, mod in [("Inversion statistics", "m02_invert"), ("Comparison with Res2DInv", "m03_compare"),
                       ("Data QC", "m01_qc")]:
        s = read_json(run_dir(cfg, mod) / "summary.json")
        if s:
            body.append(f"<h2>{title}</h2>{table(s)}")
    body.append(f"<h2>Parameters</h2>{table({**cfg['inversion'], **cfg['error_model']})}")
    (dst / "index.html").write_text(
        f"<!doctype html><meta charset='utf-8'><title>{escape(site['title'])}</title>"
        f"<style>{CSS}</style>{''.join(body)}", encoding="utf-8")
    meta = {"slug": slug, "title": site["title"], "description": site["description"],
            "rms": (read_json(run_dir(cfg, "m02_invert") / "summary.json") or {}).get("rms_pct")}
    (dst / "case.json").write_text(json.dumps(meta))
    return slug


def build_index():
    cases = [json.loads(p.read_text()) for p in sorted((ROOT / "docs").glob("*/case.json"))]
    cards = "".join(
        f"<div class='card'><a href='{c['slug']}/index.html'><b>{escape(c['title'])}</b></a>"
        f"<br>{escape(c['description'])}<br>RMS: {c['rms'] if c['rms'] is not None else 'n/a'} %</div>"
        for c in cases)
    (ROOT / "docs" / "index.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>ERT inversions with pyGIMLi</title>"
        f"<style>{CSS}</style><h1>ERT inversions with pyGIMLi</h1>"
        f"<p>Open-source alternative to Res2DInv: case studies, inversions and comparisons.</p>{cards}",
        encoding="utf-8")


def run(cfg_path=None):
    cfg = load_config(cfg_path)
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / ".nojekyll").write_text("")
    print("M4 built:", build_case(cfg))
    build_index()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    run(ap.parse_args().config)
