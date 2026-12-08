"""Verify independent examples for ingestion, aggregation and testing."""
import csv
from pathlib import Path

import pandas as pd
import pytest

from src.analysis import describe, prepare, profile, relations, temporal
from src.ingestion import load_dataset, sha256
from src.metrics import build_kpis, ratio
from src.statistics import correlate, holm, test_relationships as relationships, wilson


def test_valid_dataset_and_preserved_identifiers(input_csv):
    original=sha256(input_csv)
    frame,metadata=load_dataset(input_csv,expected_sha=original)
    assert len(frame)==metadata["rows"]==5
    assert set(frame.order_id)=={"001","002","003","004"}
    assert sha256(input_csv)==original


@pytest.mark.parametrize("text,error",[("","Missing"),("a,b\n1\n","number of fields"),
                                       ("a,b\n","No data"),("a,a\n1,2\n","duplicate"),
                                       ("a\n1\n","Required columns")])
def test_bad_csv(tmp_path,text,error):
    path=tmp_path/"invalid.csv"
    path.write_text(text,encoding="utf-8")
    with pytest.raises(ValueError,match=error):
        load_dataset(path)


def test_missing_and_format(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path/"missing.csv")
    with pytest.raises(ValueError,match="CSV"):
        load_dataset(tmp_path/"invalid.xlsx")


@pytest.mark.parametrize("field,value,error",[
    ("order_date","bad","timestamp"),("sales","NaN","Nonfinite"),
    ("days_for_shipping_real","inf","Nonfinite"),("order_item_quantity","-1","domain"),
    ("shipping_date","2000-01-01 00:00:00","precedes"),("late_delivery_risk","maybe","risk flag"),
])
def test_invalid_field(input_csv,field,value,error):
    frame=pd.read_csv(input_csv,dtype=str)
    frame.loc[0,field]=value
    frame.to_csv(input_csv,index=False)
    with pytest.raises(ValueError,match=error):
        load_dataset(input_csv)


def test_duplicate_item_rejected(input_csv):
    frame=pd.read_csv(input_csv,dtype=str)
    pd.concat([frame,frame.iloc[[0]]]).to_csv(input_csv,index=False)
    with pytest.raises(ValueError,match="Duplicate"):
        load_dataset(input_csv)


def test_kpi_uses_distinct_orders_and_excludes_canceled(input_csv):
    lines,order,_=prepare(load_dataset(input_csv)[0])
    kpis,status,recon=build_kpis(lines,order)
    k=kpis.set_index("metric").value
    assert k["Distinct orders"]==4
    assert k["Order lines"]==5
    assert k["Known noncanceled status"]==3
    assert k["Late rate"]==k["On-time rate"]==k["Early rate"]==pytest.approx(1/3)
    assert k["Mean shipping delay"]==pytest.approx(1/3)
    assert k["Median shipping delay"]==0
    assert k["Maximum observed shipping delay"]==2
    assert k["Recorded sales"]==150
    assert k["Average order value"]==37.5
    assert k["Recorded profit"]==0
    assert k["Profit margin"]==0
    assert k["Loss-making order rate"]==0.5
    assert recon.orders.sum()==status.orders.sum()==4


def test_conflicting_mode_is_not_assigned_arbitrarily(input_csv):
    frame,_=load_dataset(input_csv)
    frame.loc[frame.order_item_id.eq("012"),"shipping_mode"]="First Class"
    _,order,checks=prepare(frame)
    assert pd.isna(order.loc["001","shipping_mode"])
    assert checks["order_attribute_conflicts"]["shipping_mode"]==1


def test_temporal_boundary_sort_and_category_sums(input_csv):
    lines,order,_=prepare(load_dataset(input_csv)[0])
    result=temporal(order)
    assert result["monthly"].month.tolist()==["2017-01","2017-02","2017-03","2017-04"]
    assert result["monthly"].boundary_period.tolist()==[True,False,False,True]
    assert result["seasonal_month"].orders.sum()==2
    assert relations(lines,order)["category_finance"].sales.sum()==150


def test_descriptive_statistics_and_null_values():
    frame=pd.DataFrame({"sales":[1.,2.,3.,4.,None]})
    row=describe(frame,["sales"]).iloc[0]
    assert row["count"]==4 and row["mean"]==row["median"]==2.5
    assert row["variance"]==pytest.approx(5/3)
    assert row["iqr"]==1.5 and row["iqr_flags"]==0
    assert ratio(6,0) is None


def test_missing_profile_and_unknown_category(input_csv):
    raw=pd.read_csv(input_csv,dtype=str)
    raw.loc[0,"market"]=""
    raw.to_csv(input_csv,index=False)
    frame,_=load_dataset(input_csv)
    assert "Unknown" in set(frame.market)
    lines,_,_=prepare(frame)
    table=profile(lines,source=raw)["column_profile"].set_index("attribute")
    assert table.loc["market","missing"]==1
    assert table.loc["market","missing_pct"]==20


def test_correlation_and_interval_boundaries():
    frame=pd.DataFrame({"x":[1,2,3,None],"y":[2,4,6,8],"constant":[1]*4})
    n,r,_=correlate(frame,"x","y","Pearson")
    assert n==3 and r==pytest.approx(1)
    assert pd.isna(correlate(frame,"x","constant","Spearman")[1])
    assert pd.isna(wilson(0,0)[0])
    assert wilson(5,10)==pytest.approx((.23659,.76341),abs=.00002)
    assert holm([.01,.04,.03])==pytest.approx([.03,.06,.06])


def test_small_contingency_and_one_mode_skip_tests(input_csv):
    _,order,_=prepare(load_dataset(input_csv)[0])
    found=relationships(order).set_index("test")
    assert found.loc["Kruskal–Wallis","outcome"]=="not applicable"
    assert (found.loc["Chi-square","outcome"]=="not applicable").all()
