import Link from "next/link";
import SiteHeader from "../../components/SiteHeader";
import { Goat, Sheep, Camel } from "../../components/Avatars";
import GradeRow from "../../components/GradeRow";

// 📚 Education home — Fik's Figma design (Dec 11, 2026), in the Studio's gold night colors.
// Hero · 3 ways to learn · Find your starting point · A story before sleep · Meet Rodas + prices · footer.

const WAYS = [
  { n: "01", title: "Play a game", text: "Learn new words by feeding a goat, racing sheep or counting coffee cups.", tint: "#2f2a1d" },
  { n: "02", title: "Practice on your terms", text: "Trace fidel, match words and count. Work on screen or print a practice sheet.", tint: "#1f2c26" },
  { n: "03", title: "Make time for stories", text: "Watch a folk tale or listen to Rodas at bedtime.", tint: "#2a2438" },
];

const STORIES = [
  { title: "The clever goat", meta: "4 minutes · Pre-K and up", Pic: Goat },
  { title: "The camel who counted stars", meta: "5 minutes · Kindergarten and up", Pic: Camel },
  { title: "Bebe finds her way home", meta: "3 minutes · Pre-K and up", Pic: Sheep },
];

export default function Home() {
  return (
    <>
      <SiteHeader />

      {/* Hero */}
      <section className="wrap grid items-center gap-12 py-14 md:grid-cols-[1.1fr_1fr] md:py-20">
        <div className="min-w-0">
          <span className="inline-block rounded-full bg-brand/15 px-3 py-1 text-xs font-bold uppercase tracking-wider text-brand">
            For kids · ages 3 to 11
          </span>
          <h1 className="mb-5 mt-5 text-[clamp(40px,4.6vw,62px)] leading-[1.04]">Give your language a place to grow.</h1>
          <p className="mb-8 max-w-xl text-lg leading-relaxed text-muted">
            Help your child learn heritage languages through games, short lessons and stories with Rodas, your friendly
            AI teacher. Practice math in the same language, too.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link href="/app/" className="btn-brand">Start the free demo →</Link>
            <a href="#grades" className="btn border border-line text-ink hover:border-brand">Explore the curriculum</a>
          </div>
        </div>
        <figure className="min-w-0 rounded-[28px] border border-line bg-panel p-3">
          <img src="/images/hero.jpg"
            alt="Rodas, a young Eritrean teacher in a white dress with a tilet border, shows a letter on a tablet to a smiling girl"
            className="aspect-[16/11] w-full rounded-[20px] object-cover" />
          <figcaption className="flex justify-between px-2 pb-1 pt-3 text-xs text-muted">
            <span className="font-bold uppercase tracking-wider text-brand">Rodas · AI teacher</span>
            <span>Games · Lessons · Stories</span>
          </figcaption>
        </figure>
      </section>

      {/* Three ways to learn */}
      <section className="wrap grid gap-4 pb-16 md:grid-cols-3">
        {WAYS.map((w) => (
          <div key={w.n} className="rounded-2xl border border-white/5 p-6" style={{ background: w.tint }}>
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-black/25 text-xs font-bold text-brand">{w.n}</span>
            <h3 className="mt-4 font-body text-lg font-bold">{w.title}</h3>
            <p className="mt-1 text-sm text-muted">{w.text}</p>
          </div>
        ))}
      </section>

      {/* Find your starting point */}
      <section id="grades" className="bg-panel/60 py-16">
        <div className="wrap"><GradeRow /></div>
      </section>

      {/* A story before sleep */}
      <section id="stories" className="py-16" style={{ background: "#1d1a2b" }}>
        <div className="wrap">
          <p className="text-xs font-bold uppercase tracking-wider text-brand">Bedtime stories</p>
          <h2 className="mt-2 text-[clamp(32px,3.6vw,44px)] leading-tight">A story before sleep</h2>
          <p className="mb-8 mt-1 text-muted">Watch a short movie, or turn off the screen and listen to Rodas.</p>
          <div className="grid gap-4 md:grid-cols-3">
            {STORIES.map(({ title, meta, Pic }) => (
              <Link key={title} href="/app/stories/" className="rounded-2xl border border-line bg-panel p-5 no-underline transition hover:border-brand">
                <div className="flex items-center gap-3">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-black/25"><Pic size={34} /></span>
                  <p className="font-bold text-ink">{title}</p>
                </div>
                <p className="mt-3 text-sm text-muted">{meta}</p>
                <p className="mt-3 flex gap-4 text-sm font-semibold text-brand"><span>Watch →</span><span>Listen only →</span></p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Meet Rodas + prices */}
      <section id="pricing" className="wrap grid gap-5 py-16 lg:grid-cols-[1.15fr_1fr]">
        <div className="flex flex-col items-start gap-6 rounded-[28px] border border-line p-6 sm:flex-row sm:items-center" style={{ background: "#2a2419" }}>
          <img src="/images/rodas.jpg" alt="Rodas, the AI teacher, smiling in a white zuria with a colorful tilet border"
            className="h-40 w-32 shrink-0 rounded-2xl object-cover" />
          <div>
            <span className="rounded-full bg-black/25 px-3 py-1 text-xs font-bold uppercase tracking-wider text-brand">Meet your AI teacher</span>
            <h2 className="mt-3 text-4xl">Selam! I&apos;m Rodas.</h2>
            <p className="mt-1 font-geez text-lg text-brand">ሰላም! ኣነ ሮዳስ እየ።</p>
            <p className="mt-2 text-muted">Practice what you&apos;re learning with me. Your parents get a progress report every Friday.</p>
          </div>
        </div>
        <div className="grid gap-6 rounded-[28px] border border-line bg-panel p-6 sm:grid-cols-2">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-muted">Free demo</p>
            <p className="mt-1 font-display text-4xl">$0</p>
            <p className="mb-4 mt-1 text-sm text-muted">Try a lesson, games and one story. No card needed.</p>
            <Link href="/app/" className="btn border border-line px-4 py-2.5 text-sm text-ink hover:border-brand">Play the demo</Link>
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-brand">Full access</p>
            <p className="mt-1 font-display text-4xl">$13.99</p>
            <p className="mb-4 mt-1 text-sm text-muted">Per month, per child. Cancel anytime.</p>
            <Link href="/signup/" className="btn-brand px-4 py-2.5 text-sm">Start learning</Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-line bg-panel/60">
        <div className="wrap flex flex-wrap items-center justify-between gap-4 py-7 text-sm text-muted">
          <span className="flex items-center gap-2 font-bold text-ink">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand font-geez text-[rgb(var(--c-on-brand))]">ሀ</span> HehuLab
          </span>
          <span>Heritage languages for the next generation. Our AI voices are made from real family voices.</span>
          <span>Mesob International · <a href="/privacy/" className="hover:text-ink">Privacy</a> · <a href="/terms/" className="hover:text-ink">Terms</a></span>
        </div>
      </footer>
    </>
  );
}
