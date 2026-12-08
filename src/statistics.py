"""Exploratory order-level tests, effect sizes, and confidence intervals."""
import math

import numpy as np
import pandas as pd
from scipy import stats


def wilson(success: int, n: int) -> tuple[float,float]:
    if n == 0:
        return np.nan,np.nan
    z = stats.norm.ppf(.975)
    observed = success / n
    scale = 1 + z*z/n
    center = (observed + z*z/(2*n)) / scale
    width = z * math.sqrt(observed*(1-observed)/n+z*z/(4*n*n)) / scale
    return max(0,center-width),min(1,center+width)


def holm(values: list[float]) -> list[float]:
    adjusted = [np.nan] * len(values)
    valid = sorted((value,index) for index,value in enumerate(values) if np.isfinite(value))
    floor = 0.0
    for rank,(value,index) in enumerate(valid):
        floor = max(floor,min(1.0,value*(len(valid)-rank)))
        adjusted[index] = floor
    return adjusted


def correlate(data: pd.DataFrame, x: str, y: str, method: str) -> tuple[int,float,float]:
    pair = data[[x,y]].dropna()
    if len(pair)<3 or any(pair[name].nunique()<2 for name in (x,y)):
        return len(pair),np.nan,np.nan
    test = stats.pearsonr if method=="Pearson" else stats.spearmanr
    statistic,pvalue = test(pair[x],pair[y])
    return len(pair),float(statistic),float(pvalue)


def test_relationships(order: pd.DataFrame) -> pd.DataFrame:
    eligible = order[order["delivered_status_eligible"]]
    results = []
    def add(question,test,h0,h1,n,statistic,pvalue,effect_name,effect,assumptions):
        results.append(dict(question=question,test=test,null=h0,alternative=h1,n=n,statistic=statistic,
                            p_value=pvalue,effect_name=effect_name,effect=effect,assumptions=assumptions,
                            outcome="computed" if pd.notna(pvalue) else "not applicable"))
    for field in ("shipping_mode","market"):
        ct = pd.crosstab(eligible[field],eligible["delivery_status"])
        n = int(ct.to_numpy().sum())
        statistic = pvalue = effect = np.nan
        if min(ct.shape)>1 and n:
            value,p,_,expect = stats.chi2_contingency(ct,correction=False)
            if expect.min()>=5:
                statistic,pvalue = value,p
                effect = np.sqrt(value/(n*min(ct.shape[0]-1,ct.shape[1]-1)))
        add(f"Is {field} associated with recorded delivery status?","Chi-square",
            "Status and group are independent.","Status distribution differs by group.",n,statistic,pvalue,
            "Cramer's V",effect,"Distinct orders, mutually exclusive labels, expected cells at least 5.")
    groups = [g.dropna().to_numpy() for _,g in eligible.groupby("shipping_mode")["eligible_delay"]]
    groups = [g for g in groups if len(g)>=5]
    n = sum(map(len,groups))
    value = pvalue = effect = np.nan
    if len(groups)>1 and n>len(groups) and np.unique(np.concatenate(groups)).size>1:
        value,pvalue=stats.kruskal(*groups)
        effect=max(0,(value-len(groups)+1)/(n-len(groups)))
    add("Does delay vary by shipping mode?","Kruskal–Wallis","Delay distributions are equal across modes.",
        "At least one mode has a different delay distribution.",n,value,pvalue,"Epsilon squared",effect,
        "Distinct orders, groups with at least 5 observations, rank test with ties. Shape differences can drive significance.")
    for x,y in (("sales","profit"),("discount","profit")):
        for method in ("Pearson","Spearman"):
            n,value,pvalue=correlate(order,x,y,method)
            add(f"How are order {x} and {y} related?",method,"Population association is zero.",
                "Population association is nonzero.",n,value,pvalue,"r" if method=="Pearson" else "rho",value,
                "Pairwise observed distinct orders; Pearson is linear, Spearman is rank-based. "
                "Order size, discount policy and shared calculations may confound the association.")
    table=pd.DataFrame(results)
    table["holm_p"]=holm(table["p_value"].tolist())
    return table
