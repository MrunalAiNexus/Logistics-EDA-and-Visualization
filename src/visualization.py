"""Create and catalog reproducible academic figures from aggregate or non-identifying data."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import pandas as pd
import seaborn as sns

from config import MIN_GROUP

BLUE, NAVY = "#82b5e0","#264e72"


def generate_figures(lines, order, tables, directory: Path) -> list[dict]:
    directory.mkdir(parents=True,exist_ok=True)
    sns.set_theme(style="whitegrid",font_scale=.84,palette=[NAVY,BLUE])
    figures = []

    def emit(title,kind,variables,aggregation,n,objective,observation,interpretation,limitation,draw):
        number = len(figures)+1
        filename = f"figure_{number:02}.png"
        figure,axis=plt.subplots(figsize=(8.2,4.5),layout="constrained")
        try:
            draw(axis)
            axis.set_title(title,fontweight="bold",color=NAVY)
            figure.savefig(directory/filename,dpi=300,facecolor="white")
        finally:
            plt.close(figure)
        figures.append(dict(number=number,file=filename,title=title,chart_type=kind,variables=variables,
                            aggregation=aggregation,n=int(n),objective=objective,observation=observation,
                            interpretation=interpretation,limitations=limitation,module="src.visualization"))

    def horizontal(axis,labels,values,xlabel,ylabel,*,rate=False):
        axis.barh(labels,values,color=BLUE,edgecolor=NAVY,linewidth=.35)
        axis.invert_yaxis()
        axis.set(xlabel=xlabel,ylabel=ylabel)
        if rate:
            axis.set_xlim(0,1)
            axis.xaxis.set_major_formatter(PercentFormatter(1))
        elif any(value<0 for value in values):
            axis.axvline(0,color=NAVY,lw=.7)

    def horizontal_table(title,table,key,value,*,minimum=None,rate=False,limit=12,
                         xlabel=None,meaning="Compare the observed group totals.",ascending=False,
                         unit="orders",total=None):
        eligible = table
        if minimum is not None:
            eligible=eligible[eligible["eligible"].ge(minimum)]
        eligible=eligible.dropna(subset=[value]).nlargest(limit,value) if not ascending else eligible.dropna(subset=[value]).nsmallest(limit,value)
        if eligible.empty:
            return
        top=eligible.iloc[0]
        count = int(eligible["eligible" if rate else "orders"].sum()) if total is None else total
        displayed_labels = eligible[key].astype(str)
        if rate:
            displayed_labels = displayed_labels + eligible["eligible"].map(lambda n:f" (n={n:,})")
        rendered = f"{top[value]:.2%}" if rate else f"{top[value]:,.2f}"
        emit(title,"Horizontal bar",f"{key}, {value}",f"{unit}, ranked groups",count,
             "Compare category magnitudes on a common scale.",
             f"{top[key]} leads the displayed comparison at {rendered}" +
             (f" among {int(top['eligible']):,} eligible orders." if rate else "."),
             meaning,
             f"Up to {limit} groups shown." + (f" Groups require at least {minimum} eligible orders." if minimum else ""),
             lambda ax:horizontal(ax,displayed_labels,eligible[value],xlabel or value.replace("_"," ").title(),
                                  key.replace("_"," ").title(),rate=rate))

    def histogram(title,field,series,unit,meaning):
        series=series.dropna()
        if series.empty:
            return
        low,high=series.min(),series.max()
        bins=min(32,int(high-low+1)) if high-low<=20 and series.mod(1).eq(0).all() else 35
        def draw(ax):
            sns.histplot(series,bins=bins,ax=ax,color=BLUE,edgecolor=NAVY)
            ax.axvline(series.median(),color=NAVY,ls="--",label="Median")
            ax.set(xlabel=field,ylabel=f"Count ({unit})")
            ax.legend()
        emit(title,"Histogram",field,unit,len(series),"Inspect location, spread and tails.",
             f"Median {series.median():,.2f}, IQR {(series.quantile(.75)-series.quantile(.25)):,.2f}, "
             f"range {low:,.2f} to {high:,.2f}.",meaning,
             "Bin boundaries affect the appearance. Observed extremes remain in the analysis.",draw)

    columns=tables["column_profile"].nlargest(10,"missing").sort_values("missing_pct",ascending=False)
    total_missing=int(tables["column_profile"]["missing"].sum())
    emit("Missingness across input fields","Horizontal bar","Field, missing percent","Ten highest-count fields",
         len(lines),"Show whether missingness is concentrated in a small part of the schema.",
         f"The input has {total_missing:,} missing cells under the blank-or-whitespace convention.",
         "Column-level coverage helps separate information gaps from operational trends.",
         "The chart does not establish why values are missing.",
         lambda ax:horizontal(ax,columns.attribute,columns.missing_pct,"Missing cells (%)","Field"))

    eligible=order[order.delivered_status_eligible]
    histogram("Actual shipping days","Actual shipping days",eligible.days_for_shipping_real,"orders",
              "Observed shipping duration informs scheduling investigations.")
    histogram("Scheduled shipping days","Scheduled shipping days",eligible.days_for_shipment_scheduled,"orders",
              "Schedule concentration reflects the service structure of the dataset.")
    histogram("Shipping delay against schedule","Actual minus scheduled (days)",eligible.eligible_delay,"orders",
              "Positive values exceed the recorded schedule. Negative values are early relative to it.")
    histogram("Recorded sales per order","Sales (recorded currency units)",order.sales,"orders",
              "Sales concentration affects the interpretation of means and commercial exposure.")
    histogram("Recorded profit per order","Profit (recorded currency units)",order.profit,"orders",
              "The negative tail identifies orders with recorded losses and warrants segment review.")
    histogram("Order-line discount-rate distribution","Discount rate (fraction)",lines.order_item_discount_rate,"lines",
              "The spread shows the range of discount levels actually used.")
    histogram("Order-line quantity distribution","Units per line",lines.order_item_quantity,"lines",
              "Quantity describes purchasing intensity at order-line grain.")

    status=tables["delivery_status"].rename(columns={"status":"delivery_status"})
    horizontal_table("Recorded delivery statuses",status,"delivery_status","orders",
                     meaning="This count includes canceled and unclassified orders; rate metrics use eligible status only.")
    horizontal_table("Shipping-mode utilization",tables["by_shipping_mode"],"shipping_mode","orders",
                     meaning="Mode volume identifies where operational changes can affect the largest exposure.")
    for key in ("shipping_mode","market","order_region"):
        name=key.replace("_"," ").title()
        horizontal_table(f"Recorded late rate by {name.lower()}",tables[f"by_{key}"],key,"late_rate",rate=True,
                         minimum=MIN_GROUP,xlabel="Late status rate among eligible orders",
                         meaning="Use the rate and order count together when prioritizing review.")
    groups=[(key,g.eligible_delay.dropna()) for key,g in eligible.groupby("shipping_mode") if g.eligible_delay.count()>=5]
    if groups:
        lead=max(groups,key=lambda item:item[1].median())
        def box(ax):
            ax.boxplot([g for _,g in groups],tick_labels=[key for key,_ in groups],patch_artist=True,
                       boxprops={"facecolor":BLUE})
            ax.axhline(0,color=NAVY,ls="--",lw=.7)
            ax.set(xlabel="Shipping mode",ylabel="Delay (days)")
        emit("Shipping delay by mode","Box plot","Mode, delay","Known noncanceled orders",
             sum(len(g) for _,g in groups),"Compare location and spread relative to zero delay.",
             f"{lead[0]} has the highest displayed median at {lead[1].median():.2f} days.",
             "The distribution helps assess schedule fit across service levels.",
             "Statistical fliers are retained; modes are not randomly assigned.",box)

    def hexplot(title,frame,x,y,xlabel,ylabel,meaning):
        subset=frame[[x,y]].dropna()
        if subset.empty:
            return
        coefficient=subset[x].corr(subset[y]) if all(subset[c].nunique()>1 for c in (x,y)) else None
        def draw(ax):
            density=ax.hexbin(subset[x],subset[y],gridsize=35,mincnt=1,cmap="Blues",bins="log")
            ax.figure.colorbar(density,ax=ax,label="Orders per bin (log color scale)")
            ax.set(xlabel=xlabel,ylabel=ylabel)
        emit(title,"Hexbin",f"{x}, {y}","Full pairwise order population",len(subset),
             "Show dense and sparse regions without sampling individual observations.",
             f"Pearson r = {coefficient:.4f}." if coefficient is not None else "Correlation is undefined for a constant variable.",
             meaning,"Color is log-scaled; association does not establish causation.",draw)

    hexplot("Actual versus scheduled shipping days",eligible,"days_for_shipment_scheduled","days_for_shipping_real",
            "Scheduled shipping days","Actual shipping days","Values above equal duration indicate a schedule overrun.")
    hexplot("Sales versus profit",order,"sales","profit","Sales per order (recorded units)",
            "Profit per order (recorded units)","Density highlights whether larger orders also exhibit wider profit dispersion.")
    hexplot("Discount versus profit",order,"discount","profit","Recorded discount per order (recorded units)",
            "Profit per order (recorded units)","Use the relationship to frame a controlled discount review.")
    category=tables["category_finance"]
    for metric in ("sales","profit"):
        ranked=category.nlargest(12,metric)
        horizontal_table(f"Recorded {metric} by product category",category,"category_name",metric,
                         xlabel=f"Recorded {metric} (recorded currency units)", unit="order lines",
                         total=int(ranked["lines"].sum()),meaning="Contributions come from line-level amounts and categories need not be exclusive at order level.")
    horizontal_table("Profit margin by customer segment",tables["by_customer_segment"],"customer_segment","margin",
                     xlabel="Profit divided by sales (fraction)",meaning="Compare aggregate margins with segment mix and sales exposure.")
    losses=tables["by_customer_segment"].copy()
    observed=order.groupby("customer_segment")["loss"].mean()
    losses["loss_rate"]=losses["customer_segment"].map(observed)
    horizontal_table("Loss-making orders by segment",losses,"customer_segment","loss_rate",
                     xlabel="Fraction of profit-observed orders with a loss",meaning="Loss frequency complements aggregate profit margin.")

    monthly=tables["monthly"]
    for field,title,label in (("orders","Monthly order volume","Orders"),("sales","Monthly recorded sales","Sales (recorded units)"),
                              ("profit","Monthly recorded profitability","Profit (recorded units)"),
                              ("late_rate","Monthly late-delivery status rate","Late status rate")):
        data=monthly.dropna(subset=[field])
        if data.empty:
            continue
        peak=data.loc[data[field].idxmax()]
        def draw(ax,data=data,field=field,label=label):
            x=pd.to_datetime(data.month)
            ax.plot(x,data[field],color=NAVY,lw=1.6)
            edge=data.boundary_period
            if edge.any():
                ax.scatter(x[edge],data.loc[edge,field],facecolors="white",edgecolors=NAVY,label="Boundary month",zorder=3)
                ax.legend()
            ax.set(xlabel="Order month",ylabel=label)
            if field=="late_rate":
                ax.set_ylim(0,1)
                ax.yaxis.set_major_formatter(PercentFormatter(1))
        peak_value=f"{peak[field]:.2%}" if field=="late_rate" else f"{peak[field]:,.2f}"
        emit(title,"Line",f"Order month, {field}","Distinct orders by calendar month",data.orders.sum(),
             "Inspect evolution and identify periods requiring follow-up.",
             f"The maximum plotted value is {peak_value} in {peak.month}.",
             "Compare month-to-month patterns with changes in order mix and eligible volume.",
             "Open markers identify first and last observed months. Boundary months may have incomplete coverage.",draw)
    horizontal_table("Orders by day of week",tables["weekday"],"weekday","orders",
                     meaning="The observed weekday distribution may inform staffing questions, subject to time-zone limitations.")

    def heat(title,matrix,n,variables,interpretation,*,fmt=".2f",center=None,observe=None):
        if matrix.empty or not matrix.notna().any().any():
            return
        data=matrix.astype(float)
        def draw(ax):
            color_map = plt.get_cmap("RdBu_r" if center is not None else "Blues")
            limits = {"vmin":-1,"vmax":1} if center is not None else {}
            pixels = ax.imshow(data,cmap=color_map,aspect="auto",**limits)
            ax.figure.colorbar(pixels,ax=ax,shrink=.85)
            ax.set_xticks(range(len(data.columns)),data.columns,rotation=26,ha="right")
            ax.set_yticks(range(len(data.index)),data.index)
            if data.size<=72:
                norm = pixels.norm
                for index,row in enumerate(data.itertuples(index=False,name=None)):
                    for column,value in enumerate(row):
                        if pd.notna(value):
                            color=color_map(norm(value))
                            luminance=sum(weight*channel for weight,channel in zip((.2126,.7152,.0722),color))
                            ax.text(column,index,format(value,fmt),ha="center",va="center",fontsize=8,
                                    color="white" if luminance<.43 else NAVY)
            ax.set(xlabel=str(matrix.columns.name or "Column group"),ylabel=str(matrix.index.name or "Row group"))
        emit(title,"Heatmap",variables,"Matrix of grouped results",n,"Compare patterns across both axes.",
             observe or f"The figure displays {data.notna().sum().sum():,} observed cells.",
             interpretation,"Blank cells are unavailable or below the stated sample threshold.",draw)

    mt=monthly.assign(year=monthly["month"].str[:4],month_number=monthly["month"].str[-2:])
    heat("Order-volume calendar",mt.pivot(index="year",columns="month_number",values="orders"),monthly.orders.sum(),
         "Order year, order month, count","Calendar structure helps identify volume peaks; January 2018 is a boundary period.",fmt=".0f")
    matrix=tables["pearson_matrix"].set_index("variable")
    heat("Order-level numerical correlations",matrix,len(order),"Order sales, profit, discount, delay and line count",
         "Compare linear associations without identifier fields.",center=0,
         observe=f"The order sales–profit coefficient is {matrix.loc['sales','profit']:.4f}.")
    mix=tables["market_mode"]
    heat("Shipping mode utilization across markets",mix.pivot(index="market",columns="shipping_mode",values="orders"),
         mix.orders.sum(),"Market, shipping mode, distinct orders","Mode mix can confound direct markets comparisons.",fmt=".0f")
    heat("Late rates by market and mode",mix.assign(rate=lambda g:g.late_rate.where(g.eligible.ge(MIN_GROUP)))
         .pivot(index="market",columns="shipping_mode",values="rate"),mix.loc[mix.eligible.ge(MIN_GROUP),"eligible"].sum(),
         "Market, mode, eligible order late rate",f"Compare segments only where n≥{MIN_GROUP}.")
    regions=tables["by_order_region"].dropna(subset=["sales","profit"]).nlargest(12,"sales")
    if not regions.empty:
        def draw_regions(ax):
            regions.set_index("order_region")[["sales","profit"]].plot.barh(ax=ax,color=[BLUE,NAVY])
            ax.invert_yaxis()
            ax.set(xlabel="Recorded currency units",ylabel="Region")
            ax.legend()
        leader=regions.iloc[0]
        emit("Regional sales and profit","Paired bars","Region, sales and profit","Top regions by sales",regions.orders.sum(),
             "Reveal differences in commercial scale and recorded profit.",
             f"{leader.order_region} has recorded sales of {leader.sales:,.2f} and profit of {leader.profit:,.2f}.",
             "Review absolute contribution alongside margin.","Region aggregates omit conflicting order assignments.",draw_regions)
    risk=mix[mix.eligible.ge(MIN_GROUP)].dropna(subset=["late_rate"])
    if not risk.empty:
        peak=risk.loc[risk.late_rate.idxmax()]
        def draw_risk(ax):
            sns.scatterplot(data=risk,x="eligible",y="late_rate",hue="shipping_mode",ax=ax,s=55)
            ax.set(xlabel="Eligible orders per market–mode segment",ylabel="Recorded late rate",ylim=(0,1))
            ax.yaxis.set_major_formatter(PercentFormatter(1))
        emit("Operational volume versus delivery risk","Grouped scatter","Eligible volume, late rate and mode",
             "Market–mode cells with sufficient coverage",risk.eligible.sum(),
             "Identify combinations of high late rate and meaningful exposure.",
             f"{peak.market} / {peak.shipping_mode} has the highest displayed rate at {peak.late_rate:.2%} "
             f"({int(peak.eligible):,} eligible).","High exposure and high rates can anchor a targeted review.",
             f"Cells below {MIN_GROUP} eligible orders are omitted; each point is a segment.",draw_risk)
    return figures
