"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { useKid } from "../../../components/KidState";
import { useT } from "../../../components/uiText";
import { Paywall, useAccess } from "../../../components/Access";

// 📖 Reading and ✍️ Writing (Fik, Dec 10): the stories from HehuLab Voices, on grade shelves.
// Grade 1 to Grade 5+ (kids' stories, easiest first) and Grown-ups (culture, sports, news …). Not for Pre-K / K —
// little ones have the bedtime stories. Political stories never get here (filtered when the library is made).
// The library is made by education_library.sh and lives at /data/library/ (index.json + one file per story).
// Read: one line at a time, big, with English when you want it. Write: find the missing word (3 choices).
// Every story shows where it came from at the bottom.

const SHELVES = [
  { id: "k2", name: "Grade 1" }, { id: "k3", name: "Grade 2" }, { id: "k4", name: "Grade 3" },
  { id: "k5", name: "Grade 4" }, { id: "k6", name: "Grade 5+" }, { id: "adult", name: "Grown-ups" },
];
const CATS = { kids: "🧒 Kids", culture: "🎭 Culture", sports: "⚽ Sports", news: "📰 News", other: "📄 Other" };

function shuffle(a, seed) {
  const r = [...a];
  let s = seed;
  for (let i = r.length - 1; i > 0; i--) {
    s = (s * 9301 + 49297) % 233280;
    const j = Math.floor((s / 233280) * (i + 1));
    [r[i], r[j]] = [r[j], r[i]];
  }
  return r;
}

// ✍️ one question per line: the longest word is hidden, the child picks it from 3 words of the story
function question(story, at) {
  const words = story.text[at][0].split(/\s+/);
  const clean = (w) => w.replace(/[።፡፣፤፥፦?!"“”'.,:;()\-]/g, "");
  let k = 0;
  words.forEach((w, i) => { if (clean(w).length > clean(words[k]).length) k = i; });
  const answer = clean(words[k]);
  const pool = [...new Set(story.text.flatMap((l) => l[0].split(/\s+/).map(clean)))].filter((w) => w.length > 1 && w !== answer);
  const others = shuffle(pool, at + 7).slice(0, 2);
  return { words, k, answer, choices: shuffle([answer, ...others], at + 3) };
}

function Reader({ id, onBack }) {
  const [story, setStory] = useState(null);
  const [err, setErr] = useState("");
  const [mode, setMode] = useState("read");
  const [at, setAt] = useState(0);
  const [english, setEnglish] = useState(true);
  const [picked, setPicked] = useState(null);
  const [score, setScore] = useState(0);
  useEffect(() => {
    fetch(`/data/library/${id}.json`).then((r) => { if (!r.ok) throw new Error(); return r.json(); })
      .then(setStory).catch(() => setErr("This story could not be opened."));
  }, [id]);
  useEffect(() => {
    const key = (e) => {
      if (mode !== "read" || !story) return;
      if (e.key === "ArrowRight") setAt((a) => Math.min(story.text.length - 1, a + 1));
      if (e.key === "ArrowLeft") setAt((a) => Math.max(0, a - 1));
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [mode, story]);
  if (err) return <p className="card p-6 font-bold text-accent">{err}</p>;
  if (!story) return <p className="text-muted">Opening the story…</p>;
  const n = story.text.length;
  const [ti, en, ok] = story.text[at];
  const q = mode === "write" ? question(story, at) : null;
  const go = (d) => { setPicked(null); setAt((a) => Math.min(n - 1, Math.max(0, a + d))); };
  const finished = mode === "write" && at === n - 1 && picked;

  return (
    <div>
      <button onClick={onBack} className="font-bold text-brand">← All stories</button>
      <div className="mt-3 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-geez text-4xl font-bold">{story.title}</h1>
          <p className="mt-1 text-muted">{story.langName} · {n} lines · about {story.minutes} min · {CATS[story.cat] || story.cat}</p>
        </div>
        <div className="flex gap-2">
          {[["read", "📖 Read"], ["write", "✍️ Write"]].map(([m, name]) => (
            <button key={m} onClick={() => { setMode(m); setAt(0); setPicked(null); setScore(0); }}
              className={`rounded-xl px-5 py-2.5 text-lg font-extrabold ${mode === m ? "bg-brand text-white" : "bg-white hover:bg-line"}`}>{name}</button>
          ))}
        </div>
      </div>

      <div className="card mt-6 p-8">
        <div className="mb-5 h-2.5 overflow-hidden rounded-full bg-soft">
          <div className="h-full rounded-full bg-brand transition-all" style={{ width: `${((at + 1) / n) * 100}%` }} />
        </div>
        <p className="mb-2 text-sm font-bold text-muted">Line {at + 1} of {n}{ok === 0 ? " · 🤖 not checked yet" : ""}</p>

        {mode === "read" ? (
          <>
            <p className="font-geez text-4xl font-bold leading-relaxed">{ti}</p>
            {english && en && <p className="mt-4 text-2xl text-muted">{en}</p>}
          </>
        ) : (
          <>
            <p className="mb-2 font-bold text-muted">Which word is missing?</p>
            <p className="font-geez text-4xl font-bold leading-relaxed">
              {q.words.map((w, i) => (
                <span key={i}>{i === q.k
                  ? <span className={`mx-1 inline-block min-w-[5rem] rounded-xl border-b-4 px-2 ${picked ? (picked === q.answer ? "border-good text-good" : "border-accent text-accent") : "border-brand text-transparent"}`}>{picked ? q.answer : "____"}</span>
                  : `${w} `}</span>
              ))}
            </p>
            {english && en && <p className="mt-4 text-xl text-muted">{en}</p>}
            <div className="mt-6 flex flex-wrap gap-3">
              {q.choices.map((c) => (
                <button key={c} disabled={!!picked} onClick={() => { setPicked(c); if (c === q.answer) setScore((s) => s + 1); }}
                  className={`rounded-2xl border-4 px-6 py-3 font-geez text-2xl font-bold ${picked && c === q.answer ? "border-good bg-good/10" : picked === c ? "border-accent" : "border-line bg-white hover:border-brand"}`}>{c}</button>
              ))}
            </div>
            {picked && <p className={`mt-4 text-xl font-extrabold ${picked === q.answer ? "text-good" : "text-accent"}`}>
              {picked === q.answer ? "⭐ ጎበዝ! Well done!" : `Almost! The word is ${q.answer}.`}</p>}
            {finished && <p className="mt-4 rounded-2xl bg-soft p-4 text-2xl font-extrabold">🏁 {score} of {n} right!</p>}
          </>
        )}

        <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
          <label className="flex items-center gap-2 font-bold">
            <input type="checkbox" checked={english} onChange={(e) => setEnglish(e.target.checked)} /> Show English
          </label>
          <div className="flex gap-3">
            <button className="btn-line" disabled={at === 0} onClick={() => go(-1)}>◀ Back</button>
            <button className="btn-brand px-8" disabled={at === n - 1 || (mode === "write" && !picked)} onClick={() => go(1)}>Next ▶</button>
          </div>
        </div>
      </div>
      <p className="mt-4 text-sm text-muted">
        {story.source ? `Source: ${story.source} · retold in simple words for HehuLab.` : "Written for HehuLab."} Stories are made with AI help and checked by our team.
      </p>
    </div>
  );
}

function Library() {
  const { kid } = useKid();
  const { t } = useT();
  const params = useSearchParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [lang, setLang] = useState(kid.lang || "ti");
  const start = kid.learner === "adult" ? "adult" : SHELVES.some((s) => s.id === kid.grade) ? kid.grade : "k2";
  const [shelf, setShelf] = useState(start);
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(params.get("id") || "");
  useEffect(() => {
    fetch("/data/library/index.json").then((r) => { if (!r.ok) throw new Error(); return r.json(); })
      .then(setData).catch(() => setErr("The story library is not ready yet."));
  }, []);
  const langs = useMemo(() => {
    const m = {};
    (data?.stories || []).forEach((s) => { m[s.lang] = s.langName; });
    return Object.entries(m);
  }, [data]);
  const list = useMemo(() => (data?.stories || []).filter((s) => s.lang === lang && s.shelf === shelf
    && (!q || s.title.toLowerCase().includes(q.toLowerCase()))), [data, lang, shelf, q]);
  const openStory = (id) => { setOpen(id); window.history.replaceState(null, "", id ? `?id=${id}` : "/app/read/"); window.scrollTo(0, 0); };

  if (open) return <Reader id={open} onBack={() => openStory("")} />;
  return (
    <main>
      <p className="eyebrow text-accent">{t("read.eyebrow")}</p>
      <h1 className="mt-1 text-4xl font-bold">{t("read.title")}</h1>
      <p className="mt-2 text-lg text-muted">Pick your grade. Read line by line, then find the missing words.</p>
      {(kid.grade === "k0" || kid.grade === "k1") && kid.learner !== "adult" && (
        <p className="mt-4 rounded-2xl bg-white p-4 font-bold">🌙 Reading starts at Grade 1. For little ones, try the <Link href="/app/stories/" className="text-brand underline">bedtime stories</Link>.</p>
      )}

      {err && <p className="card mt-6 p-6 font-bold text-accent">{err}</p>}
      {data && (
        <>
          <div className="mt-6 flex flex-wrap items-center gap-2">
            {SHELVES.map((s) => {
              const c = data.stories.filter((x) => x.lang === lang && x.shelf === s.id).length;
              return (
                <button key={s.id} onClick={() => setShelf(s.id)}
                  className={`rounded-xl px-4 py-2 font-extrabold ${shelf === s.id ? "bg-brand text-white" : "bg-white hover:bg-line"}`}>
                  {s.name} <span className="text-sm opacity-70">{c}</span>
                </button>
              );
            })}
            <span className="mx-2 h-6 w-px bg-line" />
            {langs.map(([id, name]) => (
              <button key={id} onClick={() => setLang(id)} className={`chip ${lang === id ? "border-brand text-brand" : ""}`}>{name}</button>
            ))}
            <input className="input ml-auto w-64 py-2" placeholder="🔎 Find a story" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
          {list.length === 0 ? (
            <p className="card mt-6 p-8 text-lg text-muted">No stories on this shelf yet{q ? " for this search" : ""}. More come every week.</p>
          ) : (
            <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {list.map((s) => (
                <button key={s.id} onClick={() => openStory(s.id)} className="card p-5 text-left transition hover:-translate-y-0.5 hover:border-brand">
                  <p className="font-geez text-xl font-bold leading-snug">{s.title}</p>
                  <p className="mt-2 text-sm text-muted">{s.lines} lines · about {s.minutes} min · {CATS[s.cat] || s.cat}</p>
                  <p className="mt-1 text-xs text-muted">{s.english === s.lines ? "🇬🇧 English for every line" : `🇬🇧 English for ${s.english} lines`}{s.source ? ` · ${s.source}` : ""}</p>
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </main>
  );
}

// useSearchParams needs a Suspense wrapper when the site is built as static files.
function ReadPageInner() {
  return (
    <Suspense fallback={null}>
      <Library />
    </Suspense>
  );
}

// ⭐ reading and writing: part of the Education plan (the free demo shows the lock with prices)
export default function ReadPage() {
  const access = useAccess("education");
  if (!access.loading && !access.full) return <Paywall what="reading and writing" />;
  return <ReadPageInner />;
}
