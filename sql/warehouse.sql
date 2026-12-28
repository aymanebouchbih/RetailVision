CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE OR REPLACE VIEW staging.lines AS
SELECT *, CASE WHEN duplicate THEN 'duplicate' WHEN price<=0 THEN 'nonpositive price'
 WHEN qty=0 THEN 'zero quantity' ELSE 'accepted' END AS decision,
 CASE WHEN upper(left(invoice,1))='C' THEN 'cancellation' WHEN qty<0 THEN 'return' ELSE 'sale' END AS kind
FROM raw.lines;
SET LOCAL search_path=analytics,public;
CREATE TABLE IF NOT EXISTS dim_customer(customer int primary key, first_order date);
CREATE TABLE IF NOT EXISTS dim_product(sku text primary key, product text not null);
CREATE TABLE IF NOT EXISTS dim_country(country_id int primary key,country text unique not null);
CREATE TABLE IF NOT EXISTS dim_date(day date primary key, month date, weekday int, year int);
CREATE TABLE IF NOT EXISTS fact_sales(
 line_id int primary key, invoice text not null, sku text not null references dim_product,
 customer int references dim_customer, country_id int not null references dim_country,
 day date not null references dim_date, hour smallint check(hour between 0 and 23),
 qty int not null check(qty<>0),price numeric(18,6) not null check(price>0),
 kind text not null check(kind in ('sale','return','cancellation')),
 net numeric generated always as (qty*price) stored,
 check((qty>0)=(kind='sale')));
TRUNCATE fact_sales,dim_customer,dim_product,dim_country,dim_date;
CREATE TEMP TABLE accepted ON COMMIT DROP AS SELECT * FROM staging.lines WHERE decision='accepted';
INSERT INTO dim_customer SELECT customer,min(ordered_at::date) filter(where qty>0) FROM accepted WHERE customer is not null GROUP BY customer;
INSERT INTO dim_product SELECT DISTINCT ON (sku) sku,coalesce(nullif(trim(description),''),sku)
 FROM accepted ORDER BY sku,(description is null),ordered_at desc,line_id desc;
INSERT INTO dim_country SELECT row_number() over(order by country),country FROM (select distinct country from accepted) c;
INSERT INTO dim_date SELECT d::date,date_trunc('month',d),extract(isodow from d),extract(year from d)
FROM generate_series((select min(ordered_at)::date from accepted),(select max(ordered_at)::date from accepted),interval '1 day') d;
INSERT INTO fact_sales(line_id,invoice,sku,customer,country_id,day,hour,qty,price,kind)
 SELECT line_id,invoice,sku,customer,country_id,ordered_at::date,extract(hour from ordered_at),qty,price,kind
 FROM accepted JOIN dim_country USING(country);
CREATE INDEX IF NOT EXISTS time_idx ON fact_sales(day);
CREATE INDEX IF NOT EXISTS market_idx ON fact_sales(country_id,day);
CREATE INDEX IF NOT EXISTS item_idx ON fact_sales(sku);
CREATE INDEX IF NOT EXISTS buyer_idx ON fact_sales(customer);
CREATE INDEX IF NOT EXISTS order_idx ON fact_sales(invoice);
CREATE OR REPLACE VIEW sales AS
 SELECT f.*,country,product,month,weekday,year,first_order,greatest(net,0) gross,greatest(-net,0) credits
 FROM fact_sales f JOIN dim_country USING(country_id) JOIN dim_product USING(sku)
 JOIN dim_date USING(day) LEFT JOIN dim_customer USING(customer);
ANALYZE fact_sales;


