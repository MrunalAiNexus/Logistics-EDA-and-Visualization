# Week 2 data dictionary

The cleaned input contains 38 columns. The full input schema, observed dtypes, missingness and cardinality are in `outputs/tables/column_profile.csv`. Definitions follow the DataCo v5 companion dictionary and the verified Week 1 field mapping.

| Field or group | Analytical role, type and unit |
| --- | --- |
| `order_id`, `order_item_id` | Text identifiers for distinct orders and lines. Excluded from correlations and exported previews. |
| `source_record` | One-based source position including the header. Used only for provenance. |
| `order_date`, `shipping_date` | Calendar timestamps for purchase and shipping. Time zone unspecified. |
| `days_for_shipping_real`, `days_for_shipment_scheduled` | Numeric source durations in days. |
| `shipping_delay` | Derived actual minus scheduled days. |
| `delivery_status`, `late_delivery_risk` | Recorded category and Boolean source flag, preserved and analyzed separately from delay. |
| `shipping_mode` | Order-level service category. |
| `sales`, `order_profit_per_order`, `order_item_discount` | Recorded currency amounts. Sum from line to order after validating keys. |
| `order_item_discount_rate`, `product_price`, `order_item_quantity` | Discount fraction, price in recorded units, and product units per line. |
| `category_name`, `customer_segment`, `order_status` | Product category, customer segment and recorded order state. Aggregate labels only. |
| `market`, `order_region`, `order_country` | Aggregate geographic groupings. |
| `late`, `on_time`, `early`, `loss` | Derived order-level indicators defined in the methodology. |
| `sales_per_customer`, `order_item_total`, `benefit_per_order` | Compared as aliases or alternate concepts. Excluded from canonical sums. |
| Remaining product, department and descriptive fields | Profiled at column level. Free text and product identifiers are excluded from previews and report excerpts. |

No data from the excluded Week 1 customer attributes is reintroduced.
