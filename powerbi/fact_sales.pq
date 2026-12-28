let
    Raw = Csv.Document(File.Contents("C:\RetailVision\data\export\fact_sales.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"line_id", Int64.Type}, {"invoice", type text}, {"sku", type text}, {"customer", Int64.Type}, {"country_id", Int64.Type}, {"day", type date}, {"hour", Int64.Type}, {"qty", Int64.Type}, {"price", type number}, {"kind", type text}}, "en-US")
,
    Keyed = Table.AddColumn(Typed, "sku_key", each Binary.ToText(Text.ToBinary([sku]),BinaryEncoding.Hex), type text)
in Keyed