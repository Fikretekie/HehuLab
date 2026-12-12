"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import SiteHeader from "../../../components/SiteHeader";
import { PRICES, MINIMUM, loadPrices, money } from "../../../components/studioApi";
import { STUDIO_LANGS } from "../../../components/studio";

// 📺 Series & seasons (Dec 12, 2026): plan a season and see the price in DOLLARS.
// The price per minute is the Owner page's "📺 Series" price (studio/config/prices.json), so a change there shows here.
// The old demo (credits, fake balance, demo packs) was removed. Making whole seasons automatically comes later;
// for now a season starts as episode 1 on the Create page.

export default function Seasons() {
  const [, redraw] = useState(0);
  useEffect(() => { loadPrices().then((ok) => ok && redraw((x) => x + 1)); }, []);
  const [lang, setLang] = useState("ti");
  const [f, setF] = useState({ idea: "A brave shepherd boy, Haile, saves his father after a snake bite.", seasons: 1, episodes: 15, minutes: 20 });
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));
  const [mix, setMix] = useState(20); // % of real AI video (the rest: pictures with a moving camera)

  // 🎚️ How much real video (Fik, Dec 12): one Owner number (📺 Series, the price at 20% video) sets the whole scale.
  // A picture minute costs half of it, a video minute 3 times it, so 20% video = exactly the Series price.
  // With Series at $2: pictures $1/min, video $6/min; 0% = $1, 50% = $3.50, 100% = $6 a minute.
  const base = PRICES.series.perMin;
  const picMin = base * 0.5, vidMin = base * 3;
  const rate = (m) => (picMin * (100 - m) + vidMin * m) / 100;
  const perMin = rate(mix);
  const minutes = f.seasons * f.episodes * f.minutes;
  const total = Math.max(MINIMUM, minutes * perMin);
  const perEpisode = f.minutes * perMin;
  const story = PRICES.movie.perMin;

  return (
    <>
      <SiteHeader area="studio" />
      <main className="wrap py-12">
        <p className="eyebrow text-brand">📺 Series &amp; seasons</p>
        <h1 className="mt-2 text-[clamp(36px,4.4vw,56px)] leading-tight">Your own show, season by season.</h1>
        <p className="mt-3 max-w-2xl text-lg text-muted">
          Same characters in every episode. We write all the scripts first, you approve them, then the episodes are made
          a few at a time. Every price is shown before anything is made.
        </p>

        <section id="series" className="mt-10 grid gap-6 lg:grid-cols-[1.25fr_1fr]">
          {/* Plan */}
          <div className="card p-6">
            <label className="font-bold">Your show idea</label>
            <textarea className="input mt-2 min-h-[90px]" value={f.idea} onChange={(e) => set("idea", e.target.value)} />

            <p className="mt-5 font-bold">Language</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {STUDIO_LANGS.map((l) => (
                <button key={l.id} type="button" onClick={() => setLang(l.id)} aria-pressed={lang === l.id}
                  className={`rounded-full px-4 py-1.5 text-sm font-semibold ${lang === l.id ? "bg-brand text-[rgb(var(--c-on-brand))]" : "border border-line text-muted hover:text-ink"}`}>
                  {l.native} <span className="opacity-70">· {l.name}</span>
                </button>
              ))}
            </div>

            <div className="mt-6 grid gap-4 sm:grid-cols-3">
              <Num label="Seasons" v={f.seasons} min={1} max={5} on={(v) => set("seasons", v)} />
              <Num label="Episodes per season" v={f.episodes} min={1} max={30} on={(v) => set("episodes", v)} />
              <Num label="Minutes per episode" v={f.minutes} min={5} max={45} step={5} on={(v) => set("minutes", v)} />
            </div>
            <p className="mt-6 font-bold">How much real video?</p>
            <p className="text-sm text-muted">The rest is pictures with a moving camera.</p>
            <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="How much real video">
              {MIXES.map((m) => (
                <button key={m} type="button" onClick={() => setMix(m)} aria-pressed={mix === m}
                  className={`rounded-full px-4 py-1.5 text-sm font-semibold ${mix === m ? "bg-brand text-[rgb(var(--c-on-brand))]" : "border border-line text-muted hover:text-ink"}`}>
                  {m}%{m === 20 ? " ⭐" : ""}
                </button>
              ))}
            </div>
            <div className="mt-2 flex flex-wrap justify-between gap-2 text-xs text-muted">
              <span>🖼️ All pictures · {money(picMin)} a minute</span>
              <span>⭐ 20% recommended</span>
              <span>🎥 All video · {money(vidMin)} a minute</span>
            </div>
            <p className="mt-4 text-sm text-muted">
              Calm shots (bird&apos;s-eye view, slow zoom, slow pan) are pictures with a moving camera. Action shots
              (running, a snake, a fire) are real video. You can swap any scene after you see it.
            </p>
          </div>

          {/* Price */}
          <div className="card flex flex-col p-6">
            <p className="eyebrow text-muted">Price</p>
            <p className="mt-1 font-display text-5xl">{money(total)}</p>
            <p className="text-muted">{f.seasons > 1 ? `${f.seasons} seasons` : "1 season"} · {minutes} minutes in all</p>
            <div className="mt-5 space-y-2 border-t border-line pt-4 text-sm">
              <Row k={`🖼️ Pictures: ${n1((minutes * (100 - mix)) / 100)} min × ${money(picMin)}`} v={money((minutes * (100 - mix) * picMin) / 100)} />
              <Row k={`🎥 Video: ${n1((minutes * mix) / 100)} min × ${money(vidMin)}`} v={money((minutes * mix * vidMin) / 100)} />
              <Row k="Price per minute" v={money(perMin)} />
              <Row k={`One ${f.minutes}-minute episode`} v={money(perEpisode)} />
              <Row k={`${f.seasons * f.episodes} episodes × ${f.minutes} minutes`} v={money(minutes * perMin)} />
            </div>
            {story > perMin && mix <= 20 && (
              <p className="mt-4 rounded-xl bg-good/15 px-3 py-2 text-sm text-good">
                Season price: {money(perMin)} a minute instead of {money(story)} for a single story.
              </p>
            )}
            <Link href="/studio/create/?kind=movie" className="btn-brand mt-auto pt-3.5">🎬 Start with episode 1 →</Link>
            <p className="mt-2 text-center text-xs text-muted">Episode 1 is made on the Create page. You see its exact price before paying.</p>
          </div>
        </section>

        {/* Compare */}
        <section className="mt-10 card p-6">
          <h2 className="text-2xl">Compare: how much video do you want?</h2>
          <p className="mt-1 text-sm text-muted">For your {minutes} minutes. Click a row to choose it.</p>
          <table className="mt-4 w-full text-left text-sm">
            <thead className="text-muted"><tr><th className="py-2">Video</th><th>🖼️ Picture minutes</th><th>🎥 Video minutes</th><th>You pay</th><th></th></tr></thead>
            <tbody>
              {MIXES.map((m) => (
                <tr key={m} onClick={() => setMix(m)} className={`cursor-pointer border-t border-line ${mix === m ? "bg-brand/10" : "hover:bg-white/5"}`}>
                  <td className="py-2.5 font-bold">{m === 0 ? "0% (pictures only)" : m === 100 ? "100% (full video)" : `${m}% video`}</td>
                  <td>{n1((minutes * (100 - m)) / 100)}</td>
                  <td>{n1((minutes * m) / 100)}</td>
                  <td className="font-bold">{money(Math.max(MINIMUM, minutes * rate(m)))}</td>
                  <td className="text-brand">{m === 20 ? "⭐ Recommended" : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        {/* How a season is made */}
        <section className="mt-12">
          <h2 className="text-3xl">How a season is made</h2>
          <div className="mt-5 grid gap-4 md:grid-cols-4">
            {[
              ["1", "We write every script", "From your idea: characters, places and the story of each episode."],
              ["2", "You approve them", "Change any line before anything is made."],
              ["3", "Episodes are made", "A few each night, never past the budget you set."],
              ["4", "You check and publish", "Fix any scene by typing, then download or post."],
            ].map(([n, t, x]) => (
              <div key={n} className="rounded-2xl border border-line bg-panel p-5">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-brand/15 text-sm font-bold text-brand">{n}</span>
                <p className="mt-3 font-bold">{t}</p>
                <p className="mt-1 text-sm text-muted">{x}</p>
              </div>
            ))}
          </div>
          <p className="mt-6 text-sm text-muted">
            Rules: no real person&apos;s face or voice without their written OK, and every video is labelled “Made with AI”.
          </p>
        </section>
      </main>
    </>
  );
}

const MIXES = [0, 10, 20, 30, 50, 80, 100];
const n1 = (x) => (Math.round(x * 10) / 10).toString();

function Num({ label, v, min, max, step = 1, on }) {
  return (
    <div>
      <p className="text-sm font-bold">{label}</p>
      <div className="mt-2 flex items-center gap-2">
        <button type="button" className="btn border border-line px-3 py-2" onClick={() => on(Math.max(min, v - step))} aria-label={`Less ${label}`}>−</button>
        <span className="w-10 text-center font-display text-2xl tabular-nums">{v}</span>
        <button type="button" className="btn border border-line px-3 py-2" onClick={() => on(Math.min(max, v + step))} aria-label={`More ${label}`}>+</button>
      </div>
    </div>
  );
}

function Row({ k, v }) {
  return <div className="flex justify-between"><span className="text-muted">{k}</span><b>{v}</b></div>;
}
