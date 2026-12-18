# ImpactFlow semantic model

## Model design

The Power BI model is deliberately CSV-only. It has one import table,
`impactflow_trending`, loaded from `data/impactflow-trending.csv`. It does not
connect to PostgreSQL or any other database.

`ImpactFlow.SemanticModel/definition/` contains the runnable TMDL source used
by the `ImpactFlow.pbip` project. `build_model.py` regenerates the repository's
source `model.bim`, which can be converted to TMDL with pbi-tools.

### Table grain

`impactflow_trending` has one row per country, indicator and year. The
`value` column contains the measure value, while `unit` identifies whether the
value is people, percent or current US dollars. Use `indicator_code` to filter
the three indicators and do not combine their values without indicator filters.

The model adds `year_date` from the CSV `year` column for date-axis visuals.
`source_url` is hidden because it is provenance metadata rather than a report
field.

## Measures

- `Population`: maximum value where `indicator_code` is `SP.POP.TOTL`.
- `Unemployment`: maximum value where `indicator_code` is `SL.UEM.TOTL.ZS`.
- `GDP per capita`: maximum value where `indicator_code` is `NY.GDP.PCAP.CD`.

The model uses the `CsvPath` expression, which defaults to
`data/impactflow-trending.csv`. Change it only in the local Power BI model
when the approved CSV is stored elsewhere.

## Field formatting

- Date fields: `dd MMM yyyy`.
- GDP per capita: US dollars, with two decimals.
- Percentages: three decimals.
- Counts: whole numbers.
- Hide source URLs and other provenance fields not intended for report users.
