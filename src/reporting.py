"""Compose the self-contained Word report and figure catalog from executed evidence."""
import csv
import json
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

from config import DOI, SOURCE


def field(paragraph,instruction,placeholder=""):
    for kind,text in [("begin",None),("instruction",instruction),("separate",None),
                      ("text",placeholder),("end",None)]:
        run=paragraph.add_run()
        if kind=="instruction":
            node=OxmlElement("w:instrText")
            node.set(qn("xml:space"),"preserve")
            node.text=text
            run._r.append(node)
        elif kind=="text":
            run.text=text
        else:
            node=OxmlElement("w:fldChar")
            node.set(qn("w:fldCharType"),kind)
            run._r.append(node)


def generate_report(root: Path) -> Path:
    output=root/"outputs"
    docs=root/"docs"
    docs.mkdir(parents=True,exist_ok=True)
    def read(path):
        return json.loads((output/path).read_text(encoding="utf-8"))
    def rows(name):
        with (output/"tables"/f"{name}.csv").open(newline="",encoding="utf-8") as stream:
            return list(csv.DictReader(stream))
    metadata=read("metrics/dataset_metadata.json")
    kpis=read("metrics/kpis.json")
    figures=read("metrics/figure_catalog.json")
    insights=read("reports/insights.json")
    actions=read("reports/recommendations.json")
    tests=read("statistics/statistical_tests.json")
    audit_path=output/"metrics/audit.json"
    audit=json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.is_file() else None
    lookup={item["metric"]:item["value"] for item in kpis}
    doc=Document()
    doc.core_properties.title="Exploratory Data Analysis and Visualization of Logistics Data"
    doc.core_properties.author=""
    doc.core_properties.last_modified_by=""
    section=doc.sections[0]
    section.page_width,section.page_height=Mm(210),Mm(297)
    section.top_margin,section.bottom_margin=Mm(18),Mm(18)
    section.left_margin,section.right_margin=Mm(20),Mm(20)
    section.header.paragraphs[0].text="WEEK 2  |  LOGISTICS EXPLORATORY DATA ANALYSIS"
    footer=section.footer.paragraphs[0]
    footer.alignment=2
    footer.add_run("Academic submission  •  ")
    field(footer," PAGE ")
    for name in ("Title","Heading 1","Heading 2"):
        doc.styles[name].font.color.rgb=RGBColor.from_string("264E72")
    doc.styles["Normal"].font.name="Calibri"
    doc.styles["Normal"].font.size=Pt(11)
    doc.styles["Normal"].paragraph_format.space_after=Pt(6)
    sections=[]
    table_titles=[]
    embedded=set()

    def h(text):
        sections.append(text)
        doc.add_heading(text,1)
    def p(text):
        doc.add_paragraph(text)
    def code(text):
        run=doc.add_paragraph().add_run(text)
        run.font.name,run.font.size="Consolas",Pt(9)
    def table(title,headers,data):
        table_titles.append(title)
        caption=doc.add_paragraph(f"Table {len(table_titles)}. {title}",style="Caption")
        caption.paragraph_format.keep_with_next=True
        grid=doc.add_table(rows=1,cols=len(headers))
        grid.style="Light Shading Accent 1"
        grid.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for cell,value in zip(grid.rows[0].cells,headers):
            cell.text=value
        for values in data:
            row=grid.add_row()
            row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for cell,value in zip(row.cells,values):
                cell.text="—" if value is None else str(value)
    def presentation(value,unit):
        if value is None: return "Not applicable"
        if unit=="fraction": return f"{value:.2%}"
        if unit in {"orders","lines"}: return f"{int(value):,}"
        return f"{value:,.3f}"
    def chart(item):
        embedded.add(item["number"])
        doc.add_heading(f"Figure {item['number']} · {item['title']}",2)
        p(item["objective"]+f" The {item['chart_type'].lower()} compares {item['variables']} using "
          f"{item['aggregation'].lower()} (n = {item['n']:,}).")
        doc.add_picture(str(output/"figures"/item["file"]),width=Inches(6.05))
        doc.paragraphs[-1].paragraph_format.keep_with_next=True
        doc.add_paragraph(f"Figure {item['number']}. {item['title']}.",style="Caption")
        p(item["observation"])
        p(f"Operational interpretation. {item['interpretation']}")
        p(f"Limitation. {item['limitations']}")
        snippets = {
            "Histogram": "sns.histplot(values, bins=bins, ax=axis)  # observe spread and tails",
            "Horizontal bar": "axis.barh(labels, values)  # compare on a common scale",
            "Box plot": "axis.boxplot(groups)  # quartiles and extreme observations",
            "Hexbin": "axis.hexbin(x, y, mincnt=1, bins='log')  # full-pair density",
            "Line": "axis.plot(months, series)  # retain calendar order",
            "Heatmap": "axis.imshow(matrix, aspect='auto')  # display aggregate cells, leaving missing cells blank",
            "Paired bars": "summary[['sales', 'profit']].plot.barh(ax=axis)  # common units",
            "Grouped scatter": "sns.scatterplot(data=segments, x='eligible', y='late_rate', hue='shipping_mode')",
        }
        code(snippets[item["chart_type"]])
    def selected(numbers):
        for figure in figures:
            if figure["number"] in numbers:
                chart(figure)

    doc.add_heading("Exploratory Data Analysis and Visualization of Logistics Data",0)
    for line in ("Week 2 academic project","Student name  [Name]","Roll number  [Roll number]",
                 "Institution  [Institution]","Department  [Department]","Faculty  [Faculty name, if required]",
                 "Submission date  [Date]"):
        p(line)
    doc.add_page_break()
    h("Abstract")
    p(f"This study profiles {metadata['rows']:,} cleaned DataCo order lines and analyzes {lookup['Distinct orders']:,.0f} "
      f"distinct orders. Among {lookup['Known noncanceled status']:,.0f} orders with eligible recorded statuses, "
      f"the late-status rate was {lookup['Late rate']:.2%}. "
      f"The analysis separates reported status from numerical delay and presents {len(figures)} reproducible figures. "
      "The findings support schedule, market and profitability investigations using retrospective source data.")
    doc.add_heading("Table of Contents",0)
    toc=doc.add_paragraph()
    settings=OxmlElement("w:updateFields")
    settings.set(qn("w:val"),"true")
    doc.settings.element.append(settings)
    doc.add_page_break()
    h("List of figures")
    for figure in figures:
        p(f"Figure {figure['number']}. {figure['title']}")
    h("List of tables")
    table_list=doc.add_paragraph()
    h("Introduction")
    p("Logistics data connects service promises, order composition and commercial results. Mean performance alone can "
      "mask groups with persistent schedule overruns or distinct order mix. This exploratory study quantifies patterns "
      "before proposing follow-up actions.")
    h("Project objectives")
    p("Verify the source and its analytical grain, characterize distributions, quantify schedule and financial "
      "relationships, compare markets and periods, and document reproducible tests and operational implications.")
    h("Scope of the study")
    p("The unit is one order for shipping, status, and statistical inference, and one order line for product-category "
      "amounts. Markets and regions are aggregated. The extract supports retrospective EDA. Freight charges, receipt "
      "timestamps, warehouse capacity, fuel consumption, inventory and audited exchange rates are unavailable.")
    h("Dataset selection and justification")
    p("DataCo SMART Supply Chain for Big Data Analysis provides published order, shipping, status and commercial "
      "fields in a documented table. Using the verified Week 1 delivery reduces ambiguity about input provenance and makes "
      "it possible to separate source cleaning from analytical preparation.")
    h("Dataset provenance and Week 1 relationship")
    evidence=metadata.get("week_one_provenance")
    if evidence:
        table("Reconciled source dimensions",["Artifact","Rows","Attributes"],[
            ("Raw order-line CSV",f"{evidence['raw_rows']:,}",evidence["raw_columns"]),
            ("Week 1 cleaned CSV",f"{evidence['cleaned_rows']:,}",evidence["cleaned_columns"]),
            ("Week 1 rejection ledger",evidence["rejected_rows"],"Local audit ledger"),
        ])
        p(f"Retention was {evidence['retention']:.2%}. Week 1 excluded {len(evidence['excluded_attributes'])} source "
          f"attributes and added {evidence['added_attribute']} for traceability. Its published companion dictionary "
          f"contains {evidence['dictionary_entries']} descriptions. Week 2 made no changes to those files.")
        p(f"Raw SHA-256 {evidence['sha256']['raw']}. Dictionary SHA-256 {evidence['sha256']['dictionary']}.")
    p(f"Analytical input SHA-256 {metadata['sha256']}. Order dates span {metadata['order_start']} to "
      f"{metadata['order_end']}. Shipping dates span {metadata['shipping_start']} to {metadata['shipping_end']}.")
    h("Tools and technologies")
    p(f"Python {metadata['python']}. " + ", ".join(f"{name} {version}" for name,version in metadata["dependencies"].items())+".")
    h("Research and analytical methodology")
    p("Read the verified CSV with string identifiers, require unique order-line keys, parse timestamp and numeric fields, "
      "and derive a delay measure. Order-level attributes are retained only when lines agree. Financial fields are additive "
      "within orders and category tables use line amounts, while order summaries use each order once. Compare the "
      "noncanceled recorded labels and explicitly state the eligible denominator.")
    code("delay = actual_days - scheduled_days  # positive means over schedule\n"
         "order_sales = lines.groupby('order_id')['sales'].sum(min_count=1)\n"
         "late_rate = late_orders / eligible_orders  # distinct orders")
    q=metadata["analysis_quality"]
    p(f"The extract contains {q['multi_line_orders']:,} multi-line orders. Sales varies within "
      f"{q['multi_line_orders_with_varying_sales']:,} orders and profit varies within "
      f"{q['multi_line_orders_with_varying_profit']:,}. "
      "These checks support treating the recorded amounts as line contributions rather than repeated order totals. "
      "The alternative sales and profit fields are excluded from the sums to avoid counting the same concept twice.")
    conflicts=sum(q["order_attribute_conflicts"].values())
    p(f"The order-grain reconciliation detected {conflicts:,} conflicting order–attribute combinations. "
      "Any conflicting value is omitted from the relevant grouping instead of assigning an arbitrary label.")
    h("Initial data exploration")
    p(f"The input contains {metadata['rows']:,} records and {metadata['columns']} attributes. "
      f"Exact duplicate rows excluding the source position: {metadata['original_duplicate_rows']:,}. "
      "The column profile covers all exported fields, and the preview includes only shipping measures and approved labels.")
    profile=rows("column_profile")
    table("Highest missingness in the analytical input",["Attribute","Missing","Unique"],[
        (row["attribute"],row["missing"],row["cardinality"])
        for row in sorted(profile,key=lambda row:int(row["missing"]),reverse=True)[:8]
    ])
    h("Descriptive statistical analysis")
    p("Numerical summaries include means, sample dispersion, quartiles, asymmetry and tail behavior. "
      "Outliers are observations outside the 1.5×IQR fences. Discrete shipping-day variables can produce "
      "many flags when quartiles are close together.")
    table("Order-level numerical summaries",["Variable","N","Mean","Median","IQR","IQR flags"],[
        (row["variable"],row["count"],f"{float(row['mean']):.3f}" if row["mean"] else "",
         row["median"],row["iqr"],row["iqr_flags"]) for row in rows("descriptive_orders")
    ])
    h("Logistics KPI definitions and results")
    p("Recorded late, early and on-time rates divide by orders labeled Late delivery, Advance shipping or Shipping on time. "
      "Canceled and unresolved statuses are shown separately. Actual shipping days minus scheduled shipping days describes "
      "the numerical schedule difference. The mean and median use available schedules among the same eligible statuses.")
    table("Logistics and financial indicators",["Indicator","Value","Unit","Denominator"],[
        (item["metric"],presentation(item["value"],item["unit"]),item["unit"],
         presentation(item["denominator"],"orders") if item["denominator"] is not None and
         float(item["denominator"]).is_integer() else item["denominator"]) for item in kpis
    ])
    p("Financial totals sum one canonical sales and profit field. The margin is total recorded profit divided "
      "by total recorded sales. The loss rate counts negative aggregate order profits among profit-observed orders. "
      "Amounts are in recorded currency units because a verified currency conversion basis is unavailable.")
    p("The exported reconciliation cross-tabulates the risk flag, positive numerical delay and recorded status. "
      "Disagreement can reflect business definitions. The analysis preserves both variables.")
    h("Univariate exploratory analysis")
    p("Histograms display distribution shape at selected grains. Category rates are interpreted with their count base, "
      "and the frequency of missing fields is reviewed independently.")
    code("q1, q3 = values.quantile([.25, .75])  # robust central spread\n"
         "flags = (values < q1 - 1.5*(q3-q1)) | (values > q3 + 1.5*(q3-q1))")
    selected([1,4,6])
    h("Bivariate exploratory analysis")
    p("Mode–delay distributions compare typical performance and spread. Hexbins show dense pairwise relationships "
      "using all complete pairs and avoid disclosing selected customer records.")
    code("axis.hexbin(order_sales, order_profit, mincnt=1, bins='log')  # density, no sampling")
    selected([14,16,17])
    qty=rows("quantity_sales")[0]
    if qty["pearson"]:
        p(f"The line-level Pearson association between quantity and sales was {float(qty['pearson']):.4f} "
          f"across {int(qty['n']):,} complete pairs. It is descriptive because multiple lines may share an order.")
    else:
        p("The line-level quantity–sales correlation is undefined for the available observations.")
    h("Multivariate exploratory analysis")
    p("Joint market–mode summaries expose differences hidden by whole-market averages. The matrix includes only numeric "
      "measurements and counts. Identifier encodings cannot contribute to correlation.")
    code("pivot = grouped.pivot(index='market', columns='shipping_mode', values='late_rate')\n"
         "# The figure masks cells with fewer than 30 eligible orders.")
    selected([28,30,32])
    h("Temporal analysis")
    p("The order date anchors all demand and service comparisons. The first and last observed months and years are "
      "boundary periods. Interior months support exploratory seasonal comparisons, though complete coverage cannot "
      "be established independently. The appendix shows commercial and weekday trend panels.")
    code("orders['month'] = orders['order_date'].dt.to_period('M')  # calendar order month")
    selected([22,25,27])
    table("Yearly order volumes and boundary flags",["Year","Orders","Eligible","Boundary"],[
        (row["year"],row["orders"],row["eligible"],row["boundary_period"]) for row in rows("yearly")
    ])
    h("Geographic and market analysis")
    p("Market, region and country tables use aggregate representations. The views exclude granular coordinates or "
      "addresses. Rate comparisons show the eligible denominator and omit small cells from displayed rankings.")
    selected([12,13,31])
    h("Statistical analysis")
    p("Each inferential comparison uses distinct orders. Chi-square requires expected cells of at least five. "
      "The rank comparison uses Kruskal–Wallis for shipping days with ties and unequal spread. Pearson and Spearman "
      "describe different structures. Holm adjustment controls multiplicity for the reported family of tests. "
      "Wilson 95% intervals describe eligible-order late-rate uncertainty under an independent binomial model. "
      "Shared period, geography and logistics partners may induce residual dependence, and results remain exploratory.")
    table("Wilson 95% intervals for recorded late rates by shipping mode",
          ["Mode","Eligible orders","Late orders","Late rate","95% interval"],[
        (row["segment"],row["eligible"],row["late_orders"],f"{float(row['rate']):.2%}",
         f"{float(row['lower']):.2%} to {float(row['upper']):.2%}")
        for row in rows("late_rate_intervals") if row["segment_type"]=="shipping_mode" and row["lower"]
    ])
    for item in tests:
        doc.add_heading(item["test"]+" · "+item["question"],2)
        p(f"H₀ {item['null']} H₁ {item['alternative']} {item['assumptions']}")
        if item["p_value"] is None:
            p(f"Not applicable for this subset. Available sample size {item['n']:,}.")
            continue
        pr="< 1e-300" if item["p_value"]==0 else f"{item['p_value']:.4g}"
        pa="< 1e-300" if item["holm_p"]==0 else f"{item['holm_p']:.4g}"
        p(f"n = {item['n']:,}, statistic {item['statistic']:.5g}, p {pr}, Holm-adjusted p {pa}. "
          f"{item['effect_name']} = {item['effect']:.4f}. "
          + ("The exploratory test rejects the null at the adjusted 0.05 threshold."
             if item["holm_p"]<.05 else "The adjusted result does not reject the null at 0.05."))
        p("Judge practical relevance using the effect size and group exposure. A small effect can have a small p-value "
          "in a large retrospective dataset.")
    h("Visualization selection and justification")
    p(f"The pipeline produced {len(figures)} high-resolution figures. Histograms show spread, boxes compare groups, "
      "hexagonal bins handle dense comparisons, lines preserve temporal order, and heatmaps organize two-way results.")
    h("Key logistics findings")
    for item in insights:
        doc.add_heading(item["question"],2)
        p(f"{item['reference']}. {item['evidence']}")
        p(item["interpretation"]+" "+item["limitation"])
    h("Operational recommendations")
    for item in actions:
        doc.add_heading(item["priority"]+" priority · "+item["action"],2)
        p(f"Evidence. {item['evidence']} Monitoring KPI. {item['monitoring_kpi']}. "
          f"Expected qualitative benefit. {item['expected_benefit']} {item['limitation']}")
    h("Testing and validation")
    if audit:
        table("Independent audit outcomes",["Status","Checks"],audit["counts"].items())
        p(f"Pytest recorded {audit['pytest']['passed']} passed, {audit['pytest']['failed']} failed, and "
          f"{audit['pytest']['skipped']} skipped. The executed notebook and isolated repeat were assessed separately. "
          "See the local final test and statistical validation reports for case evidence.")
        p(f"The first complete analysis ran in {audit['runs']['first_seconds']:.2f} seconds and the isolated repeat "
          f"in {audit['runs']['second_seconds']:.2f} seconds, excluding DOC conversion and audit execution.")
    else:
        p("Final audit evidence will appear after the independent checks and report regeneration.")
    h("Limitations of the study")
    p("The dataset lacks customer receipt timestamps, freight costs, precise service promises, actual dispatch constraints "
      "and currency documentation adequate for cross-market conversion. Observed shipping delay uses dataset field "
      "semantics. Rates and intervals refer to the source population. Correlation, grouped associations and temporal "
      "patterns do not establish causes. The privacy review is scoped to generated artifacts.")
    h("Future scope")
    p("Verify operational definitions with carrier and warehouse records. Obtain actual receipt timestamps and explicit "
      "service-level policies, then repeat stratified comparisons with independent event records.")
    h("Conclusion")
    p("A read-only, order-aware workflow produced reproducible descriptive, statistical and visual evidence. "
      "Schedule alignment, recorded risk labels and segment mix warrant review before operational policy changes.")
    h("References")
    for text in (
        f"Constante, F., Silva, F., & Pereira, A. (2019). DataCo SMART Supply Chain for Big Data Analysis (Version 5). Mendeley Data. {DOI}",
        f"Mendeley Data dataset and CC BY 4.0 license. {SOURCE} . https://creativecommons.org/licenses/by/4.0/",
        "Pandas documentation. https://pandas.pydata.org/docs/",
        "SciPy statistical functions. https://docs.scipy.org/doc/scipy/reference/stats.html",
        "Matplotlib documentation. https://matplotlib.org/stable/",
        "Seaborn statistical graphics. https://seaborn.pydata.org/",
    ): p(text)
    h("Appendix")
    code(".\\.venv\\Scripts\\python.exe main.py  # verified default input\n"
         ".\\.venv\\Scripts\\python.exe -m pytest -q tests  # synthetic fixtures\n"
         ".\\.venv\\Scripts\\python.exe scripts/execute_notebook.py  # notebook evidence")
    p("Full coefficient matrices, statistical details, and Wilson intervals appear in the exported tables. "
      "Supplementary figures below preserve their stable catalog numbers.")
    selected(set(range(1,len(figures)+1))-embedded)
    field(toc,r' TOC \o "1-1" \h \z ', "\n".join(sections))
    table_list.text="\n".join(f"Table {number}. {name}" for number,name in enumerate(table_titles,1))
    path=docs/"Week_2_Logistics_EDA_Report.docx"
    doc.save(path)
    catalog=["# Visualization catalog","",
             "All plots use the full relevant population unless the caption specifies an eligibility or display threshold."]
    for item in figures:
        catalog.extend(["",f"## Figure {item['number']}. {item['title']}",""]+[
            f"- **{key.replace('_',' ').capitalize()}** {value}"
            for key,value in item.items() if key not in {"number","title"}
        ])
    (docs/"VISUALIZATION_CATALOG.md").write_text("\n".join(catalog)+"\n",encoding="utf-8")
    return path
