"""Descriptive, relational, temporal and geographic analysis."""
import numpy as np
import pandas as pd

from src.ingestion import CATEGORIES, MEASURES


def sum_observed(values):
    return values.sum(min_count=1)


def prepare(lines: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Create an order view and exclude conflicts only from affected analyses."""
    lines = lines.copy()
    lines["shipping_delay"] = lines["days_for_shipping_real"] - lines["days_for_shipment_scheduled"]
    groups = lines.groupby("order_id", sort=False)
    fields = ["order_date", "shipping_date", "shipping_mode", "delivery_status", "market", "order_region",
              "order_country", "customer_segment", "late_delivery_risk", "days_for_shipping_real",
              "days_for_shipment_scheduled", "shipping_delay"]
    unique = groups[fields].nunique(dropna=False)
    order = groups[fields].first()
    for name in fields:
        order.loc[unique[name].gt(1), name] = pd.NA
    financial = groups[["sales", "order_profit_per_order", "order_item_discount"]].sum(min_count=1)
    order = order.join(financial).rename(columns={"order_profit_per_order": "profit", "order_item_discount": "discount"})
    order["lines"] = groups.size()
    order["delivered_status_eligible"] = order["delivery_status"].isin(
        ["Advance shipping", "Late delivery", "Shipping on time"])
    order["late"] = order["delivery_status"].eq("Late delivery").where(order["delivered_status_eligible"])
    order["on_time"] = order["delivery_status"].eq("Shipping on time").where(order["delivered_status_eligible"])
    order["early"] = order["delivery_status"].eq("Advance shipping").where(order["delivered_status_eligible"])
    order["eligible_delay"] = order["shipping_delay"].where(order["delivered_status_eligible"])
    order["loss"] = order["profit"].lt(0).where(order["profit"].notna())
    aliases = {}
    for alias, canonical in (("sales_per_customer", "sales"), ("benefit_per_order", "order_profit_per_order")):
        if alias in lines:
            aliases[alias] = int(lines[alias].eq(lines[canonical]).sum())
    evidence = {
        "order_attribute_conflicts": {k: int(v) for k, v in unique.gt(1).sum().items()},
        "multi_line_orders": int(order["lines"].gt(1).sum()),
        "multi_line_orders_with_varying_sales": int((groups["sales"].nunique() > 1).sum()),
        "multi_line_orders_with_varying_profit": int((groups["order_profit_per_order"].nunique() > 1).sum()),
        "alias_equal_counts": aliases,
    }
    return lines, order, evidence


def describe(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    rows = []
    for name in columns:
        s = frame[name].dropna()
        q1, q3 = s.quantile([.25,.75]) if len(s) else (np.nan, np.nan)
        spread = q3 - q1
        low, high = q1 - 1.5 * spread, q3 + 1.5 * spread
        rows.append(dict(variable=name,count=len(s),min=s.min(),max=s.max(),mean=s.mean(),median=s.median(),
                         std=s.std(),variance=s.var(),q1=q1,q3=q3,iqr=spread,skew=s.skew(),
                         kurtosis=s.kurt(),lower_fence=low,upper_fence=high,
                         iqr_flags=int((s.lt(low)|s.gt(high)).sum())))
    return pd.DataFrame(rows)


def profile(lines: pd.DataFrame, *, source=None) -> dict[str, pd.DataFrame]:
    fields = lines if source is None else source
    missing = fields.isna() | fields.astype("string").apply(lambda col: col.str.strip().eq("").fillna(False))
    return {
        "column_profile": pd.DataFrame({"attribute": fields.columns, "dtype": fields.dtypes.astype(str).values,
                                       "missing": missing.sum().values, "missing_pct": (missing.mean()*100).values,
                                       "cardinality": fields.mask(missing).nunique().values}),
        "descriptive_lines": describe(lines, MEASURES + ["shipping_delay"]),
        "category_counts": pd.concat([lines[name].value_counts().rename_axis("value").reset_index(name="lines")
                                      .assign(attribute=name) for name in CATEGORIES], ignore_index=True),
    }


def group_metrics(order: pd.DataFrame, keys: str | list[str]) -> pd.DataFrame:
    observable = order.dropna(subset=[keys] if isinstance(keys,str) else keys)
    return observable.groupby(keys, observed=True).agg(
        orders=("lines","size"), eligible=("late","count"), late_orders=("late","sum"),
        late_rate=("late","mean"), early_rate=("early","mean"), on_time_rate=("on_time","mean"),
        mean_delay=("eligible_delay","mean"), sales=("sales",sum_observed), profit=("profit",sum_observed),
    ).assign(margin=lambda g: g.profit.div(g.sales.where(g.sales.ne(0)))).reset_index()


def temporal(order: pd.DataFrame) -> dict[str, pd.DataFrame]:
    dated = order.dropna(subset=["order_date"]).sort_values("order_date").copy()
    dates = dated["order_date"]
    dated["month"] = dates.dt.to_period("M").astype(str)
    dated["year"] = dates.dt.year
    dated["weekday"] = dates.dt.day_name()
    dated["month_of_year"] = dates.dt.month
    monthly = group_metrics(dated,"month").sort_values("month")
    yearly = group_metrics(dated,"year").sort_values("year")
    for table,key in ((monthly,"month"),(yearly,"year")):
        table["boundary_period"] = table[key].isin([table[key].min(),table[key].max()])
    complete = dated[~dated["month"].isin(monthly.loc[monthly["boundary_period"],"month"])]
    return {"monthly":monthly,"yearly":yearly,"weekday":group_metrics(dated,"weekday"),
            "seasonal_month":group_metrics(complete,"month_of_year")}


def relations(lines: pd.DataFrame, order: pd.DataFrame) -> dict[str,pd.DataFrame]:
    category = lines.groupby("category_name", observed=True).agg(
        lines=("sales","size"), orders=("order_id","nunique"), sales=("sales",sum_observed),
        profit=("order_profit_per_order",sum_observed), mean_discount_rate=("order_item_discount_rate","mean"))
    category["margin"] = category["profit"].div(category["sales"].where(category["sales"].ne(0)))
    finance = order[["sales","profit","discount","eligible_delay","lines"]]
    quantity = lines[["order_item_quantity","sales"]].corr().iloc[0,1]
    return {
        **{f"by_{key}":group_metrics(order,key) for key in
           ["shipping_mode","market","order_region","order_country","customer_segment"]},
        "market_mode":group_metrics(order,["market","shipping_mode"]),
        "region_mode":group_metrics(order,["order_region","shipping_mode"]),
        "segment_market":group_metrics(order,["customer_segment","market"]),
        "market_status":pd.crosstab(order["market"],order["delivery_status"]).reset_index(),
        "category_finance":category.reset_index(),
        "pearson_matrix":finance.corr(method="pearson").rename_axis("variable").reset_index(),
        "spearman_matrix":finance.corr(method="spearman").rename_axis("variable").reset_index(),
        "quantity_sales":pd.DataFrame([{"unit":"order line","pearson":quantity,
                                      "n":len(lines[["order_item_quantity","sales"]].dropna())}]),
    }
