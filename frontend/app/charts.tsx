import { useEffect, useRef, useState } from "react";
import { Maximize2, Minimize2 } from "lucide-react";
import { Button } from "../components/ui/button";
import type { EChartsOption } from "echarts";
export type Row = Record<string, any>;
export const money = (n: number) =>
  n == null
    ? "—"
    : "£" +
      n.toLocaleString("en-GB", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
export const compact = (n: number) =>
  new Intl.NumberFormat("en-GB", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(n);
export const dateLabel = (d: string) =>
  new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
export const colors = ["#8b80ff", "#2dd4bf", "#5ba7ff", "#ee91bb", "#f7b85e"];
const aliases: Record<string, string> = {
  USA: "United States of America", RSA: "South Africa",
  EIRE: "Ireland",
  "Czech Republic": "Czechia",
};
let world: Promise<any>;
export function Panel({
  name,
  children,
  tools,
  className = "",
}: {
  name: string;
  children: React.ReactNode;
  tools?: React.ReactNode;
  className?: string;
}) {
  const [large, set] = useState(false);
  useEffect(() => {
    function close(e: KeyboardEvent) {
      if (e.key === "Escape") set(false);
    }
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);
  return (
    <section className={"panel " + className + (large ? " expanded" : "")}>
      <header>
        <h2>{name}</h2>
        {tools}
        <Button
          variant="ghost"
          aria-label={large ? "Close fullscreen" : "Fullscreen " + name}
          onClick={() => set(!large)}
        >
          {large ? <Minimize2 /> : <Maximize2 />}
        </Button>
      </header>
      {children}
    </section>
  );
}
export function Chart({
  options,
  click,
  map = false,
  mini = false,
}: {
  options: EChartsOption;
  click?: (p: any) => void;
  map?: boolean;
  mini?: boolean;
}) {
  const node = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let cleanup = () => {},
      dead = false;
    async function render() {
      const e = await import("echarts");
      if (map && !e.getMap("world")) {
        world ??= fetch("/world.json").then((r) => r.json());
        const geo = await world;
        geo.features = geo.features.filter(
          (f: Row) => f.properties.name !== "Antarctica",
        );
        e.registerMap("world", geo);
      }
      if (dead || !node.current) return;
      const el = node.current,
        chart = e.init(el, undefined, { renderer: "svg" });
      const style = getComputedStyle(el);
      const muted = style.getPropertyValue("--muted"),
        edge = style.getPropertyValue("--edge");
      chart.setOption({
        color: colors,
        animationDuration: 450,
        textStyle: { fontFamily: style.fontFamily, color: muted },
        grid: { left: 8, right: 26, top: 18, bottom: 10, containLabel: true },
        categoryAxis: {
          axisTick: { show: false },
          axisLine: { show: false },
          axisLabel: { color: muted, fontSize: 11, margin: 14 },
        },
        valueAxis: {
          splitLine: { lineStyle: { color: edge, type: "dashed" } },
          axisLabel: { color: muted, fontSize: 11, formatter: compact },
        },
        tooltip: {
          trigger: map ? "item" : "axis",
          confine: true,
          backgroundColor: style.getPropertyValue("--panel"),
          borderColor: edge,
          textStyle: { color: style.color, fontSize: 12 },
        },
        ...options,
        xAxis: options.xAxis
          ? {
              axisTick: { show: false },
              axisLine: { show: false },
              ...options.xAxis,
              axisLabel: {
                color: muted,
                fontSize: 11,
                hideOverlap: true,
                ...(options.xAxis as Row).axisLabel,
              },
            }
          : undefined,
        yAxis: options.yAxis
          ? {
              splitLine: { lineStyle: { color: edge, type: "dashed" } },
              ...options.yAxis,
              axisLabel: {
                color: muted,
                fontSize: 11,
                ...(options.yAxis as Row).axisLabel,
              },
            }
          : undefined,
      });
      if (click) chart.on("click", click);
      const obs = new ResizeObserver(() => {
        if (!dead && el.clientWidth) chart.resize();
      });
      obs.observe(el);
      cleanup = () => {
        obs.disconnect();
        chart.dispose();
      };
    }
    render();
    return () => {
      dead = true;
      cleanup();
    };
  }, [options, map, click]);
  return <div ref={node} className={mini ? "mini" : "chart"} />;
}
export function line(
  name: string,
  data: number[],
  color: string,
  prior = false,
): any {
  return {
    type: "line",
    name,
    data,
    smooth: 0.32,
    showSymbol: false,
    symbolSize: 8,
    lineStyle: {
      width: prior ? 2 : 2.8,
      type: prior ? "dashed" : "solid",
      color,
    },
    itemStyle: { color },
    areaStyle: prior
      ? undefined
      : {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: color + "66" },
              { offset: 1, color: color + "00" },
            ],
          },
        },
  };
}
export function World({
  rows,
  pick,
}: {
  rows: Row[];
  pick: (s: string) => void;
}) {
  const data = rows.map((r) => ({
    name: aliases[r.country] || r.country,
    value: r.revenue,
    country: r.country,
  }));
  return (
    <Chart
      map
      click={(p) => {
        if (p.data) pick(p.data.country);
      }}
      options={{
        tooltip: {
          trigger: "item",
          formatter: (p: any) =>
            p.name + " · " + (p.data ? money(p.value) : "No sales"),
        },
        visualMap: {
          show: false,
          type: "piecewise",
          pieces: [
            ...data
              .slice(0, 4)
              .map((d, i) => ({
                value: d.value,
                color: ["#7664f9", "#9686ff", "#ab9dfd", "#bcb3fa"][i],
              })),
            { lte: data[4]?.value ?? -1e12, color: "#7367be" },
          ],
        },
        series: [
          {
            type: "map",
            map: "world",
            roam: true,
            scaleLimit: { min: 1, max: 8 },
            top: 8,
            bottom: 4,
            left: 0,
            right: 0,
            itemStyle: {
              areaColor: "#7583a538",
              borderColor: "#8190b144",
              borderWidth: 0.55,
            },
            emphasis: {
              label: { show: false },
              itemStyle: { areaColor: "#14b8a6" },
            },
            data,
          },
        ],
      }}
    />
  );
}

