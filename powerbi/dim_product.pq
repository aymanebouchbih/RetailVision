let
    Raw = Csv.Document(File.Contents("C:\RetailVision\data\export\dim_product.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Raw, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, {{"sku", type text}, {"product", type text}}, "en-US")
,
    Keyed = Table.AddColumn(Typed, "sku_key", each Binary.ToText(Text.ToBinary([sku]),BinaryEncoding.Hex), type text)
in Keyed