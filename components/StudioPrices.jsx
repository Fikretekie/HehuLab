"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { PRICES, MINIMUM, FAST_EXTRA, UHD_EXTRA, money, loadPrices } from "./studioApi";

// 💲 The real per-minute prices (the owner can change them on the Owner page; this reads them live).
export default function StudioPrices() {
  const [, redraw] = useState(0);
  useEffect(() => { loadPrices().then((ok) => ok && redraw((x) => x + 1)); }, []);
  const order = ["news", "ad", "docu", "movie", "anim", "series", "voice"];
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_1.6fr]">
      <div>
        <h2 className="mb-2 text-4xl font-bold">Simple prices</h2>
        <p className="mb-4 text-lg text-muted">Pay per video. No monthly plan needed. You see the exact price before anything is made.</p>
        <ul className="space-y-2 text-muted">
          <li>✓ Every order is at least <b className="text-ink">{money(MINIMUM)}</b></li>
          <li>✓ 🚀 Fast delivery: +{Math.round(FAST_EXTRA * 100)}%</li>
          <li>✓ 📺 4K video: +{Math.round(UHD_EXTRA * 100)}%</li>
          <li>✓ If a video cannot be made, you are not charged</li>
        </ul>
        <Link href="/studio/create/" className="btn-brand mt-5 inline-flex px-6">✨ See my price</Link>
      </div>
      <div className="card p-6">
        {order.map((k) => (
          <div key={k} className="flex items-center justify-between border-b border-line py-3 last:border-0">
            <span className="text-lg font-bold">{PRICES[k].icon} {PRICES[k].label}</span>
            <span><b className="font-display text-2xl">{money(PRICES[k].perMin)}</b> <span className="text-muted">a minute</span></span>
          </div>
        ))}
        <p className="mt-3 text-sm text-muted">Example: a 5-minute news video = {money(Math.max(MINIMUM, 5 * PRICES.news.perMin))}. Every order is at least {money(MINIMUM)}.</p>
      </div>
    </div>
  );
}
