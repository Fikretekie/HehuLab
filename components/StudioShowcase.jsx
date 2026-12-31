"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ThreeList, MotionHelp } from "./Shots3D";
import { say, UI_LANGS, useWords } from "./words";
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

function Play({ big }) {
  return <span className={`flex shrink-0 items-center justify-center rounded-full bg-sun pl-0.5 text-white shadow-lg transition group-hover:scale-110 ${big ? "h-12 w-12 text-xl" : "h-8 w-8 text-xs"}`}>▶</span>;
}

function NewsPreview() {
  // A friendly picture of what a finished news video looks like (drawn with CSS, no real footage).
  return (
    <div className="relative aspect-video w-full overflow-hidden rounded-2xl border border-line bg-gradient-to-br from-[#1d4f9e] via-[#16305a] to-[#0b1528]">
      <div className="absolute inset-0 opacity-30" style={{ backgroundImage: "radial-gradient(circle at 75% 30%, #35e0e6 0, transparent 40%)" }} />
      <div className="absolute right-4 top-4 rounded-lg bg-white/90 px-3 py-1 font-display text-sm font-extrabold text-[#102542]">Your logo</div>
      <div className="absolute left-4 top-4 flex items-center gap-2 rounded-full bg-[#D93A4A] px-3 py-1 text-xs font-extrabold text-white">
        <span className="h-2 w-2 animate-pulse rounded-full bg-white" /> NEWS
      </div>
      <svg className="absolute inset-x-0 bottom-0 h-3/4 w-full" viewBox="0 0 400 150" preserveAspectRatio="none" aria-hidden="true">
        <circle cx="300" cy="45" r="22" fill="#BFE9FF" opacity="0.9" />
        <path d="M0 150 L0 95 L70 45 L120 85 L180 30 L250 90 L310 60 L400 105 L400 150 Z" fill="#2b5ea8" opacity="0.85" />
        <path d="M0 150 L0 115 L90 80 L160 110 L240 75 L330 105 L400 90 L400 150 Z" fill="#163a6e" />
      </svg>
      <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 to-transparent p-5 pt-12">
        <p className="font-geez text-xl font-bold text-white">ጽቡቕ ኩነታት ኣየር ኣብ ኣስመራ</p>
        <p className="text-sm text-white/80">Good weather in Asmara · News 1 of 5</p>
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/25">
          <div className="h-full w-2/5 rounded-full bg-sun" />
        </div>
      </div>
      <div className="absolute left-1/2 top-1/2 flex h-16 w-16 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-sun text-2xl text-white shadow-lg">▶</div>
    </div>
  );
}

function Placeholder({ m }) {
  return (
    <span className="flex h-full w-full flex-col items-center justify-center gap-1 bg-gradient-to-br from-[#1d4f9e] via-[#16305a] to-[#0b1528]">
      <span className="text-3xl">{m.pic}</span>
      <span className="text-xs font-bold text-white/70">example coming soon</span>
    </span>
  );
}

const WAVE = [3, 6, 9, 5, 8, 4, 7, 10, 6, 3, 5, 8, 4, 7, 9, 5];
const filmOf = (samples, m) => samples[m.sample || m.kind] || (m.demo ? { url: m.demo, title: "" } : null);
const samplesP = {}; // the example films: asked once for each language
export function useSamples() { // 🌍 Dec 31: in the language of the visitor; not made yet = the English one
  const [, lang] = useWords();
  const [samples, setSamples] = useState({});
  useEffect(() => {
    let live = true;
    const t = setTimeout(() => { // (the page starts in English for a moment)
      samplesP[lang] = samplesP[lang] || studioConfig().then(({ api }) => (api ? fetch(`${api}/studio/samples?lang=${lang}`).then((r) => r.json()).then((d) => d.samples || {}) : {})).catch(() => { delete samplesP[lang]; return {}; });
      samplesP[lang].then((x) => live && setSamples(x));
    }, lang === "en" ? 60 : 0);
    return () => { live = false; clearTimeout(t); };
  }, [lang]);
  return samples;
}
const playOnHover = { onMouseEnter: (e) => e.currentTarget.querySelector("video")?.play().catch(() => {}), onMouseLeave: (e) => e.currentTarget.querySelector("video")?.pause() };

// Dec 17 (Fik: "the same choice shows twice in two designs"): ONE set of cards for the Studio home page AND Create's
// "What would you like to make?". In Create, `onPick(kind, sub)` starts that kind right there, `owner` adds our cost
// and the customer price, and `withLesson` adds the kids-lesson cartoon card.
// 🔷 Dec 31 (Fik: "the landing page is very long, make the boxes smaller", his Figma design A): small cards, all the same height. A click opens the
// card with everything that stood on it before (long text, minutes, what you give and get, the 3D list, our cost, Sign up, Free try). home = also the row of real examples and "Help me choose".
export default function StudioShowcase({ onPick = null, owner = false, withLesson = false, home = false, between = null }) {
  const samples = useSamples(), [t, lang] = useWords();
  const nameOf = (m) => (home ? say(`c_${m.sample || m.kind}`, lang) : m.title), getOf = (m) => (home ? say(`g_${m.sample || m.kind}`, lang) : m.get); // (inside Create: English, as before)
  const other = (s) => s?.lang && s.lang !== lang && <span className="mt-1 block text-sm font-bold text-muted">{t("h_in", { lang: UI_LANGS.find(([id]) => id === s.lang)?.[1] || s.lang })}</span>;
  const [open, setOpen] = useState(null);
  const [member, setMember] = useState(false);
  const [, redraw] = useState(0);
  useEffect(() => { setMember(signedIn()); loadPrices().then((ok) => ok && redraw((x) => x + 1)); }, []);
  useEffect(() => {
    if (!open) return undefined;
    const esc = (e) => e.key === "Escape" && setOpen(null);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [open]);
  // 🎨 Dec 22 (Fik): ONE animation card with two choices (was two cards: cartoon story + kids lesson)
  const cards = withLesson ? MAKES.map((m) => (m.kind === "anim" ? { ...m, subs: [["story", "📖 Cartoon story"], ["lesson", "🧒 Kids lesson"]] } : m)) : MAKES;
  const [pickSub, setPickSub] = useState({});
  const sel = open && cards.find((m) => (m.sample || m.kind) === open);
  const selFilm = sel && filmOf(samples, sel);
  const selPrice = sel && PRICES[sel.kind];
  const subOf = (m) => (m.subs ? pickSub[m.kind] || m.subs[0][0] : m.sub);
  const subChips = (m) => m.subs && (
    <div className="flex flex-wrap gap-1.5">
      {m.subs.map(([id, label]) => (
        <button key={id} type="button" onClick={() => setPickSub({ ...pickSub, [m.kind]: id })}
          className={`rounded-full border px-2.5 py-1 text-xs font-bold ${subOf(m) === id ? "border-brand bg-soft text-brand" : "border-line"}`}>{label}</button>
      ))}
    </div>
  );
  const real = ["ad", "docu", "news", "movie", "anim", "3d"].map((k) => MAKES.find((m) => (m.sample || m.kind) === k)).filter((m) => filmOf(samples, m)).slice(0, 5);
  const row = real.length === 5 ? real : real.slice(0, 2); // one big + four small, or two big ones
  const tile = (m, big) => (
    <button key={m.sample || m.kind} type="button" onClick={() => setOpen(m.sample || m.kind)} aria-label={`Watch the ${m.title} example`} data-tile={m.sample || m.kind}
      className={`group relative block overflow-hidden rounded-2xl border border-line bg-black text-left transition hover:border-brand ${big ? `col-span-2 aspect-video ${row.length === 5 ? "md:row-span-2 md:aspect-auto" : ""}` : "aspect-video"}`}>
      <video src={filmOf(samples, m).url} muted loop autoPlay playsInline preload="metadata" className="absolute inset-0 h-full w-full object-cover" />
      <span className="absolute inset-x-0 bottom-0 flex items-center justify-between gap-2 bg-gradient-to-t from-black/85 to-transparent px-3 pb-2.5 pt-8 text-white">
        <b className={`font-geez ${big ? "text-lg" : "text-sm"}`}>{nameOf(m)}</b><Play big={big} />
      </span>
    </button>
  );

  return (
    <>
      {home && (
        <section aria-label="Real examples" className="mb-10">
          <h2 className="text-3xl font-bold">{t("h_real")}</h2>
          <p className="mb-4 mt-1 text-muted">{t("h_real_text")} <Link href="/studio/info/" className="font-bold text-brand hover:underline">How it works &amp; prices →</Link></p>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            {row.map((m, i) => tile(m, i === 0 || row.length < 5))}
            {row.length < 2 && <div className="col-span-2"><NewsPreview /></div>}
          </div>
        </section>
      )}
      {home && between}
      {home && <h2 className="mb-4 text-3xl font-bold">{t("h_make")}</h2>}
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">
        {cards.map((m) => {
          const s = filmOf(samples, m);
          const price = PRICES[m.kind];
          return (
            <div key={m.kind + (m.sub || "")} {...playOnHover} className="card group flex flex-col overflow-hidden rounded-2xl border p-0 transition hover:border-brand">
              <button type="button" onClick={() => setOpen(m.sample || m.kind)} aria-label={`${m.title}: see an example and more`} className="flex flex-1 flex-col text-left">
                <span className="relative block aspect-[16/8] w-full overflow-hidden bg-ink">
                  {s && m.kind !== "voice" ? (
                    <video src={`${s.url}#t=1.5`} muted loop playsInline preload="metadata" className="h-full w-full object-cover" />
                  ) : s && m.kind === "voice" ? (
                    <span className="flex h-full w-full items-center justify-center gap-1 bg-gradient-to-br from-[#16305a] to-[#0b1528]">
                      {WAVE.map((h, i) => <span key={i} className="w-1 rounded-full bg-sun" style={{ height: `${h * 5}px` }} />)}
                    </span>
                  ) : <Placeholder m={m} />}
                  {s && <span className="absolute bottom-2 right-2"><Play /></span>}
                  {m.tag && <span className="absolute left-2 top-2 rounded-full bg-good px-2 py-0.5 text-xs font-extrabold text-white">{m.tag}</span>}
                </span>
                <span className="flex w-full flex-1 flex-col px-3.5 pb-3 pt-2.5">
                  <b className="font-display text-lg leading-tight">{nameOf(m)}</b>
                  <span className="mt-0.5 text-sm leading-snug text-muted">{getOf(m)}</span>
                  {price && <span className="mt-auto pt-1.5 text-sm text-muted"><b className="font-display text-base text-ink">{money(price.perMin)}</b> about a min</span>}
                  {owner && price && m.kind !== "series" && <span className="mt-1 text-xs font-bold text-muted">👑 our cost about {money(costPerMinute(m.kind))} a min</span>}
                </span>
              </button>
              {onPick && (
                <div className="grid gap-2 px-3.5 pb-3.5">
                  {subChips(m)}
                  {!m.href ? <button type="button" className="btn-brand w-full rounded-xl px-3 py-2 text-sm" onClick={() => onPick(m.kind, subOf(m))}>✨ Make it</button>
                    : <Link href={member ? m.href : "/studio/signup/"} className="btn-brand w-full rounded-xl px-3 py-2 text-sm">{member ? "✨ Make it" : "Sign up"}</Link>}
                </div>
              )}
            </div>
          );
        })}
        <Link href="/studio/create/" className={`flex flex-col items-start justify-center gap-1 rounded-2xl border border-dashed border-brand/60 bg-brand/10 p-4 transition hover:bg-brand/20 ${home ? "" : "hidden"}`}>
          <b className="font-display text-lg">Not sure?</b><span className="text-sm text-muted">Tell our helper your idea. It asks you a few easy questions.</span><b className="mt-1 text-brand">Help me choose →</b>
        </Link>
      </div>

      {sel && (
        <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/80 p-4 sm:p-6 lg:items-center" onClick={() => setOpen(null)}>
          <div role="dialog" aria-label={sel.title} className="card w-full max-w-5xl p-5" onClick={(e) => e.stopPropagation()}>
            <div className="mb-3 flex items-center justify-between gap-3">
              <h3 className="text-2xl font-bold">{sel.pic} {sel.title}{selFilm?.title ? ` · ${selFilm.title}` : ""}</h3>
              <button type="button" className="shrink-0 rounded-xl border border-line px-3 py-1.5 font-extrabold hover:border-brand" onClick={() => setOpen(null)}>✕ Close</button>
            </div>
            <div className="grid gap-5 lg:grid-cols-[1.35fr_1fr]">
              <div>
                {selFilm ? (
                  sel.kind === "voice"
                    ? <audio src={selFilm.url} controls autoPlay className="w-full" />
                    : <video src={selFilm.url} controls autoPlay playsInline className="aspect-video w-full rounded-2xl bg-black" />
                ) : (
                  <div className="aspect-video w-full overflow-hidden rounded-2xl"><Placeholder m={sel} /></div>
                )}
                {home && other(selFilm)}
                <p className="mt-2 text-sm text-muted">Made with HehuLab Studio · AI voice and AI video · marked “Made with AI”.</p>
              </div>
              <div className="flex flex-col gap-3">
                {selPrice && <p className="text-muted"><b className="font-display text-3xl text-ink">{money(selPrice.perMin)}</b> about a min</p>}
                {owner && selPrice && sel.kind !== "series" && <p className="text-sm font-bold text-muted">👑 our cost about {money(costPerMinute(sel.kind))} a min · customers pay {money(selPrice.perMin)}</p>}
                <p>{sel.text}</p>
                <ul className="grid gap-1 text-[15px] text-muted"><li>✍️ You give: <b className="text-ink">{sel.give}</b></li><li>🎬 You get: <b className="text-ink">{sel.get}</b></li><li>⏱ {sel.time}</li></ul>
                {sel.sub === "3d" && <div><ThreeList small /><p className="mt-2 text-sm font-bold">💲 + about {money(shotPrice({ id: "map" }, "docu"))} for each 3D map{owner ? ` · 👑 our cost about ${money(shotCostUsd({ id: "map" }))}` : ""}</p></div>}
                {subChips(sel)}
                <div className="mt-auto flex flex-wrap gap-2 pt-1">
                  {onPick && !sel.href
                    ? <button type="button" className="btn-brand px-6" onClick={() => { setOpen(null); onPick(sel.kind, subOf(sel)); }}>✨ Make this →</button>
                    : <Link href={member ? sel.href || sel.link || `/studio/create/?kind=${sel.kind}` : "/studio/signup/"} className="btn-brand px-6">{member ? "✨ Make this →" : "Sign up to make this →"}</Link>}
                  {!member && FREE_TRY[sel.kind] && <Link href={FREE_TRY[sel.kind]} className="btn-line px-5">🎁 Free try</Link>}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
      {home && ( // ❓ Dec 28 (Fik: "a small tab to explain why you use this, why you use that"): one line, the whole guide opens
        <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 rounded-2xl border border-line bg-panel px-5 py-3">
          <b className="font-display text-lg">AI video or 3D? <span className="ml-1 rounded-full bg-good px-2 py-0.5 align-middle text-xs font-extrabold text-white">New</span></b>
          <span className="text-muted">You can use all three in one film. This is when each one works best.</span>
          <span className="ml-auto flex flex-wrap items-center gap-4"><MotionHelp kind="docu" label="See the difference" className="font-bold text-brand hover:underline" /><Link href="/studio/create/?kind=docu" className="font-bold text-brand hover:underline">🎞️ Make a documentary →</Link></span>
        </div>
      )}
    </>
  );
}
