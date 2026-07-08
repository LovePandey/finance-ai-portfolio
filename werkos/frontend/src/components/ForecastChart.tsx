import { ComposedChart, Area, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import type { Forecast } from "../types";

const eur = (n: number) => n.toLocaleString("de-DE", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
const shortDate = (d: string) => {
  const dt = new Date(d);
  return dt.toLocaleDateString("de-DE", { day: "2-digit", month: "2-digit" });
};

export function ForecastChart({ forecast }: { forecast: Forecast }) {
  const data = forecast.weeks.map((w) => ({
    ...w,
    label: shortDate(w.week_start),
    band: Math.max(0, w.high - w.low),
  }));

  return (
    <div>
      <ResponsiveContainer width="100%" height={220}>
        <ComposedChart data={data} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="#333a41" strokeDasharray="2 4" vertical={false} />
          <XAxis dataKey="label" tick={{ fill: "#8b939b", fontSize: 10, fontFamily: "var(--mono)" }} axisLine={{ stroke: "#3c444b" }} tickLine={false} />
          <YAxis tick={{ fill: "#8b939b", fontSize: 10, fontFamily: "var(--mono)" }} axisLine={false} tickLine={false} tickFormatter={(v) => eur(v)} width={70} />
          <Tooltip
            contentStyle={{ background: "#1f2429", border: "1px solid #3c444b", fontFamily: "var(--mono)", fontSize: 12 }}
            labelStyle={{ color: "#e7e4db" }}
            formatter={(value: number, name: string) => [eur(value), name === "expected_inflow" ? "Erwartet" : name]}
          />
          <Area dataKey="low" stackId="band" stroke="none" fill="transparent" isAnimationActive={false} />
          <Area dataKey="band" stackId="band" stroke="none" fill="#ff6a13" fillOpacity={0.15} isAnimationActive={false} />
          <Line dataKey="expected_inflow" stroke="#ff6a13" strokeWidth={2} dot={false} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
      <div className="financing-grid" style={{ marginTop: 4 }}>
        <div className="financing-stat">
          <label>DSO</label>
          <div className="value">{forecast.dso_days} Tage</div>
        </div>
        <div className="financing-stat">
          <label>Volatilität (wöchentl.)</label>
          <div className="value">{forecast.volatility.toFixed(2)}</div>
        </div>
        <div className="financing-stat">
          <label>Top-3-Kundenanteil</label>
          <div className="value">{(forecast.customer_concentration * 100).toFixed(0)}%</div>
        </div>
      </div>
    </div>
  );
}
