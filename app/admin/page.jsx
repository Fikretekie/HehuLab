"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import SiteHeader from "../../components/SiteHeader";
import CostsPage from "../../components/CostsPage";
import { MAKES } from "../../components/StudioShowcase";
import { PRICES, usual, cardFee, money, profitOf, signed, adminGet, adminPost, signedIn, musicAdd, MUSIC_FOLDERS } from "../../components/studioApi";

// ⚙️ HehuLab Owner page (Fik, Dec 7): one place for the whole of HehuLab.
// Overview · Customers (top spenders first, approve/block, personal discount) · Orders · Prices · Team (owner/admin/staff)
// · Promo codes (person's name, % / $ off or free months, end date, people limit, reports) · Health (checks, logs, email)
// Coming next: Education (when its accounts are real) · Voices counts.
// Who sees what comes from the server (studio/config/team.json); this page only hides tabs you cannot use.

const TABS = [
  { id: "overview", name: "Overview", icon: "📊" },
  { id: "costs", name: "Costs", icon: "💰", owner: true, area: "overview" },
  { id: "customers", name: "Customers", icon: "👥" },
  { id: "orders", name: "Orders", icon: "🎞️" },
  { id: "prices", name: "Prices", icon: "💲" },
  { id: "promos", name: "Promo codes", icon: "🎁" },
  { id: "presenters", name: "Presenters", icon: "🎤" },
  { id: "music", name: "Music", icon: "🎵", area: "presenters" },
  { id: "examples", name: "Examples", icon: "⭐", area: "orders" },
  { id: "library", name: "Guide library", icon: "📚", area: "orders" },
  { id: "voices", name: "Voices", icon: "🎙️", area: "presenters" },
  { id: "health", name: "Health", icon: "🩺" },
  { id: "team", name: "Team", icon: "🔑" },
];
// 👑 Dec 31 (Fik: "a real admin dashboard… the menu should be on the side, collapsed"): the same pages, sorted; the menu folds to icons
const GROUPS = [["", ["overview"]], ["Films", ["orders", "examples", "library"]], ["Money", ["costs", "prices", "promos"]], ["People", ["customers", "team"]], ["Sound", ["presenters", "voices", "music"]], ["System", ["health"]]];
const FOLD = "hehu-admin-menu";
const AREA_NAMES = { overview: "Overview", customers: "Customers", orders: "Orders", prices: "Prices", promos: "Promo codes", presenters: "Presenters", health: "Health" };
const STATUS_ICON = { approved: "✅", waiting: "⏳", blocked: "⛔", done: "✅", queued: "⏳", running: "⚙️", failed: "😕", awaiting_payment: "💳" };

const day = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "—");
const time = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "—");

function Stat({ label, value, note }) {
  return (
    <div className="card p-5">
      <p className="text-sm font-bold text-muted">{label}</p>
      <p className="mt-1 font-display text-4xl font-bold">{value}</p>
      {note && <p className="mt-1 text-sm text-muted">{note}</p>}
    </div>
  );
}

function Numbers({ d }) { // (what stood on the Overview before Dec 31)
  const a = d.accounts || {};
  return (
    <div className="grid gap-8">
      <section>
        <h2 className="mb-3 text-2xl font-bold">People</h2>
        <div className="grid gap-4 md:grid-cols-4">
          <Stat label="All HehuLab accounts" value={a.total ?? "—"} note={a.error ? "could not count (permission)" : `+${a.today} today · +${a.week} this week`} />
          <Stat label="🎬 Studio" value={d.studio.total} note={`✅ ${d.studio.approved} approved · ⏳ ${d.studio.waiting} waiting`} />
          <Stat label="📚 Education" value={d.education.total} note="demo — counts once connected" />
          <Stat label="New this week" value={`+${a.week ?? d.studio.week}`} note={`+${a.today ?? d.studio.today} today`} />
        </div>
      </section>
      <section>
        <h2 className="mb-3 text-2xl font-bold">Money</h2>
        <div className="grid gap-4 md:grid-cols-4">
          <Stat label="Paid this month" value={money(d.money.paid_month)} note={`payments: ${d.payments}`} />
          <Stat label="Paid in total" value={money(d.money.paid_total)} />
          <Stat label="GPU cost (all done orders)" value={money(d.money.gpu_cost_total)} note="estimate" />
          <Stat label="👑 Your own videos cost" value={money(d.money.gpu_cost_owner)} note={`${d.orders.owner_videos} owner videos`} />
        </div>
      </section>
      <section>
        <h2 className="mb-3 text-2xl font-bold">Orders and the GPU</h2>
        <div className="grid gap-4 md:grid-cols-4">
          <Stat label="Orders" value={d.orders.total} note={`+${d.orders.week} this week`} />
          <Stat label="By status" value={Object.values(d.orders.by_status).reduce((x, y) => x + y, 0)}
            note={Object.entries(d.orders.by_status).map(([k, v]) => `${STATUS_ICON[k] || ""} ${v}`).join(" · ") || "none yet"} />
          <Stat label="GPU machine" value={d.gpu.on === null ? "?" : d.gpu.on ? "🟢 On" : "⚪ Off"}
            note={d.gpu.queue ? `${d.gpu.queue} waiting · oldest ${d.gpu.oldest_wait_min} min` : "nothing waiting"} />
          <Stat label="🎙️ Voices (recordings)" value="soon" note="counts from voices.hehulab.org" />
        </div>
        {d.gpu.start_error && <p className="mt-3 rounded-2xl bg-accent/10 p-4 font-bold text-accent">⚠️ The GPU could not start: {d.gpu.start_error}</p>}
        {d.gpu.oldest_wait_min > 30 && <p className="mt-3 rounded-2xl bg-accent/10 p-4 font-bold text-accent">⚠️ An order has waited {d.gpu.oldest_wait_min} minutes. Check the GPU.</p>}
      </section>
    </div>
  );
}

const KIND_ICON = { news: "📰", docu: "🎞️", movie: "🎬", ad: "📣", anim: "🎨", voice: "🎙️", series: "📺" };
const FILM_SAYS = { queued: "Waiting", running: "Making", done: "Ready", failed: "Failed", awaiting_payment: "Not paid" };
const week = (days) => { // Monday to today
  const mon = (x) => { const t = new Date(x + "T12:00:00"); t.setDate(t.getDate() - ((t.getDay() + 6) % 7)); return t.toISOString().slice(0, 10); };
  return (days || []).filter((x) => mon(x.day) === mon(days[0].day));
};
const add = (l, k) => l.reduce((n, x) => n + (x[k] || 0), 0);

function Overview({ me, go }) {
  const [d, setD] = useState(null), [c, setC] = useState(null), [err, setErr] = useState(""), [all, setAll] = useState(false);
  const owner = me.role === "owner", may = (t) => TABS.some((x) => x.id === t && me.areas.includes(x.area || x.id) && (!x.owner || owner));
  useEffect(() => {
    const load = () => { adminGet("overview").then((x) => { setD(x); setErr(""); }).catch((e) => setErr(e.message)); if (owner) adminGet("costs").then(setC).catch(() => {}); };
    load(); const t = setInterval(() => { if (!document.hidden) load(); }, 30000); return () => clearInterval(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (err && !d) return <p className="font-bold text-accent">⚠️ {err}</p>;
  if (!d) return <p className="text-muted">Loading…</p>;
  const w = c?.days?.length ? week(c.days) : null, income = w ? add(w, "income") : 0, cost = w ? add(w, "cost") : 0, top = w ? Math.max(0.01, ...w.map((x) => Math.max(x.income || 0, x.cost || 0))) : 1;
  const films = d.films || [], now = films.filter((x) => ["queued", "running"].includes(x.status)), last = films.filter((x) => !["queued", "running"].includes(x.status)), td = d.todo || {};
  const todo = [
    d.gpu.start_error && ["health", "🖥️", "The video machine could not start", d.gpu.start_error],
    d.gpu.oldest_wait_min > 30 && ["orders", "⏳", `A film has waited ${d.gpu.oldest_wait_min} minutes`, "Look at Health"],
    td.failed > 0 && ["orders", "😕", `${td.failed} film${td.failed > 1 ? "s" : ""} failed in the last 3 days`, "The customer can try again for free"],
    td.customers > 0 && ["customers", "👥", `${td.customers} new customer${td.customers > 1 ? "s wait" : " waits"} for your yes`, "Approve or block"],
    td.library > 0 && ["library", "📚", `${td.library} sample picture${td.library > 1 ? "s wait" : " waits"} for your yes`, "They teach our AI what people and places look like"],
    td.examples > 0 && ["examples", "🌍", `${td.examples} of 15 examples are missing`, "Documentary, ad and kids' story in 5 languages"],
    td.ideas === 0 && ["examples", "🔁", "Visitors see our 7 first ideas", "Add pictures from your own films"],
  ].filter(Boolean).filter(([t]) => may(t));
  return (
    <div className="grid min-w-0 grid-cols-1 gap-6">
      {owner && (
        <section aria-label="This week" className="grid gap-4 sm:grid-cols-3">
          {[["Paid this week", income, ""], ["Our cost this week", cost, ""], ["Profit this week", income - cost, income - cost >= 0 ? "text-good" : "text-accent"]].map(([name, n, tone]) => (
            <button key={name} type="button" onClick={() => go("costs")} className="card p-5 text-left hover:border-brand"><p className="text-sm font-bold text-muted">{name}</p><p className={`mt-1 font-display text-4xl font-bold ${tone}`}>{w ? (n < 0 ? signed(n) : money(n)) : "…"}</p></button>))}
          {w && <div className="card p-5 sm:col-span-3"><p className="mb-3 text-sm font-bold text-muted">Each day · <span className="text-brand">■ paid</span> · <span className="text-accent">■ cost</span></p>
            <div className="flex h-28 items-end gap-3" role="img" aria-label={`This week: paid ${money(income)}, cost ${money(cost)}`}>{[...w].reverse().map((x) => <div key={x.day} className="flex min-w-0 flex-1 flex-col items-center gap-1"><div className="flex h-20 w-full items-end justify-center gap-1"><i className="w-1/3 max-w-[28px] rounded-t bg-brand" style={{ height: `${Math.max(2, (100 * (x.income || 0)) / top)}%` }} title={money(x.income || 0)} /><i className="w-1/3 max-w-[28px] rounded-t bg-accent" style={{ height: `${Math.max(2, (100 * (x.cost || 0)) / top)}%` }} title={money(x.cost || 0)} /></div><span className="text-xs text-muted">{new Date(x.day + "T12:00:00").toLocaleDateString(undefined, { weekday: "short" })}</span></div>)}</div></div>}
        </section>)}
      <div className="grid min-w-0 grid-cols-1 gap-6 xl:grid-cols-2">
        <section className="card min-w-0 p-5"><h2 className="text-xl font-bold">Being made now</h2>
          {!now.length ? <p className="mt-2 text-muted">Nothing is being made. The video machine is {d.gpu.on ? "still on" : "off, so it costs nothing"}.</p>
            : <ul className="mt-3 grid min-w-0 grid-cols-1 gap-3">{now.map((x) => <li key={x.id}><a href={`/studio/video/?id=${x.id}`} className="block rounded-xl border border-line p-3 hover:border-brand"><span className="flex justify-between gap-3"><b className="min-w-0 truncate font-geez">{KIND_ICON[x.style] || "🎬"} {x.title || "Untitled"}</b><span className="shrink-0 font-bold">{x.status === "queued" ? "Waiting" : `${x.progress || 0}%`}</span></span>
              <span className="mt-2 block h-2 overflow-hidden rounded-full bg-line"><span className="block h-full bg-brand" style={{ width: `${x.progress || 0}%` }} /></span><span className="mt-1 block truncate text-xs text-muted">{x.owner_video ? "👑 yours" : x.email} · {x.message || time(x.created)}</span></a></li>)}</ul>}</section>
        <section className="card min-w-0 p-5"><h2 className="text-xl font-bold">Waiting for you</h2>
          {!todo.length ? <p className="mt-2 text-muted">Nothing. Everything is done. ✅</p> : <ul className="mt-3 grid min-w-0 grid-cols-1 gap-2">{todo.map(([t, icon, name, note]) => <li key={name}><button type="button" onClick={() => go(t)} className="flex w-full items-center gap-3 rounded-xl border border-line p-3 text-left hover:border-brand"><span className="text-2xl">{icon}</span><span className="min-w-0 flex-1"><b className="block">{name}</b><span className="block truncate text-sm text-muted">{note}</span></span><span className="text-brand">→</span></button></li>)}</ul>}
          {owner && td.prepaid > 0 && <p className="mt-3 text-sm font-bold text-muted">💳 {money(td.prepaid)} is paid for films whose pictures are being chosen.</p>}</section>
      </div>
      <section className="card min-w-0 p-5"><div className="flex items-center justify-between gap-3"><h2 className="text-xl font-bold">Latest films</h2>{may("orders") && <button type="button" className="font-bold text-brand" onClick={() => go("orders")}>All orders →</button>}</div>
        {!last.length ? <p className="mt-2 text-muted">No films yet.</p> : <ul className="mt-3 divide-y divide-line">{last.map((x) => <li key={x.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2.5"><a href={`/studio/video/?id=${x.id}`} className="min-w-0 flex-1 basis-56 truncate font-geez font-bold hover:text-brand">{KIND_ICON[x.style] || "🎬"} {x.title || "Untitled"}</a>
          <span className="text-sm text-muted">{x.owner_video ? "👑 yours" : x.email}</span><span className={`text-sm font-bold ${x.status === "failed" ? "text-accent" : x.status === "done" ? "text-good" : "text-muted"}`}>{FILM_SAYS[x.status] || x.status}</span>
          <span className="text-sm">{x.owner_video ? "$0" : money(x.paid_usd || 0)} <span className="text-muted">· cost {money(x.cost_usd || 0)}</span></span><span className="w-28 text-right text-sm text-muted">{time(x.created)}</span></li>)}</ul>}</section>
      <div><button type="button" className="btn-line py-2" aria-expanded={all} onClick={() => setAll((v) => !v)}>{all ? "▴ Hide" : "▾ Show"} all numbers (accounts, totals, machine)</button>{all && <div className="mt-5"><Numbers d={d} /></div>}</div>
    </div>
  );
}

function Customers() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [find, setFind] = useState("");
  const [disc, setDisc] = useState({});
  const load = () => adminGet("customers").then(setD).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const change = async (email, patch) => {
    setErr("");
    try { await adminPost("customers", { email, ...patch }); await load(); } catch (e) { setErr(e.message); }
  };
  const rows = (d?.users || []).filter((u) => !find || `${u.email} ${u.name}`.toLowerCase().includes(find.toLowerCase()));
  return (
    <div>
      <div className="mb-4 flex items-center gap-3">
        <input className="input max-w-sm" placeholder="🔎 Find by name or email" value={find} onChange={(e) => setFind(e.target.value)} />
        <span className="text-muted">{d ? `${d.users.length} accounts · top spenders first` : "Loading…"}</span>
      </div>
      {err && <p className="mb-3 font-bold text-accent">⚠️ {err}</p>}
      <div className="card overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b-2 border-line text-muted">
            <tr><th className="p-3">#</th><th className="p-3">Customer</th><th className="p-3">Status</th><th className="p-3">Orders</th><th className="p-3">Spent</th><th className="p-3">Last order</th><th className="p-3">Joined</th><th className="p-3">Discount</th><th className="p-3"></th></tr>
          </thead>
          <tbody>
            {rows.map((u, i) => (
              <tr key={u.email} className="border-b border-line">
                <td className="p-3 text-muted">{i + 1}</td>
                <td className="p-3"><b>{u.name}</b><br /><span className="text-muted">{u.email}</span>
                  {(u.country || u.product) && <><br /><span className="text-xs text-muted">{[u.country, { studio: "🎬 Studio", education: "📚 Education", both: "🎬+📚 Both" }[u.product]].filter(Boolean).join(" · ")}</span></>}</td>
                <td className="p-3">{STATUS_ICON[u.status]} {u.status}</td>
                <td className="p-3">{u.orders}</td>
                <td className="p-3 font-bold">{money(u.spent_usd)}</td>
                <td className="p-3">{day(u.last_order)}</td>
                <td className="p-3">{day(u.created)}</td>
                <td className="p-3">
                  <span className="flex items-center gap-1">
                    <input className="input w-16 py-1" type="number" min="0" max="100" value={disc[u.email] ?? u.discount_pct ?? 0}
                      onChange={(e) => setDisc({ ...disc, [u.email]: e.target.value })} />%
                    {disc[u.email] !== undefined && Number(disc[u.email]) !== Number(u.discount_pct || 0) && (
                      <button className="font-bold text-brand" onClick={() => change(u.email, { discount_pct: Number(disc[u.email]) })}>Save</button>
                    )}
                  </span>
                </td>
                <td className="whitespace-nowrap p-3 font-bold">
                  {u.status !== "approved" && <button className="mr-3 text-good" onClick={() => change(u.email, { status: "approved" })}>Approve</button>}
                  {u.status !== "blocked" && <button className="text-accent" onClick={() => change(u.email, { status: "blocked" })}>Block</button>}
                  {u.status === "blocked" && <button className="text-muted" onClick={() => change(u.email, { status: "waiting" })}>Unblock</button>}
                </td>
              </tr>
            ))}
            {d && rows.length === 0 && <tr><td className="p-6 text-muted" colSpan="9">No accounts yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Orders() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  // ⭐ show a finished order as the example on the Studio home page
  const useAsSample = async (o) => {
    const kind = o.kind === "voice" ? "voice" : o.style || "news";
    if (!window.confirm(`Show “${o.title || kind}” as the ${kind} example on the Studio home page?`)) return;
    try { await adminPost("samples", { job_id: o.id, kind }); setMsg(`⭐ Now the ${kind} example on the Studio home page.`); }
    catch (e) { setErr(e.message); }
  };
  useEffect(() => { adminGet("orders").then(setD).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="font-bold text-accent">⚠️ {err}</p>;
  if (!d) return <p className="text-muted">Loading…</p>;
  return (
    <>
    {msg && <p className="mb-3 font-bold text-good">{msg}</p>}
    <div className="card overflow-x-auto p-0">
      <table className="w-full text-left text-sm">
        <thead className="border-b-2 border-line text-muted">
          <tr><th className="p-3">When</th><th className="p-3">Who</th><th className="p-3">What</th><th className="p-3">Length</th><th className="p-3">Price</th><th className="p-3">Paid</th><th className="p-3">Our cost</th><th className="p-3">Status</th><th className="p-3">Home page</th></tr>
        </thead>
        <tbody>
          {d.orders.map((o) => (
            <tr key={o.id} className="border-b border-line">
              <td className="p-3">{time(o.created)}<br /><span className="text-xs text-muted">#{o.id}</span></td>
              <td className="p-3">{o.owner_video ? "👑 owner" : o.email || "—"}</td>
              <td className="p-3">{(PRICES[o.style] || PRICES.voice).icon} {o.title || (PRICES[o.style] || PRICES.voice).label}</td>
              <td className="p-3">{o.seconds ? `${o.seconds} s` : "—"}</td>
              <td className="p-3">{o.owner_video ? "—" : money(o.price_usd || 0)}</td>
              <td className="p-3 font-bold">{o.paid_usd ? money(o.paid_usd) : "—"}{o.credit_usd > 0 && <><br /><span className="text-xs text-muted">+ ⭐ {money(o.credit_usd)} credit</span></>}</td>
              <td className="p-3">{o.cost_real_usd != null ? <span title="The GPU minutes it really used + its pictures">{money(o.cost_real_usd)} <span className="text-xs text-muted">real</span></span> : o.cost_usd != null ? `about ${money(o.cost_usd)}` : "—"}
                {o.paid_usd > 0 && <><br /><span className="text-xs text-muted">Stripe {money(o.card_fee_usd)}{o.fee_exact ? "" : " (about)"}{o.tax_usd > 0 ? ` · tax ${money(o.tax_usd)} (not yours)` : ""}</span><br /><span className="text-xs font-bold">profit {signed(Math.round((o.paid_usd - o.card_fee_usd - (o.cost_real_usd ?? o.cost_usd ?? 0)) * 100) / 100)}</span></>}</td>
              <td className="p-3" title={o.message}>{STATUS_ICON[o.status] || ""} {o.status}</td>
              <td className="p-3">{o.status === "done" && (
                <button className="whitespace-nowrap font-bold text-brand" onClick={() => useAsSample(o)}>⭐ Use as sample</button>
              )}</td>
            </tr>
          ))}
          {d.orders.length === 0 && <tr><td className="p-6 text-muted" colSpan="9">No orders yet.</td></tr>}
        </tbody>
      </table>
    </div>
    </>
  );
}

function Prices({ canEdit }) {
  const [d, setD] = useState(null);
  const [form, setForm] = useState(null);
  const [msg, setMsg] = useState("");
  const load = () => adminGet("prices").then((x) => {
    setD(x);
    setForm({ ...Object.fromEntries(Object.entries(x.prices).map(([k, v]) => [k, v.times])), minimum: x.minimum_usd, fast: Math.round(x.fast_extra * 100) });
  }).catch((e) => setMsg(e.message));
  useEffect(() => { load(); }, []);
  if (!form) return <p className="text-muted">{msg || "Loading…"}</p>;
  // 💲 Dec 25: a usual 5-minute video of each kind — all our costs, Stripe's fee, the price (times x everything)
  const row = (k) => { const { cost } = usual(k), t = Number(form[k]) || 1, c = d.cost;
    const price = Math.max(Number(form.minimum) || 0, (t * (cost + c.fee_usd)) / (1 - t * c.fee_pct)); return { cost, price, fee: cardFee(price) }; };
  const save = async () => {
    setMsg("");
    try {
      await adminPost("prices", { prices: Object.fromEntries(Object.keys(d.prices).map((k) => [k, { times: Number(form[k]) }])),
        minimum_usd: Number(form.minimum), fast_extra: Number(form.fast) / 100 });
      setMsg("✅ Saved. Customers see the new prices within a minute.");
      load();
    } catch (e) { setMsg("⚠️ " + e.message); }
  };
  return (
    <div className="grid max-w-3xl grid-cols-[minmax(0,1fr)] gap-4">
      <div className="card min-w-0 p-4 md:p-6">
        <div className="overflow-x-auto"><table className="w-full min-w-[620px] text-left [&_td]:pr-4 [&_th]:pr-4">
          <thead className="text-sm text-muted"><tr><th className="pb-2">Service</th><th className="pb-2">Price = our costs ×</th><th className="pb-2">Our costs + Stripe</th><th className="pb-2">Customer pays</th><th className="pb-2">Your profit</th></tr></thead>
          <tbody>
            {Object.entries(d.prices).map(([k, v]) => (
              <tr key={k} className="border-t border-line">
                <td className="py-3 font-bold">{PRICES[k]?.icon} {v.label}</td>
                <td className="py-3">× <input className="input inline w-20 py-1" type="number" step="0.1" min="1" max="6" disabled={!canEdit}
                  value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} /></td>
                <td className="py-3 text-muted">{money(row(k).cost)} + {money(row(k).fee)}</td>
                <td className="py-3 font-bold">{money(row(k).price)}</td>
                <td className="py-3 font-bold text-good">{signed(row(k).price - row(k).fee - row(k).cost)}</td>
              </tr>
            ))}
            <tr className="border-t border-line">
              <td className="py-3 font-bold">Minimum per order</td>
              <td className="py-3">$ <input className="input inline w-24 py-1" type="number" step="0.5" min="0" disabled={!canEdit} value={form.minimum} onChange={(e) => setForm({ ...form, minimum: e.target.value })} /></td>
              <td className="py-3 text-muted" colSpan={3}>very small videos cost at least this</td>
            </tr>
            <tr className="border-t border-line">
              <td className="py-3 font-bold">🚀 Fast delivery extra</td>
              <td className="py-3"><input className="input inline w-24 py-1" type="number" step="1" min="0" disabled={!canEdit} value={form.fast} onChange={(e) => setForm({ ...form, fast: e.target.value })} /> %</td>
              <td className="py-3 text-muted" colSpan={3}>first in line</td>
            </tr>
          </tbody>
        </table></div>
        {canEdit && <button className="btn-brand mt-4" onClick={save}>💾 Save prices</button>}
        {msg && <p className="mt-3 font-bold">{msg}</p>}
        {d.stripe_tax && <p className={`mt-4 rounded-2xl border-2 p-3 text-sm font-bold ${d.stripe_tax.on ? "border-good text-good" : "border-accent text-accent"}`}>
          {d.stripe_tax.on ? "🏛️ Sales tax: ON. Stripe adds it on top, collects it and pays it."
            : d.stripe_tax.on === false ? `🏛️ Sales tax: OFF. Stripe refused it, customers pay no tax now. Open Stripe → Settings → Managed Payments and switch it on. (${d.stripe_tax.why})`
            : "🏛️ Sales tax: not tested yet. It shows here after the first payment page is opened."}</p>}
        <p className="mt-4 text-sm text-muted">
          Examples: a usual 5-minute video. Our costs = GPU ({money(d.gpu_rate)} an hour), pictures, text AI and checks, helping GPUs, waiting time. Stripe keeps {(d.cost.fee_pct * 100).toFixed(1)}% + 30¢;
          the customer’s sales tax is added on top by Stripe and is never yours. {d.learned?.videos ? `📈 Learned from your last ${d.learned.videos} videos: real costs are ${Math.round(d.learned.fix * 100)}% of our first guess.` : "📈 After 3 finished videos the system corrects these costs by itself."}
          {d.changed ? ` Last change: ${time(d.changed)}.` : ""} For one person’s discount, use Customers. For codes, Promo codes (next).
        </p>
      </div>
    </div>
  );
}


const PROMO_BLANK = { code: "", person_name: "", person_email: "", kind: "percent", value: 20, months: 3, expires: "", max_people: 0,
  applies: "studio", report_to_person: true };

function Promos() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [f, setF] = useState(() => ({ ...PROMO_BLANK, expires: new Date(Date.now() + 90 * 864e5).toISOString().slice(0, 10) }));
  const load = () => adminGet("promos").then(setD).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const save = async (data) => {
    setErr(""); setMsg("");
    try { setD(await adminPost("promos", data)); if (data.kind) { setMsg(`✅ ${data.code.toUpperCase()} saved`); setF({ ...PROMO_BLANK, expires: f.expires }); } }
    catch (e) { setErr(e.message); }
  };
  const report = async (code) => {
    setErr(""); setMsg("");
    try { const r = await adminPost("promos/report", { code }); setMsg(`📧 Sent ${r.sent} email(s)`); } catch (e) { setErr(e.message); }
  };
  const link = (code) => `${typeof window !== "undefined" ? window.location.origin : ""}/studio/signup/?promo=${code}`;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  return (
    <div className="grid min-w-0 grid-cols-1 gap-6 xl:grid-cols-[1fr_380px]">
      <div>
        {err && <p className="mb-3 font-bold text-accent">⚠️ {err}</p>}
        {msg && <p className="mb-3 font-bold text-good">{msg}</p>}
        <div className="card overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b-2 border-line text-muted">
              <tr><th className="p-3">Code</th><th className="p-3">For</th><th className="p-3">Gives</th><th className="p-3">Sign-ups</th><th className="p-3">Orders</th><th className="p-3">Paid</th><th className="p-3">Ends</th><th className="p-3"></th></tr>
            </thead>
            <tbody>
              {(d?.codes || []).map((c) => (
                <tr key={c.code} className={`border-b border-line ${c.open ? "" : "opacity-60"}`}>
                  <td className="p-3"><b>{c.code}</b><br /><button className="text-xs text-brand" onClick={() => navigator.clipboard?.writeText(link(c.code))}>📋 copy sign-up link</button></td>
                  <td className="p-3">{c.person_name || "—"}<br /><span className="text-xs text-muted">{c.person_email}{c.report_to_person ? " · gets reports" : ""}</span></td>
                  <td className="p-3">{c.text}</td>
                  <td className="p-3 font-bold">{c.signups}{c.max_people ? ` / ${c.max_people}` : ""}<br /><span className="text-xs font-normal text-muted">+{c.signups_week} this week</span></td>
                  <td className="p-3">{c.orders}</td>
                  <td className="p-3">{money(c.revenue_usd)}</td>
                  <td className="p-3">{c.expires}<br /><span className="text-xs text-muted">{!c.active ? "⏸ off" : c.open ? "🟢 open" : "⛔ ended / full"}</span></td>
                  <td className="whitespace-nowrap p-3 font-bold">
                    <button className="mr-3 text-brand" onClick={() => report(c.code)}>📧 Report</button>
                    <button className={c.active ? "text-accent" : "text-good"} onClick={() => save({ code: c.code, active: !c.active })}>{c.active ? "Switch off" : "Switch on"}</button>
                  </td>
                </tr>
              ))}
              {d && d.codes.length === 0 && <tr><td className="p-6 text-muted" colSpan="8">No promo codes yet. Make the first one on the right →</td></tr>}
            </tbody>
          </table>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-sm text-muted">
          <button className="btn-line py-2" onClick={() => report("")}>📧 Send all reports now</button>
          Reports also go out by themselves every Monday at 9 am (to you, and to each person who “gets reports”).
        </div>
      </div>
      <div className="card h-fit p-5">
        <p className="mb-3 text-lg font-bold">🎁 New promo code</p>
        <div className="grid gap-2">
          <input className="input uppercase" placeholder="CODE, for example SELAM-AMEN" value={f.code} onChange={(e) => setF({ ...f, code: e.target.value.toUpperCase() })} />
          <input className="input" placeholder="Person or campaign name (optional)" value={f.person_name} onChange={set("person_name")} />
          <input className="input" placeholder="Their email, for reports (optional)" value={f.person_email} onChange={set("person_email")} />
          <div className="grid grid-cols-2 gap-2 [&>*]:min-w-0">
            <select className="input" value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value, applies: e.target.value === "free_months" ? "education" : "studio" })}>
              <option value="percent">% off</option><option value="amount">$ off each order</option><option value="free_months">Free months (Education)</option>
            </select>
            <input className="input" type="number" min="1" value={f.value} onChange={set("value")} />
          </div>
          <select className="input" value={f.applies} onChange={set("applies")}>
            {f.kind !== "free_months" && <option value="studio">🎬 Studio</option>}
            <option value="education">📚 Education (when payments are live)</option>
            <option value="both">Both</option>
          </select>
          {f.kind !== "free_months" && (
            <label className="text-sm font-bold">How long it lasts for each person
              <select className="input mt-1" value={f.months} onChange={set("months")}>
                <option value="1">1 month</option><option value="3">3 months</option><option value="6">6 months</option><option value="12">12 months</option><option value="0">until the code ends</option>
              </select>
            </label>
          )}
          <label className="text-sm font-bold">Last day people can use the code<input className="input mt-1" type="date" value={f.expires} onChange={set("expires")} /></label>
          <label className="text-sm font-bold">Most people (0 = no limit)<input className="input mt-1" type="number" min="0" value={f.max_people} onChange={set("max_people")} /></label>
          <label className="flex items-center gap-2 text-sm font-bold"><input type="checkbox" checked={f.report_to_person} onChange={set("report_to_person")} /> Email this person their numbers every Monday</label>
          <button className="btn-brand mt-2" disabled={f.code.length < 3 || !f.expires}
            onClick={() => save({ ...f, value: Number(f.value), months: Number(f.months), max_people: Number(f.max_people) })}>Save code</button>
        </div>
      </div>
    </div>
  );
}


function Presenters() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [names, setNames] = useState({});
  const load = () => adminGet("presenters").then(setD).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const save = async (data) => {
    setErr("");
    try { setD(await adminPost("presenters", data)); } catch (e) { setErr(e.message); }
  };
  if (err) return <p className="font-bold text-accent">⚠️ {err}</p>;
  if (!d) return <p className="text-muted">Loading…</p>;
  if (d.presenters.length === 0) return <div className="card p-8 text-lg text-muted">No presenter photos yet — run go.sh once (it copies them from the GPU test).</div>;
  return (
    <div>
      <p className="mb-4 text-muted">Our AI presenters (not real people). Pick the photo version, give her a name, switch her on or off. Creators choose one in Create → Your look.</p>
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {d.presenters.map((p) => (
          <div key={p.id} className={`card p-4 ${p.active ? "" : "opacity-60"}`}>
            <div className="grid grid-cols-2 gap-2 [&>*]:min-w-0">
              {Object.entries(p.versions || {}).map(([v, url]) => (
                <button key={v} onClick={() => save({ id: p.id, version: Number(v) })}
                  className={`overflow-hidden rounded-xl border-4 ${p.version === Number(v) ? "border-brand" : "border-transparent"}`}>
                  <img src={url} alt={`${p.name} version ${v}`} className="aspect-video w-full object-cover" />
                  <span className="block py-1 text-xs font-bold">{p.version === Number(v) ? "✓ in use" : `version ${v}`}</span>
                </button>
              ))}
            </div>
            <div className="mt-3 flex gap-2">
              <input className="input py-2" maxLength={30} value={names[p.id] ?? p.name} onChange={(e) => setNames({ ...names, [p.id]: e.target.value })} />
              {names[p.id] !== undefined && names[p.id] !== p.name && (
                <button className="btn-brand py-2" onClick={() => save({ id: p.id, name: names[p.id] })}>Save</button>
              )}
            </div>
            <label className="mt-3 flex items-center gap-2 text-sm font-bold">
              <input type="checkbox" checked={p.active} onChange={(e) => save({ id: p.id, active: e.target.checked })} /> Creators can choose her
            </label>
          </div>
        ))}
      </div>
    </div>
  );
}

// 📚 Dec 23 (Fik): the HehuLab Guide Library — sample pictures customers gave for real groups, places and leaders. Wikimedia
// photos are shared at once; a customer's upload / Google paste is used by others only after your ✅ here. 2 × 👎 → back here.
function GuideLibrary() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const load = () => adminGet("library").then(setD).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const act = async (data) => { setErr(""); try { setD(await adminPost("library", data)); } catch (e) { setErr(e.message); } };
  const TYPE = { people: "👥 People", place: "📍 Place", leader: "🙋 Real leader (photo shown)" };
  return (
    <div>
      <p className="mb-4 text-muted">When a customer's story names one of these, our AI uses these pictures as a guide (new drawings, never the same picture)
        and does not ask them. ⏳ Waiting = only that customer uses it until you press ✅. Wrong pictures spoil every later video — check the uniform, the land, the person.</p>
      {err && <p className="mb-3 font-bold text-accent">⚠️ {err}</p>}
      {!d ? <p className="text-muted">Loading…</p> : !d.items.length ? <div className="card p-6 text-muted">Empty for now — it fills up when customers add sample pictures.</div> : (
        <div className="card p-0">
          {d.items.map((g) => (
            <div key={g.key} className={`flex flex-wrap items-center gap-4 border-b border-line p-4 last:border-0 ${g.status === "pending" ? "bg-sun/10" : ""}`}>
              <div className="flex gap-2">{g.pics.map((u, i) => <img key={i} src={u} alt="" className="h-20 w-32 rounded-lg object-cover" />)}</div>
              <div className="min-w-[14rem] flex-1">
                <p className="font-geez text-lg font-extrabold">{g.name}</p>
                <p className="text-sm text-muted">{TYPE[g.type]} · {g.source === "wikimedia" ? "Wikimedia (free licence)" : "a customer's picture"}{g.credit ? ` · ${g.credit}` : ""}{g.reports ? ` · 👎 ${g.reports}` : ""}</p>
                <p className="text-xs text-muted">Other names: {(g.aliases || []).join(", ")}</p>
                <input className="input mt-1 py-1 text-sm" placeholder="Add another name (e.g. Janjaweed, ሓይልታት ቅልጡፍ ደገፍ) + Enter" maxLength={60}
                  onKeyDown={(e) => { if (e.key === "Enter" && e.target.value.trim()) { act({ key: g.key, action: "alias", alias: e.target.value.trim() }); e.target.value = ""; } }} />
              </div>
              <span className={`rounded-full px-3 py-1 text-sm font-extrabold ${g.status === "live" ? "bg-good text-white" : "bg-sun text-ink"}`}>{g.status === "live" ? "✅ Shared" : "⏳ Waiting for you"}</span>
              <div className="flex gap-2">
                {g.status !== "live" && <button className="btn-brand py-1.5" onClick={() => act({ key: g.key, action: "approve" })}>✅ Share it</button>}
                <button className="btn-line py-1.5" onClick={() => act({ key: g.key, action: "reject" })}>🗑️ Remove</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Voices() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { adminGet("voices").then(setD).catch((e) => setErr(e.message)); }, []);
  const save = async (data) => { setErr(""); try { setD(await adminPost("voices", data)); } catch (e) { setErr(e.message); } };
  return (
    <div>
      <p className="mb-4 text-muted">Every AI voice of the Studio. ▶ listen to its sample, give it a name, and switch it on when it is good
        enough — then customers can pick it in Create → Your look. New voices made on the GPU appear here switched off.</p>
      {err && <p className="mb-3 font-bold text-accent">⚠️ {err}</p>}
      {!d ? <p className="text-muted">Loading…</p> : (
        <div className="card p-0">
          {d.voices.map((v) => (
            <div key={v.id} className="flex flex-wrap items-center gap-4 border-b border-line p-4 last:border-0">
              <div className="min-w-[14rem] flex-1">
                <input className="input py-1.5 font-bold" defaultValue={v.name} maxLength={40}
                  onBlur={(e) => e.target.value.trim() && e.target.value !== v.name && save({ id: v.id, name: e.target.value })} />
                <input className="input mt-1.5 py-1 text-sm" defaultValue={v.note} maxLength={120} placeholder="What it is good for"
                  onBlur={(e) => e.target.value !== v.note && save({ id: v.id, note: e.target.value || " " })} />
                <p className="mt-1 text-xs text-muted">id: {v.id}</p>
              </div>
              {v.sample_url ? <audio src={v.sample_url} controls preload="none" className="h-9" /> : <span className="text-sm text-muted">no sample yet</span>}
              <button onClick={() => save({ id: v.id, public: !v.public })}
                className={`min-w-[11rem] rounded-xl px-4 py-2 font-extrabold ${v.public ? "bg-good text-white" : "bg-soft text-muted"}`}>
                {v.public ? "✅ Customers see it" : "🧪 Only you (off)"}
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Folders({ value, onChange }) {
  const tick = (id) => onChange(value.includes(id) ? value.filter((x) => x !== id) : [...value, id]);
  return (
    <div className="flex flex-wrap gap-1.5">
      {MUSIC_FOLDERS.map((f) => (
        <button key={f.id} type="button" onClick={() => tick(f.id)}
          className={`rounded-full border-2 px-2.5 py-0.5 text-xs font-bold ${value.includes(f.id) ? "border-brand bg-brand text-white" : "border-line text-muted"}`}>{f.name}</button>
      ))}
    </div>
  );
}

// ⭐ Dec 17 (Fik): the example video on every Studio card (Daily news, Ads, Documentaries, Short movies, Animation,
// Series, Voice only) — see it, upload one from the computer, change it, or remove it. ("⭐ Use as sample" in Orders
// still works too.)
const EX_LANGS = [["en", "English"], ["ti", "Tigrinya"], ["so", "Somali"], ["sw", "Swahili"], ["am", "Amharic"]];
function Examples() { // 🌍 Dec 31 (Fik: "the examples should show English as a default… when you tap, it changes"): one example for every kind AND language
  const [d, setD] = useState(null), [making, setMaking] = useState({}), [err, setErr] = useState(""), [busy, setBusy] = useState({}), [open, setOpen] = useState(null), [title, setTitle] = useState(""), [whyNot, setWhyNot] = useState({}), [edits, setEdits] = useState({});
  const load = () => adminGet("samples").then((r) => { setD(r.have || {}); setWhyNot(r.why_not || {}); }).catch((e) => setErr(e.message)), look = () => adminGet("samples/make").then((r) => setMaking(r.making || {})).catch(() => {});
  useEffect(() => { load(); look(); const t = setInterval(() => { if (!document.hidden) { look(); load(); } }, 30000); return () => clearInterval(t); }, []);
  const all = Object.entries(making).flatMap(([k, l]) => Object.entries(l).map(([id, m]) => ({ k, id, ...m }))), writing = all.filter((m) => ["working", "ordering"].includes(m.status)).length, ready = all.filter((m) => m.status === "words");
  useEffect(() => { if (!writing) return undefined; const t = setInterval(look, 4000); return () => clearInterval(t); }, [writing]); // (while our AI writes: every 4 seconds)
  useEffect(() => { if (!open) return undefined; const esc = (e) => e.key === "Escape" && setOpen(null); window.addEventListener("keydown", esc); return () => window.removeEventListener("keydown", esc); }, [open]);
  const kinds = MAKES.filter((m) => m.sub !== "book").map((x) => (x.sample === "3d" ? { ...x, kind: "3d" } : x));
  const upload = async (kind, lang, file) => {
    if (!file) return;
    const id = `${kind}.${lang}`;
    setErr("");
    try {
      const { upload_url: url, content_type: ctype } = await adminPost("samples", { action: "upload", kind, lang });
      await new Promise((ok, no) => { // plain PUT with progress (videos can be 100+ MB)
        const x = new XMLHttpRequest();
        x.open("PUT", url); x.setRequestHeader("Content-Type", ctype);
        x.upload.onprogress = (e) => e.lengthComputable && setBusy((b) => ({ ...b, [id]: Math.round((100 * e.loaded) / e.total) }));
        x.onload = () => (x.status < 300 ? ok() : no(new Error(`upload failed (${x.status})`)));
        x.onerror = () => no(new Error("upload failed: check the connection"));
        x.send(file);
      });
      setD((await adminPost("samples", { action: "uploaded", kind, lang, title: title || file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").slice(0, 80) })).have || {});
    } catch (e) { setErr(e.message); }
    setBusy((b) => ({ ...b, [id]: undefined }));
  };
  const act = async (f) => { setErr(""); try { await f(); } catch (e) { setErr(e.message); } };
  if (!d) return <p className="text-muted">{err ? `⚠️ ${err}` : "Loading…"}</p>;
  const x = open && { m: kinds.find((m) => m.kind === open[0]), lang: open[1], s: d[open[0]]?.[open[1]], mk: making[open[0]]?.[open[1]], pct: busy[open.join(".")] }, langName = (id) => EX_LANGS.find(([l]) => l === id)[1];
  const send = (body) => act(async () => setMaking((await adminPost("samples/make", body)).making || {}));
  const can = kinds.filter((m) => !whyNot[m.kind] && d[m.kind]), missing = can.flatMap((m) => EX_LANGS.filter(([id]) => !d[m.kind]?.[id] && !["words", "film", "working", "ordering"].includes(making[m.kind]?.[id]?.status)).map(([id]) => [m.kind, id]));
  const sum = ready.reduce((n, m) => n + (m.cost || 0), 0), noCost = ready.some((m) => m.cost == null), sameNumbers = (p, q) => (p.match(/\d+/g) || []).sort().join() === (q.match(/\d+/g) || []).sort().join();
  const box = x?.mk, rows = (box?.rows || []).map((y) => ({ ...y, text: edits[open.join(".")]?.[y.at] ?? y.text })), write = (at, text) => setEdits((e) => ({ ...e, [open.join(".")]: { ...(e[open.join(".")] || {}), [at]: text } }));
  const nothing = Object.entries(whyNot).filter(([k]) => d[k] && kinds.some((m) => m.kind === k));
  return (
    <div className="grid min-w-0 grid-cols-1 gap-8">
      <section className="min-w-0">
        <p className="mb-4 max-w-3xl text-muted">Every visitor sees the examples in his own language. An empty box shows the English one. Tap a box to watch, change or fill it.</p>
        {err && !x && <p role="alert" className="mb-3 font-bold text-accent">⚠️ {err}</p>}
        <div className="card mb-5 grid min-w-0 gap-3 p-4" data-all-languages>
          <p className="text-lg font-bold">🌍 All examples in every language</p>
          <p className="text-sm text-muted">1. Our AI writes the missing words (a few cents). 2. You or a friend read them: tap a box that says “📝 read”. 3. You make the films. Nothing is made before you tap.</p>
          <div className="flex flex-wrap items-center gap-3">
            {missing.length > 0 && <button type="button" className={ready.length ? "btn-line py-2" : "btn-brand py-2"} disabled={writing > 0} onClick={() => send({ all: "words" })}>1. Write all {missing.length} missing</button>}
            {writing > 0 && <b role="status" className="text-brand">⏳ Our AI is writing: {writing} left…</b>}
            {ready.length > 0 && <button type="button" className="btn-brand py-2" disabled={writing > 0} onClick={() => window.confirm(`Make ${ready.length} film${ready.length === 1 ? "" : "s"} now? Our cost: about ${money(sum)}${noCost ? " or more" : ""}. They are made one after the other. Did somebody read the words?`) && send({ all: "go" })}>2. Make all {ready.length} · 👑 our cost about {money(sum)}{noCost ? " or more" : ""}</button>}
            {!missing.length && !writing && !ready.length && <b className="text-good">✅ Every example that can be translated is there or is being made.</b>}
          </div>
          {nothing.length > 0 && <p className="text-sm font-bold">⚠️ Not possible yet for {nothing.map(([k]) => kinds.find((m) => m.kind === k).title).join(", ")}: these are uploaded files. Tap one of their empty boxes to see what to do.</p>}
        </div>
        <div className="card overflow-x-auto p-0"><table className="w-full min-w-[640px] text-left">
          <thead className="border-b-2 border-line text-sm text-muted"><tr><th className="p-3">Example</th>{EX_LANGS.map(([id, n]) => <th key={id} className="p-3">{n}</th>)}</tr></thead>
          <tbody>{kinds.map((m) => <tr key={m.kind} className="border-b border-line"><th scope="row" className="p-3 font-bold">{m.pic} {m.title}</th>
            {EX_LANGS.map(([id]) => { const s = d[m.kind]?.[id], mk = making[m.kind]?.[id], pct = busy[`${m.kind}.${id}`]; return (
              <td key={id} className="p-2"><button type="button" aria-label={`${m.title} in ${id}`} onClick={() => { setOpen([m.kind, id]); setTitle(""); setErr(""); }} className={`w-full rounded-lg border px-3 py-2 text-sm font-bold ${mk?.status === "words" ? "border-sun text-sun" : s ? "border-good text-good" : "border-dashed border-line text-muted hover:border-brand"}`}>{pct !== undefined ? `${pct}%` : mk?.status === "words" ? "📝 read" : mk && mk.status !== "failed" ? (mk.status === "film" ? `⏳ ${mk.progress || 0}%` : "⏳ writing") : mk ? "⚠️ failed" : s ? "▶ ready" : "+ add"}</button></td>); })}</tr>)}</tbody></table></div>
      </section>
      {x && <div className="fixed inset-0 z-50 overflow-y-auto bg-black/70 p-3 sm:p-8" onClick={(e) => e.target === e.currentTarget && setOpen(null)}>
        <section role="dialog" aria-modal="true" aria-label={`${x.m.title} in ${langName(x.lang)}`} className="card mx-auto grid w-full min-w-0 max-w-3xl grid-cols-1 gap-4 p-5" style={{ background: "#0b1322" }} data-example>
          <div className="flex items-start justify-between gap-3"><h2 className="text-xl font-bold">{x.m.pic} {x.m.title} · {langName(x.lang)}</h2><button type="button" className="btn-line shrink-0 px-4 py-2" onClick={() => setOpen(null)}>✕ Close</button></div>
          {err && <p role="alert" className="font-bold text-accent">⚠️ {err}</p>}
          {x.s && <><div className="aspect-video w-full overflow-hidden rounded-xl bg-black">{x.m.kind === "voice" ? <div className="flex h-full items-center p-4"><audio src={x.s.url} controls className="w-full" /></div> : <video src={x.s.url} controls playsInline preload="metadata" className="h-full w-full" />}</div><p className="text-muted">{x.s.title || "(no title)"}</p></>}
          {!x.s && !box?.rows && <p className="text-muted">No example yet: visitors see the English one.</p>}
          {box?.status === "failed" && <p role="alert" className="font-bold text-accent">⚠️ {box.error || "It did not work."}</p>}
          {["working", "ordering"].includes(box?.status) && <p role="status" className="text-lg font-bold text-brand">⏳ {box.status === "working" ? `Our AI writes the words in ${langName(x.lang)}… (about 1 minute)` : "The order is being made…"} You can close this window.</p>}
          {box?.status === "film" && <p role="status" className="text-lg font-bold text-brand">⏳ {box.progress || 0}%{box.step ? ` · ${box.step}` : ""}<span className="mt-1 block text-base font-normal text-muted">It comes here by itself. You can close this window.</span></p>}
          {!x.s && whyNot[x.m.kind] && <div className="rounded-xl border-2 border-sun p-4"><p className="font-bold">We cannot translate this one yet</p><p className="mt-1">{whyNot[x.m.kind]}</p></div>}
          {!x.s && !whyNot[x.m.kind] && (!box || box.status === "failed") && !box?.rows && <div><button type="button" className="btn-brand w-full py-3" onClick={() => send({ kind: x.m.kind, lang: x.lang })}>🌍 Write it in {langName(x.lang)}</button><p className="mt-1 text-sm text-muted">Our AI writes the words first (a few cents). You read them and see our cost. The film is made only when you tap again.</p></div>}
          {box?.rows && ["words", "failed"].includes(box.status) && <div className="grid min-w-0 grid-cols-1 gap-3" data-words>
            <p className="font-bold">📝 Read the words. Somebody who speaks {langName(x.lang)} should correct them here.</p>
            <div className="grid max-h-[50vh] min-w-0 grid-cols-1 gap-3 overflow-y-auto rounded-xl border border-line p-3">{rows.map((y) => { const long = y.max && y.text.length > y.max, num = !sameNumbers(y.was, y.text), empty = y.say && !y.text.trim(); return (
              <div key={y.at} className="grid min-w-0 gap-2 border-b border-line pb-3 sm:grid-cols-2"><div className="min-w-0"><p className="text-xs font-bold text-muted">{y.label}</p><p className="whitespace-pre-wrap break-words font-geez">{y.was}</p></div>
                <label className="min-w-0"><span className="sr-only">{y.label} in {langName(x.lang)}</span><textarea className="input w-full font-geez text-base" rows={Math.min(6, Math.max(1, Math.ceil(y.text.length / 38)))} value={y.text} onChange={(e) => write(y.at, e.target.value)} />
                  {(long || num || empty) && <span className="mt-1 block text-sm font-bold text-accent">⚠️ {empty ? "The voice has nothing to say here." : long ? `Too long for the screen: ${y.text.length} of ${y.max} letters. The end will be cut.` : "The numbers are not the same as on the left. Please check."}</span>}</label></div>); })}</div>
            <button type="button" className="btn-brand w-full py-3" disabled={rows.some((y) => y.say && !y.text.trim())} onClick={() => send({ kind: x.m.kind, lang: x.lang, go: true, rows: rows.map(({ at, text }) => ({ at, text })) })}>✅ The words are good: make it · 👑 our cost {box.cost == null ? "not known" : `about ${money(box.cost)}`}</button>
            <p className="text-sm text-muted">{x.m.kind === "ad" ? "The design, photos, colors and numbers stay. The voice is new, and the presenter is drawn again so his lips fit. Pictures of your app stay as they are." : x.m.kind === "voice" ? "The same text, read in the new language." : "The same pictures, clips, 3D and music. The voice and the words on the screen are new. An old film has no saved moving clips: they are made again, and that is in the cost."}</p>
            <button type="button" className="justify-self-start text-sm font-bold text-brand underline" onClick={() => { if (window.confirm("Throw these words away and write them again?")) act(async () => { await adminPost("samples/make", { kind: x.m.kind, lang: x.lang, drop: true }); setEdits((e) => ({ ...e, [open.join(".")]: undefined })); setMaking((await adminPost("samples/make", { kind: x.m.kind, lang: x.lang })).making || {}); }); }}>🔁 Write them again</button>
          </div>}
          <details className="min-w-0" open={Boolean(x.s)}><summary className="cursor-pointer text-sm font-bold text-muted">{x.s ? "Change or remove this example" : "Or upload a finished file"}</summary>
          <input className="input mt-3" maxLength={80} placeholder="Title (you can leave it empty)" value={title} onChange={(e) => setTitle(e.target.value)} />
          <div className="mt-2 flex flex-wrap gap-2"><label className={`btn-line cursor-pointer py-2 ${x.pct !== undefined ? "opacity-60" : ""}`}>{x.pct !== undefined ? `Uploading… ${x.pct}%` : x.s ? "Change the video" : "Upload a video"}<input type="file" accept={x.m.kind === "voice" ? "audio/mpeg,.mp3" : "video/mp4,.mp4"} className="hidden" disabled={x.pct !== undefined} onChange={(e) => { upload(x.m.kind, x.lang, e.target.files[0]); e.target.value = ""; }} /></label>
            {x.s && <button type="button" className="btn-line py-2" onClick={() => { if (window.confirm("Remove this example?")) act(async () => { setD((await adminPost("samples", { action: "remove", kind: x.m.kind, lang: x.lang })).have || {}); load(); }); }}>Remove</button>}</div>
          {x.s?.upload && <p className="mt-2 text-sm text-muted">This is an uploaded file. To translate it, choose the film you made in the Studio: Orders → “⭐ Use as sample”.</p>}</details>
        </section></div>}
      <Ideas />
    </div>
  );
}

function Ideas() { // 🔁 Dec 31: ready-made pictures for visitors; many pictures for one idea, every tap shows the next one
  const [list, setList] = useState(null), [err, setErr] = useState(""), [busy, setBusy] = useState(""), [pick, setPick] = useState(null), [mine, setMine] = useState([]), [more, setMore] = useState(""), [name, setName] = useState(""), [words, setWords] = useState(null);
  useEffect(() => { adminGet("ideas").then((r) => setList(r.ideas || [])).catch((e) => setErr(e.message)); }, []);
  const save = async (l, say, write = false) => { setBusy(say); setErr(""); try { const r = await adminPost("ideas", { ideas: l.map(({ id, text, pics }) => ({ id, text, pics })), ...(write ? { write: true } : {}) }); setList(r.ideas); return r.ideas; } catch (e) { setErr(e.message); return null; } finally { setBusy(""); } };
  const load = async (before = "") => { setBusy("Loading your pictures…"); try { const r = await adminGet(`ideas/pictures${before ? `?before=${before}` : ""}`); setMine((o) => (before ? [...o, ...r.pics] : r.pics)); setMore(r.next || ""); } catch (e) { setErr(e.message); } setBusy(""); };
  if (!list) return <p className="text-muted">{err ? `⚠️ ${err}` : "Loading…"}</p>;
  const at = pick && list.find((x) => x.id === pick);
  return (
    <section className="min-w-0" data-ideas-admin><h2 className="text-2xl font-bold">🔁 Ready-made pictures for visitors</h2>
      <p className="mb-4 mt-1 max-w-3xl text-muted">A visitor taps an idea and gets a picture at once. It costs us nothing. Give one idea many pictures (5 to 7): two friends then see different ones. Only AI pictures from your own films. Pick different subjects, not only war.</p>
      {err && <p role="alert" className="mb-3 font-bold text-accent">⚠️ {err}</p>}{busy && <p role="status" className="mb-3 font-bold text-brand">⏳ {busy}</p>}
      <div className="grid min-w-0 grid-cols-1 gap-3">{list.map((x) => (
        <div key={x.id} className="card min-w-0 p-4"><div className="flex flex-wrap items-center gap-3"><b className="text-lg">{x.text.en}</b><span className="min-w-0 truncate font-geez text-sm text-muted">{EX_LANGS.slice(1).map(([l]) => x.text[l]).filter(Boolean).join(" · ")}</span>
          <span className="ml-auto flex flex-wrap gap-3 text-sm font-bold"><button type="button" className="text-brand" onClick={() => setWords(words?.id === x.id ? null : { ...x })}>✏️ Words</button><button type="button" className="text-brand" onClick={() => { setPick(pick === x.id ? null : x.id); if (!mine.length) load(); }}>🖼️ Add pictures</button><button type="button" className="text-accent" onClick={() => { if (window.confirm(`Remove “${x.text.en}”?`)) save(list.filter((y) => y !== x), "Saving…"); }}>Remove</button></span></div>
          {words?.id === x.id && <div className="mt-3 grid gap-2 sm:grid-cols-2">{EX_LANGS.map(([l, n]) => <label key={l} className="text-sm font-bold text-muted">{n}<input className="input mt-1 py-2 font-geez text-ink" maxLength={60} value={words.text[l] || ""} onChange={(e) => setWords({ ...words, text: { ...words.text, [l]: e.target.value } })} /></label>)}<button type="button" className="btn-brand self-end py-2" onClick={async () => { if (await save(list.map((y) => (y.id === x.id ? { ...y, text: words.text } : y)), "Saving…")) setWords(null); }}>Save the words</button></div>}
          <div className="mt-3 flex flex-wrap gap-2">{x.pics.map((k, i) => <span key={k} className="relative"><img src={x.urls?.[i]} alt="" className="h-20 w-36 rounded-lg bg-black object-cover" /><button type="button" aria-label="Remove this picture" className="absolute right-1 top-1 rounded bg-black/75 px-1.5 text-sm font-bold text-white" onClick={() => save(list.map((y) => (y === x ? { ...y, pics: y.pics.filter((z) => z !== k) } : y)), "Saving…")}>✕</button></span>)}{!x.pics.length && <span className="text-sm font-bold text-accent">No picture yet: visitors do not see this idea.</span>}</div>
          {at?.id === x.id && <div className="mt-4 border-t border-line pt-3"><p className="font-bold">Tap the pictures that fit. They come from your own films.</p><div className="mt-2 grid max-h-[420px] grid-cols-2 gap-2 overflow-y-auto sm:grid-cols-4 lg:grid-cols-6">{mine.filter((p) => !x.pics.includes(p.key)).map((p) => <button key={p.key} type="button" title={p.title} className="overflow-hidden rounded-lg border border-line hover:border-brand" onClick={() => save(list.map((y) => (y.id === x.id ? { ...y, pics: [...y.pics, p.key] } : y)), "Saving…")}><img src={p.url} alt={p.title} loading="lazy" className="aspect-video w-full object-cover" /></button>)}</div>
            <div className="mt-3 flex flex-wrap gap-2">{more && <button type="button" className="btn-line py-1.5" onClick={() => load(more)}>Older films</button>}<button type="button" className="btn-brand py-1.5" onClick={() => setPick(null)}>✓ Done</button></div></div>}
        </div>))}</div>
      <form className="mt-4 flex max-w-2xl flex-wrap gap-2" onSubmit={async (e) => { e.preventDefault(); if (!name.trim()) return; const l = await save([...list, { text: { en: name.trim() }, pics: [] }], "Our AI writes it in the other 4 languages…", true); if (l) { setName(""); setPick(l[l.length - 1].id); if (!mine.length) load(); } }}>
        <input className="input min-w-0 flex-1 py-2" maxLength={60} placeholder="New idea in English, for example: A bedtime story in the village" value={name} onChange={(e) => setName(e.target.value)} /><button type="submit" className="btn-brand py-2" disabled={!name.trim() || Boolean(busy)}>+ Add</button></form>
    </section>
  );
}

// 🎵 Dec 17 (Fik: "I need a better UI for the folders"): like folders on a computer — the folder list on the left
// (with how many songs, empty ones in red), the chosen folder's songs on the right. Add a library song to the folder
// in one click, take it out in one click, upload new songs straight into it. "All songs" keeps every song with all its
// folders (the old view), delete and the source.
const FOLDER_GROUPS = [
  { name: "Openings & endings", ids: ["intro", "outro", "news_intro", "news_outro"] },
  { name: "By kind of video", ids: ["news", "ad", "docu", "kids"] },
  { name: "Movie moods", ids: ["movie_happy", "movie_calm", "movie_sad", "movie_action", "movie_suspense"] },
  { name: "Special", ids: ["moments"] },
];
const FOLDER_USE = {
  intro: "Plays under the 🎬 Opening title of stories, documentaries, cartoons and series.",
  outro: "Plays under the 🏁 Closing (the end, lesson, credits).",
  news_intro: "Opens every news bulletin.", news_outro: "Closes every news bulletin.",
  news: "Plays softly under the news.", ad: "Plays under ads — keep these soft or bright, not rocky.",
  docu: "Calm music under documentaries.", kids: "Calm and happy parts of cartoons.",
  movie_happy: "Happy parts of stories.", movie_calm: "Calm parts of stories (the most used).",
  movie_sad: "Sad scenes (also used as a short 🎵 cue).", movie_action: "Running, chasing, storms (also a short 🎵 cue).",
  movie_suspense: "Fear, darkness, waiting (also a short 🎵 cue).", moments: "⚡ Special moments the creator marks.",
};

function Music() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [f, setF] = useState({ files: [], title: "", folders: [], source: "" });
  const [done, setDone] = useState("");
  const [sel, setSel] = useState("all");          // the folder on the right ("all" = every song)
  const [adding, setAdding] = useState(false);    // "➕ Add songs to this folder" list open
  const [openFolders, setOpenFolders] = useState(null); // song whose folder ticks are open
  const [upload, setUpload] = useState(false);
  const [playing, setPlaying] = useState(null);
  const player = useRef(null);
  const load = () => adminGet("music").then(setD).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  // many songs at once: each gets its file name as its name (rename later), the same folders and source
  const nameOf = (file) => file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim().slice(0, 80);
  const add = async () => {
    setErr(""); setBusy(true); setDone("");
    let n = 0;
    for (const file of f.files) {
      try {
        setDone(`Uploading ${n + 1} of ${f.files.length}: ${file.name}`);
        setD(await musicAdd(file, f.files.length === 1 && f.title.trim() ? f.title : nameOf(file), f.folders, f.source));
        n += 1;
      } catch (e) { setErr(`${file.name}: ${e.message}`); }
    }
    setDone(`✅ ${n} song(s) added.`);
    setF({ files: [], title: "", folders: f.folders, source: f.source });
    setBusy(false);
  };
  const save = async (data) => { try { setD(await adminPost("music", data)); } catch (e) { setErr(e.message); } };
  const del = (t) => window.confirm(`Delete “${t.title}” from the music library (all folders)?`) && save({ delete: t.id });
  const putIn = (t, folder) => save({ id: t.id, folders: [...t.folders, folder] });
  const takeOut = (t, folder) => save({ id: t.id, folders: t.folders.filter((x) => x !== folder) });
  const play = (t) => {
    const a = player.current;
    if (!a) return;
    if (playing === t.id) { a.pause(); setPlaying(null); return; }
    a.src = t.url; a.play().catch(() => {}); setPlaying(t.id);
  };
  const folderName = (id) => MUSIC_FOLDERS.find((x) => x.id === id)?.name || id;
  const count = (id) => (d ? d.tracks.filter((t) => t.folders.includes(id)).length : 0);
  const empty = d ? MUSIC_FOLDERS.filter((x) => !d.tracks.some((t) => t.folders.includes(x.id))) : [];
  const shown = !d ? [] : sel === "all" ? d.tracks : d.tracks.filter((t) => t.folders.includes(sel));
  const others = !d || sel === "all" ? [] : d.tracks.filter((t) => !t.folders.includes(sel));

  // 🎵 what the GPU heard (or the owner set): click to change — 🌸 soft → 🙂 medium → 🔥 energetic; 🥁 drums on/off
  const FEEL = { soft: "🌸 Soft", medium: "🙂 Medium", energetic: "🔥 Energetic" };
  const nextFeel = { soft: "medium", medium: "energetic", energetic: "soft" };
  const Feel = ({ t }) => (
    <span className="flex items-center gap-1">
      <button className={`rounded-full px-2 py-0.5 text-xs font-extrabold ${t.feel === "energetic" ? "bg-accent text-white" : t.feel === "soft" ? "bg-good text-white" : t.feel ? "bg-sun text-ink" : "border border-line text-muted"}`}
        title={t.feel ? `${t.feel_by === "owner" ? "You set this" : `Heard by our GPU${t.bpm ? ` · ${t.bpm} BPM · energy ${t.energy}` : ""}`} — click to change` : "Not measured yet (the GPU listens next time it starts) — click to set it yourself"}
        onClick={() => save({ id: t.id, feel: nextFeel[t.feel] || "soft" })}>{FEEL[t.feel] || "? feel"}</button>
      <button className={`rounded-full px-2 py-0.5 text-xs font-extrabold ${t.drums ? "bg-ink text-white" : "border border-line text-muted"}`}
        title="Strong drums / beat — click to change" onClick={() => save({ id: t.id, drums: !t.drums })}>🥁{t.drums ? " drums" : ""}</button>
    </span>
  );

  const Row = ({ t, inFolder }) => (
    <div className="border-b border-line p-3 last:border-0">
      <div className="flex flex-wrap items-center gap-3">
        <button className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full ${playing === t.id ? "bg-brand text-white" : "bg-soft text-ink"}`}
          onClick={() => play(t)} aria-label={playing === t.id ? "Pause" : "Play"}>{playing === t.id ? "❚❚" : "▶"}</button>
        <div className="min-w-[12rem] flex-1">
          <p className="flex flex-wrap items-center gap-2 font-bold">{t.title} <Feel t={t} /></p>
          <div className="mt-1 flex flex-wrap gap-1">
            {t.folders.length === 0 && <span className="text-xs font-bold text-accent">Not in any folder — automatic music will not use it</span>}
            {t.folders.map((x) => <span key={x} className="rounded-full bg-soft px-2 py-0.5 text-xs font-bold text-ink">{folderName(x)}</span>)}
          </div>
        </div>
        {inFolder
          ? <button className="btn-line px-3 py-1.5 text-sm" onClick={() => takeOut(t, sel)}>➖ Take out of this folder</button>
          : <>
              <button className="btn-line px-3 py-1.5 text-sm" onClick={() => setOpenFolders(openFolders === t.id ? null : t.id)}>📁 Folders</button>
              <button className="px-2 text-sm font-bold text-accent" onClick={() => del(t)}>🗑 Delete</button>
            </>}
      </div>
      {openFolders === t.id && !inFolder && (
        <div className="mt-3 rounded-xl bg-soft/40 p-3">
          <Folders value={t.folders} onChange={(folders) => save({ id: t.id, folders })} />
          <p className="mt-2 text-xs text-muted">From: {t.source} · added {day(t.created)}</p>
        </div>
      )}
    </div>
  );

  return (
    <div className="grid gap-6 lg:grid-cols-[17rem_1fr]">
      <audio ref={player} onEnded={() => setPlaying(null)} className="hidden" />
      {/* 📁 the folders */}
      <div className="card h-fit p-3">
        <button className={`mb-2 flex w-full items-center justify-between rounded-xl px-3 py-2 text-left font-extrabold ${sel === "all" ? "bg-brand text-white" : "hover:bg-soft"}`}
          onClick={() => { setSel("all"); setAdding(false); }}>
          <span>🎵 All songs</span><span>{d ? d.tracks.length : "…"}</span>
        </button>
        {FOLDER_GROUPS.map((g) => (
          <div key={g.name} className="mb-2">
            <p className="px-3 pb-1 pt-2 text-xs font-extrabold uppercase tracking-wide text-muted">{g.name}</p>
            {g.ids.map((id) => {
              const n = count(id);
              return (
                <button key={id} className={`flex w-full items-center justify-between rounded-xl px-3 py-1.5 text-left text-sm font-bold ${sel === id ? "bg-brand text-white" : "hover:bg-soft"}`}
                  onClick={() => { setSel(id); setAdding(false); }}>
                  <span>{folderName(id)}</span>
                  <span className={`rounded-full px-2 text-xs ${n === 0 ? "bg-accent text-white" : sel === id ? "bg-white/20" : "bg-soft text-ink"}`}>{d ? (n === 0 ? "empty" : n) : "…"}</span>
                </button>
              );
            })}
          </div>
        ))}
      </div>

      {/* 🎶 the songs of the chosen folder */}
      <div className="grid h-fit gap-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h3 className="text-2xl font-bold">{sel === "all" ? "🎵 All songs" : folderName(sel)}</h3>
            <p className="text-muted">{sel === "all" ? "Every song in the library. 📁 Folders shows and changes where a song is used." : FOLDER_USE[sel]}</p>
            <p className="text-xs text-muted">🌸 / 🙂 / 🔥 and 🥁 = what our GPU heard in each song (click to correct it). Soft folders pick 🌸 first; action and ⚡ moments pick 🔥 with 🥁 first.</p>
          </div>
          <div className="flex gap-2">
            {sel !== "all" && <button className="btn-line py-2" onClick={() => setAdding(!adding)}>{adding ? "Done adding" : "➕ Add songs from the library"}</button>}
            <button className="btn-brand py-2" onClick={() => { setUpload(!upload); setF((x) => ({ ...x, folders: sel === "all" ? x.folders : [sel] })); }}>⬆️ Upload new songs</button>
          </div>
        </div>
        {err && <p className="font-bold text-accent">⚠️ {err}</p>}
        {sel === "all" && empty.length > 0 && d?.tracks.length > 0 && (
          <p className="text-sm font-bold text-accent">Empty folders: {empty.map((x) => x.name).join(", ")} — a nearby folder is used instead.</p>
        )}

        {upload && (
          <div className="card grid gap-3 p-5">
            <p className="text-lg font-bold">⬆️ Upload new songs{sel !== "all" ? ` into ${folderName(sel)}` : ""}</p>
            <input type="file" multiple accept="audio/mpeg,audio/mp4,audio/x-m4a,audio/wav,.mp3,.m4a,.wav" onChange={(e) => {
              const files = Array.from(e.target.files || []);
              setF({ ...f, files, title: files.length === 1 ? nameOf(files[0]) : "" });
            }} />
            <p className="text-xs text-muted">Tip: hold Ctrl and click to pick many songs at once.</p>
            {f.files.length === 1 && <input className="input" maxLength={80} placeholder="Name, e.g. Happy morning" value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />}
            {f.files.length > 1 && <p className="text-sm font-bold">{f.files.length} songs picked — each keeps its file name.</p>}
            <p className="text-sm font-bold">Folders</p>
            <Folders value={f.folders} onChange={(folders) => setF({ ...f, folders })} />
            <input className="input" maxLength={200} placeholder="Where it is from, e.g. YouTube Audio Library" value={f.source} onChange={(e) => setF({ ...f, source: e.target.value })} />
            <button className="btn-brand" disabled={busy || !f.files.length || !f.source.trim() || !f.folders.length} onClick={add}>{busy ? "Uploading…" : `Add ${f.files.length > 1 ? f.files.length + " songs" : ""} to the library`}</button>
            {done && <p className="text-sm font-bold">{done}</p>}
            <p className="text-xs text-muted">MP3, M4A or WAV, up to 20 MB. Free sources: YouTube Audio Library (“no attribution required”), Pixabay Music.</p>
          </div>
        )}

        {adding && (
          <div className="card p-0">
            <p className="border-b border-line p-3 font-extrabold">➕ Songs from your library not yet in {folderName(sel)} — ▶ listen, then add</p>
            {others.length === 0 ? <p className="p-4 text-muted">Every song is already in this folder.</p> : others.map((t) => (
              <div key={t.id} className="flex flex-wrap items-center gap-3 border-b border-line p-3 last:border-0">
                <button className={`flex h-9 w-9 items-center justify-center rounded-full ${playing === t.id ? "bg-brand text-white" : "bg-soft text-ink"}`} onClick={() => play(t)}>{playing === t.id ? "❚❚" : "▶"}</button>
                <span className="flex flex-1 flex-wrap items-center gap-2 font-bold">{t.title} <Feel t={t} /></span>
                <button className="btn-brand px-3 py-1.5 text-sm" onClick={() => putIn(t, sel)}>➕ Add</button>
              </div>
            ))}
          </div>
        )}

        {!d ? <p className="text-muted">Loading…</p> : shown.length === 0 ? (
          <div className="card p-8 text-lg text-muted">{sel === "all" ? "No music yet. Press ⬆️ Upload new songs." : "This folder is empty. Press ➕ Add songs from the library, or ⬆️ Upload new songs."}</div>
        ) : (
          <div className="card p-0">
            {shown.map((t) => <Row key={t.id} t={t} inFolder={sel !== "all"} />)}
          </div>
        )}
      </div>
    </div>
  );
}

function Health() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = (run) => { setBusy(true); (run ? adminPost("health", {}) : adminGet("health")).then(setD).catch((e) => setErr(e.message)).finally(() => setBusy(false)); };
  useEffect(() => { load(false); }, []);
  if (err) return <p className="font-bold text-accent">⚠️ {err}</p>;
  if (!d) return <p className="text-muted">Loading…</p>;
  const bad = d.checks.filter((c) => !c.ok);
  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-center gap-3">
        <span className={`text-2xl font-bold ${bad.length ? "text-accent" : "text-good"}`}>{bad.length ? `⚠️ ${bad.length} thing(s) need a look` : "✅ All good"}</span>
        <span className="text-muted">last check {time(d.last_run)} · checks run every 15 minutes · alerts go to {d.owners.join(", ") || "nobody yet (add yourself in Team)"}</span>
        <button className="btn-line py-2" onClick={() => load(true)} disabled={busy}>{busy ? "Checking…" : "🔄 Check now"}</button>
      </div>
      <div className="card p-0">
        {d.checks.map((c) => (
          <div key={c.key} className="flex gap-3 border-b border-line p-4 last:border-0">
            <span>{c.ok ? "✅" : "⚠️"}</span><span className={c.ok ? "" : "font-bold text-accent"}>{c.text}</span>
          </div>
        ))}
      </div>
      {d.email && (
        <div className="grid gap-4 md:grid-cols-4">
          <Stat label="📧 Email status" value={d.email.status || "?"} note={d.email.production ? "out of the sandbox" : "sandbox"} />
          <Stat label="Sent in 24 hours" value={d.email.sent_24h ?? "—"} note={`limit ${d.email.per_day ?? "?"} a day`} />
          <Stat label="Bounces" value={`${d.email.bounce_rate}%`} note="keep under 2% (AWS warns at 5%)" />
          <Stat label="Complaints" value={`${d.email.complaint_rate}%`} note="keep under 0.08%" />
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <p className="mb-2 font-bold">🖥️ Server errors (last 24 hours)</p>
          {d.server_errors.length === 0 ? <p className="text-muted">None 🎉</p> : (
            <pre className="max-h-80 overflow-auto whitespace-pre-wrap text-xs">{d.server_errors.map((e) => `${time(e.at)}  ${e.text}`).join("\n\n")}</pre>
          )}
        </div>
        <div className="card p-5">
          <p className="mb-2 font-bold">🎛️ GPU machine log (last lines)</p>
          {d.gpu_log.length === 0 ? <p className="text-muted">No log yet (the GPU has not run).</p> : (
            <pre className="max-h-80 overflow-auto whitespace-pre-wrap text-xs">{d.gpu_log.join("\n")}</pre>
          )}
        </div>
      </div>
      <p className="text-sm text-muted">CloudShell keeps no history, so the real logs are here: the Studio server (CloudWatch) and the GPU machine.</p>
    </div>
  );
}

function Team({ me }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [f, setF] = useState({ email: "", name: "", role: "staff", areas: ["customers"] });
  const load = () => adminGet("team").then(setD).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const save = async (data) => {
    setErr("");
    try { await adminPost("team", data); setF({ email: "", name: "", role: "staff", areas: ["customers"] }); await load(); } catch (e) { setErr(e.message); }
  };
  const tick = (a) => setF({ ...f, areas: f.areas.includes(a) ? f.areas.filter((x) => x !== a) : [...f.areas, a] });
  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
      <div className="card overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b-2 border-line text-muted"><tr><th className="p-3">Person</th><th className="p-3">Access</th><th className="p-3">Can see</th><th className="p-3"></th></tr></thead>
          <tbody>
            {(d?.members || []).map((m) => (
              <tr key={m.email} className="border-b border-line">
                <td className="p-3"><b>{m.name || m.email.split("@")[0]}</b><br /><span className="text-muted">{m.email}</span></td>
                <td className="p-3 font-bold">{m.role === "owner" ? "👑 Owner" : m.role === "admin" ? "🔑 Admin (full)" : "🧩 Staff (partial)"}</td>
                <td className="p-3">{m.role === "staff" ? m.areas.map((a) => AREA_NAMES[a]).join(", ") || "nothing yet" : "everything"}</td>
                <td className="p-3">{m.email !== me.email && <button className="font-bold text-accent" onClick={() => save({ email: m.email, remove: true })}>Remove</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="card h-fit p-5">
        <p className="mb-3 text-lg font-bold">➕ Give someone access</p>
        <p className="mb-3 text-sm text-muted">They log in with this email (they must confirm it). Then they see the Owner page.</p>
        <input className="input mb-2" placeholder="Their email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} />
        <input className="input mb-3" placeholder="Name (optional)" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />
        {[["staff", "🧩 Staff — only the parts I tick"], ...(me.role === "owner" ? [["admin", "🔑 Admin — full access"], ["owner", "👑 Owner — full access + team"]] : [])].map(([id, label]) => (
          <label key={id} className="mb-1 flex items-center gap-2 font-bold"><input type="radio" name="role" checked={f.role === id} onChange={() => setF({ ...f, role: id })} /> {label}</label>
        ))}
        {f.role === "staff" && (
          <div className="mt-2 grid grid-cols-2 gap-1 rounded-2xl bg-soft p-3">
            {Object.entries(AREA_NAMES).map(([a, n]) => (
              <label key={a} className="flex items-center gap-2 text-sm"><input type="checkbox" checked={f.areas.includes(a)} onChange={() => tick(a)} /> {n}</label>
            ))}
          </div>
        )}
        <button className="btn-brand mt-4 w-full" onClick={() => save(f)} disabled={!f.email}>Save access</button>
        {err && <p className="mt-3 font-bold text-accent">⚠️ {err}</p>}
      </div>
    </div>
  );
}

export default function OwnerPage() {
  const [me, setMe] = useState(null);
  const [err, setErr] = useState("");
  const [tab, setTabState] = useState("overview");
  const [small, setSmall] = useState(false), [slide, setSlide] = useState(false); // small = only the icons (computer) · slide = the open menu on a phone
  useEffect(() => { try { setSmall(localStorage.getItem(FOLD) === "1"); } catch (e) { /* fine */ } }, []);
  const fold = () => setSmall((v) => { try { localStorage.setItem(FOLD, v ? "0" : "1"); } catch (e) { /* fine */ } return !v; });
  const setTab = (id) => { setTabState(id); setSlide(false); try { window.history.replaceState(null, "", `?tab=${id}`); } catch (e) { /* fine */ } window.scrollTo(0, 0); }; // (a reload stays on this page)
  useEffect(() => { if (!slide) return undefined; const f = (e) => e.key === "Escape" && setSlide(false); window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f); }, [slide]);
  useEffect(() => {
    if (!signedIn()) return setErr("login");
    adminGet("me").then((m) => {
      setMe(m);
      const want = new URLSearchParams(window.location.search).get("tab");
      const can = (t) => m.areas.includes(t.area || t.id);
      setTab(TABS.some((t) => t.id === want && can(t)) ? want : TABS.find((t) => can(t) && !t.soon)?.id || "overview");
    }).catch((e) => setErr(e.message));
  }, []);
  const tabs = useMemo(() => TABS.filter((t) => me?.areas.includes(t.area || t.id) && (!t.owner || me.role === "owner")), [me]);

  const shown = GROUPS.map(([name, ids]) => [name, ids.map((id) => tabs.find((t) => t.id === id)).filter(Boolean)]).filter(([, l]) => l.length), here = TABS.find((t) => t.id === tab);
  const menu = (thin) => (
    <nav aria-label="Owner menu" className="grid gap-4 p-3">{shown.map(([name, l]) => (
      <div key={name || "top"} className="grid gap-1">{name && (thin ? <hr className="border-line" /> : <p className="px-3 text-xs font-bold text-muted">{name}</p>)}
        {l.map((t) => <button key={t.id} type="button" title={thin ? t.name : undefined} aria-label={t.name} aria-current={tab === t.id ? "page" : undefined} onClick={() => setTab(t.id)} className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-left font-bold ${thin ? "justify-center" : ""} ${tab === t.id ? "bg-brand/15 text-brand" : "text-ink hover:bg-soft"}`}><span aria-hidden="true" className="text-lg leading-none">{t.icon}</span>{!thin && t.name}</button>)}</div>))}</nav>);

  return (
    <>
      <SiteHeader area="studio" />
      <div className="flex min-h-screen items-stretch">
        {me && (
          <aside data-admin-menu={small ? "small" : "open"} className={`sticky top-0 hidden h-screen shrink-0 flex-col overflow-y-auto border-r border-line bg-panel lg:flex ${small ? "w-[72px]" : "w-60"}`}>
            <div className={`flex items-center gap-2 px-3 pt-4 ${small ? "justify-center" : "justify-between"}`}>{!small && <b className="px-3 font-display text-lg">Owner page</b>}
              <button type="button" aria-label={small ? "Open the menu" : "Fold the menu"} aria-expanded={!small} onClick={fold} className="rounded-lg border border-line px-2.5 py-1.5 font-bold hover:border-brand">{small ? "»" : "«"}</button></div>
            {menu(small)}
          </aside>)}
        {me && slide && <div className="fixed inset-0 z-50 bg-black/60 lg:hidden" onClick={() => setSlide(false)}><div role="dialog" aria-label="Owner menu" data-admin-slide className="h-full w-72 max-w-[85vw] overflow-y-auto border-r border-line bg-panel" onClick={(e) => e.stopPropagation()}><div className="flex items-center justify-between px-3 pt-4"><b className="px-3 font-display text-lg">Owner page</b><button type="button" aria-label="Close the menu" className="px-3 py-1.5 text-xl font-bold" onClick={() => setSlide(false)}>✕</button></div>{menu(false)}</div></div>}
        <main className="min-w-0 flex-1 bg-soft px-4 py-6 sm:px-8">
          <div className="mx-auto max-w-7xl">
            <div className="mb-6 flex flex-wrap items-center gap-3">
              {me && <button type="button" data-admin-open aria-label="Open the menu" className="rounded-xl border border-line bg-panel px-3 py-2 text-xl font-bold lg:hidden" onClick={() => setSlide(true)}>☰</button>}
              <div className="min-w-0 flex-1"><h1 className="text-3xl font-bold">{me ? here?.name : "HehuLab Owner page"}</h1>{me && <p className="truncate text-sm text-muted">{me.email || "owner key"} · {me.role === "owner" ? "👑 Owner" : me.role === "admin" ? "🔑 Admin" : "🧩 Staff"}</p>}</div>
              <Link href="/studio/create/" className="btn-line hidden py-2 sm:inline-flex">✨ Make a video</Link>
            </div>
            {err === "login" && <div className="card p-8 text-lg">👤 Please <Link href="/studio/login/" className="font-bold text-brand">log in</Link> first.</div>}
            {err && err !== "login" && <div className="card p-8 text-lg">🔒 {err}</div>}
            {me && (
            <>
              {tab === "overview" && <Overview me={me} go={setTab} />}
              {tab === "costs" && me.role === "owner" && <CostsPage />}
              {tab === "customers" && <Customers />}
              {tab === "orders" && <Orders />}
              {tab === "prices" && <Prices canEdit={me.areas.includes("prices")} />}
              {tab === "team" && <Team me={me} />}
              {tab === "promos" && <Promos />}
              {tab === "presenters" && <Presenters />}
              {tab === "music" && <Music />}
              {tab === "examples" && <Examples />}
              {tab === "voices" && <Voices />}
              {tab === "library" && <GuideLibrary />}
              {tab === "health" && <Health />}
              {TABS.find((t) => t.id === tab)?.soon && (
                <div className="card p-8 text-lg text-muted">
                  {tab === "promos" ? "🎁 Promo codes with a person's name, % or $ off, end date, use limit and reports to you and the influencer — the next part." : "🩺 Health: GPU, stuck orders, server errors, email bounces, with early-warning emails — coming after promo codes."}
                </div>
              )}
            </>
            )}
          </div>
        </main>
      </div>
    </>
  );
}
