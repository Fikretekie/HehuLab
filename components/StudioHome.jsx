"use client";

import HeroBox from "./HeroBox";
import ReadyIdeas from "./ReadyIdeas";
import StudioFooter from "./StudioFooter";
import StudioShowcase from "./StudioShowcase";
import { LangPick, useWords } from "./words";

// 🎬 HehuLab Studio, the welcome page. 🌍 Dec 31 (Fik: "the examples should show English as a default… when you tap, it changes"): one language choice on top
// changes the words AND the example films. How it works, prices and questions are on /studio/info/.
const LANGS = [ // Dec 13 (Fik): launch with Tigrinya, English, Amharic, Somali, Swahili; Tigre, Bilen, Kunama later
  ["English", "English", true], ["ትግርኛ", "Tigrinya", true], ["Soomaali", "Somali", true], ["Kiswahili", "Swahili", true], ["አማርኛ", "Amharic", true],
  ["ትግሬ", "Tigre", false], ["ብሊን", "Bilen", false], ["Kunama", "Kunama", false],
];

export default function StudioHome() {
  const [t] = useWords();
  return (
    <>
      <main className="wrap-studio pb-12">
        <section className="py-8 text-center lg:py-10">
          <div className="mb-4 flex flex-wrap items-center justify-center gap-3"><p className="chip border border-line text-brand">🎬 {t("h_tag")}</p><LangPick /></div>
          <h1 className="text-4xl font-bold leading-tight sm:text-5xl lg:text-6xl">{t("h_title")}</h1>
          <p className="mx-auto mb-7 mt-3 max-w-3xl text-lg text-muted"><b className="text-ink">{t("h_lead")}</b> {t("h_text")}</p>
          <HeroBox />
          <p className="mt-5 text-sm font-bold text-muted">✓ {t("h_free")} · ✓ {t("h_price")} · ✓ {t("h_logo")}</p>
        </section>
        <StudioShowcase home between={<div className="mb-10"><ReadyIdeas /></div>} />
        <section className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl border border-line bg-panel px-5 py-3.5">
          <h2 className="text-lg font-bold">{t("h_langs")}</h2>
          <div className="flex flex-wrap gap-1.5">
            {LANGS.map(([native, en, ready]) => (
              <span key={en} className={`rounded-full border px-2.5 py-1 text-[13px] font-bold ${ready ? "border-brand/60 text-ink" : "border-line text-muted"}`}>
                <span className="font-geez">{native}</span>{native !== en && <span className="ml-1.5 opacity-80">{en}</span>}{ready ? <span className="text-good"> ✓</span> : <span className="ml-1.5 text-xs">🚧 coming soon</span>}
              </span>
            ))}
          </div>
          <p className="w-full text-sm text-muted">Tigrinya, English and Amharic are ready. Somali and Swahili are new (beta). Tigre, Bilen and Kunama are under construction.</p>
        </section>
      </main>
      <StudioFooter />
    </>
  );
}
