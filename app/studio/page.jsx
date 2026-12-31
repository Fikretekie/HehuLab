import SiteHeader from "../../components/SiteHeader";
import StudioShowcase from "../../components/StudioShowcase";
import HeroBox from "../../components/HeroBox";
import StudioFooter from "../../components/StudioFooter";

// 🎬 HehuLab Studio — the welcome page (Fik, Dec 5: "more welcoming, not intimidating").
// Dec 14 (Fik: "simplify"): only the welcome, every service (small video + info + sign up) and our languages.
// How it works, who it is for, prices and questions moved to /studio/info/ (menu: How it works · Prices).

// ready: true = order today · "month" = coming this month · false = coming as families record more
const LANGS = [ // Dec 13 (Fik): launch with Tigrinya, English, Amharic, Somali, Swahili; Tigre, Bilen, Kunama later
  ["English", "English", true], ["ትግርኛ", "Tigrinya", true], ["አማርኛ", "Amharic", true], ["Soomaali", "Somali", true],
  ["Kiswahili", "Swahili", true], ["ትግሬ", "Tigre", false], ["ብሊን", "Bilen", false], ["Kunama", "Kunama", false],
];

export default function StudioHome() {
  return (
    <>
      <SiteHeader area="studio" />
      <main className="wrap-studio pb-12">
        {/* 1. Welcome (Dec 31, Fik's Figma design "A · Electric blue": one box first, a short page) */}
        <section className="py-10 text-center lg:py-12">
          <p className="chip mb-4 border border-line text-brand">🎬 HehuLab Studio · in our languages</p>
          <h1 className="text-4xl font-bold leading-tight sm:text-5xl lg:text-6xl">What video do you want to make?</h1>
          <p className="mx-auto mb-7 mt-3 max-w-3xl text-lg text-muted">
            <b className="text-ink">Tell your story in your own language.</b> News, ads, documentaries, movies and cartoons — in Tigrinya, English, Amharic, Somali and Swahili. Just your words and pictures.
          </p>
          <HeroBox />
          <p className="mt-5 text-sm font-bold text-muted">✓ Free try, no account, no card · ✓ See the price first · ✓ Your logo on every video</p>
        </section>

        {/* 2. Real examples, every kind of video, AI video or 3D */}
        <StudioShowcase home />

        {/* 3. Languages */}
        <section className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 rounded-2xl border border-line bg-panel px-5 py-3.5">
          <h2 className="text-lg font-bold">Our languages</h2>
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
