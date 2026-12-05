"use client";

import { useEffect, useState } from "react";
import SiteHeader from "../../../components/SiteHeader";
import StoryBuilder, { FREE, KINDS } from "../../../components/StoryBuilder";

// 🎁 Free try (Fik, Dec 5): before buying anything, make a short News, Documentary or Movie for free —
// upload a logo, pictures for each part, the words — and watch it. Made in the browser, so it costs nothing.
// /studio/try/#news, #docu or #movie opens that one straight away.

const PICK = [
  { id: "news", example: "Today's 3 top stories for your channel" },
  { id: "docu", example: "The story of your village in 3 chapters" },
  { id: "movie", example: "A short tale in 3 scenes with subtitles" },
];

export default function FreeTry() {
  const [kind, setKind] = useState(null);
  useEffect(() => {
    const fromHash = () => {
      const h = window.location.hash.slice(1);
      setKind(KINDS[h] ? h : null);
    };
    fromHash();
    window.addEventListener("hashchange", fromHash);
    return () => window.removeEventListener("hashchange", fromHash);
  }, []);
  const pick = (k) => {
    setKind(k);
    history.replaceState(null, "", k ? `#${k}` : " ");
    window.scrollTo({ top: 0 });
  };

  return (
    <>
      <SiteHeader area="studio" />
      <main className="mx-auto max-w-6xl px-6 pb-20 pt-8">
        {kind ? (
          <StoryBuilder key={kind} kind={kind} free onBack={() => pick(null)} />
        ) : (
          <>
            <p className="chip mb-4 bg-good/20">🎁 Free · no account · no card</p>
            <h1 className="mb-3 text-5xl font-bold">Try the Studio for free</h1>
            <p className="mb-8 max-w-2xl text-xl text-muted">
              Pick what you want to make. Upload your logo and pictures, write the words, and watch your video. It takes about 5
              minutes.
            </p>
            <div className="grid gap-4 md:grid-cols-3">
              {PICK.map((p) => {
                const K = KINDS[p.id];
                return (
                  <button key={p.id} onClick={() => pick(p.id)}
                    className="card group p-6 text-left transition hover:-translate-y-1 hover:border-brand">
                    <span className="mb-3 block text-5xl" aria-hidden="true">{K.icon}</span>
                    <h2 className="mb-1 text-2xl font-bold">{K.title.replace(" Builder", "")}</h2>
                    <p className="mb-3 text-muted">{K.what}</p>
                    <p className="text-sm"><b>For example:</b> <span className="text-muted">{p.example}</span></p>
                    <span className="mt-4 inline-block font-extrabold text-brand group-hover:underline">Start free →</span>
                  </button>
                );
              })}
            </div>
            <div className="card mt-8 grid gap-4 p-6 md:grid-cols-4">
              {[
                ["1", "Upload your logo"],
                ["2", `Add up to ${FREE.pics} pictures for each part`],
                ["3", "Write the words"],
                ["4", "Watch it and download"],
              ].map(([n, t]) => (
                <div key={n} className="flex items-center gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-brand font-bold text-white">{n}</span>
                  <span className="font-bold">{t}</span>
                </div>
              ))}
            </div>
            <p className="mt-4 text-sm text-muted">
              The free try makes up to {FREE.parts} parts with a small “Free demo” mark. Your pictures never leave your computer.
            </p>
          </>
        )}
      </main>
    </>
  );
}
