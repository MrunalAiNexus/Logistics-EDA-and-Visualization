# Logistics EDA and Visualization

Week 2 academic study of DataCo order activity, shipping performance, commercial outcomes, and operational segments. The pipeline uses read-only data from the separate Week 1 project and produces aggregate analytical evidence.

## Data and findings

DataCo SMART Supply Chain for Big Data Analysis, version 5, was published by Fabian Constante, Fernando Silva, and António Pereira (2019). It is available under CC BY 4.0. The analytical input is the Week 1 cleaned CSV. Week 2 adds derived delay and order-level aggregates without changing the source files. [Publisher record](https://data.mendeley.com/datasets/8gx2fvg2k6/5) · [DOI](https://doi.org/10.17632/8gx2fvg2k6.5) · [License](https://creativecommons.org/licenses/by/4.0/)

The original batch has 180,519 rows and 53 attributes. The cleaned batch has 180,519 rows and 38 attributes, covering 65,752 distinct orders. The recorded late rate is 57.31% over 62,897 orders with eligible noncanceled statuses. Average actual minus scheduled time is 0.566 days. Second Class averaged approximately two days over schedule. The published risk flag differs from the positive-delay rule in 1,650 cases, all outside the eligible status group. Sales and profit are in recorded currency units.

The three highest-priority follow-ups are to review schedule fit by mode, reconcile the risk flag with cancellation logic, and compare eligible volumes with delay rates before changing operations. The study does not infer causal effects or forecast performance.

## Setup and run

Use Python 3.13, Pandas, NumPy, SciPy, Matplotlib, Seaborn, OpenPyXL, Python-docx, Pytest, and Jupyter tooling. From this project directory in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade 'pip>=26.2'
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py
$week2Temp = ".pytest-week2-$([guid]::NewGuid().ToString('N'))"
.\.venv\Scripts\python.exe -m pytest -q tests --basetemp $week2Temp --junitxml outputs/metrics/pytest.xml
.\.venv\Scripts\python.exe scripts/execute_notebook.py
.\.venv\Scripts\python.exe scripts/repeat.py
.\.venv\Scripts\python.exe scripts/audit.py
.\.venv\Scripts\python.exe main.py --stage report
.\scripts\convert_word.ps1
```

For one PowerShell workflow, run `.\scripts\verify_submission.ps1` after setup. Add `-ConvertWord` for native DOC conversion when Word is available and no legacy copy exists. The dependency-advisory scan can be run separately with `pip-audit`; the report records whether scan evidence is available.

The default source and provenance files live in the sibling `Logistics-Data-Cleaning` directory. For a matching cleaned CSV elsewhere, use `python main.py --input <file> --output-dir <results-folder>`. Keep production data outside Git. To reproduce from the publisher source, download the v5 structured CSV and dictionary through the publisher record, verify their checksums against [the methodology](docs/METHODOLOGY.md), and run the separate Week 1 cleaning pipeline first. Synthetic tests do not need the public dataset or Week 1.

For interactive exploration, open [the notebook](notebooks/Week_2_Logistics_EDA.ipynb) with the project kernel after running the pipeline. Its saved outputs contain aggregate tables and figures.

## Architecture and outputs

| Location | Role |
| --- | --- |
| `src/ingestion.py` | Validate read-only files, schema, types, hashes and Week 1 provenance |
| `src/analysis.py`, `src/metrics.py`, `src/statistics.py` | Profile, aggregate, verify denominators and test relationships |
| `src/visualization.py`, `src/insights.py`, `src/reporting.py` | Generate figures, interpretations, actions and the academic report |
| `outputs/figures/` | Numbered 300-DPI PNGs |
| `outputs/tables/`, `outputs/statistics/`, `outputs/metrics/` | CSV, XLSX and JSON evidence |
| `outputs/reports/`, `outputs/logs/` | Audit, insights and run logs |
| `docs/` | Methodology, data dictionary, visualization catalog and submission files |

Selected figures: [schedule delay](outputs/figures/figure_04.png), [late rate by mode](outputs/figures/figure_11.png), [monthly volume](outputs/figures/figure_22.png), and [market–mode late rates](outputs/figures/figure_30.png). Generated deliverables are local and omitted from the proposed public repository.

## Release preparation

The dedicated repository can be initialized on a fresh copy with `git init -b main`. Verify its root with `git rev-parse --show-toplevel`. Review the intended files and staged names before any commit. Use only these commands after approving publication and confirming the target remote:

```powershell
git add -- .gitignore .github README.md LICENSE requirements.txt config.py main.py src tests scripts notebooks docs
git diff --cached --name-only
git diff --cached --check
git commit -m "Add Week 2 logistics exploratory analysis"
git remote add origin https://github.com/<OWNER>/Logistics-EDA-and-Visualization.git
git push -u origin main
```

GitHub Actions uses synthetic fixtures. Hosted execution is unverified. See [LICENSE](LICENSE) for project code and third-party data terms. No source-code reuse license has been selected.

## Limitations

The extract lacks verified customer receipt timestamps, carrier capacity, freight costs, and audited exchange rates. Shipping-day differences represent the source measures. Temporal boundaries may be partial. Statistical associations are exploratory and may reflect product and market mix.
