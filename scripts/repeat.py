"""Run an independent full analysis in a separate artifact directory."""
import argparse
import json
from pathlib import Path
import sys

import psutil

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from main import main


def repeat(directory: Path) -> int:
    code=main(["--output-dir",str(directory)])
    usage=psutil.Process().memory_info()
    (directory/"outputs/metrics/process.json").write_text(json.dumps(
        {"exit_code":code,"peak_working_set_bytes":getattr(usage,"peak_wset",None)}),encoding="utf-8")
    return code


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/".audit-runs/repeat")
    raise SystemExit(repeat(parser.parse_args().output_dir))
