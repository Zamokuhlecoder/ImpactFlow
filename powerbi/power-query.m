// Power Query source for the CSV-only ImpactFlow Power BI model.

shared CsvPath = "data/impactflow-trending.csv"
    meta [
        IsParameterQuery=true,
        Type="Text",
        IsParameterQueryRequired=true
    ];

shared ImpactFlowTrending =
    let
        Source = Csv.Document(
            File.Contents(CsvPath),
            [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]
        ),
        PromotedHeaders = Table.PromoteHeaders(
            Source,
            [PromoteAllScalars=true]
        ),
        ChangedType = Table.TransformColumnTypes(
            PromotedHeaders,
            {
                {"year", Int64.Type},
                {"country", type text},
                {"country_iso3", type text},
                {"indicator_code", type text},
                {"indicator_name", type text},
                {"value", type number},
                {"unit", type text},
                {"source", type text},
                {"source_url", type text},
                {"retrieved_at", type datetime}
            }
        ),
        AddedYearDate = Table.AddColumn(
            ChangedType,
            "year_date",
            each #date([year], 12, 31),
            type date
        )
    in
        AddedYearDate;
