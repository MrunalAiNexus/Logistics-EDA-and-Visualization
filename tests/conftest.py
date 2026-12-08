"""Synthetic logistics fixtures with transparent expected totals."""
import pandas as pd
import pytest


@pytest.fixture
def input_csv(tmp_path):
    records=[]
    schedule=[
        ("001","011","2017-01-01 08:00:00","Late delivery",4,2,10,2),
        ("001","012","2017-01-01 08:00:00","Late delivery",4,2,20,-4),
        ("002","021","2017-02-01 08:00:00","Shipping on time",2,2,30,5),
        ("003","031","2017-03-01 08:00:00","Advance shipping",1,2,40,7),
        ("004","041","2017-04-01 08:00:00","Shipping canceled",2,2,50,-10),
    ]
    for order,item,date,status,actual,scheduled,sales,profit in schedule:
        records.append(dict(order_id=order,order_item_id=item,order_date=date,shipping_date=date,
            days_for_shipping_real=actual,days_for_shipment_scheduled=scheduled,sales=sales,
            order_profit_per_order=profit,order_item_discount=2,order_item_discount_rate=.1,
            product_price=10,order_item_quantity=1,shipping_mode="Second Class",delivery_status=status,
            market="Market A",order_region="Region A",order_country="Country A",category_name="Category A",
            customer_segment="Consumer",order_status="COMPLETE",late_delivery_risk=status=="Late delivery"))
    path=tmp_path/"input.csv"
    pd.DataFrame(records[::-1]).to_csv(path,index=False)
    return path
