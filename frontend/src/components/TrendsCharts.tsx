import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from "recharts";
import { CATEGORIES, CATEGORY_META, SEVERITY_META } from "@/lib/constants";
import type { Category, Trends } from "@/lib/types";

const tooltipStyle = { background: "#111827", border: "1px solid #1E293B", borderRadius: 8, color: "#F1F5F9", fontSize: 12 };
const axis = { stroke: "#475569", fontSize: 11, tickLine: false, axisLine: false } as const;

export function ChartCard({ title, children, testId, className }: { title: string; children: React.ReactNode; testId: string; className?: string }) {
  return (
    <div className={`rounded-lg border border-slate-800 bg-panel p-5 ${className ?? ""}`} data-testid={testId}>
      <p className="font-mono text-xs uppercase tracking-[0.2em] text-slate-400">{title}</p>
      <div className="mt-4 h-64">{children}</div>
    </div>
  );
}

export function CategoryBars({ t }: { t: Trends }) {
  const data = t.by_category.map((c) => ({ name: CATEGORY_META[c.name as Category]?.label ?? c.name, count: c.count, key: c.name }));
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} layout="vertical" margin={{ left: 10 }}>
        <XAxis type="number" {...axis} allowDecimals={false} />
        <YAxis type="category" dataKey="name" {...axis} width={100} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(148,163,184,0.06)" }} />
        <Bar dataKey="count" radius={[0, 4, 4, 0]}>
          {data.map((d) => <Cell key={d.key} fill={CATEGORY_META[d.key as Category]?.color ?? "#38BDF8"} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function SeverityDonut({ t }: { t: Trends }) {
  const data = t.severity.filter((s) => s.count > 0).map((s) => ({ name: `${s.name} · ${SEVERITY_META[Number(s.name)].label}`, value: s.count, sev: Number(s.name) }));
  return (
    <ResponsiveContainer width="100%" height="100%">
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius="55%" outerRadius="85%" paddingAngle={2} stroke="none">
          {data.map((d) => <Cell key={d.sev} fill={SEVERITY_META[d.sev].color} />)}
        </Pie>
        <Tooltip contentStyle={tooltipStyle} />
        <Legend wrapperStyle={{ fontSize: 11, color: "#94A3B8" }} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function DailyArea({ t }: { t: Trends }) {
  // One flat row per day ({date, total, customer_pain: n, ...}) so each category is its own area.
  const data = t.daily.map((p) => ({ date: p.date, total: p.total, ...p.by_category }));
  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data}>
        <CartesianGrid stroke="#1E293B" vertical={false} />
        <XAxis dataKey="date" {...axis} tickFormatter={(d: string) => d.slice(5)} minTickGap={24} />
        <YAxis {...axis} allowDecimals={false} width={28} />
        <Tooltip contentStyle={tooltipStyle} />
        {CATEGORIES.map((c) => (
          <Area key={c} type="monotone" dataKey={c} name={CATEGORY_META[c].label} stackId="1" stroke={CATEGORY_META[c].color} fill={CATEGORY_META[c].color} fillOpacity={0.25} />
        ))}
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function SweepBars({ t }: { t: Trends }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={t.sweeps_daily}>
        <CartesianGrid stroke="#1E293B" vertical={false} />
        <XAxis dataKey="date" {...axis} tickFormatter={(d: string) => d.slice(5)} minTickGap={24} />
        <YAxis {...axis} allowDecimals={false} width={28} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(148,163,184,0.06)" }} />
        <Bar dataKey="count" name="Sweeps" fill="#10B981" radius={[3, 3, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function RankList({ items, testId }: { items: { name: string; count: number }[]; testId: string }) {
  const max = Math.max(1, ...items.map((i) => i.count));
  if (!items.length) return <p className="text-sm text-slate-500">No data yet.</p>;
  return (
    <ul className="flex flex-col gap-2.5 overflow-y-auto h-full pr-1" data-testid={testId}>
      {items.map((i) => (
        <li key={i.name} className="text-sm">
          <div className="flex justify-between text-slate-300"><span className="truncate">{i.name}</span><span className="font-mono text-slate-500">{i.count}</span></div>
          <div className="mt-1 h-1.5 rounded bg-slate-800"><div className="h-1.5 rounded bg-sky-500/70" style={{ width: `${(i.count / max) * 100}%` }} /></div>
        </li>
      ))}
    </ul>
  );
}
