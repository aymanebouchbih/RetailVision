import { useState } from "react";
import { Chart, line, colors, Panel, money, type Row } from "./charts";
import { Button } from "../components/ui/button";
import {
  Download,
  Search,
  ChevronLeft,
  ChevronRight,
  Sparkles,
} from "lucide-react";
export function Table({
  rows,
  title,
  pick,
}: {
  rows: Row[];
  title: string;
  pick?: (r: Row) => void;
}) {
  const [query, search] = useState(""),
    [pos, set] = useState(0);
  const filtered = rows.filter((r) =>
    Object.values(r).join(" ").toLowerCase().includes(query.toLowerCase()),
  );
  const cols = Object.keys(rows[0] || {});
  return (
    <Panel
      name={title}
      className="wide"
      tools={
        <label className="search">
          <Search />
          <input
            aria-label={"Search " + title}
            placeholder="Search…"
            value={query}
            onChange={(e) => {
              search(e.target.value);
              set(0);
            }}
          />
        </label>
      }
    >
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {cols.map((c) => (
                <th key={c}>{c.replaceAll("_", " ")}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filtered.slice(pos, pos + 10).map((r, i) => (
              <tr
                key={i}
                onClick={() => pick?.(r)}
                style={{ cursor: pick ? "pointer" : "auto" }}
              >
                {cols.map((c) => (
                  <td key={c}>
                    {r[c] == null
                      ? "—"
                      : typeof r[c] === "number"
                        ? r[c].toLocaleString("en-GB", {
                            maximumFractionDigits: 4,
                          })
                        : r[c]}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <footer className="pager">
        {filtered.length ? pos + 1 : 0}–{Math.min(filtered.length, pos + 10)} of{" "}
        {filtered.length}
        <Button
          aria-label="Previous page"
          disabled={!pos}
          variant="ghost"
          onClick={() => set(pos - 10)}
        >
          <ChevronLeft />
        </Button>
        <Button
          aria-label="Next page"
          variant="ghost"
          disabled={pos + 10 >= filtered.length}
          onClick={() => set(pos + 10)}
        >
          <ChevronRight />
        </Button>
      </footer>
    </Panel>
  );
}
function Heat({ rows, cohort }: { rows: Row[]; cohort: boolean }) {
  const ys: string[] = cohort
    ? Array.from(new Set(rows.map((r) => r.cohort.slice(0, 7))))
    : ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const points = rows
    .map((r) =>
      cohort
        ? [
            (new Date(r.month).getTime() - new Date(r.cohort).getTime()) /
              2629800000,
            ys.indexOf(r.cohort.slice(0, 7)),
            r.retention,
          ]
        : [r.hour, r.weekday - 1, r.orders],
    )
    .map(([x, y, v]) => [Math.round(x), y, v]);
  return (
    <Panel
      name={cohort ? "Monthly retention · %" : "Orders by weekday & hour"}
      className="wide"
    >
      <Chart
        options={{
          tooltip: {
            trigger: "item",
            formatter: (p: any) =>
              !p.value
                ? ""
                : ys[p.value[1]] +
                  " · " +
                  (cohort ? "M+" : "") +
                  p.value[0] +
                  (cohort ? "" : ":00") +
                  " · " +
                  p.value[2] +
                  (cohort ? "%" : " orders"),
          },
          xAxis: {
            type: "category",
            data: Array.from(
              {
                length: cohort
                  ? Math.max(0, ...points.map((p) => p[0])) + 1
                  : 24,
              },
              (_, i) => (cohort ? "M+" : "") + i,
            ),
          },
          yAxis: { type: "category", inverse: true, data: ys },
          visualMap: {
            show: false,
            min: 0,
            max: cohort ? 100 : Math.max(1, ...points.map((p) => p[2])),
            inRange: { color: ["#8785ce20", "#9385ff", "#5043df"] },
          },
          series: [
            {
              type: "heatmap",
              data: points,
              itemStyle: {
                borderWidth: 2,
                borderColor: "#8083ae33",
                borderRadius: 4,
              },
            },
          ],
        }}
      />
    </Panel>
  );
}
function Timeline({
  title,
  rows,
  keys,
}: {
  title: string;
  rows: Row[];
  keys: string[];
}) {
  return (
    <Panel name={title} className="wide">
      <Chart
        options={{
          legend: { top: 0, textStyle: { color: "#8894ac" } },
          grid: { top: 42, left: 10, right: 12, bottom: 4, containLabel: true },
          xAxis: {
            type: "category",
            data: rows.map((r) => r.day || r.month.slice(0, 7)),
          },
          yAxis: { type: "value" },
          series: keys.map((k, i) =>
            line(
              k,
              rows.map((r) => r[k]),
              colors[i],
            ),
          ),
        }}
      />
    </Panel>
  );
}
export function Details({
  page,
  tables: t,
  data,
  pickMarket,
  pickSku,
  url,
  params,
}: {
  page: number;
  tables: Record<string, Row[]>;
  data: Row;
  pickMarket: (s: string) => void;
  pickSku: (s: string) => void;
  url: string;
  params: string;
}) {
  const c = data.current;
  const product = (r: Row) => pickSku(r.sku);
  if (page === 1 && t[3])
    return (
      <>
        <Timeline
          title="Running sales · GBP"
          rows={t[3]}
          keys={["cumulative"]}
        />
        <Timeline
          title="Seven trading days · GBP"
          rows={t[3]}
          keys={["net", "moving_avg", "gross"]}
        />
        <Heat rows={t[4]} cohort={false} />
      </>
    );
  if (page === 2 && t[5])
    return (
      <>
        <Panel name="Pareto · cumulative gross sales (%)" className="wide">
          <p>
            {t[5].findIndex((r) => r.pareto_pct >= 80) + 1} of {t[5].length}{" "}
            products reach 80% of gross sales.
          </p>
          <Chart
            click={(p) => product(t[5][p.dataIndex])}
            options={{
              xAxis: {
                type: "category",
                data: t[5].map((r) => r.sku),
                name: "",
              },
              yAxis: { type: "value", max: 100 },
              series: [
                {
                  ...line(
                    "Share %",
                    t[5].map((r) => r.pareto_pct),
                    colors[0],
                  ),
                  markLine: {
                    symbol: "none",
                    label: { show: false },
                    data: [{ yAxis: 80 }],
                  },
                },
              ],
            }}
          />
        </Panel>
        <Table title="Product ranking" rows={t[5]} pick={product} />
      </>
    );
  if (page === 3 && t[7]) {
    const groups: Record<string, number> = {};
    t[7].forEach((r) => (groups[r.segment] = (groups[r.segment] || 0) + 1));
    return (
      <>
        <Panel name="RFM segments">
          <Chart
            options={{
              legend: { bottom: 0, textStyle: { color: "#8995aa" } },
              tooltip: { trigger: "item" },
              series: [
                {
                  type: "pie",
                  radius: ["47%", "71%"],
                  center: ["50%", "42%"],
                  label: { show: false },
                  data: Object.entries(groups).map(([name, value]) => ({
                    name,
                    value,
                  })),
                },
              ],
            }}
          />
        </Panel>
        <Panel name="Repeat purchase">
          <h1>{t[13][0].repeat_pct ?? "—"}%</h1>
          <p>
            {t[13][0].repeaters} identified customers bought more than once.
          </p>
          {Object.entries(groups).map(([k, n]) => (
            <div className="market" key={k}>
              {k}
              <span>{n}</span>
            </div>
          ))}
        </Panel>
        <Timeline
          title="Customer acquisition"
          rows={t[8]}
          keys={["acquired", "returning"]}
        />
        <Table title="RFM scores" rows={t[7]} />
      </>
    );
  }
  if (page === 4 && t[6])
    return (
      <Table
        title="Market ranking"
        rows={t[6]}
        pick={(r) => pickMarket(r.country)}
      />
    );
  if (page === 5 && t[9])
    return (
      <>
        <Heat cohort rows={t[9]} />
        <p className="wide">
          Repeat purchase · {t[13][0].repeat_pct ?? "—"}% of identified buyers.
          Cohorts use first observed purchase month. Partial boundary months may
          understate activity.
        </p>
        <Table title="Monthly cohorts" rows={t[9]} />
        <Table title="Order lifecycle" rows={t[10]} />
      </>
    );
  if (page === 6 && t[11])
    return (
      <>
        <Timeline
          title="Credits & cancellations · GBP"
          rows={t[11]}
          keys={["credits", "cancellations"]}
        />
        <Table title="Monthly exposure" rows={t[11]} />
        <Table title="Affected products" pick={product} rows={t[12]} />
      </>
    );
  if (page === 7 && t.raw)
    return (
      <>
        <Table title="Source audit · all rows" rows={t.raw} />
        <Table title="Cleaning decisions · full file" rows={t[29]} />
        <Table title="Reconciliation · filtered" rows={t[30]} />
        <Table title="Pipeline history" rows={t.runs} />
      </>
    );
  if ((page === 0 || page === 8) && t[6] && t[5]) {
    const best = t[6][0],
      top = t[5][0];
    return (
      <>
        {page === 8 && (
          <Panel name="Download report">
            <p>Current filters · GBP</p>
            {[
              "PDF · Executive brief",
              "XLSX · Daily sales & markets",
              "CSV · Daily sales",
            ].map((s) => (
              <Button key={s} className="mt-4 w-full" variant="outline" asChild>
                <a href={url + s.split(" ")[0].toLowerCase() + "?" + params}>
                  <Download />
                  {s}
                </a>
              </Button>
            ))}
          </Panel>
        )}
        <Panel name="Business insights" className="insights">
          <div>
            <Sparkles />{" "}
            <span>
              <strong>Market leader</strong>
              {best.country} leads with {money(best.revenue)} in net sales.
              Review market concentration.
            </span>
          </div>
          <div>
            <Sparkles />
            <span>
              <strong>Sales mix</strong>
              {top.product} accounts for {top.share_pct ?? "—"}% of gross sales.
              Verify service fees before planning inventory.
            </span>
          </div>
          <div>
            <Sparkles />
            <span>
              <strong>Credit exposure</strong>
              {money(c.credits)} in credits. Review high-value reversals.
            </span>
          </div>
        </Panel>
      </>
    );
  }
  return null;
}
