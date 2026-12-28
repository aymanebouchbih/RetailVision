let
    Raw = Csv.Document(File.Contents("C:\RetailVision\data\export\dim_date.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"day", type date}, {"month", type date}, {"weekday", Int64.Type}, {"year", Int64.Type}}, "en-US")
in Typed