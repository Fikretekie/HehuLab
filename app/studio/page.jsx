import Link from "next/link";
import SiteHeader from "../../components/SiteHeader";
import StudioShowcase from "../../components/StudioShowcase";
import StudioPrices from "../../components/StudioPrices";

// 🎬 HehuLab Studio — the welcome page (Fik, Dec 5: "more welcoming, not intimidating").
// Simple first: what you can make, how daily news works, who it is for, prices in one line, questions.
// The full maker (movies, documentaries, ads, voice, all prices) lives at /studio/make/.

const STEPS = [
  { n: 1, pic: "✍️", title: "Write your news", text: "Type or paste each news story. One box for each story." },
  { n: 2, pic: "🖼️", title: "Add pictures and your logo", text: "We tell you how many pictures fit each story. Your logo sits in the corner." },
  { n: 3, pic: "🎙️", title: "Pick a voice", text: "Choose an AI voice, or use your own recording." },
  { n: 4, pic: "▶️", title: "Watch, fix, download", text: "Watch it first. Change anything you like, then download and upload to YouTube." },
];

const FOR = [
  { pic: "📺", title: "YouTube creators", text: "Daily news, explainers and stories for your community, without a studio or a camera." },
  { pic: "🏪", title: "Small businesses", text: "Ads for your shop, restaurant or event, in the languages your customers speak." },
  { pic: "👨‍👩‍👧", title: "Families and communities", text: "Celebrations, history and culture, told in our own languages for the next generation." },
];

// ready: true = order today · "month" = coming this month · false = coming as families record more
const LANGS = [ // Dec 13 (Fik): launch with Tigrinya, English, Amharic, Somali, Swahili; Tigre, Bilen, Kunama later
  ["English", "English", true], ["ትግርኛ", "Tigrinya", true], ["አማርኛ", "Amharic", true], ["Soomaali", "Somali", "beta"],
  ["Kiswahili", "Swahili", "beta"], ["ትግሬ", "Tigre", false], ["ብሊን", "Bilen", false], ["Kunama", "Kunama", false],
];

const FAQ = [
  ["Is there a free try?", "Yes. Make a short news, documentary or movie (up to 3 parts) with your logo and pictures, for free, before you buy anything."],
  ["Do I need a camera or editing skills?", "No. You bring the words and pictures; the Studio puts them together into a video."],
  ["Can I use my own voice?", "Yes. In the News Builder you can add your own recording for each story instead of the AI voice."],
  ["Will I know the price before anything is made?", "Always. Every order shows its price first. If a video cannot be made, you are not charged."],
  ["Can I change something after I see it?", "Yes. Go back to any step, add or remove pictures, fix the text, and make it again."],
  ["Is it labeled as AI?", "Yes. Every video says “Made with AI”. Our presenters and voices are made by AI — never a real person's face or voice without their written OK."],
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
              Make YouTube news, ads, documentaries, short movies and cartoons in Tigrinya, English and Amharic — and now Somali and Swahili (new).
              No camera, no studio, no editing.
              Just your words and your pictures.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link href="/studio/create/" className="btn-brand px-7 text-lg">✨ Make a video</Link>
              <Link href="/studio/try/" className="btn-line px-7 text-lg">🎁 Try it free</Link>
            </div>
            <p className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-sm font-bold text-muted">
              <span>✓ Free try, no account, no card</span>
              <span>✓ See the price before anything is made</span>
              <span>✓ Fix anything before you download</span>
              <span>✓ Your logo on every video</span>
            </p>
          </div>
          <div className="w-full max-w-md justify-self-end"><NewsPreview /></div>
        </section>

        {/* 2. What do you want to make? */}
        <section className="wrap py-10">
          <h2 className="mb-2 text-4xl font-bold">What would you like to make today?</h2>
          <p className="mb-8 text-lg text-muted">Hover to see a real example. Click to watch it big — then make your own, step by step.</p>
          <StudioShowcase />
        </section>

        {/* 2b. Free try */}
        <section className="wrap py-6">
          <div className="flex flex-wrap items-center justify-between gap-6 rounded-xl3 border-2 border-good/50 bg-good/10 p-8">
            <div>
              <p className="mb-1 text-3xl font-bold">🎁 Try it free first</p>
              <p className="text-lg text-muted">Make a short news, documentary or movie with your own logo and pictures. No account, no card.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link href="/studio/try/#news" className="btn-brand">📰 News</Link>
              <Link href="/studio/try/#docu" className="btn-brand">🎞️ Documentary</Link>
              <Link href="/studio/try/#movie" className="btn-brand">🎬 Short movie</Link>
            </div>
          </div>
        </section>

        {/* 3. How daily news works */}
        <section id="how" className="wrap scroll-mt-6 py-14">
          <div className="card p-8 lg:p-12">
            <p className="chip mb-4">📰 Daily news</p>
            <h2 className="mb-2 text-4xl font-bold">How it works: 4 easy steps</h2>
            <p className="mb-10 text-lg text-muted">Your first news video takes about 10 minutes. After that, even less.</p>
            <ol className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
              {STEPS.map((s) => (
                <li key={s.n} className="relative">
                  <div className="mb-4 flex items-center gap-3">
                    <span className="flex h-12 w-12 items-center justify-center rounded-full bg-brand font-display text-xl font-bold text-white">{s.n}</span>
                    <span className="text-3xl" aria-hidden="true">{s.pic}</span>
                  </div>
                  <h3 className="mb-1 text-xl font-bold">{s.title}</h3>
                  <p className="text-muted">{s.text}</p>
                </li>
              ))}
            </ol>
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <Link href="/studio/create/?kind=news" className="btn-brand px-7 text-lg">Try it now →</Link>
              <span className="text-muted">Add intro, outro and short breaks between stories too.</span>
            </div>
          </div>
        </section>

        {/* 4. Who it is for */}
        <section className="wrap py-10">
          <h2 className="mb-8 text-4xl font-bold">Made for our community</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {FOR.map((f) => (
              <div key={f.title} className="card p-6">
                <span className="mb-3 block text-4xl" aria-hidden="true">{f.pic}</span>
                <h3 className="mb-1 text-xl font-bold">{f.title}</h3>
                <p className="text-muted">{f.text}</p>
              </div>
            ))}
          </div>
        </section>

        {/* 5. Languages */}
        <section className="wrap py-10">
          <div className="card flex flex-wrap items-center justify-between gap-6 p-8">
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

        {/* 6. Prices, simply */}
        <section id="prices" className="wrap scroll-mt-6 py-10">
          <StudioPrices />
        </section>

        {/* 7. Questions */}
        <section className="wrap py-10">
          <h2 className="mb-6 text-4xl font-bold">Questions</h2>
          <div className="grid gap-3 lg:grid-cols-2">
            {FAQ.map(([q, a]) => (
              <details key={q} className="card group p-5">
                <summary className="cursor-pointer list-none text-lg font-bold">
                  <span className="mr-2 inline-block text-brand transition group-open:rotate-90">▸</span>{q}
                </summary>
                <p className="mt-3 text-muted">{a}</p>
              </details>
            ))}
          </div>
        </section>

        {/* 8. Last call */}
        <section className="wrap pt-10">
          <div className="rounded-xl3 bg-brand p-10 text-center text-white lg:p-14">
            <h2 className="mb-3 text-4xl font-bold">Ready to make your first news?</h2>
            <p className="mb-8 text-lg text-white/85">Write it, add your pictures, and watch it come to life.</p>
            <div className="flex flex-wrap justify-center gap-3">
              <Link href="/studio/try/" className="btn-sun px-8 text-lg">🎁 Try it free</Link>
              <Link href="/studio/create/?kind=news" className="btn-line border-white/40 bg-transparent px-8 text-lg text-white">📰 Make my daily news</Link>
            </div>
          </div>
          <p className="mt-8 text-center">
            <Link href="/" className="font-extrabold text-brand hover:underline">📚 Go to HehuLab Education →</Link>
          </p>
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
