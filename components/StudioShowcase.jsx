"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { studioConfig } from "./studioApi";

// 🎬 "What would you like to make?" — every service with a small example video (Fik, Dec 9).
// The examples come from the Studio server (/studio/samples): the owner picks them on the Owner page.
// Hover = the example plays (no sound); click = a bigger player with "Make this".

export const MAKES = [
  { kind: "news", pic: "📰", title: "Daily news", tag: "Most popular",
    text: "Your news bulletin: an AI presenter, your logo, headlines and breaks between stories.",
    give: "Your news text and pictures", get: "A video ready for YouTube", time: "About 15 minutes" },
  { kind: "ad", pic: "📣", title: "Ads", text: "A short ad for your shop, restaurant or event.",
    give: "Your shop, offer and photos", get: "A 15–60 second video", time: "About 20 minutes" },
  { kind: "docu", pic: "🎞️", title: "Documentaries", text: "A place, a tradition or a person, told calmly in chapters.",
    give: "Your topic and photos", get: "A film in chapters", time: "About 20 minutes" },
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
];

function Placeholder({ m }) {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-2 bg-gradient-to-br from-[#1d4f9e] via-[#16305a] to-[#0b1528]">
      <span className="text-5xl">{m.pic}</span>
      <span className="text-xs font-bold text-white/70">example coming soon</span>
    </div>
  );
}

export default function StudioShowcase() {
  const [samples, setSamples] = useState({});
  const [open, setOpen] = useState(null);
  useEffect(() => {
    studioConfig().then(({ api }) => api && fetch(api + "/studio/samples").then((r) => r.json()).then((d) => setSamples(d.samples || {})).catch(() => {}));
  }, []);
  const sel = open && MAKES.find((m) => m.kind === open);

  return (
    <>
      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-5">
        {MAKES.map((m) => {
          const s = samples[m.kind];
          return (
            <button key={m.kind} onClick={() => setOpen(m.kind)}
              className={`card group flex flex-col overflow-hidden p-0 text-left transition hover:-translate-y-1 hover:border-brand ${m.tag ? "border-brand" : ""}`}>
              <div className="relative aspect-video w-full bg-ink">
                {s && m.kind !== "voice" ? (
                  <video src={s.url} muted loop playsInline preload="metadata" className="h-full w-full object-cover"
                    onMouseEnter={(e) => e.currentTarget.play().catch(() => {})} onMouseLeave={(e) => e.currentTarget.pause()} />
                ) : s && m.kind === "voice" ? (
                  <div className="flex h-full w-full items-center justify-center gap-1 bg-gradient-to-br from-[#1d4f9e] to-[#0b1528]">
                    {[3, 6, 9, 5, 8, 4, 7, 10, 6, 3, 5, 8].map((h, i) => (
                      <span key={i} className="w-1.5 rounded-full bg-sun transition-all group-hover:animate-pulse" style={{ height: `${h * 6}px` }} />
                    ))}
                  </div>
                ) : <Placeholder m={m} />}
                <span className="absolute left-2 top-2 rounded-full bg-black/60 px-2 py-0.5 text-xs font-extrabold text-white">{m.pic} {m.title}</span>
                {s && <span className="absolute bottom-2 right-2 flex h-9 w-9 items-center justify-center rounded-full bg-sun text-ink shadow-lg">▶</span>}
                {m.tag && <span className="absolute right-2 top-2 rounded-full bg-good px-2 py-0.5 text-xs font-extrabold text-white">{m.tag}</span>}
              </div>
              <div className="flex flex-1 flex-col p-4">
                <p className="mb-3 text-[15px] text-muted">{m.text}</p>
                <dl className="mt-auto space-y-1 border-t border-line pt-3 text-sm">
                  <div><dt className="inline font-extrabold">You give: </dt><dd className="inline text-muted">{m.give}</dd></div>
                  <div><dt className="inline font-extrabold">You get: </dt><dd className="inline text-muted">{m.get}</dd></div>
                  <div><dt className="inline font-extrabold">Ready in: </dt><dd className="inline text-muted">{m.time}</dd></div>
                </dl>
                <span className="mt-3 font-extrabold text-brand group-hover:underline">{s ? "▶ Watch the example" : "Make one →"}</span>
              </div>
            </button>
          );
        })}
      </div>

      {sel && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-6" onClick={() => setOpen(null)}>
          <div className="card w-full max-w-4xl p-5" onClick={(e) => e.stopPropagation()}>
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-2xl font-bold">{sel.pic} {sel.title}{samples[sel.kind]?.title ? ` · ${samples[sel.kind].title}` : ""}</h3>
              <button className="text-2xl text-muted" onClick={() => setOpen(null)} aria-label="Close">✕</button>
            </div>
            {samples[sel.kind] ? (
              sel.kind === "voice"
                ? <audio src={samples[sel.kind].url} controls autoPlay className="w-full" />
                : <video src={samples[sel.kind].url} controls autoPlay playsInline className="aspect-video w-full rounded-2xl bg-black" />
            ) : (
              <div className="aspect-video w-full overflow-hidden rounded-2xl"><Placeholder m={sel} /></div>
            )}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="text-muted">Made with HehuLab Studio · AI voice and AI video · marked “Made with AI”.</p>
              <Link href={sel.href || `/studio/create/?kind=${sel.kind}`} className="btn-brand px-6">✨ Make this →</Link>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
