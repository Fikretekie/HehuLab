"use client";
import { useEffect, useState } from "react";
import { adminGet, money, signed } from "./studioApi";

// 💰 Dec 29 (Fik): "cost monitoring on my owner's page: Seedream, Qwen and OpenAI after every video is done, plus the GPU and my profit, my cost and
// daily net income, weekly". Everything comes from the server (admin_costs); this page only adds up days to weeks.
const WHO = [["seedream", "🎨 Seedream"], ["qwen", "✍️ Qwen"], ["openai", "🧠 OpenAI"], ["ai", "🤖 AI (old)"], ["gpu", "🖥️ GPU"], ["fee", "💳 Card fees"]];
const sum = (l, k) => l.reduce((n, x) => n + (x[k] || 0), 0);
const cents = (n) => (!n ? "—" : n < 0.01 ? "<$0.01" : money(n));
const dayName = (d, o = { weekday: "short", month: "short", day: "numeric" }) => new Date(d + "T12:00:00").toLocaleDateString(undefined, o);
const monday = (d) => { const x = new Date(d + "T12:00:00"); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x.toISOString().slice(0, 10); };
const tone = (n) => (n > 0.004 ? "text-good" : n < -0.004 ? "text-accent" : "text-muted");
const plus = (n) => (Math.abs(n) < 0.005 ? "$0.00" : signed(n));

function Total({ name, days }) {
  const inc = sum(days, "income"), cost = sum(days, "cost"), net = inc - cost;
  return (
    <div className="card p-5">
      <p className="text-sm font-bold text-muted">{name}</p>
      <p className={`mt-1 font-display text-4xl font-bold ${tone(net)}`}>{plus(net)}</p>
      <p className="mt-1 text-sm font-bold">Income {money(inc)} − cost {money(cost)}</p>
      <p className="mt-2 text-xs text-muted">{WHO.filter(([k]) => sum(days, k) >= 0.005).map(([k, n]) => `${n} ${money(sum(days, k))}`).join(" · ") || "Nothing spent"}</p>
    </div>
  );
}

export default function CostsPage() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [by, setBy] = useState("day");
  const load = () => { setBusy(true); return adminGet("costs").then((x) => { setD(x); setErr(""); }).catch((e) => setErr(e.message)).finally(() => setBusy(false)); };
  useEffect(() => { load(); const t = setInterval(() => { if (!document.hidden) load(); }, 60000); return () => clearInterval(t); }, []);
  if (!d) return <p className="card p-8 text-lg text-muted">{err ? `⚠️ ${err}` : "⏳ Adding up your costs…"}</p>;
  const days = d.days, today = days[0], week = days.filter((x) => monday(x.day) === monday(today.day)), month = days.filter((x) => x.day.slice(0, 7) === today.day.slice(0, 7));
  const weeks = Object.entries(days.reduce((m, x) => ({ ...m, [monday(x.day)]: [...(m[monday(x.day)] || []), x] }), {})).sort((a, b) => (a[0] < b[0] ? 1 : -1)).slice(0, 5);
  const rows = by === "day" ? days.slice(0, 14).map((x) => ({ name: x === today ? "Today" : dayName(x.day), days: [x] })) : weeks.map(([m, l], i) => ({ name: i ? `Week of ${dayName(m, { month: "short", day: "numeric" })}` : "This week", days: l }));
  const top = Math.max(0.01, ...rows.map((r) => Math.max(sum(r.days, "income"), sum(r.days, "cost"))));
  const old = sum(days, "ai") > 0.004 || d.videos.some((v) => v.ai > 0.004), cols = WHO.filter(([k]) => k !== "ai" || old);
  return (
    <div className="grid gap-8">
      {err && <p className="font-bold text-accent">⚠️ {err} (you see the last numbers)</p>}
      <section className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3"><h2 className="text-2xl font-bold">Net income</h2>
          <button type="button" className="btn-line py-1.5 text-sm" disabled={busy} onClick={load}>{busy ? "⏳ Adding up…" : `🔄 ${new Date(d.at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })} · refresh`}</button></div>
        <div className="grid gap-4 md:grid-cols-3"><Total name="Today" days={[today]} /><Total name="This week (since Monday)" days={week} /><Total name="This month" days={month} /></div>
        <p className="mt-2 text-sm text-muted">Your own videos bring no income, but their cost counts. Failed videos, tests and pictures without a film count too.</p>
      </section>
      <section className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center gap-2"><h2 className="mr-2 text-2xl font-bold">Income and cost</h2>
          {[["day", "Each day"], ["week", "Each week"]].map(([id, n]) => <button key={id} type="button" aria-pressed={by === id} className={`chip ${by === id ? "border-brand text-brand" : ""}`} onClick={() => setBy(id)}>{n}</button>)}</div>
        <div className="card overflow-x-auto p-0">
          <table className="w-full min-w-[860px] text-left text-sm">
            <thead className="border-b-2 border-line text-muted"><tr><th className="p-3">{by === "day" ? "Day" : "Week"}</th><th className="w-52 p-3"><span className="text-good">■</span> Income <span className="ml-2 text-accent">■</span> Cost</th>
              {cols.map(([k, n]) => <th key={k} className="p-3 text-right">{n}</th>)}<th className="p-3 text-right">My cost</th><th className="p-3 text-right">Income</th><th className="p-3 text-right">Net income</th></tr></thead>
            <tbody>{rows.map((r) => { const inc = sum(r.days, "income"), cost = sum(r.days, "cost"), v = sum(r.days, "videos"), f = sum(r.days, "failed"); return (
              <tr key={r.name} className="border-b border-line tabular-nums">
                <td className="whitespace-nowrap p-3"><b>{r.name}</b><br /><span className="text-xs text-muted">{v ? `${v} video${v > 1 ? "s" : ""}` : "no video"}{f ? ` · ${f} failed` : ""}</span></td>
                <td className="p-3"><span className="block h-2 rounded-r bg-good" style={{ width: `${(100 * inc) / top}%` }} /><span className="mt-1 block h-2 rounded-r bg-accent" style={{ width: `${(100 * cost) / top}%` }} /></td>
                {cols.map(([k]) => <td key={k} className="p-3 text-right">{cents(sum(r.days, k))}</td>)}
                <td className="p-3 text-right font-bold">{money(cost)}</td><td className="p-3 text-right">{money(inc)}</td><td className={`p-3 text-right font-extrabold ${tone(inc - cost)}`}>{plus(inc - cost)}</td>
              </tr>); })}</tbody>
          </table>
        </div>
      </section>
      <section className="min-w-0">
        <h2 className="mb-3 text-2xl font-bold">Each finished video</h2>
        <div className="card overflow-x-auto p-0">
          <table className="w-full min-w-[980px] text-left text-sm">
            <thead className="border-b-2 border-line text-muted"><tr><th className="p-3">Video</th>{cols.map(([k, n]) => <th key={k} className="p-3 text-right">{n}</th>)}<th className="p-3 text-right">My cost</th><th className="p-3 text-right">Customer paid</th><th className="p-3 text-right">Profit</th></tr></thead>
            <tbody>{d.videos.map((v) => (
              <tr key={v.id} className="border-b border-line align-top tabular-nums">
                <td className="max-w-xs p-3"><a className="font-bold hover:text-brand" href={`/studio/video/?id=${v.id}`}><span className="font-geez">{v.status === "failed" ? "😕 " : ""}{v.title || v.kind || "video"}</span></a>
                  <br /><span className="text-xs text-muted">{new Date(v.at).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}{v.edit ? " · edit" : ""}{v.gpu_min ? ` · ${v.gpu_min} min of work` : ""}{v.place === "oregon" ? " · 🏔️ Oregon" : ""}{v.status === "failed" ? " · failed" : ""}</span></td>
                {cols.map(([k]) => <td key={k} className="p-3 text-right">{cents(v[k])}{k === "fee" && v.fee > 0 && !v.fee_exact ? " (about)" : ""}</td>)}
                <td className="p-3 text-right font-bold">{money(v.cost)}</td>
                <td className="p-3 text-right">{v.owner_video ? <span className="text-muted">👑 your own</span> : <>{money(v.paid)}{v.credit > 0 && <><br /><span className="text-xs text-muted">+ ⭐ {money(v.credit)} credit</span></>}</>}</td>
                <td className={`p-3 text-right font-extrabold ${tone(v.profit)}`}>{plus(v.profit)}</td>
              </tr>))}
              {!d.videos.length && <tr><td className="p-6 text-muted" colSpan={cols.length + 4}>No finished video in the last 5 weeks.</td></tr>}</tbody>
          </table>
        </div>
      </section>
      <section className="rounded-2xl border-2 border-line p-5 text-sm text-muted">
        <p className="font-extrabold text-ink">How sure are these numbers?</p>
        <ul className="mt-2 grid gap-1">
          {d.openrouter && <li>🔎 OpenRouter itself counted for Seedream + Qwen: today {money(d.openrouter.daily)}, this week {money(d.openrouter.weekly)}, this month {money(d.openrouter.monthly)} (its days start in the evening, New York time).</li>}
          <li>🎨 ✍️ Seedream and Qwen are the real amounts of each call. 🧠 OpenAI is counted from its price list. 🖥️ The GPU is minutes × price, with the 3 minutes before it switches off.</li>
          {old && <li>🤖 “AI (old)” is from before this page: we did not write down who was paid.</li>}
          <li>Not in here: small monthly AWS bills (storage, website), refunds, and AWS or Claude tools outside the Studio.</li>
        </ul>
      </section>
    </div>
  );
}
