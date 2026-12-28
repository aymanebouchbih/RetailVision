let
    Raw = Csv.Document(File.Contents("C:\RetailVision\data\export\dim_country.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"country_id", Int64.Type}, {"country", type text}}, "en-US")
in Typed