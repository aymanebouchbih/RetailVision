CREATE OR REPLACE TEMP VIEW s AS SELECT * FROM analytics.sales;
-- 1. Daily net
select day,sum(net) revenue from s group by day order by day;
-- 2. Monthly growth
with m as (select month,sum(net) revenue from s group by month)
select *,round(100*(revenue/nullif(lag(revenue) over(order by month),0)-1),2) growth_pct from m order by month;
-- 3. Trading days
with d as (select day,sum(net) net,sum(gross) gross from s group by day)
select *,sum(net) over(order by day) cumulative,round(avg(net) over(order by day rows 6 preceding),2) moving_avg from d order by day;
-- 4. Order timing
select weekday,hour,count(distinct invoice) orders from s where qty>0 group by weekday,hour order by 1,2;
-- 5. Product contribution
with p as (select sku,max(product) product,sum(gross) gross,sum(net) revenue,sum(greatest(qty,0)) units,sum(credits) credits from s group by sku)
select rank() over(order by gross desc) rank,*,round(100*gross/nullif(sum(gross) over(),0),3) share_pct,round(100*sum(gross) over(order by gross desc,sku)/nullif(sum(gross) over(),0),4) pareto_pct from p order by gross desc,sku;
-- 6. Markets
select country,sum(net) revenue,count(distinct invoice) filter(where qty>0) orders,round(sum(gross)/nullif(count(distinct invoice) filter(where qty>0),0),2) basket,count(distinct customer) buyers from s group by country order by revenue desc;
-- 7. RFM
with r as (select customer,(select max(day) from s)-max(day) recency,count(distinct invoice) frequency,sum(gross) monetary from s where qty>0 and customer is not null group by customer),
scores as (select *,ntile(5) over(order by recency desc,customer) r,ntile(5) over(order by frequency,customer) f,ntile(5) over(order by monetary,customer) m from r)
select *,case when r>=4 and f>=4 and m>=4 then 'Champions' when r<=2 and f>=3 then 'At risk' when frequency>=3 then 'Loyal' when frequency=1 then 'One-time' else 'Returning' end segment from scores order by monetary desc;
-- 8. Acquisition
select month,count(distinct customer) filter(where date_trunc('month',first_order)=month) acquired,count(distinct customer) filter(where first_order<month) as "returning" from s where qty>0 group by month order by month;
-- 9. Acquisition cohorts
with a as (select distinct customer,date_trunc('month',first_order)::date cohort,month from s where qty>0 and customer is not null),
base as (select customer,cohort from a where month=cohort), sizes as (select cohort,count(*) n from base group by cohort),
grid as (select cohort,n,generate_series(cohort,(select max(month) from s),'1 month')::date as month from sizes)
select g.cohort,g.month,g.n,count(b.customer) active,round(100.0*count(b.customer)/g.n,1) retention from grid g left join a using(cohort,month) left join base b on b.customer=a.customer and b.cohort=a.cohort group by 1,2,3 order by 1,2;
-- 10. Next purchase
with o as (select distinct customer,day,invoice from s where customer is not null and qty>0)
select customer,day,invoice,lead(day) over(partition by customer order by day,invoice)-day days_to_next from o order by customer,day;
-- 11. Monthly credits
select month,sum(credits) credits,sum(credits) filter(where kind='cancellation') cancellations,round(100*sum(credits)/nullif(sum(gross),0),2) rate_pct from s group by month order by month;
-- 12. Credit exposure
select sku,max(product) product,sum(credits) credits,sum(gross) gross,round(100*sum(credits)/nullif(sum(gross),0),2) rate_pct from s group by sku having sum(credits)>0 order by credits desc;
-- 13. Repeat buyers
with o as (select customer,count(distinct invoice) n from s where customer is not null and qty>0 group by customer) select count(*) buyers,count(*) filter(where n>1) repeaters,round(100.0*count(*) filter(where n>1)/nullif(count(*),0),2) repeat_pct from o;
-- 14. Order size
select invoice,sum(qty) units,count(distinct sku) items,sum(net) basket from s where qty>0 group by invoice order by basket desc;
-- 15. Median ticket
with o as (select invoice,sum(net) v from s where qty>0 group by invoice) select percentile_cont(.5) within group(order by v) median_gbp from o;
-- 16. Best seller by market
with p as (select country,sku,sum(gross) amount from s group by 1,2) select distinct on(country) * from p order by country,amount desc,sku;
-- 17. Customer concentration
with p as (select customer,sum(net) amount from s where customer is not null group by customer) select *,cume_dist() over(order by amount) from p order by amount desc;
-- 18. Anonymous share
select month,round(100*sum(case when customer is null then gross else 0 end)/nullif(sum(gross),0),2) anonymous_pct from s group by month order by month;
-- 19. Credit types
select kind,count(*) lines,sum(net) amount from s group by kind;
-- 20. Weekday productivity
select weekday,sum(net)/count(distinct day) avg_trading_day from s group by weekday order by weekday;
-- 21. Monthly top three
with p as (select month,sku,sum(net) v from s group by 1,2),r as(select *,row_number() over(partition by month order by v desc,sku) pos from p) select * from r where pos<=3 order by month,pos;
-- 22. Price range
select sku,min(price),max(price),count(distinct price) prices from s where qty>0 group by sku order by prices desc;
-- 23. Weekly orders
select date_trunc('week',day) as week,count(distinct invoice) orders from s where qty>0 group by 1 order by 1;
-- 24. First baskets
select distinct on(customer) customer,day,invoice,sum(gross) basket from s where customer is not null and qty>0 group by customer,day,invoice order by customer,day,invoice;
-- 25. Buyer lifetime
select customer,max(day)-min(day) span_days,sum(net) net from s where customer is not null group by customer order by span_days desc;
-- 26. Country mix
select country,100*sum(gross)/nullif(sum(sum(gross)) over(),0) weight from s group by country order by weight desc;
-- 27. Calendar coverage
select d.day,count(s.line_id) lines from analytics.dim_date d left join s using(day) group by d.day order by 1;
-- 28. Co-purchases among the 20 highest grossing SKUs
with leaders as (select sku from analytics.fact_sales where qty>0 group by sku order by sum(net) desc,sku limit 20), o as materialized (select distinct invoice,sku from analytics.fact_sales join leaders using(sku) where qty>0) select a.sku as item_a,b.sku as item_b,count(*) orders from o a join o b on a.invoice=b.invoice and a.sku<b.sku group by 1,2 order by orders desc limit 20;
-- 29. Lineage audit
select decision,count(*) lines from staging.lines group by decision;
-- 30. Reconciliation
select count(*) lines,count(distinct line_id) unique_lines,sum(gross)-sum(credits)-sum(net) residual from s;


