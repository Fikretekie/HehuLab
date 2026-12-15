"use client";

// ⭐ Who may use what (Dec 15, 2026 — Fik: "Studio only or Education only gets that access only").
// One HehuLab login; the PLAN decides what opens:  education · creator (Studio credit) · both (bundle).
// Education without a plan = the free demo: the first FREE_LESSONS lessons on the path (+ games and stories).
// The Studio never needs a plan: anyone can pay per video; the Creator plan adds monthly credit.
import { useEffect, useState } from "react";
import Link from "next/link";
import { getMe, signedIn } from "./studioApi";

export const FREE_LESSONS = 3;

export function useAccess(area = "education") {
  const [s, set] = useState({ loading: true, full: false, signed: false });
  useEffect(() => {
    if (!signedIn()) return set({ loading: false, full: false, signed: false });
    getMe()
      .then((m) => set({ loading: false, full: (m.opens || []).includes(area), signed: true, plan: m.plan || "", credit: m.credit_usd || 0 }))
      .catch(() => set({ loading: false, full: false, signed: true }));
  }, [area]);
  return s;
}

// The friendly lock: what the demo is, what unlocking costs, and one button.
export function Paywall({ what = "this part" }) {
  const access = useAccess("education");
  return (
    <div className="card mx-auto my-10 max-w-xl p-8 text-center">
      <p className="text-5xl">🔓</p>
      <h2 className="mt-3 text-3xl font-bold">Unlock {what}</h2>
      <p className="mt-2 text-lg text-muted">
        The free demo has the first {FREE_LESSONS} lessons, games and stories. The full plan opens every level, homework,
        reading and the Friday report for your child.
      </p>
      <div className="mt-6 flex flex-wrap justify-center gap-3">
        <Link href="/account/?plan=education" className="btn-brand px-6">📚 Education · $13.99 a month</Link>
        <Link href="/account/?plan=both" className="btn-line px-6">⭐ With the Studio · $24.99</Link>
      </div>
      {!access.signed && <p className="mt-4 text-sm text-muted">Already have a plan? <Link href="/login/" className="font-bold text-brand">Log in</Link></p>}
    </div>
  );
}
