"use client";
import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  ChartNoAxesCombined,
  Package,
  Users,
  Globe2,
  Layers3,
  Undo2,
  ShieldCheck,
  Files,
  PanelLeft,
  Sun,
  Moon,
  CalendarDays,
  ChevronDown,
  RotateCcw,
  ArrowDownRight,
  ArrowUpRight,
  ShoppingBag,
  Wallet,
  ReceiptText,
  PoundSterling,
  Database,
  ChevronRight,
  ArrowRight,
  X,
} from "lucide-react";
import { Button } from "../components/ui/button";
import {
  Chart,
  World,
  Panel,
  line,
  colors,
  money,
  dateLabel,
  compact,
  type Row,
} from "./charts";
import { Details } from "./details";

const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const pages = [
  "Overview",
  "Sales",
  "Products",
  "Customers",
  "Geography",
  "Retention",
  "Cancellations",
  "Quality",
  "Reports",
];
const titles = [
  "Executive overview",
  "Sales analytics",
  "Products",
  "Customers",
  "Geography",
  "Retention",
  "Cancellations",
  "Data quality",
  "Reports",
];
const icons = [
  LayoutDashboard,
  ChartNoAxesCombined,
  Package,
  Users,
  Globe2,
  Layers3,
  Undo2,
  ShieldCheck,
  Files,
];
const metrics: Record<string, [string, typeof Wallet, boolean]> = {
  revenue: ["Net revenue", PoundSterling, true],
  orders: ["Orders", ShoppingBag, false],
  customers: ["Customers", Users, false],
  basket: ["Avg. order value", Wallet, true],
  gross: ["Gross sales", ReceiptText, true],
  credits: ["Credits", Undo2, true],
  rate: ["Credit rate", ChartNoAxesCombined, false],
  units: ["Units sold", Package, false],
  cancellations: ["Cancelled invoices", Files, false],
};
const iso = (d: Date) => d.toISOString().slice(0, 10);
function preset(finish: string, n: number) {
  const d = new Date(finish);
  d.setUTCDate(0);
  const end = iso(d);
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() - n + 1);
  return { start: iso(d), end };
}
function label(s: string) {
  return dateLabel(s) + " " + s.slice(0, 4);
}
function show(key: string, n: number) {
  return n == null
    ? "—"
    : metrics[key][2]
      ? money(n)
      : n.toLocaleString("en-GB") + (key === "rate" ? "%" : "");
}
export default function Home() {
  const [page, go] = useState(0),
    [dark, theme] = useState(true),
    [small, collapse] = useState(false),
    [mobile, menu] = useState(false);
  const [meta, init] = useState<Row>(),
    [dates, period] = useState({ start: "", end: "" }),
    [country, market] = useState(""),
    [sku, item] = useState(""),
    [edit, setEdit] = useState(false);
  const [data, load] = useState<Row>(),
    [error, fail] = useState(""),
    [metric, select] = useState("revenue"),
    [compare, toggle] = useState(true);
  const params = new URLSearchParams({ ...dates, country, sku }).toString();
  useEffect(() => {
    theme(localStorage.theme !== "light");
    const sync = () => {
      go(Math.max(0, pages.indexOf(location.hash.slice(1))));
      menu(false);
      select("revenue");
      setEdit(false);
      window.scrollTo(0, 0);
    };
    sync();
    window.addEventListener("hashchange", sync);
    fetch(api + "/meta")
      .then((r) => r.json())
      .then((m) => {
        init(m);
        period(preset(m.finish, 3));
      })
      .catch(() => fail("Warehouse unavailable. Check the API and reload."));
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  useEffect(() => {
    if (!dates.start) return;
    const ctrl = new AbortController();
    load(undefined);
    fail("");
    fetch(api + "/dashboard?page=" + pages[page] + "&" + params, {
      signal: ctrl.signal,
    })
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(load)
      .catch(() => {
        if (!ctrl.signal.aborted)
          fail("Could not load this period. Check the API or reset filters.");
      });
    return () => ctrl.abort();
  }, [page, params, dates.start]);
  const keys =
    page === 1
      ? ["gross", "revenue", "orders", "basket"]
      : page === 6
        ? ["credits", "rate", "cancellations", "gross"]
        : page === 2
          ? ["units", "gross", "credits", "revenue"]
          : ["revenue", "orders", "customers", "basket"];
  const prev = data?.previous && compare;
  const t = data?.tables;
  function reset() {
    if (meta) period(preset(meta.finish, 3));
    market("");
    item("");
    setEdit(false);
    toggle(true);
  }
  function pickSku(s: string) {
    item(s);
    location.hash = "Products";
  }
  function pickMarket(s: string) {
    market(s);
    location.hash = "Geography";
  }
  const buckets = (data?.trend || []) as Row[];
  const prior = (data?.prior || []) as Row[];
  const span = dates.start
    ? Math.ceil(
        ((Date.parse(dates.end) - Date.parse(dates.start)) / 86400000 + 1) / 31,
      )
    : 1;
  function bin(s: string) {
    return Math.floor(
      (Date.parse(s) - Date.parse(dates.start)) / 86400000 / span,
    );
  }
  const count = dates.start ? Math.floor(bin(dates.end)) + 1 : 0;
  const days = Array.from({ length: count }, (_, i) =>
    iso(new Date(Date.parse(dates.start) + i * span * 86400000)),
  );
  const offset =
    (Date.parse(dates.end) - Date.parse(dates.start)) / 86400000 + 1;
  function values(arr: Row[], k: string, shift = 0) {
    const byDate = new Map(
      arr.map((row) => [
        bin(iso(new Date(Date.parse(row.bucket) + shift * 86400000))),
        row[k],
      ]),
    );
    return days.map(
      (_, i) => byDate.get(i) ?? (k === "basket" || k === "rate" ? null : 0),
    );
  }
  return (
    <div
      className={
        (dark ? "dark " : "light ") +
        (small ? "small " : "") +
        (mobile ? "open " : "") +
        "shell"
      }
    >
      {mobile && (
        <button
          className="shade"
          aria-label="Close menu"
          onClick={() => menu(false)}
        />
      )}
      <aside>
        <div className="brand">
          <img alt="" src="/logo.svg" width="36" />
          <strong>RetailVision</strong>
        </div>
        <nav>
          {pages.map((p, i) => {
            const Icon = icons[i];
            return (
              <div key={p}>
                {[0, 1, 7].includes(i) && (
                  <small>
                    {i === 0
                      ? "Workspace"
                      : i === 1
                        ? "Analytics"
                        : "Management"}
                  </small>
                )}
                <a
                  href={"#" + p}
                  title={titles[i]}
                  onClick={() => menu(false)}
                  className={i === page ? "active" : ""}
                >
                  <Icon />
                  <span>{i === 7 ? titles[i] : p}</span>
                </a>
              </div>
            );
          })}
        </nav>
        <div className="source">
          <Database />
          <span>
            UCI Online Retail<em>PostgreSQL · GBP</em>
          </span>
        </div>
        <div className="profile">
          <b>AB</b>
          <span>
            Aymane Bouchbih<em>Data Analyst</em>
          </span>
        </div>
      </aside>
      <main>
        <div className="bar">
          <Button
            aria-label="Toggle navigation"
            variant="ghost"
            onClick={() =>
              innerWidth <= 900 ? menu(!mobile) : collapse(!small)
            }
          >
            <PanelLeft />
          </Button>
          <i />
          Workspace <ChevronRight />
          <strong>{pages[page]}</strong>
          <div className="grow" />
          {data && (
            <div className="status">
              <u />
              Connected
            </div>
          )}
          <Button
            variant="ghost"
            aria-label="Switch theme"
            onClick={() => {
              localStorage.theme = dark ? "light" : "dark";
              theme(!dark);
            }}
          >
            {dark ? <Sun /> : <Moon />}
          </Button>
        </div>
        <article>
          <div className="heading">
            <h1>{titles[page]}</h1>
            {meta && (
              <div className="filters">
                <div className="select">
                  <Globe2 />
                  <select
                    aria-label="Market"
                    value={country}
                    onChange={(e) => market(e.target.value)}
                  >
                    <option value="">All markets</option>
                    {meta.markets.map((m: string) => (
                      <option key={m}>{m}</option>
                    ))}
                  </select>
                  <ChevronDown />
                </div>
                <Button variant="outline" onClick={() => setEdit(!edit)}>
                  <CalendarDays />
                  {label(dates.start)} – {label(dates.end)}
                  <ChevronDown />
                </Button>
                <Button
                  variant="outline"
                  aria-label="Reset filters"
                  onClick={reset}
                >
                  <RotateCcw />
                </Button>
                {edit && (
                  <form
                    className="popover"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      const start = String(f.get("start")),
                        end = String(f.get("end"));
                      if (start <= end) {
                        period({ start, end });
                        setEdit(false);
                      } else fail("Start must precede end");
                    }}
                  >
                    <strong>Reporting period</strong>
                    {["start", "end"].map((k) => (
                      <label key={k}>
                        {k}
                        <input
                          type="date"
                          required
                          name={k}
                          min={meta.start}
                          max={meta.finish}
                          defaultValue={k === "start" ? dates.start : dates.end}
                        />
                      </label>
                    ))}
                    <div className="flex gap-2">
                      {[1, 3, 6, 12].map((n) => (
                        <Button
                          type="button"
                          variant="outline"
                          key={n}
                          onClick={() => {
                            period(preset(meta.finish, n));
                            setEdit(false);
                          }}
                        >
                          {n}M
                        </Button>
                      ))}
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => {
                          period({ start: meta.start, end: meta.finish });
                          setEdit(false);
                        }}
                      >
                        All
                      </Button>
                    </div>
                    <label>
                      Compare previous period
                      <input
                        type="checkbox"
                        checked={compare}
                        onChange={(e) => toggle(e.target.checked)}
                      />
                    </label>
                    <Button>Apply dates</Button>
                  </form>
                )}
              </div>
            )}
          </div>
          {sku && (
            <Button variant="outline" onClick={() => item("")}>
              SKU {sku}
              <X />
            </Button>
          )}
          {error ? (
            <p role="alert">{error}</p>
          ) : !data ? (
            <div className="skeleton">
              {keys.map((k) => (
                <section key={k} />
              ))}
              <section />
            </div>
          ) : data.current.revenue == null && page !== 7 ? (
            <section>
              No transactions for these filters.{" "}
              <Button onClick={reset}>Reset filters</Button>
            </section>
          ) : (
            <motion.div
              key={page + params}
              initial={{ opacity: 0, y: 5 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.22 }}
            >
              {data.partial && (
                <p>
                  Partial final day · {label(meta!.finish)}. Comparison
                  unavailable.
                </p>
              )}
              {page !== 7 && (
                <div className="cards">
                  {keys.map((k, i) => {
                    const [title, Icon] = metrics[k],
                      old = prev && data.previous[k],
                      v = data.current[k],
                      diff =
                        old && v != null
                          ? ((v - old) / Math.abs(old)) * 100
                          : null;
                    return (
                      <button
                        className="kpi"
                        key={k}
                        disabled={page > 1}
                        onClick={() => select(k)}
                        title={
                          old ? "Previous period · " + show(k, old) : title
                        }
                      >
                        <div>
                          <b
                            style={{
                              background: colors[i] + "20",
                              color: colors[i],
                            }}
                          >
                            <Icon />
                          </b>
                          {title}
                        </div>
                        <strong>{show(k, v)}</strong>
                        <Chart
                          mini
                          options={{
                            grid: {
                              left: 1,
                              right: 1,
                              top: 3,
                              bottom: 0,
                              containLabel: false,
                            },
                            tooltip: { show: false },
                            xAxis: {
                              type: "category",
                              show: false,
                              boundaryGap: false,
                              data: days,
                            },
                            yAxis: { show: false, type: "value", scale: true },
                            series: [
                              {
                                ...line(k, values(buckets, k), colors[i]),
                                silent: true,
                                lineStyle: { width: 1.75 },
                              },
                            ],
                          }}
                        />
                        <footer>
                          {diff != null ? (
                            <>
                              <b
                                className={
                                  diff < 0 !==
                                  ["rate", "credits", "cancellations"].includes(
                                    k,
                                  )
                                    ? "down"
                                    : "up"
                                }
                              >
                                {diff < 0 ? (
                                  <ArrowDownRight />
                                ) : (
                                  <ArrowUpRight />
                                )}
                                {Math.abs(diff).toFixed(1)}%
                              </b>{" "}
                              vs previous
                            </>
                          ) : (
                            "No comparison"
                          )}
                        </footer>
                      </button>
                    );
                  })}
                </div>
              )}
              <div className="gridMain">
                {page < 2 && (
                  <Panel
                    name={metrics[metric][0] + " trend"}
                    className={page === 1 ? "wide" : ""}
                    tools={
                      <select
                        value={metric}
                        aria-label="Trend metric"
                        onChange={(e) => select(e.target.value)}
                      >
                        {keys.map((k) => (
                          <option value={k} key={k}>
                            {metrics[k][0]}
                          </option>
                        ))}
                      </select>
                    }
                  >
                    <div className="legend">
                      <span />
                      Current period{" "}
                      {prev && (
                        <>
                          <span />
                          Previous period
                        </>
                      )}
                      <em>{span === 1 ? "Daily" : span + "-day intervals"}</em>
                    </div>
                    <Chart
                      click={(p) => {
                        const d = days[p.dataIndex];
                        if (d)
                          period({
                            start: d,
                            end: [
                              dates.end,
                              iso(
                                new Date(Date.parse(d) + (span - 1) * 86400000),
                              ),
                            ].sort()[0],
                          });
                      }}
                      options={{
                        tooltip: {
                          trigger: "axis",
                          confine: true,
                          valueFormatter: (v: any) => show(metric, v),
                        },
                        xAxis: {
                          type: "category",
                          boundaryGap: false,
                          data: days.map(dateLabel),
                          axisLabel: {
                            hideOverlap: true,
                            interval: Math.floor(count / 7),
                          },
                        },
                        yAxis: {
                          type: "value",
                          axisLabel: {
                            formatter: (v: number) =>
                              (metrics[metric][2] ? "£" : "") + compact(v),
                          },
                        },
                        series: [
                          line("Current", values(buckets, metric), colors[0]),
                          ...(prev
                            ? [
                                line(
                                  "Previous",
                                  values(prior, metric, offset),
                                  "#8793b0",
                                  true,
                                ),
                              ]
                            : []),
                        ],
                      }}
                    />
                  </Panel>
                )}
                {(page === 0 || page === 4) && t[6] && (
                  <Panel
                    name="Revenue by market"
                    className={page === 4 ? "wide atlas" : "atlas"}
                    tools={
                      page === 0 ? (
                        <a href="#Geography">
                          View all <ArrowRight />
                        </a>
                      ) : null
                    }
                  >
                    <World rows={t[6]} pick={pickMarket} />
                    {t[6].slice(0, 3).map((r: Row, i: number) => (
                      <button
                        key={r.country}
                        onClick={() => pickMarket(r.country)}
                        className="market"
                      >
                        <b
                          style={{
                            background: ["#7664f9", "#9686ff", "#ab9dfd"][i],
                          }}
                        />
                        {r.country}
                        <span>{money(r.revenue)}</span>
                      </button>
                    ))}
                  </Panel>
                )}
                {page === 0 && t[5] && (
                  <Panel
                    name="Top products"
                    tools={
                      <a href="#Products">
                        View all <ArrowRight />
                      </a>
                    }
                  >
                    {t[5].map((r: Row, i: number) => (
                      <button
                        className="product"
                        key={r.sku}
                        onClick={() => pickSku(r.sku)}
                      >
                        <em>0{i + 1}</em>
                        <span>{r.product.toLowerCase()}</span>
                        <div>
                          <b
                            style={{
                              width: (100 * r.gross) / t[5][0].gross + "%",
                            }}
                          />
                        </div>
                        {money(r.gross)}
                      </button>
                    ))}
                    <p>Ranked by gross sales · GBP</p>
                  </Panel>
                )}
                <Details
                  page={page}
                  tables={t}
                  data={data}
                  pickMarket={pickMarket}
                  pickSku={pickSku}
                  url={api + "/export/"}
                  params={params}
                />
              </div>
            </motion.div>
          )}
          <footer className="foot">
            UCI Online Retail · Historical data · GBP{" "}
            {meta &&
              " · " +
                label(meta.start) +
                " – " +
                label(meta.finish) +
                " (partial)"}
          </footer>
        </article>
      </main>
    </div>
  );
}

