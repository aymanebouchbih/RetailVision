(TableName as text) as table =>
let
    DB = PostgreSQL.Database("127.0.0.1:55432", "retail", [CreateNavigationProperties=false]),
    Source = DB{[Schema="analytics", Item=TableName]}[Data]
in Source
