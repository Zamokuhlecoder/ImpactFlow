// Power Query source for ImpactFlow PostgreSQL.
// Configure these parameters in Power BI Desktop. Do not store passwords here.

section ImpactFlow;

shared Server = "localhost" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true];
shared Database = "impactflow" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true];
shared Schema = "public" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true];

shared LoadTable = (tableName as text) as table =>
    let
        Source = PostgreSQL.Database(Server, Database),
        SelectedSchema = Source{[Name=Schema,Kind="Schema"]}[Data],
        SelectedTable = SelectedSchema{[Name=tableName,Kind="Table"]}[Data]
    in
        SelectedTable;

shared dim_date =
    let
        Source = LoadTable("dim_date"),
        Typed = Table.TransformColumnTypes(Source, {
            {"date_key", Int64.Type},
            {"full_date", type date},
            {"day", Int64.Type},
            {"month", Int64.Type},
            {"month_name", type text},
            {"quarter", Int64.Type},
            {"year", Int64.Type}
        })
    in
        Typed;

shared dim_programme =
    let
        Source = LoadTable("dim_programme"),
        Typed = Table.TransformColumnTypes(Source, {
            {"programme_key", Int64.Type},
            {"programme_id", type text},
            {"programme_name", type text},
            {"programme_category", type text},
            {"programme_status", type text}
        })
    in
        Typed;

shared dim_location =
    let
        Source = LoadTable("dim_location"),
        Typed = Table.TransformColumnTypes(Source, {
            {"location_key", Int64.Type},
            {"province", type text},
            {"district", type text},
            {"municipality", type text},
            {"location_name", type text}
        })
    in
        Typed;

shared dim_beneficiary =
    let
        Source = LoadTable("dim_beneficiary"),
        Typed = Table.TransformColumnTypes(Source, {
            {"beneficiary_key", Int64.Type},
            {"beneficiary_id", type text},
            {"gender", type text},
            {"age_group", type text},
            {"province", type text},
            {"registration_date", type date}
        })
    in
        Typed;

shared dim_indicator =
    let
        Source = LoadTable("dim_indicator"),
        Typed = Table.TransformColumnTypes(Source, {
            {"indicator_key", Int64.Type},
            {"indicator_id", type text},
            {"indicator_name", type text},
            {"indicator_category", type text},
            {"measurement_unit", type text},
            {"description", type text}
        })
    in
        Typed;

shared dim_organisation =
    let
        Source = LoadTable("dim_organisation"),
        Typed = Table.TransformColumnTypes(Source, {
            {"organisation_key", Int64.Type},
            {"organisation_id", type text},
            {"organisation_name", type text},
            {"organisation_type", type text}
        })
    in
        Typed;

shared fact_beneficiary_participation =
    let
        Source = LoadTable("fact_beneficiary_participation"),
        Typed = Table.TransformColumnTypes(Source, {
            {"participation_key", Int64.Type},
            {"beneficiary_key", Int64.Type},
            {"programme_key", Int64.Type},
            {"location_key", Int64.Type},
            {"date_key", Int64.Type},
            {"participation_count", Int64.Type},
            {"attendance_status", type text}
        })
    in
        Typed;

shared fact_programme_outcomes =
    let
        Source = LoadTable("fact_programme_outcomes"),
        Typed = Table.TransformColumnTypes(Source, {
            {"outcome_key", Int64.Type},
            {"programme_key", Int64.Type},
            {"location_key", Int64.Type},
            {"indicator_key", Int64.Type},
            {"date_key", Int64.Type},
            {"baseline_value", type number},
            {"target_value", type number},
            {"actual_value", type number},
            {"achievement_percentage", type number}
        })
    in
        Typed;

shared fact_expenditure =
    let
        Source = LoadTable("fact_expenditure"),
        Typed = Table.TransformColumnTypes(Source, {
            {"expenditure_key", Int64.Type},
            {"programme_key", Int64.Type},
            {"organisation_key", Int64.Type},
            {"location_key", Int64.Type},
            {"date_key", Int64.Type},
            {"budget_amount", Currency.Type},
            {"actual_expenditure", Currency.Type},
            {"remaining_budget", Currency.Type}
        })
    in
        Typed;

shared fact_assessments =
    let
        Source = LoadTable("fact_assessments"),
        Typed = Table.TransformColumnTypes(Source, {
            {"assessment_key", Int64.Type},
            {"beneficiary_key", Int64.Type},
            {"programme_key", Int64.Type},
            {"indicator_key", Int64.Type},
            {"date_key", Int64.Type},
            {"assessment_score", type number},
            {"assessment_type", type text}
        })
    in
        Typed;

shared bi_v_quality_summary = LoadTable("bi_v_quality_summary");
shared bi_v_quality_issues = LoadTable("bi_v_quality_issues");
