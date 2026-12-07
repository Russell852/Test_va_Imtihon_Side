"use client";

import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import strings from "@/lib/strings.uz";
import styles from "./ResultsChart.module.css";

const ch = strings.chart;

// "2026-12" -> "Dek"
function monthLabel(month) {
  return strings.months[Number(month.slice(5, 7)) - 1] || month;
}

function ChartTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload;
  return (
    <div className={styles.tooltip}>
      <strong>{point.average_percent}%</strong>
      <span>
        {monthLabel(point.month)} • {ch.count(point.count)}
      </span>
    </div>
  );
}

// Monthly average percent (dynamics from the API). Months without results are gaps.
export default function ResultsChart({ dynamics }) {
  const hasData = dynamics.some((p) => p.average_percent !== null);
  if (!hasData) return <p className={styles.empty}>{ch.noData}</p>;
  return (
    <div className={styles.chart} role="img" aria-label={ch.dynamicsLabel}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={dynamics} margin={{ top: 16, right: 16, bottom: 0, left: -16 }}>
          <CartesianGrid stroke="var(--color-border)" vertical={false} />
          <XAxis
            dataKey="month"
            tickFormatter={monthLabel}
            stroke="var(--color-muted)"
            tick={{ fill: "var(--color-muted)", fontSize: 12 }}
            tickLine={false}
          />
          <YAxis
            domain={[0, 100]}
            ticks={[0, 25, 50, 75, 100]}
            tickFormatter={(v) => `${v}%`}
            stroke="var(--color-muted)"
            tick={{ fill: "var(--color-muted)", fontSize: 12 }}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip content={<ChartTooltip />} cursor={{ stroke: "var(--color-border)" }} />
          <Line
            type="monotone"
            dataKey="average_percent"
            name={ch.average}
            stroke="var(--color-primary)"
            strokeWidth={2}
            dot={{ r: 4, fill: "var(--color-primary)", stroke: "var(--color-surface)", strokeWidth: 2 }}
            activeDot={{ r: 6 }}
            connectNulls
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
