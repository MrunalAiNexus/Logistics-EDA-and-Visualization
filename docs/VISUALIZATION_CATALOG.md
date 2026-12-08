# Visualization catalog

All plots use the full relevant population unless the caption specifies an eligibility or display threshold.

## Figure 1. Missingness across input fields

- **File** figure_01.png
- **Chart type** Horizontal bar
- **Variables** Field, missing percent
- **Aggregation** Ten highest-count fields
- **N** 180519
- **Objective** Show whether missingness is concentrated in a small part of the schema.
- **Observation** The input has 180,519 missing cells under the blank-or-whitespace convention.
- **Interpretation** Column-level coverage helps separate information gaps from operational trends.
- **Limitations** The chart does not establish why values are missing.
- **Module** src.visualization

## Figure 2. Actual shipping days

- **File** figure_02.png
- **Chart type** Histogram
- **Variables** Actual shipping days
- **Aggregation** orders
- **N** 62897
- **Objective** Inspect location, spread and tails.
- **Observation** Median 3.00, IQR 3.00, range 0.00 to 6.00.
- **Interpretation** Observed shipping duration informs scheduling investigations.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 3. Scheduled shipping days

- **File** figure_03.png
- **Chart type** Histogram
- **Variables** Scheduled shipping days
- **Aggregation** orders
- **N** 62897
- **Objective** Inspect location, spread and tails.
- **Observation** Median 4.00, IQR 2.00, range 0.00 to 4.00.
- **Interpretation** Schedule concentration reflects the service structure of the dataset.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 4. Shipping delay against schedule

- **File** figure_04.png
- **Chart type** Histogram
- **Variables** Actual minus scheduled (days)
- **Aggregation** orders
- **N** 62897
- **Objective** Inspect location, spread and tails.
- **Observation** Median 1.00, IQR 1.00, range -2.00 to 4.00.
- **Interpretation** Positive values exceed the recorded schedule. Negative values are early relative to it.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 5. Recorded sales per order

- **File** figure_05.png
- **Chart type** Histogram
- **Variables** Sales (recorded currency units)
- **Aggregation** orders
- **N** 65752
- **Objective** Inspect location, spread and tails.
- **Observation** Median 504.89, IQR 533.99, range 9.99 to 3,449.91.
- **Interpretation** Sales concentration affects the interpretation of means and commercial exposure.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 6. Recorded profit per order

- **File** figure_06.png
- **Chart type** Histogram
- **Variables** Profit (recorded currency units)
- **Aggregation** orders
- **N** 65752
- **Objective** Inspect location, spread and tails.
- **Observation** Median 72.73, IQR 150.87, range -4,325.85 to 980.28.
- **Interpretation** The negative tail identifies orders with recorded losses and warrants segment review.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 7. Order-line discount-rate distribution

- **File** figure_07.png
- **Chart type** Histogram
- **Variables** Discount rate (fraction)
- **Aggregation** lines
- **N** 180519
- **Objective** Inspect location, spread and tails.
- **Observation** Median 0.10, IQR 0.12, range 0.00 to 0.25.
- **Interpretation** The spread shows the range of discount levels actually used.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 8. Order-line quantity distribution

- **File** figure_08.png
- **Chart type** Histogram
- **Variables** Units per line
- **Aggregation** lines
- **N** 180519
- **Objective** Inspect location, spread and tails.
- **Observation** Median 1.00, IQR 2.00, range 1.00 to 5.00.
- **Interpretation** Quantity describes purchasing intensity at order-line grain.
- **Limitations** Bin boundaries affect the appearance. Observed extremes remain in the analysis.
- **Module** src.visualization

## Figure 9. Recorded delivery statuses

- **File** figure_09.png
- **Chart type** Horizontal bar
- **Variables** delivery_status, orders
- **Aggregation** orders, ranked groups
- **N** 65752
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Late delivery leads the displayed comparison at 36,048.00.
- **Interpretation** This count includes canceled and unclassified orders; rate metrics use eligible status only.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 10. Shipping-mode utilization

- **File** figure_10.png
- **Chart type** Horizontal bar
- **Variables** shipping_mode, orders
- **Aggregation** orders, ranked groups
- **N** 65752
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Standard Class leads the displayed comparison at 39,324.00.
- **Interpretation** Mode volume identifies where operational changes can affect the largest exposure.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 11. Recorded late rate by shipping mode

- **File** figure_11.png
- **Chart type** Horizontal bar
- **Variables** shipping_mode, late_rate
- **Aggregation** orders, ranked groups
- **N** 62897
- **Objective** Compare category magnitudes on a common scale.
- **Observation** First Class leads the displayed comparison at 100.00% among 9,602 eligible orders.
- **Interpretation** Use the rate and order count together when prioritizing review.
- **Limitations** Up to 12 groups shown. Groups require at least 30 eligible orders.
- **Module** src.visualization

## Figure 12. Recorded late rate by market

- **File** figure_12.png
- **Chart type** Horizontal bar
- **Variables** market, late_rate
- **Aggregation** orders, ranked groups
- **N** 62897
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Pacific Asia leads the displayed comparison at 57.68% among 16,853 eligible orders.
- **Interpretation** Use the rate and order count together when prioritizing review.
- **Limitations** Up to 12 groups shown. Groups require at least 30 eligible orders.
- **Module** src.visualization

## Figure 13. Recorded late rate by order region

- **File** figure_13.png
- **Chart type** Horizontal bar
- **Variables** order_region, late_rate
- **Aggregation** orders, ranked groups
- **N** 38781
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Central Africa leads the displayed comparison at 60.04% among 533 eligible orders.
- **Interpretation** Use the rate and order count together when prioritizing review.
- **Limitations** Up to 12 groups shown. Groups require at least 30 eligible orders.
- **Module** src.visualization

## Figure 14. Shipping delay by mode

- **File** figure_14.png
- **Chart type** Box plot
- **Variables** Mode, delay
- **Aggregation** Known noncanceled orders
- **N** 62897
- **Objective** Compare location and spread relative to zero delay.
- **Observation** Second Class has the highest displayed median at 2.00 days.
- **Interpretation** The distribution helps assess schedule fit across service levels.
- **Limitations** Statistical fliers are retained; modes are not randomly assigned.
- **Module** src.visualization

## Figure 15. Actual versus scheduled shipping days

- **File** figure_15.png
- **Chart type** Hexbin
- **Variables** days_for_shipment_scheduled, days_for_shipping_real
- **Aggregation** Full pairwise order population
- **N** 62897
- **Objective** Show dense and sparse regions without sampling individual observations.
- **Observation** Pearson r = 0.5138.
- **Interpretation** Values above equal duration indicate a schedule overrun.
- **Limitations** Color is log-scaled; association does not establish causation.
- **Module** src.visualization

## Figure 16. Sales versus profit

- **File** figure_16.png
- **Chart type** Hexbin
- **Variables** sales, profit
- **Aggregation** Full pairwise order population
- **N** 65752
- **Objective** Show dense and sparse regions without sampling individual observations.
- **Observation** Pearson r = 0.1982.
- **Interpretation** Density highlights whether larger orders also exhibit wider profit dispersion.
- **Limitations** Color is log-scaled; association does not establish causation.
- **Module** src.visualization

## Figure 17. Discount versus profit

- **File** figure_17.png
- **Chart type** Hexbin
- **Variables** discount, profit
- **Aggregation** Full pairwise order population
- **N** 65752
- **Objective** Show dense and sparse regions without sampling individual observations.
- **Observation** Pearson r = 0.1392.
- **Interpretation** Use the relationship to frame a controlled discount review.
- **Limitations** Color is log-scaled; association does not establish causation.
- **Module** src.visualization

## Figure 18. Recorded sales by product category

- **File** figure_18.png
- **Chart type** Horizontal bar
- **Variables** category_name, sales
- **Aggregation** order lines, ranked groups
- **N** 161385
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Fishing leads the displayed comparison at 6,929,653.69.
- **Interpretation** Contributions come from line-level amounts and categories need not be exclusive at order level.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 19. Recorded profit by product category

- **File** figure_19.png
- **Chart type** Horizontal bar
- **Variables** category_name, profit
- **Aggregation** order lines, ranked groups
- **N** 161277
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Fishing leads the displayed comparison at 756,220.77.
- **Interpretation** Contributions come from line-level amounts and categories need not be exclusive at order level.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 20. Profit margin by customer segment

- **File** figure_20.png
- **Chart type** Horizontal bar
- **Variables** customer_segment, margin
- **Aggregation** orders, ranked groups
- **N** 65752
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Consumer leads the displayed comparison at 0.11.
- **Interpretation** Compare aggregate margins with segment mix and sales exposure.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 21. Loss-making orders by segment

- **File** figure_21.png
- **Chart type** Horizontal bar
- **Variables** customer_segment, loss_rate
- **Aggregation** orders, ranked groups
- **N** 65752
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Corporate leads the displayed comparison at 0.21.
- **Interpretation** Loss frequency complements aggregate profit margin.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 22. Monthly order volume

- **File** figure_22.png
- **Chart type** Line
- **Variables** Order month, orders
- **Aggregation** Distinct orders by calendar month
- **N** 65752
- **Objective** Inspect evolution and identify periods requiring follow-up.
- **Observation** The maximum plotted value is 2,124.00 in 2017-12.
- **Interpretation** Compare month-to-month patterns with changes in order mix and eligible volume.
- **Limitations** Open markers identify first and last observed months. Boundary months may have incomplete coverage.
- **Module** src.visualization

## Figure 23. Monthly recorded sales

- **File** figure_23.png
- **Chart type** Line
- **Variables** Order month, sales
- **Aggregation** Distinct orders by calendar month
- **N** 65752
- **Objective** Inspect evolution and identify periods requiring follow-up.
- **Observation** The maximum plotted value is 1,143,775.11 in 2017-09.
- **Interpretation** Compare month-to-month patterns with changes in order mix and eligible volume.
- **Limitations** Open markers identify first and last observed months. Boundary months may have incomplete coverage.
- **Module** src.visualization

## Figure 24. Monthly recorded profitability

- **File** figure_24.png
- **Chart type** Line
- **Variables** Order month, profit
- **Aggregation** Distinct orders by calendar month
- **N** 65752
- **Objective** Inspect evolution and identify periods requiring follow-up.
- **Observation** The maximum plotted value is 131,501.16 in 2017-08.
- **Interpretation** Compare month-to-month patterns with changes in order mix and eligible volume.
- **Limitations** Open markers identify first and last observed months. Boundary months may have incomplete coverage.
- **Module** src.visualization

## Figure 25. Monthly late-delivery status rate

- **File** figure_25.png
- **Chart type** Line
- **Variables** Order month, late_rate
- **Aggregation** Distinct orders by calendar month
- **N** 65752
- **Objective** Inspect evolution and identify periods requiring follow-up.
- **Observation** The maximum plotted value is 59.86% in 2016-06.
- **Interpretation** Compare month-to-month patterns with changes in order mix and eligible volume.
- **Limitations** Open markers identify first and last observed months. Boundary months may have incomplete coverage.
- **Module** src.visualization

## Figure 26. Orders by day of week

- **File** figure_26.png
- **Chart type** Horizontal bar
- **Variables** weekday, orders
- **Aggregation** orders, ranked groups
- **N** 65752
- **Objective** Compare category magnitudes on a common scale.
- **Observation** Saturday leads the displayed comparison at 9,430.00.
- **Interpretation** The observed weekday distribution may inform staffing questions, subject to time-zone limitations.
- **Limitations** Up to 12 groups shown.
- **Module** src.visualization

## Figure 27. Order-volume calendar

- **File** figure_27.png
- **Chart type** Heatmap
- **Variables** Order year, order month, count
- **Aggregation** Matrix of grouped results
- **N** 65752
- **Objective** Compare patterns across both axes.
- **Observation** The figure displays 37 observed cells.
- **Interpretation** Calendar structure helps identify volume peaks; January 2018 is a boundary period.
- **Limitations** Blank cells are unavailable or below the stated sample threshold.
- **Module** src.visualization

## Figure 28. Order-level numerical correlations

- **File** figure_28.png
- **Chart type** Heatmap
- **Variables** Order sales, profit, discount, delay and line count
- **Aggregation** Matrix of grouped results
- **N** 65752
- **Objective** Compare patterns across both axes.
- **Observation** The order sales–profit coefficient is 0.1982.
- **Interpretation** Compare linear associations without identifier fields.
- **Limitations** Blank cells are unavailable or below the stated sample threshold.
- **Module** src.visualization

## Figure 29. Shipping mode utilization across markets

- **File** figure_29.png
- **Chart type** Heatmap
- **Variables** Market, shipping mode, distinct orders
- **Aggregation** Matrix of grouped results
- **N** 65752
- **Objective** Compare patterns across both axes.
- **Observation** The figure displays 20 observed cells.
- **Interpretation** Mode mix can confound direct markets comparisons.
- **Limitations** Blank cells are unavailable or below the stated sample threshold.
- **Module** src.visualization

## Figure 30. Late rates by market and mode

- **File** figure_30.png
- **Chart type** Heatmap
- **Variables** Market, mode, eligible order late rate
- **Aggregation** Matrix of grouped results
- **N** 62897
- **Objective** Compare patterns across both axes.
- **Observation** The figure displays 20 observed cells.
- **Interpretation** Compare segments only where n≥30.
- **Limitations** Blank cells are unavailable or below the stated sample threshold.
- **Module** src.visualization

## Figure 31. Regional sales and profit

- **File** figure_31.png
- **Chart type** Paired bars
- **Variables** Region, sales and profit
- **Aggregation** Top regions by sales
- **N** 54811
- **Objective** Reveal differences in commercial scale and recorded profit.
- **Observation** Western Europe has recorded sales of 5,894,380.77 and profit of 625,446.08.
- **Interpretation** Review absolute contribution alongside margin.
- **Limitations** Region aggregates omit conflicting order assignments.
- **Module** src.visualization

## Figure 32. Operational volume versus delivery risk

- **File** figure_32.png
- **Chart type** Grouped scatter
- **Variables** Eligible volume, late rate and mode
- **Aggregation** Market–mode cells with sufficient coverage
- **N** 62897
- **Objective** Identify combinations of high late rate and meaningful exposure.
- **Observation** Africa / First Class has the highest displayed rate at 100.00% (536 eligible).
- **Interpretation** High exposure and high rates can anchor a targeted review.
- **Limitations** Cells below 30 eligible orders are omitted; each point is a segment.
- **Module** src.visualization
