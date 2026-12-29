"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ThreeList } from "./Shots3D";
import { PRICES, loadPrices, money, signedIn, studioConfig, costPerMinute, shotCostUsd, shotPrice } from "./studioApi";

// 🎬 "What would you like to make?" — every service with a small example video (Fik, Dec 9).
// The examples come from the Studio server (/studio/samples): the owner picks them on the Owner page.
// Dec 14 (Fik: "simplify — every service with its own info, sign up and a small video"):
// each card = a small example video that plays by itself (no sound), one line, the price, and Sign up / Make it.
// Click the video = a bigger player with sound.
const FREE_TRY = { news: "/studio/try/#news", docu: "/studio/try/#docu", movie: "/studio/try/#movie" };

export const MAKES = [
  { kind: "news", pic: "📰", title: "Daily news", tag: "Most popular",
    text: "Your news bulletin: an AI presenter, your logo, headlines and breaks between stories.",
    give: "Your news text and pictures", get: "A video ready for YouTube", time: "About 15 minutes" },
  { kind: "ad", pic: "📣", title: "Ads", text: "A professional ad for your shop or app: moving numbers, your photos and an AI presenter who talks in your language.",
    give: "Your website link or a few words", get: "A 6–60 second ad, wide and upright", time: "About 20 to 40 minutes" },
  { kind: "docu", pic: "🎞️", title: "Documentaries", text: "A place, a tradition or a person, told calmly in chapters.",
    give: "Your topic and photos", get: "A film in chapters", time: "About 20 minutes" },
  // 🛠️ Dec 29 (Fik: "put it in there, and say clearly it has a map and military, others are coming soon"): opens Create like a documentary, the 3D question comes first
  { kind: "docu", sub: "3d", sample: "3d", pic: "🛠️", title: "3D films", tag: "New", link: "/studio/create/?kind=docu&three=1", demo: "/images/3d/preview.mp4",
    text: "Show how it happened: a 3D map of the real places, vehicles, city streets, planes and ships.",
    give: "Your story and the names of the places", get: "A film with 3D scenes", time: "About 40 to 60 minutes" },
  { kind: "movie", pic: "🎬", title: "Short movies", text: "A story told scene by scene, with moving AI video and subtitles.",
    give: "Your story and pictures", get: "A short film", time: "About 30 minutes" },
  { kind: "anim", pic: "🎨", title: "Animation", tag: "New",
    text: "Cartoons that move in every scene: a story, or a kids lesson (letters, numbers, colors).",
    give: "Your story or lesson and cartoon pictures", get: "An animated video", time: "About 30 minutes" },
  { kind: "series", pic: "📺", title: "Series & seasons", href: "/studio/make/#series",
    text: "A whole season: many episodes of your own show, written and made episode by episode.",
    give: "Your show idea and characters", get: "Episodes for a season", time: "A few episodes a day" },
  { kind: "voice", pic: "🎙️", title: "Voice only", text: "Type any text and get it read aloud in our AI voice.",
    give: "Your text", get: "An MP3 voice file", time: "About 10 minutes" },
  // 📚 Dec 22 (Fik): a whole book read aloud — Hana, Zuri or Ayana, one MP3 per chapter + the whole book
  { kind: "voice", sub: "book", sample: "book", pic: "📚", title: "Book → audio", tag: "New", link: "/studio/create/?kind=voice&book=1",
    text: "Your book read aloud by the AI voice you choose: one MP3 per chapter, plus the whole book.",
    give: "Your book (Word or text)", get: "An audiobook", time: "A few hours for a whole book" },
];

// 🎨 Dec 17: the kids-lesson cartoon, shown as its own card inside Create (uses the Animation example video)
const LESSON = { kind: "anim", sub: "lesson", pic: "🎨", title: "Animation · kids lesson",
  text: "A cartoon that teaches: letters, numbers, colors, good manners.", time: "About 30 minutes" };

// 💬 Dec 29 (Fik: "all the features should be in the Easy chat"): the chat's first question shows EVERY card from this one list (a new card is there by itself)
export const PICKS = MAKES.flatMap((m) => (m.kind === "anim" ? [{ ...m, sub: "story", title: "Animation · cartoon story", text: "Cartoon pictures that move, a lively voice and happy music." }, LESSON] : [m]));

function Placeholder({ m }) {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-2 bg-gradient-to-br from-[#1d4f9e] via-[#16305a] to-[#0b1528]">
      <span className="text-5xl">{m.pic}</span>
      <span className="text-xs font-bold text-white/70">example coming soon</span>
    </div>
  );
}

// Dec 17 (Fik: "the same choice shows twice in two designs"): ONE set of cards for the Studio home page AND Create's
// "What would you like to make?". In Create, `onPick(kind, sub)` starts that kind right there, `owner` adds our cost
// and the customer price, and `withLesson` adds the kids-lesson cartoon card.
export default function StudioShowcase({ onPick = null, owner = false, withLesson = false }) {
  const [samples, setSamples] = useState({});
  const [open, setOpen] = useState(null);
  const [member, setMember] = useState(false);
  const [, redraw] = useState(0);
  useEffect(() => { setMember(signedIn()); loadPrices().then((ok) => ok && redraw((x) => x + 1)); }, []);
  useEffect(() => {
    studioConfig().then(({ api }) => api && fetch(api + "/studio/samples").then((r) => r.json()).then((d) => setSamples(d.samples || {})).catch(() => {}));
  }, []);
  // 🎨 Dec 22 (Fik): ONE animation card with two choices (was two cards: cartoon story + kids lesson)
  const cards = withLesson ? MAKES.map((m) => (m.kind === "anim" ? { ...m, subs: [["story", "📖 Cartoon story"], ["lesson", "🧒 Kids lesson"]] } : m)) : MAKES;
  const [pickSub, setPickSub] = useState({});
  const sel = open && MAKES.find((m) => (m.sample || m.kind) === open);
  const selFilm = sel && (samples[sel.sample || sel.kind] || (sel.demo ? { url: sel.demo, title: "" } : null));

  return (
    <>
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {cards.map((m) => {
          const s = samples[m.sample || m.kind] || (m.demo ? { url: m.demo, title: "" } : null);
          const price = PRICES[m.kind];
          const make = m.href || m.link || `/studio/create/?kind=${m.kind}`;
          return (
            <div key={m.kind + (m.sub || "")} className={`card flex flex-col overflow-hidden p-0 ${m.tag ? "border-brand" : ""}`}>
              <button type="button" onClick={() => setOpen(m.sample || m.kind)} className="group relative aspect-video w-full bg-ink" aria-label={`Watch the ${m.title} example`}>
                {s && m.kind !== "voice" ? (
                  <video src={s.url} muted loop autoPlay playsInline preload="metadata" className="h-full w-full object-cover" />
                ) : s && m.kind === "voice" ? (
                  <div className="flex h-full w-full items-center justify-center gap-1 bg-gradient-to-br from-[#1d4f9e] to-[#0b1528]">
                    {[3, 6, 9, 5, 8, 4, 7, 10, 6, 3, 5, 8].map((h, i) => (
                      <span key={i} className="w-1.5 animate-pulse rounded-full bg-sun" style={{ height: `${h * 6}px`, animationDelay: `${i * 90}ms` }} />
                    ))}
                  </div>
                ) : <Placeholder m={m} />}
                {s && <span className="absolute bottom-2 right-2 flex h-10 w-10 items-center justify-center rounded-full bg-sun text-ink shadow-lg transition group-hover:scale-110">▶</span>}
                {m.tag && <span className="absolute right-2 top-2 rounded-full bg-good px-2 py-0.5 text-xs font-extrabold text-white">{m.tag}</span>}
              </button>
              <div className="flex flex-1 flex-col p-5">
                <div className="mb-1 flex items-baseline justify-between gap-2">
                  <h3 className="text-2xl font-bold">{m.pic} {m.title}</h3>
                  {price && <span className="whitespace-nowrap text-sm text-muted"><b className="font-display text-lg text-ink">{money(price.perMin)}</b> about a min</span>}
                </div>
                <p className="mb-4 text-muted">{m.text} <span className="whitespace-nowrap">⏱ {m.time.toLowerCase()}.</span></p>
                {m.sub === "3d" && <div className="-mt-2 mb-4"><ThreeList small /><p className="mt-2 text-sm font-bold">💲 + about {money(shotPrice({ id: "map" }, "docu"))} for each 3D map{owner ? ` · 👑 our cost about ${money(shotCostUsd({ id: "map" }))}` : ""}</p></div>}
                {m.subs && (
                  <div className="-mt-2 mb-3 flex flex-wrap gap-2">
                    {m.subs.map(([id, label]) => (
                      <button key={id} type="button" onClick={() => setPickSub({ ...pickSub, [m.kind]: id })}
                        className={`rounded-full border-2 px-3 py-1 text-sm font-bold ${(pickSub[m.kind] || m.subs[0][0]) === id ? "border-brand bg-soft text-brand" : "border-line"}`}>{label}</button>
                    ))}
                  </div>
                )}
                {owner && price && m.kind !== "series" && (
                  <p className="-mt-2 mb-3 text-sm font-bold text-muted">👑 our cost about {money(costPerMinute(m.kind))} a min · customers pay {money(price.perMin)}</p>
                )}
                <div className="mt-auto flex flex-wrap gap-2">
                  {onPick && !m.href
                    ? <button type="button" className="btn-brand px-5" onClick={() => onPick(m.kind, m.subs ? pickSub[m.kind] || m.subs[0][0] : m.sub)}>✨ Make it</button>
                    : member
                    ? <Link href={make} className="btn-brand px-5">✨ Make it</Link>
                    : <Link href="/studio/signup/" className="btn-brand px-5">Sign up</Link>}
                  {!member && FREE_TRY[m.kind] && <Link href={FREE_TRY[m.kind]} className="btn-line px-5">🎁 Free try</Link>}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {sel && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-6" onClick={() => setOpen(null)}>
          <div className="card w-full max-w-4xl p-5" onClick={(e) => e.stopPropagation()}>
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-2xl font-bold">{sel.pic} {sel.title}{selFilm?.title ? ` · ${selFilm.title}` : ""}</h3>
              <button className="text-2xl text-muted" onClick={() => setOpen(null)} aria-label="Close">✕</button>
            </div>
            {selFilm ? (
              sel.kind === "voice"
                ? <audio src={selFilm.url} controls autoPlay className="w-full" />
                : <video src={selFilm.url} controls autoPlay playsInline className="aspect-video w-full rounded-2xl bg-black" />
            ) : (
              <div className="aspect-video w-full overflow-hidden rounded-2xl"><Placeholder m={sel} /></div>
            )}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="text-muted">Made with HehuLab Studio · AI voice and AI video · marked “Made with AI”.</p>
              {onPick && !sel.href
                ? <button type="button" className="btn-brand px-6" onClick={() => { setOpen(null); onPick(sel.kind, sel.sub); }}>✨ Make this →</button>
                : <Link href={member ? sel.href || sel.link || `/studio/create/?kind=${sel.kind}` : "/studio/signup/"} className="btn-brand px-6">{member ? "✨ Make this →" : "Sign up to make this →"}</Link>}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
