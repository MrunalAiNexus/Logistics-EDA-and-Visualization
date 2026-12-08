"""Order-level KPIs with explicit denominators and source reconciliation."""
import pandas as pd

from src.analysis import sum_observed


def ratio(numerator, denominator):
    return numerator / denominator if pd.notna(denominator) and denominator != 0 else None


def build_kpis(lines: pd.DataFrame, order: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    eligible = order[order["delivered_status_eligible"]]
    delay = eligible["shipping_delay"].dropna()
    profit = order["profit"].dropna()
    sales = order["sales"].dropna()
    total_sales, total_profit = sum_observed(sales),sum_observed(profit)
    table = []
    def add(name,value,unit,denominator):
        table.append(dict(metric=name,value=value,unit=unit,denominator=denominator))
    add("Distinct orders",len(order),"orders",len(order))
    add("Order lines",len(lines),"lines",len(lines))
    add("Known noncanceled status",len(eligible),"orders",len(order))
    for label,field in (("Late rate","late"),("On-time rate","on_time"),("Early rate","early")):
        add(label,ratio(int(eligible[field].sum()),len(eligible)),"fraction",len(eligible))
    for field,label in (("days_for_shipping_real","Mean actual shipping days"),
                        ("days_for_shipment_scheduled","Mean scheduled shipping days")):
        add(label,eligible[field].mean(),"days",int(eligible[field].count()))
    for label,value in (("Mean shipping delay",delay.mean()),("Median shipping delay",delay.median()),
                        ("Maximum observed shipping delay",delay.max())):
        add(label,value,"days",len(delay))
    financial = [
        ("Recorded sales",total_sales,"recorded currency units",len(sales)),
        ("Average order value",sales.mean(),"recorded currency units/order",len(sales)),
        ("Recorded profit",total_profit,"recorded currency units",len(profit)),
        ("Average profit",profit.mean(),"recorded currency units/order",len(profit)),
        ("Profit margin",ratio(total_profit,total_sales),"fraction",total_sales),
        ("Loss-making order rate",ratio(int(profit.lt(0).sum()),len(profit)),"fraction",len(profit)),
    ]
    for row in financial:
        add(*row)
    matched = order.dropna(subset=["late_delivery_risk","shipping_delay"]).copy()
    matched["calculated_late"] = matched["shipping_delay"].gt(0)
    matched["agreement"] = matched["late_delivery_risk"].eq(matched["calculated_late"])
    reconciliation = matched.groupby(["delivered_status_eligible","delivery_status",
                                      "late_delivery_risk","calculated_late"],dropna=False).agg(
        orders=("agreement","size"), agreements=("agreement","sum")).reset_index()
    add("Risk-flag disagreement",int((~matched["agreement"]).sum()),"orders",len(matched))
    status = order["delivery_status"].fillna("Unknown/conflicting").value_counts().rename_axis("status").reset_index(name="orders")
    return pd.DataFrame(table), status, reconciliation
