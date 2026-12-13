"use client";

import { useState } from "react";
import Link from "next/link";

// 🎯 "Find your starting point." (Figma, Dec 11): language pills on the right, one small tile per grade.
// Every subject, math included, is taught in the language picked here.
const LANGS = ["Tigrinya", "Amharic", "Somali", "Swahili"];
const SOON = ["Tigre", "Bilen", "Kunama"]; // 🚧 under construction (Fik, Dec 13)

const GRADES = [
  { name: "Pre-Kindergarten", what: "First words and songs", tint: "#3a2a26" },
  { name: "Kindergarten", what: "The letters", tint: "#38331f" },
  { name: "Grade 1", what: "First words", tint: "#24352a" },
  { name: "Grade 2", what: "Read sentences", tint: "#222d3d" },
  { name: "Grade 3", what: "Talk in sentences", tint: "#2c2740" },
  { name: "Grade 4", what: "Read longer stories", tint: "#3a2533" },
  { name: "Grade 5", what: "Write your own story", tint: "#203533" },
];

export default function GradeRow() {
  const [lang, setLang] = useState("Tigrinya");
  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-[clamp(32px,3.6vw,44px)] leading-tight">Find your starting point.</h2>
          <p className="mt-1 text-muted">Pick a language and a grade. Lessons include math in the same language.</p>
        </div>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Language">
          {LANGS.map((l) => (
            <button key={l} type="button" onClick={() => setLang(l)} aria-pressed={lang === l}
              className={`rounded-full px-4 py-1.5 text-sm font-semibold transition ${lang === l
                ? "bg-brand text-[rgb(var(--c-on-brand))]" : "border border-line text-muted hover:text-ink"}`}>
              {l}
            </button>
          ))}
          {SOON.map((l) => (
            <span key={l} title="Under construction" className="cursor-not-allowed rounded-full border border-line px-4 py-1.5 text-sm font-semibold text-muted opacity-60">
              {l} 🚧 soon
            </span>
          ))}
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        {GRADES.map((g) => (
          <Link key={g.name} href="/app/" style={{ background: g.tint }}
            className="rounded-2xl border border-white/5 p-4 no-underline transition hover:-translate-y-0.5 hover:border-brand">
            <p className="text-sm font-bold text-ink">{g.name}</p>
            <p className="mt-1 text-xs text-muted">{g.what}</p>
          </Link>
        ))}
      </div>
      <p className="mt-4 text-sm text-muted">A {lang} learner does math in {lang}. Not sure about the grade? A 2-minute placement game picks it.</p>
    </>
  );
}
