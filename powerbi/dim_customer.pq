let
    Raw = Csv.Document(File.Contents("C:\RetailVision\data\export\dim_customer.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"customer", Int64.Type}, {"first_order", type date}}, "en-US")
in Typed