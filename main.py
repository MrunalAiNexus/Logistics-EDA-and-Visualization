"""Execute and export the Week 2 logistics exploratory analysis."""
import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import platform
from time import perf_counter

import pandas as pd

import config
from src.analysis import describe, prepare, profile, relations, temporal
from src.ingestion import load_dataset, sha256, verify_week_one
from src.insights import build_insights
from src.metrics import build_kpis
from src.statistics import test_relationships, wilson
from src.visualization import generate_figures


def json_write(path: Path, value) -> None:
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")


def serialize(table):
    return json.loads(table.to_json(orient="records",double_precision=12))


def run(source: Path, root: Path, *, provenance=False, figures=True) -> dict:
    """Run analysis, generate artifacts and verify the input remains unchanged."""
    root=root.resolve()
    if root.is_relative_to(config.WEEK_ONE.resolve()):
        raise ValueError("Output directory cannot be within the Week 1 project.")
    source=source.resolve()
    if source.is_relative_to((root/"outputs").resolve()):
        raise ValueError("Input must be outside the generated outputs directory.")
    stages={}
    started=perf_counter()
    files={name: root/"outputs"/name for name in ["figures","tables","metrics","statistics","reports","logs"]}
    for path in files.values():
        path.mkdir(parents=True,exist_ok=True)
    log=[]
    def record(stage,previous):
        stages[stage]=round(perf_counter()-previous,3)
        message=f"{stage}: {stages[stage]:.3f} s"
        print(message,flush=True)
        log.append(message)
    clock=perf_counter()
    evidence=verify_week_one(source,config.WEEK_ONE) if provenance else None
    record("Provenance",clock)
    clock=perf_counter()
    frame,metadata=load_dataset(source,expected_sha=config.CLEAN_SHA if provenance else None)
    full=pd.read_csv(source,dtype="string",keep_default_na=False)
    metadata["original_duplicate_rows"]=int(full.duplicated(subset=[name for name in full if name!="source_record"]).sum())
    aliases={}
    for name,canonical in (("sales_per_customer","order_item_total"),("benefit_per_order","order_profit_per_order")):
        if {name,canonical} <= set(full):
            aliases[f"{name} equals {canonical}"]=int(full[name].eq(full[canonical]).sum())
    metadata["alias_equal_counts"]=aliases
    record("Ingestion",clock)
    clock=perf_counter()
    lines,order,quality=prepare(frame)
    tables=profile(lines,source=full)
    del full
    tables.update(relations(lines,order))
    tables.update(temporal(order))
    tables["descriptive_orders"]=describe(order,["sales","profit","discount","eligible_delay","lines"])
    kpis,status,reconciliation=build_kpis(lines,order)
    tables.update(kpis=kpis,delivery_status=status,risk_reconciliation=reconciliation)
    tests=test_relationships(order)
    tables["statistical_tests"]=tests
    interval=[]
    for key in ["shipping_mode","market","order_region"]:
        for row in tables[f"by_{key}"].itertuples(index=False):
            low,high=wilson(int(row.late_orders),int(row.eligible))
            interval.append(dict(segment_type=key,segment=getattr(row,key),eligible=int(row.eligible),
                                 late_orders=int(row.late_orders),rate=row.late_rate,lower=low,upper=high))
    tables["late_rate_intervals"]=pd.DataFrame(interval)
    record("Analysis",clock)
    clock=perf_counter()
    charts=generate_figures(lines,order,tables,files["figures"]) if figures else []
    insights,recommendations=build_insights(tables,charts)
    record("Visualization",clock)
    clock=perf_counter()
    for key,table in tables.items():
        table.to_csv(files["tables"]/f"{key}.csv",index=False)
    with pd.ExcelWriter(files["tables"]/"analysis_tables.xlsx",engine="openpyxl") as workbook:
        for key,table in tables.items():
            table.to_excel(workbook,sheet_name=key[:31],index=False)
    for key,table in {"kpis":kpis,"statistical_tests":tests,"late_rate_intervals":tables["late_rate_intervals"]}.items():
        dest=files["metrics"] if key=="kpis" else files["statistics"]
        json_write(dest/f"{key}.json",serialize(table))
    kpis.to_csv(files["metrics"]/"kpis.csv",index=False)
    kpis.to_excel(files["metrics"]/"kpis.xlsx",index=False)
    safe_fields=["shipping_mode","delivery_status","days_for_shipping_real","days_for_shipment_scheduled"]
    sample=lines[safe_fields]
    json_write(files["metrics"]/"safe_preview.json",{"first":serialize(sample.head(5)),"last":serialize(sample.tail(5))})
    metadata["dimensions_verified_again"]=metadata["rows"]==len(lines)
    metadata["analysis_quality"]=quality
    metadata["week_one_provenance"]=evidence
    metadata["dependencies"]={p:importlib.metadata.version(p) for p in
                              ["pandas","numpy","matplotlib","seaborn","scipy","openpyxl","python-docx","pytest","nbclient"]}
    metadata["python"]=platform.python_version()
    json_write(files["metrics"]/"dataset_metadata.json",metadata)
    json_write(files["metrics"]/"figure_catalog.json",charts)
    json_write(files["reports"]/"insights.json",insights)
    json_write(files["reports"]/"recommendations.json",recommendations)
    for name,data in (("INSIGHTS",insights),("RECOMMENDATIONS",recommendations)):
        text=[f"# {name.title()}"]
        for item in data:
            text.extend([""]+[f"- **{k.replace('_',' ').capitalize()}** {v}" for k,v in item.items()])
        (files["reports"]/f"{name}.md").write_text("\n".join(text)+"\n",encoding="utf-8")
    record("Exports",clock)
    if sha256(source)!=metadata["sha256"]:
        raise ValueError("Source changed during the pipeline run.")
    stages["total_seconds"]=round(perf_counter()-started,3)
    json_write(files["metrics"]/"performance.json",stages)
    (files["logs"]/"pipeline.log").write_text(datetime.now(timezone.utc).isoformat()+"\n"+"\n".join(log)+"\n",encoding="utf-8")
    print(f"Complete: {len(lines):,} lines, {len(order):,} orders, {len(charts)} figures, {len(tables)} tables.")
    return {"metadata":metadata,"kpis":kpis,"figures":charts,"tables":tables}


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=config.DEFAULT_INPUT)
    parser.add_argument("--output-dir",type=Path,default=config.ROOT)
    parser.add_argument("--stage",choices=["all","analysis","report"],default="all")
    parser.add_argument("--skip-figures",action="store_true",help="Use only for quick analytical regression runs.")
    args=parser.parse_args(argv)
    try:
        if args.output_dir.resolve().is_relative_to(config.WEEK_ONE.resolve()):
            raise ValueError("Output directory cannot be inside Week 1.")
        if args.stage!="report":
            run(args.input,args.output_dir,provenance=args.input.resolve()==config.DEFAULT_INPUT.resolve(),
                figures=not args.skip_figures)
        if args.stage in {"all","report"}:
            from src.reporting import generate_report
            generate_report(args.output_dir)
    except (OSError,ValueError) as exc:
        parser.exit(1,f"Error: {exc}\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
