"""Verify repeatable pipeline output and report contents using no Week 1 files."""
import hashlib
from pathlib import Path

from docx import Document
import matplotlib.pyplot as plt
from PIL import Image

from main import run
from src.ingestion import sha256
from src.reporting import generate_report


def test_end_to_end_figure_report_and_repeat(input_csv,tmp_path):
    digest=sha256(input_csv)
    first=tmp_path/"first"
    second=tmp_path/"second"
    result=run(input_csv,first)
    run(input_csv,second,figures=False)
    assert sha256(input_csv)==digest
    for table in (first/"outputs/tables").glob("*.csv"):
        assert table.read_bytes()==(second/"outputs/tables"/table.name).read_bytes()
    assert 10 < len(result["figures"]) <= 35
    assert not plt.get_fignums()
    for number,figure in enumerate(result["figures"],1):
        assert figure["number"]==number
        asset=first/"outputs/figures"/figure["file"]
        assert asset.stat().st_size>1000
        with Image.open(asset) as png:
            assert abs(png.info["dpi"][0]-300)<1
    doc=Document(generate_report(first))
    titles={p.text for p in doc.paragraphs if p.style.name=="Heading 1"}
    assert {"References","Statistical analysis","Logistics KPI definitions and results"}<=titles
    assert len(doc.inline_shapes)==len(result["figures"])
    assert any("Mendeley Data" in p.text for p in doc.paragraphs)
    assert "Distinct orders" in [r.cells[0].text for t in doc.tables for r in t.rows]
    assert "001" not in (first/"outputs/metrics/safe_preview.json").read_text(encoding="utf-8")
