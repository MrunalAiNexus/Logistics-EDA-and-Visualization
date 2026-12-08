"""Derive traceable operational observations and prioritized actions."""
import pandas as pd

from config import MIN_GROUP


def build_insights(tables: dict[str,pd.DataFrame], figures: list[dict]) -> tuple[list[dict],list[dict]]:
    references={figure["title"]:f"Figure {figure['number']}" for figure in figures}
    insights=[]
    actions=[]
    def add(question,evidence,figure,interpretation,limitation,action,priority,kpi,benefit):
        observations={"question":question,"evidence":evidence,"reference":references.get(figure,figure),
                      "interpretation":interpretation,"limitation":limitation}
        insights.append(observations)
        actions.append({"priority":priority,"problem":question,"evidence":evidence,"action":action,
                        "expected_benefit":benefit,"monitoring_kpi":kpi,"limitation":limitation})
    mode=tables["by_shipping_mode"].dropna(subset=["mean_delay"])
    if not mode.empty:
        top=mode.sort_values("mean_delay",ascending=False).iloc[0]
        add("Which shipping mode most exceeds its recorded schedule?",
            f"{top.shipping_mode} averaged {top.mean_delay:.2f} days over schedule across its delay-observed orders "
            f"and recorded a {top.late_rate:.2%} late status rate among {int(top.eligible):,} eligible orders.",
            "Shipping delay by mode","This mode is the first candidate for a schedule fit review.",
            "Mode mix, service promises and dispatch constraints can differ.",
            "Review the scheduled day thresholds and stratify by market before trialing revised promises.",
            "High","Median delay and eligible-order late rate by mode","Better visibility of schedule fit.")
    markets=tables["by_market"].query("eligible >= @MIN_GROUP").dropna(subset=["late_rate"])
    if not markets.empty:
        top=markets.nlargest(1,"late_rate").iloc[0]
        low=markets.nsmallest(1,"late_rate").iloc[0]
        add("Which sufficiently observed market has the highest recorded late rate?",
            f"{top.market} recorded {top.late_rate:.2%} over {int(top.eligible):,} eligible orders. "
            f"The spread between the highest and lowest qualifying markets was {(top.late_rate-low.late_rate)*100:.2f} percentage points.",
            "Recorded late rate by market","A market–mode breakdown can show whether the aggregate warrants targeted review.",
            "Observed rates cannot distinguish network issues from mix effects.",
            "Review the highest-rate market by mode, eligible volume and period.",
            "Medium","Late rate and eligible volume within market–mode cells","Clearer prioritization of investigations.")
    categories=tables["category_finance"].dropna(subset=["sales","margin"])
    if not categories.empty:
        top=categories.nlargest(1,"sales").iloc[0]
        bottom=categories[categories["lines"].ge(MIN_GROUP)].nsmallest(1,"margin")
        weak=f" {bottom.iloc[0].category_name} had the lowest eligible category margin at {bottom.iloc[0].margin:.2%}." if not bottom.empty else ""
        add("Which categories contribute sales and which show weak profitability?",
            f"{top.category_name} led recorded line sales at {top.sales:,.2f} across {int(top.lines):,} lines."+weak,
            "Recorded sales by product category","Category sales rankings and margins answer different commercial questions.",
            "Units are recorded currency units and categories are not exclusive at order grain.",
            "Review low-margin categories against contribution, returns and discount approvals.",
            "Medium","Category profit margin alongside sales and line count","Separates commercial scale from margin weakness.")
    stats=tables["statistical_tests"]
    result=stats[(stats.test=="Spearman") & stats.question.str.contains("discount")].dropna(subset=["effect"])
    if not result.empty:
        observed=result.iloc[0]
        add("Is discount associated with profit?",
            f"The order-level Spearman association was {observed.effect:.4f} across {int(observed.n):,} orders.",
            "Discount versus profit","Treat the observed association as an exploratory signal and compare within similar order sizes.",
            "Order size and policy can confound discount and recorded profit.",
            "Compare discount bands within order-value strata before changing discount policy.",
            "Medium","Order profit and loss rate by discount band and order-value stratum","More interpretable discount monitoring.")
    monthly=tables["monthly"]
    complete=monthly[~monthly.boundary_period & monthly.late_rate.notna()]
    if len(complete)>2:
        peak=complete.loc[complete.orders.idxmax()]
        correlation=complete.orders.corr(complete.late_rate)
        add("Do high-volume interior months coincide with higher late rates?",
            f"{peak.month} led interior-month volume at {int(peak.orders):,} orders with a "
            f"{peak.late_rate:.2%} late rate. Volume versus monthly late-rate Pearson r was {correlation:.4f}.",
            "Monthly order volume","Volume alone should not be used as a causal explanation for late status.",
            "Interior observed months may still contain gaps, and monthly aggregation masks operational mix.",
            "Monitor eligible volume and late rates together across comparable months.",
            "Medium","Monthly eligible volume and late rate by service mode","Earlier detection of volume and service shifts.")
    mismatch=tables["risk_reconciliation"]
    disagreements=int((mismatch.orders-mismatch.agreements).sum())
    canceled=int((mismatch.loc[~mismatch.delivered_status_eligible,"orders"]-
                  mismatch.loc[~mismatch.delivered_status_eligible,"agreements"]).sum())
    add("Does the risk flag agree with calculated delay?",
        f"There were {disagreements:,} disagreements among {int(mismatch.orders.sum()):,} comparable orders. "
        f"{canceled:,} were outside the three eligible delivery-status labels.",
        "Risk-flag reconciliation table","The risk indicator and numerical proxy should remain separate operational variables.",
        "Definitions may reflect business semantics or cancellation processing.",
        "Audit the label cross-tab and confirm risk logic with the source owner.",
        "High","Risk-flag disagreement rate by recorded status","Prevents mislabeled performance indicators.")
    return insights, sorted(actions,key=lambda item:item["priority"]!="High")
