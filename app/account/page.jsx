"use client";

// ⭐ My account & plans (Dec 15, 2026): one login for HehuLab — pick what opens.
//   📚 Education (one child) · 🎬 Studio Creator (monthly video credit, +20%) · ⭐ both together (cheaper)
// The Studio also works with no plan at all: pay per video. Owner (👑) sees our cost and his profit per plan.
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import SiteHeader from "../../components/SiteHeader";
import { CARD_STATEMENT, COST, PLANS, PLAN_OFF, buyPlan, clipCostUsd, clipPrice, getMe, loadPrices, money, signedIn } from "../../components/studioApi";

const CARDS = [
  { id: "education", icon: "📚", title: "Education", per: "a month · 1 child",
    points: ["Every level, lesson and game", "Homework, reading & writing", "Friday report for parents"] },
  { id: "creator", icon: "🎬", title: "Studio Creator", per: "a month",
    points: ["credit", "off", "Use it on any video: news, ads, cartoons, 4K…", "Unused credit carries over"] },
  { id: "both", icon: "⭐", title: "Education + Studio", per: "a month", best: true,
    points: ["Everything in Education", "credit", "off", "Cheaper than both apart"] },
];

function Account() {
  const params = useSearchParams();
  const want = params.get("plan");
  const [me, setMe] = useState(null);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [, redraw] = useState(0);
  const signed = typeof window !== "undefined" && signedIn();
  useEffect(() => {
    loadPrices().then(() => redraw((x) => x + 1));
    if (signedIn()) getMe().then(setMe).catch(() => setMe({}));
  }, []);
  const owner = Boolean(me?.admin);
  async function buy(plan) {
    setBusy(plan); setErr("");
    try { window.location.href = (await buyPlan(plan)).checkout_url; } catch (e) { setErr(e.message); setBusy(""); }
  }
  const stripe = (p) => p.usd * COST.fee_pct + COST.fee_usd;
  const creditCost = (p) => (p.credit / (1 - PLAN_OFF / 100)) * (clipCostUsd() / clipPrice("docu")); // 👑 what the videos bought with it cost us
  const apart = PLANS.education.usd + PLANS.creator.usd;
  return (
    <>
      <SiteHeader area="studio" />
      <main className="wrap-studio pb-24 pt-6">
        <h1 className="text-4xl font-bold">My HehuLab</h1>
        {params.get("ok") && <p className="mt-4 rounded-2xl bg-good-soft p-4 font-bold text-good">🎉 Thank you! Your plan is on. It can take a minute to show here.</p>}
        {params.get("cancelled") && <p className="mt-4 rounded-2xl bg-soft p-4 font-bold">No problem — nothing was paid. You can pick a plan any time.</p>}
        {me && (
          <div className="card mt-6 flex flex-wrap items-center gap-6 p-6">
            <span className="text-lg">Your plan: <b>{me.plan ? `${CARDS.find((c) => c.id === me.plan)?.icon} ${CARDS.find((c) => c.id === me.plan)?.title}` : "none yet (Studio: pay per video)"}</b></span>
            <span className="text-lg">Studio credit: <b>{money(me.credit_usd || 0)}</b>{me.credit_waiting_usd > 0 && <span className="text-sm text-muted"> + {money(me.credit_waiting_usd)} waiting on a payment you didn't finish (it comes back by itself)</span>}</span>
            {(me.prepaid || []).map((x) => <span key={x.set} className="text-lg">💳 “{x.title || "Your film"}” is paid ({money(x.usd)}) and waits for you: <a href="/studio/create/" className="font-bold text-brand">open it</a></span>)}
            {me.plan && <span className="text-sm text-muted">To stop the plan, email us at hehulabai@gmail.com — it ends at the end of the month, your credit stays.</span>}
          </div>
        )}
        <h2 className="mb-2 mt-10 text-3xl font-bold">Pick what you need</h2>
        <p className="mb-6 text-lg text-muted">The Studio also works with no plan: pay for each video when you make it.</p>
        <div className="grid gap-6 md:grid-cols-3">
          {CARDS.map((c) => {
            const p = PLANS[c.id];
            return (
              <div key={c.id} className={`card relative flex flex-col p-6 ${want === c.id || c.best ? "border-brand" : ""}`}>
                {c.best && <span className="absolute -top-3 right-5 rounded-full bg-good px-3 py-0.5 text-sm font-extrabold text-white">Save {money(apart - p.usd)}</span>}
                <p className="text-4xl">{c.icon}</p>
                <h3 className="mt-2 text-2xl font-bold">{c.title}</h3>
                <p className="mt-1"><b className="font-display text-3xl">{money(p.usd)}</b> <span className="text-muted">{c.per}</span></p>
                <ul className="my-5 space-y-1.5">
                  {c.points.map((pt) => <li key={pt}>✓ {pt === "credit" ? `${money(p.credit)} of video credit every month` : pt === "off" ? `${PLAN_OFF}% off every video` : pt}</li>)}
                </ul>
                {owner && (
                  <p className="mb-4 rounded-xl bg-soft p-3 text-sm font-bold">
                    👑 Stripe fee about {money(stripe(p))}.
                    {p.credit > 0 ? ` The ${money(p.credit)} credit costs us about ${money(creditCost(p))}, and every video is ${PLAN_OFF}% cheaper for them.` : ""}
                    {" "}Profit before tax ≈ {money(p.usd - stripe(p) - creditCost(p))} a month + what they pay for more videos.
                  </p>
                )}
                {signed ? (
                  <button className="btn-brand mt-auto" disabled={busy === c.id || me?.plan === c.id} onClick={() => buy(c.id)}>
                    {me?.plan === c.id ? "✓ Your plan" : busy === c.id ? "Opening the payment…" : `Choose ${c.title}`}
                  </button>
                ) : (
                  <Link href={`/signup/?product=${c.id === "creator" ? "studio" : c.id}`} className="btn-brand mt-auto text-center">Sign up to choose</Link>
                )}
              </div>
            );
          })}
        </div>
        {err && <p className="mt-4 font-bold text-accent">{err}</p>}
        <p className="mt-8 text-sm text-muted">Prices in US dollars; sales tax is added by Stripe where needed. Your card statement will say {CARD_STATEMENT}. You can switch plans any time.</p>
      </main>
    </>
  );
}

export default function AccountPage() {
  return (
    <Suspense fallback={null}>
      <Account />
    </Suspense>
  );
}
