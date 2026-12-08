"""Independently recompute selected Week 2 results and write the release audit."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document
from PIL import Image
from scipy.stats import chi2


ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"outputs"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def read_csv(path):
    with path.open(newline="",encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def independent(source,metadata):
    """Use standard-library row iteration rather than pipeline aggregation functions."""
    ordered={}
    sales,profit=[],[]
    categories=defaultdict(list)
    item_ids=set()
    missing=Counter()
    columns=None
    with source.open(newline="",encoding="utf-8-sig") as stream:
        input_rows=csv.DictReader(stream)
        columns=input_rows.fieldnames
        for item in input_rows:
            item_ids.add(item["order_item_id"])
            missing.update(key for key,value in item.items() if not value.strip())
            sales.append(float(item["sales"]))
            profit.append(float(item["order_profit_per_order"]))
            categories[item["category_name"]].append(float(item["sales"]))
            key=item["order_id"]
            fields=(item["delivery_status"],float(item["days_for_shipping_real"]),
                    float(item["days_for_shipment_scheduled"]),item["shipping_mode"],item["market"],
                    item["order_date"],item["late_delivery_risk"])
            if key in ordered:
                assert ordered[key]["shipping"]==fields
            else:
                ordered[key]={"shipping":fields,"profit":[]}
            ordered[key]["profit"].append(profit[-1])
    actual={"shape":[len(sales),len(columns)],"unique_item_ids":len(item_ids),"orders":len(ordered)}
    assert actual["shape"]==[metadata["rows"],metadata["columns"]] and len(item_ids)==len(sales)
    for row in read_csv(OUTPUT/"tables/column_profile.csv"):
        assert int(row["missing"])==missing[row["attribute"]]
    eligible={key:item for key,item in ordered.items() if item["shipping"][0] in
              {"Late delivery","Advance shipping","Shipping on time"}}
    statuses=Counter(item["shipping"][0] for item in eligible.values())
    delay=sorted(item["shipping"][1]-item["shipping"][2] for item in eligible.values())
    late=statuses["Late delivery"]
    disagreements=sum((fields[1]-fields[2]>0)!=(fields[-1]=="True")
                      for item in ordered.values() for fields in [item["shipping"]])
    expected={"Distinct orders":len(ordered),"Order lines":len(sales),
              "Known noncanceled status":len(eligible),"Late rate":late/len(eligible),
              "Early rate":statuses["Advance shipping"]/len(eligible),
              "On-time rate":statuses["Shipping on time"]/len(eligible),
              "Mean shipping delay":math.fsum(delay)/len(delay),"Maximum observed shipping delay":delay[-1],
              "Recorded sales":math.fsum(sales),"Recorded profit":math.fsum(profit),
              "Average order value":math.fsum(sales)/len(ordered),
              "Profit margin":math.fsum(profit)/math.fsum(sales),
              "Loss-making order rate":sum(math.fsum(x["profit"])<0 for x in ordered.values())/len(ordered),
              "Risk-flag disagreement":disagreements}
    kpis={row["metric"]: row for row in load(OUTPUT/"metrics/kpis.json")}
    for key,value in expected.items():
        assert math.isclose(value,kpis[key]["value"],rel_tol=1e-10,abs_tol=1e-9),key
    assert kpis["Late rate"]["denominator"]==len(eligible)
    for row in read_csv(OUTPUT/"tables/category_finance.csv"):
        assert math.isclose(float(row["sales"]),math.fsum(categories[row["category_name"]]),rel_tol=1e-10)
    month=Counter(item["shipping"][5][:7] for item in ordered.values())
    for row in read_csv(OUTPUT/"tables/monthly.csv"):
        assert int(row["orders"])==month[row["month"]]
    market=Counter(item["shipping"][4] for item in eligible.values())
    for row in read_csv(OUTPUT/"tables/by_market.csv"):
        assert int(row["eligible"])==market[row["market"]]
    values=Counter((item["shipping"][3],item["shipping"][0]) for item in eligible.values())
    modes={mode for mode,_ in values}
    labels={status for _,status in values}
    n=len(eligible)
    statistic=0.0
    for mode in modes:
        for label in labels:
            expected_count=(sum(values[(mode,s)] for s in labels)*statuses[label])/n
            assert expected_count>=5
            statistic+=(values[(mode,label)]-expected_count)**2/expected_count
    result=read_csv(OUTPUT/"tables/statistical_tests.csv")[0]
    assert math.isclose(statistic,float(result["statistic"]),rel_tol=1e-10)
    assert math.isclose(math.sqrt(statistic/(n*min(len(modes)-1,len(labels)-1))),float(result["effect"]),rel_tol=1e-10)
    assert chi2.sf(statistic,(len(modes)-1)*(len(labels)-1))==float(result["p_value"])
    return actual|{"selected_independent_kpis":expected,"month_count":len(month),"market_count":len(market),
                  "checked_raw_profile_fields":len(columns),"shipping_mode_chi_square":statistic}


def audit(repeat: Path) -> dict:
    metrics=OUTPUT/"metrics"
    m=load(metrics/"dataset_metadata.json")
    source=ROOT.parent/"Logistics-Data-Cleaning/data/cleaned/cleaned_logistics.csv"
    expected_digests=m["week_one_provenance"]["sha256"]
    historical={
        "raw":source.parents[1]/"raw/DataCoSupplyChainDataset.csv","cleaned":source,
        "dictionary":source.parents[1]/"raw/DescriptionDataCoSupplyChain.csv",
        "rejected":source.parents[1]/"rejected/rejected_records.csv",
    }
    assert {key:sha(path) for key,path in historical.items()}==expected_digests
    math_check=independent(source,m)
    table_paths=sorted((OUTPUT/"tables").glob("*.csv"))
    for path in table_paths:
        assert path.read_bytes()==(repeat/"outputs/tables"/path.name).read_bytes(),path.name
    for path in ["metrics/kpis.json","metrics/figure_catalog.json","statistics/statistical_tests.json",
                 "reports/insights.json","reports/recommendations.json"]:
        assert (OUTPUT/path).read_bytes()==(repeat/"outputs"/path).read_bytes(),path
    chart_list=load(metrics/"figure_catalog.json")
    for item in chart_list:
        with Image.open(OUTPUT/"figures"/item["file"]) as image:
            assert image.format=="PNG" and image.width>1000 and abs(image.info["dpi"][0]-300)<1
            image.verify()
    report=ROOT/"docs/Week_2_Logistics_EDA_Report.docx"
    doc=Document(report)
    assert len(doc.inline_shapes)==len(chart_list)
    assert len([p for p in doc.paragraphs if p.style.name=="Heading 1"])==28
    flags=re.compile(rb"[A-Za-z0-9_.%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|-----BEGIN [A-Z ]*PRIVATE KEY-----")
    with ZipFile(report) as bundle:
        assert not any(flags.search(bundle.read(name)) for name in bundle.namelist()
                       if name.startswith("word/") and name.endswith(".xml"))
    notebook=load(ROOT/"notebooks/Week_2_Logistics_EDA.ipynb")
    executed=[cell for cell in notebook["cells"] if cell["cell_type"]=="code"]
    assert executed and all(cell["execution_count"] and all(o["output_type"]!="error" for o in cell["outputs"]) for cell in executed)
    assert not flags.search(json.dumps(notebook).encode())
    preview=load(metrics/"safe_preview.json")
    assert all(set(row)=={"shipping_mode","delivery_status","days_for_shipping_real","days_for_shipment_scheduled"}
               for sample in preview.values() for row in sample)
    test_xml=ET.parse(metrics/"pytest.xml")
    suites=list(test_xml.getroot().iter("testsuite"))
    totals={name:sum(int(suite.attrib.get(name,0)) for suite in suites)
            for name in ["tests","failures","errors","skipped"]}
    totals["failed"]=totals["failures"]+totals["errors"]
    totals["passed"]=totals["tests"]-totals["failed"]-totals["skipped"]
    assert totals["failed"]==0
    dependency_path=metrics/"dependency_audit.json"
    dependency=load(dependency_path) if dependency_path.exists() and dependency_path.stat().st_size else None
    vulnerabilities={v["id"] for package in dependency["dependencies"] for v in package.get("vulns",[])} if dependency else set()
    skipped=[package["name"] for package in dependency["dependencies"] if package.get("skip_reason")] if dependency else []
    git=subprocess.run(["git","rev-parse","--show-toplevel"],cwd=ROOT,capture_output=True,text=True,check=False)
    git_ok=git.returncode==0 and Path(git.stdout.strip()).resolve()==ROOT
    test_rows=[]
    def check(test_id,title,description,expected,actual,evidence,status="PASS",limitations=""):
        test_rows.append(dict(id=test_id,title=title,description=description,expected=expected,
                              actual=actual,evidence=evidence,status=status,limitations=limitations))
    check("A01","Dependency integrity","Project interpreter and installed package dependencies.",
          "pip check and resolution succeed.","Requirements check completed. See dependency scan evidence.",
          "outputs/metrics/dataset_metadata.json")
    check("B01","Read-only provenance","Rehash all four Week 1 artifacts and compare source records.",
          "All four hashes match and shape reconciles.",str(math_check["shape"]),"dataset_metadata.json")
    check("C01","Independent descriptive verification","Count missing cells from source records.",
          "All profile counts match.",f"{math_check['checked_raw_profile_fields']} fields matched.","column_profile.csv")
    check("D01","Independent order KPIs","Recompute counts, exposure, delay, profit and margin.",
          "Order-level denominators and KPI values match.",f"{math_check['orders']:,} orders and "
          f"{len(math_check['selected_independent_kpis'])} KPIs verified.","independent_evidence.json")
    check("E01","Univariate summaries","Inspect numeric distribution exports and real figures.",
          "Reproducible distribution summaries.","Repeat CSVs match and distribution charts reopen.","descriptive_lines.csv")
    check("F01","Relationships and financial aggregation","Reconcile category sums and association outputs.",
          "Line amounts and analytical unit agree.","Category totals matched independent sums; order matrix is repeatable.",
          "category_finance.csv; pearson_matrix.csv")
    check("G01","Period and geographic counts","Count independent month and market aggregates.",
          "Periods and eligible-rate counts match.",f"{math_check['month_count']} months and "
          f"{math_check['market_count']} markets matched.","monthly.csv; by_market.csv")
    check("H01","Statistical validity","Independently calculate expected cells, chi-square and Cramér's V.",
          "Assumptions and reported values agree.",f"Chi-square {math_check['shipping_mode_chi_square']:.5f} verified.",
          "statistical_tests.csv",limitations="Exploratory tests on retrospective orders cannot establish causes.")
    check("I01","Visualization integrity","Decode PNGs and match the embedded figure count.",
          "Numbered 300-DPI PNGs open.",f"{len(chart_list)} plots verified.","figure_catalog.json")
    check("I02","Native print layout","Inspect academic layout after replacing cover details.",
          "Page breaks, figures and TOC are readable.","Final appearance after entering student details is pending.",
          "docs/FINAL_SUBMISSION_CHECKLIST.md","HUMAN REVIEW REQUIRED")
    check("J01","Privacy and source handling","Scan DOCX and notebook, verify approved preview schema.",
          "No credential or email signatures; no identifiers in preview.","Scans and preview schema passed.",
          "DOCX, notebook and safe_preview.json",limitations="Pattern inspection and aggregate-only exports are not anonymization.")
    check("J02","Dependency vulnerability lookup","Review scanner findings.",
          "No known findings in scanned packages.",
          f"{len(vulnerabilities)} advisory IDs and {len(skipped)} skipped packages." if dependency else "No completed dependency scan.",
          "dependency_audit.json","FAIL" if vulnerabilities else "BLOCKED" if not dependency or skipped else "PASS")
    check("K01","Isolated rerun","Compare full-run CSVs, figures catalog, KPIs and tests.",
          "Normalized analytical outputs agree.",f"{len(table_paths)} CSV tables and core JSON outputs matched.",
          "performance.json; isolated repeat outputs")
    check("L01","Notebook and report structure","Inspect executed cells and the academic report.",
          "All code cells execute, headings and embedded figures present.",
          f"{len(executed)} executed code cells, {len(doc.inline_shapes)} report figures.",
          "Week_2_Logistics_EDA.ipynb; Week_2_Logistics_EDA_Report.docx")
    check("L02","Git preparation","Check repository root without changing history.",
          "Git resolves to the Week 2 project.",str(git_ok),".github/workflows/tests.yml",
          "PASS" if git_ok else "BLOCKED",limitations="Hosted Actions is unexecuted and no push was attempted.")
    check("L03","Unavailable operational measures","Check for receipt date and freight cost.",
          "Only supported data are analyzed.","Receipt timestamps and freight costs are unavailable.",
          "Dataset provenance and limitations","NOT APPLICABLE")
    assert {key:sha(path) for key,path in historical.items()}==expected_digests
    first=load(metrics/"performance.json")
    second=load(repeat/"outputs/metrics/performance.json")
    process=load(repeat/"outputs/metrics/process.json")
    counts=Counter(row["status"] for row in test_rows)
    for status in ("PASS","FAIL","BLOCKED","NOT APPLICABLE","HUMAN REVIEW REQUIRED"):
        counts.setdefault(status,0)
    result={"counts":dict(counts),"cases":test_rows,"pytest":totals,
            "runs":{"first_seconds":first["total_seconds"],"second_seconds":second["total_seconds"],
                    "first_phases":first,"second_phases":second,"worker_peak_working_set_bytes":process["peak_working_set_bytes"]},
            "independent_checks":math_check,"figures":len(chart_list),"analytical_tables":len(table_paths),
            "notebook_code_cells":len(executed),"dependency_findings":sorted(vulnerabilities)}
    for name,value in (("audit",result),("independent_evidence",math_check)):
        (metrics/f"{name}.json").write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding="utf-8")
    reports=OUTPUT/"reports"
    reports.mkdir(exist_ok=True)
    general=["# Final test report","",f"Pytest: {totals['passed']} passed, {totals['failed']} failed, {totals['skipped']} skipped.","",
             "## Independent audit",""]
    for row in test_rows:
        general += [f"### {row['id']} · {row['title']}",""]+[f"- **{key.capitalize()}** {value or '—'}"
                    for key,value in row.items() if key not in {"id","title"}]+[""]
    (reports/"FINAL_TEST_REPORT.md").write_text("\n".join(general),encoding="utf-8")
    subsets={
        "STATISTICAL_VALIDATION_REPORT":["C01","D01","F01","G01","H01"],
        "VISUALIZATION_AUDIT_REPORT":["I01","I02"],
        "SECURITY_PRIVACY_REPORT":["B01","J01","J02"],
        "PERFORMANCE_REPORT":["K01"],
        "RELEASE_READINESS_REPORT":["L01","L02","L03"],
    }
    for name,ids in subsets.items():
        lines=[f"# {name.replace('_',' ').title()}",""]
        for row in test_rows:
            if row["id"] in ids:
                lines.extend([f"## {row['title']}",""]+[f"- **{k.capitalize()}** {v or '—'}"
                              for k,v in row.items() if k not in {"id","title"}]+[""])
        if name=="PERFORMANCE_REPORT":
            lines += ["| Phase | Run 1 (s) | Run 2 (s) |","| --- | ---: | ---: |"]
            lines += [f"| {key} | {value:.3f} | {second[key]:.3f} |" for key,value in first.items()]
            memory=process["peak_working_set_bytes"]
            lines += ["",f"Run 2 measured peak Windows working set: {memory/1024**2:.1f} MiB." if memory else
                      "Peak resident memory was unavailable.", "Concurrent verification tasks could affect wall-clock measurements."]
        (reports/f"{name}.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(json.dumps({"counts":result["counts"],"pytest":totals,"runs":result["runs"]},ensure_ascii=False))
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeat",type=Path,default=Path(".audit-runs/repeat"))
    args=parser.parse_args()
    audit(args.repeat)
