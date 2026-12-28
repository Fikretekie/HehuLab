import Link from "next/link";
import SiteHeader from "../../components/SiteHeader";
import StudioShowcase from "../../components/StudioShowcase";
import { MotionGuide } from "../../components/Shots3D";

// 🎬 HehuLab Studio — the welcome page (Fik, Dec 5: "more welcoming, not intimidating").
// Dec 14 (Fik: "simplify"): only the welcome, every service (small video + info + sign up) and our languages.
// How it works, who it is for, prices and questions moved to /studio/info/ (menu: How it works · Prices).

// ready: true = order today · "month" = coming this month · false = coming as families record more
const LANGS = [ // Dec 13 (Fik): launch with Tigrinya, English, Amharic, Somali, Swahili; Tigre, Bilen, Kunama later
  ["English", "English", true], ["ትግርኛ", "Tigrinya", true], ["አማርኛ", "Amharic", true], ["Soomaali", "Somali", true],
  ["Kiswahili", "Swahili", true], ["ትግሬ", "Tigre", false], ["ብሊን", "Bilen", false], ["Kunama", "Kunama", false],
];

function NewsPreview() {
  // A friendly picture of what a finished news video looks like (drawn with CSS, no real footage).
  return (
    <div className="relative aspect-video w-full overflow-hidden rounded-xl3 border-2 border-line bg-gradient-to-br from-[#1d4f9e] via-[#16305a] to-[#0b1528] shadow-2xl">
      <div className="absolute inset-0 opacity-30" style={{ backgroundImage: "radial-gradient(circle at 75% 30%, #ffc93c 0, transparent 40%)" }} />
      <div className="absolute right-4 top-4 rounded-lg bg-white/90 px-3 py-1 font-display text-sm font-extrabold text-[#102542]">Your logo</div>
      <div className="absolute left-4 top-4 flex items-center gap-2 rounded-full bg-[#B8441C] px-3 py-1 text-xs font-extrabold text-white">
        <span className="h-2 w-2 animate-pulse rounded-full bg-white" /> NEWS
      </div>
      <svg className="absolute inset-x-0 bottom-0 h-3/4 w-full" viewBox="0 0 400 150" preserveAspectRatio="none" aria-hidden="true">
        <circle cx="300" cy="45" r="22" fill="#FFC93C" opacity="0.9" />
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
      <div className="absolute left-1/2 top-1/2 flex h-16 w-16 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full bg-sun text-2xl text-ink shadow-lg">▶</div>
    </div>
  );
}

export default function StudioHome() {
  return (
    <>
      <SiteHeader area="studio" />
      <main className="pb-24">
        {/* 1. Welcome */}
        <section className="wrap grid items-center gap-10 py-12 md:grid-cols-[1.35fr_0.9fr]">
          <div>
            <p className="chip mb-5">🎬 HehuLab Studio · in our languages</p>
            <h1 className="mb-5 text-5xl font-bold leading-[1.1] lg:text-6xl">Tell your story in your own language.</h1>
            <p className="mb-8 max-w-xl text-xl text-muted">
              News, ads, documentaries, movies and cartoons — in Tigrinya, English, Amharic, Somali and Swahili. Just your words and pictures.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link href="/studio/create/" className="btn-brand px-7 text-lg">✨ Make a video</Link>
              <Link href="/studio/try/" className="btn-line px-7 text-lg">🎁 Try it free</Link>
            </div>
            <p className="mt-6 text-sm font-bold text-muted">✓ Free try, no account, no card · ✓ See the price first · ✓ Your logo on every video</p>
          </div>
          <div className="w-full max-w-md justify-self-end"><NewsPreview /></div>
        </section>

        {/* 2. What do you want to make? */}
        <section className="wrap py-10">
          <h2 className="mb-2 text-4xl font-bold">What would you like to make?</h2>
          <p className="mb-8 text-lg text-muted">Each one plays a real example. Click it to watch with sound. <Link href="/studio/info/" className="font-bold text-brand hover:underline">How it works &amp; prices →</Link></p>
          <StudioShowcase />
          {/* ❓ Dec 28 (Fik: "a small tab to explain why you use this, why you use that") */}
          <div className="card mx-auto mt-8 max-w-3xl p-6">
            <h3 className="mb-1 text-2xl font-bold">AI video or 3D? <span className="rounded-full bg-good px-2 py-0.5 align-middle text-xs font-extrabold text-white">New</span></h3>
            <p className="mb-4 text-muted">You can use all three in one film. This is when each one works best.</p>
            <MotionGuide kind="docu" />
            <Link href="/studio/create/?kind=docu" className="btn-brand mt-4 inline-block px-5">🎞️ Make a documentary</Link>
          </div>
        </section>

        {/* 3. Languages */}
        <section className="wrap py-6">
          <div className="card flex flex-wrap items-center justify-between gap-6 p-6">
            <div>
              <h2 className="mb-1 text-3xl font-bold">Our languages</h2>
              <p className="text-muted">Tigrinya, English and Amharic are ready. Somali and Swahili are new (beta). Tigre, Bilen and Kunama are under construction.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              {LANGS.map(([native, en, ready]) => (
                <span key={en} className={`rounded-full border-2 px-4 py-2 font-extrabold ${ready === true ? "border-brand bg-brand text-white" : ready ? "border-brand/60 text-ink" : "border-line text-muted"}`}>
                  <span className="font-geez">{native}</span>{native !== en && <span className="ml-1.5 text-sm opacity-80">{en}</span>}
                  {ready === true ? " ✓" : ready === "beta" ? <span className="ml-1.5 text-xs">✓ new · beta</span> : ready === "month" ? <span className="ml-1.5 text-xs">this month</span> : <span className="ml-1.5 text-xs">🚧 coming soon</span>}
                </span>
              ))}
            </div>
          </div>
        </section>

      </main>
      <footer className="bg-ink text-white">
        <div className="wrap flex flex-wrap justify-between gap-4 py-8 text-sm">
          <span className="font-display text-xl font-bold">HehuLab Studio</span>
          <span>Our presenters and voices are made by AI. Every video is marked “Made with AI”.</span>
          <span>Mesob International · <Link href="/privacy/" className="underline">Privacy</Link> · <Link href="/terms/" className="underline">Terms</Link></span>
        </div>
      </footer>
    </>
  );
}
