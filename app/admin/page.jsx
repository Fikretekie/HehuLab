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

function Overview() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { adminGet("overview").then(setD).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="font-bold text-accent">⚠️ {err}</p>;
  if (!d) return <p className="text-muted">Loading…</p>;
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
    <div className="grid gap-6 xl:grid-cols-[1fr_380px]">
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
          <div className="grid grid-cols-2 gap-2">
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
            <div className="grid grid-cols-2 gap-2">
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
function Examples() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState({});
  const [titles, setTitles] = useState({});
  const load = () => adminGet("samples").then((r) => setD(r.samples || {})).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const upload = async (kind, file) => {
    if (!file) return;
    setErr("");
    try {
      const { upload_url: url, content_type: ctype } = await adminPost("samples", { action: "upload", kind });
      await new Promise((ok, bad) => { // plain PUT with progress (videos can be 100+ MB)
        const x = new XMLHttpRequest();
        x.open("PUT", url);
        x.setRequestHeader("Content-Type", ctype);
        x.upload.onprogress = (e) => e.lengthComputable && setBusy((b) => ({ ...b, [kind]: Math.round((100 * e.loaded) / e.total) }));
        x.onload = () => (x.status < 300 ? ok() : bad(new Error(`upload failed (${x.status})`)));
        x.onerror = () => bad(new Error("upload failed — check the connection"));
        x.send(file);
      });
      const r = await adminPost("samples", { action: "uploaded", kind, title: titles[kind] || file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").slice(0, 80) });
      setD(r.samples || {});
    } catch (e) { setErr(e.message); }
    setBusy((b) => ({ ...b, [kind]: undefined }));
  };
  const remove = async (m) => {
    if (!window.confirm(`Remove the example video from “${m.title}”? The card will show "example coming soon" again.`)) return;
    try { const r = await adminPost("samples", { action: "remove", kind: m.kind }); setD(r.samples || {}); } catch (e) { setErr(e.message); }
  };
  return (
    <div>
      <p className="mb-4 text-muted">The small video on each card of the Studio page. Upload a video from your computer (MP4; MP3 for Voice only),
        change it any time, or remove it. You can also pick a finished order with ⭐ Use as sample in Orders.</p>
      {err && <p className="mb-3 font-bold text-accent">⚠️ {err}</p>}
      {!d ? <p className="text-muted">Loading…</p> : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {MAKES.filter((m) => m.sub !== "book").map((x) => (x.sample === "3d" ? { ...x, kind: "3d" } : x)).map((m) => {
            const s = d[m.kind];
            const pct = busy[m.kind];
            return (
              <div key={m.kind} className="card overflow-hidden p-0">
                <div className="aspect-video w-full bg-ink">
                  {s ? (m.kind === "voice" ? <div className="flex h-full items-center justify-center p-4"><audio src={s.url} controls className="w-full" /></div>
                    : <video src={s.url} controls muted playsInline preload="metadata" className="h-full w-full object-cover" />)
                    : <div className="flex h-full flex-col items-center justify-center gap-1 text-white/70"><span className="text-4xl">{m.pic}</span><span className="text-xs font-bold">no example yet</span></div>}
                </div>
                <div className="p-4">
                  <p className="font-extrabold">{m.pic} {m.title}</p>
                  <p className="mb-3 text-sm text-muted">{s ? `Now: ${s.title || "(no title)"}` : "Shows “example coming soon”."}</p>
                  <input className="input mb-2 text-sm" maxLength={80} placeholder="Title (optional), e.g. The Rabbit and the Baby Bird"
                    value={titles[m.kind] || ""} onChange={(e) => setTitles({ ...titles, [m.kind]: e.target.value })} />
                  <div className="flex flex-wrap gap-2">
                    <label className={`btn-brand cursor-pointer px-4 py-2 text-sm ${pct !== undefined ? "opacity-60" : ""}`}>
                      {pct !== undefined ? `Uploading… ${pct}%` : s ? "🔁 Change video" : "⬆️ Upload video"}
                      <input type="file" accept={m.kind === "voice" ? "audio/mpeg,.mp3" : "video/mp4,.mp4"} className="hidden" disabled={pct !== undefined}
                        onChange={(e) => { upload(m.kind, e.target.files[0]); e.target.value = ""; }} />
                    </label>
                    {s && <button className="btn-line px-4 py-2 text-sm" onClick={() => remove(m)}>🗑 Remove</button>}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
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
  const [tab, setTab] = useState("overview");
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

  return (
    <>
      <SiteHeader area="studio" />
      <main className="min-h-screen bg-soft">
        <div className="mx-auto max-w-7xl px-6 py-10">
          <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
            <div>
              <h1 className="text-4xl font-bold">⚙️ HehuLab Owner page</h1>
              {me && <p className="mt-1 text-muted">{me.email || "owner key"} · {me.role === "owner" ? "👑 Owner" : me.role === "admin" ? "🔑 Admin" : "🧩 Staff"}</p>}
            </div>
            <Link href="/studio/create/" className="btn-line">✨ Make a video (at cost)</Link>
          </div>
          {err === "login" && <div className="card p-8 text-lg">👤 Please <Link href="/studio/login/" className="font-bold text-brand">log in</Link> first.</div>}
          {err && err !== "login" && <div className="card p-8 text-lg">🔒 {err}</div>}
          {me && (
            <>
              <div className="mb-6 flex flex-wrap gap-2">
                {tabs.map((t) => (
                  <button key={t.id} className={`chip ${tab === t.id ? "border-brand text-brand" : ""}`} onClick={() => setTab(t.id)}>
                    {t.icon} {t.name}{t.soon ? " · soon" : ""}
                  </button>
                ))}
              </div>
              {tab === "overview" && <Overview />}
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
    </>
  );
}
