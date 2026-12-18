# CSV-only report page specifications

The report uses only `impactflow_trending` from
`data/impactflow-trending.csv`. It does not include programme, beneficiary,
financial or quality data.

## National Context

Use `year_date` for the date axis and `indicator_name` for the legend.

KPI cards:

- Population
- Unemployment
- GDP per capita

Visuals:

- Population trend (line chart).
- Unemployment trend (line chart).
- GDP per capita trend (line chart).
- Indicator comparison table with `year`, `indicator_name`, `value` and `unit`.

Slicers: year and indicator.

Do not combine values across indicators without filtering by `indicator_code`.
The 2025 observations are World Bank estimates and should not be presented as
final survey results.

## Visual design

Use deep charcoal backgrounds, restrained purple accents, clear titles, consistent spacing and accessible contrast. Avoid decorative charts and excessive colour.
