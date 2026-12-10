import React from "react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import { asText, RecordData } from "./api";
export function Table({
  rows,
  columns,
  select,
}: {
  rows: RecordData[];
  columns: string[];
  select?: (r: RecordData) => void;
}) {
  if (!rows.length) return <p className="empty">No records match this view.</p>;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {columns.map((k) => (
              <th key={k}>{k.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={r.id ?? i}>
              {columns.map((k, j) => (
                <td key={k}>
                  {select && j === 0 ? (
                    <button className="link" onClick={() => select(r)}>
                      {asText(r[k])}
                    </button>
                  ) : ["severity", "band", "status"].includes(k) ? (
                    <span className={"tag " + String(r[k]).replaceAll(" ", "")}>
                      {asText(r[k])}
                    </span>
                  ) : (
                    asText(r[k])
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Chart({
  title,
  data,
  area = false,
}: {
  title: string;
  data: Record<string, number>;
  area?: boolean;
}) {
  const values = Object.entries(data).map(([name, value]) => ({ name, value }));
  const colors: Record<string, string> = {
    Low: "#54b8ad",
    Medium: "#e2b86f",
    High: "#ef946e",
    Critical: "#e96f86",
  };
  return (
    <section className="panel">
      <h3>{title}</h3>
      {values.length ? (
        <ResponsiveContainer width="100%" height={175}>
          {area ? (
            <AreaChart data={values}>
              <XAxis dataKey="name" tick={{ fill: "#9aaac0", fontSize: 10 }} />
              <YAxis width={25} tick={{ fill: "#9aaac0", fontSize: 10 }} />
              <Tooltip />
              <Area
                isAnimationActive={false}
                type="linear"
                dataKey="value"
                stroke="#6c9dfc"
                fill="#294463"
              />
            </AreaChart>
          ) : (
            <BarChart data={values} layout="vertical" margin={{ right: 18 }}>
              <XAxis
                type="number"
                allowDecimals={false}
                tick={{ fill: "#9aaac0", fontSize: 10 }}
              />
              <YAxis
                type="category"
                dataKey="name"
                width={102}
                tick={{ fill: "#bbc8d7", fontSize: 11 }}
              />
              <Tooltip cursor={{ fill: "#182535" }} />
              <Bar
                isAnimationActive={false}
                dataKey="value"
                radius={[0, 4, 4, 0]}
                maxBarSize={14}
              >
                {values.map((v) => (
                  <Cell key={v.name} fill={colors[v.name] ?? "#6797de"} />
                ))}
              </Bar>
            </BarChart>
          )}
        </ResponsiveContainer>
      ) : (
        <p className="empty">No observations recorded.</p>
      )}
    </section>
  );
}
export function Field({
  label,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return (
    <label>
      {label}
      <input {...props} />
    </label>
  );
}
