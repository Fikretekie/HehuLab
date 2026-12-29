import Link from "next/link";
import StudioUser from "./StudioUser";

// Two sides of HehuLab, each with its own menu:
//   📚 Education = the kids' learning site (curriculum, stories, parents, pricing)
//   🎬 Studio    = making media (movies, news, documentaries, ads, voice / text to speech, credits)
const MENUS = {
  edu: [
    { href: "/education/#features", label: "Features" },
    { href: "/education/#grades", label: "Curriculum" },
    { href: "/education/#stories", label: "Bedtime stories" },
    { href: "/education/#parents", label: "Parents" },
    { href: "/education/#pricing", label: "Pricing" },
  ],
  // Dec 14 (Fik: "the top bar is misleading"): every service sits under one "Make" menu, so nothing is missing
  // (Animation was) and nothing is shown twice. How it works + Prices are one page.
  studio: [
    { href: "/studio/my/", label: "🎞️ My videos" }, // Dec 18 (Fik: "where is my videos")
    { href: "/studio/library/", label: "Pictures" },
    // 🎁 Free try = the "Try it free" button on the right (visitors only — members make the real thing)
    { href: "/studio/info/", label: "How it works & prices" },
  ],
};

// ✨ the Make menu: one line per service, each opens its own maker (long movies + series plan first)
const MAKE = [
  ["/studio/create/?kind=news", "📰", "Daily news", "a news bulletin with a presenter"],
  ["/studio/create/?kind=ad", "📣", "Ad", "15–60 seconds for your shop or event"],
  ["/studio/create/?kind=docu", "🎞️", "Documentary", "a calm film in chapters"],
  ["/studio/create/?kind=movie", "🎬", "Short movie / story", "scene by scene, moving video"],
  ["/studio/create/?kind=anim", "🎨", "Animation", "cartoon story or kids lesson · new"],
  ["/studio/make/#series", "📺", "Long movie & series", "plan a season, see the budget"],
  ["/studio/create/?kind=voice", "🎙️", "Voice only", "your text read aloud (MP3)"],
];

function MakeMenu() {
  // Dec 15 (Fik): no drop-down any more — one clear button. The Create page itself shows the big
  // "What would you like to make?" cards (news, movie, ad…), so a first-time user has one choice at a time.
  return (
    <a href="/studio/create/" className="btn-brand px-5 py-2.5">✨ Make a video</a>
  );
}

// 🎞️ Dec 29: Fik's own design for My videos — a quiet bar, the open page is lit up. (The gold "Make a new video" button is in the page.)
const ICON = { "/studio/my/": <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M8 4v16M16 4v16M3 9h5M3 15h5M16 9h5M16 15h5" /></>, "/studio/library/": <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="m3 17 5-5 4 4 3-3 6 5" /><circle cx="9" cy="9" r="1.3" /></>, "/studio/info/": <><circle cx="12" cy="12" r="9" /><path d="M9.5 9.5a2.5 2.5 0 1 1 3.4 2.3c-.6.3-.9.7-.9 1.4M12 16.5v.1" /></> };
function QuietHeader({ here }) {
  const seg = (on) => `rounded-lg px-3.5 py-1.5 ${on ? "bg-brand/15 text-brand" : "text-ink hover:text-brand"}`;
  return (
    <header className="border-b border-line/60">
      <div className="wrap flex flex-wrap items-center gap-x-4 gap-y-3 py-3.5 text-sm font-semibold">
        <Link href="/studio/" className="flex items-center gap-2.5 no-underline">
          <span className="rounded-lg bg-brand px-2 py-1 font-geez text-base font-bold" style={{ color: "rgb(var(--c-on-brand))" }}>ሀሁ</span>
          <span className="font-library text-2xl font-bold text-ink">HehuLab</span>
        </Link>
        <div className="flex rounded-xl border border-line bg-panel p-1" aria-label="HehuLab sections">
          <Link href="/education/" className={seg(false)}>Education</Link>
          <Link href="/studio/" className={seg(true)}>Studio</Link>
        </div>
        <nav aria-label="Main" className="flex flex-wrap items-center gap-1">
          {MENUS.studio.map((m) => (
            <a key={m.href} href={m.href} aria-current={here === m.href ? "page" : undefined} className={`flex items-center gap-2 rounded-lg px-3 py-2 ${here === m.href ? "bg-brand/15 text-brand" : "hover:text-brand"}`}>
              <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">{ICON[m.href]}</svg>{m.label.replace("🎞️ ", "")}
            </a>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-4"><StudioUser menu /></div>
      </div>
    </header>
  );
}

export default function SiteHeader({ area = "edu", quiet = "" }) {
  if (quiet) return <QuietHeader here={quiet} />;
  const studio = area === "studio";
  const tab = (on) =>
    `rounded-full px-4 py-1.5 text-sm font-bold transition ${on ? "bg-brand text-white" : "text-muted hover:text-ink"}`;
  return (
    <header className="wrap flex flex-wrap items-center justify-between gap-4 py-4">
      <div className="flex flex-wrap items-center gap-5">
        <Link href={studio ? "/studio/" : "/education/"} className="flex items-center gap-2.5 no-underline">
          <span className="rounded-xl bg-brand px-2.5 py-0.5 font-geez text-lg font-bold text-white">ሀሁ</span>
          <span className="font-display text-2xl font-bold text-ink">HehuLab</span>
        </Link>
        <div className="flex rounded-full border border-line bg-panel p-1" role="tablist" aria-label="HehuLab sections">
          <Link href="/education/" className={tab(!studio)} aria-selected={!studio}>📚 Education</Link>
          <Link href="/studio/" className={tab(studio)} aria-selected={studio}>🎬 Studio</Link>
        </div>
      </div>
      <nav aria-label="Main" className="flex flex-wrap items-center gap-x-5 gap-y-2 text-[15px] font-bold">
        {studio && <MakeMenu />}
        {MENUS[area].map((m) => (
          <a key={m.href} href={m.href} className="hover:text-brand">{m.label}</a>
        ))}
        {studio ? (
          <StudioUser />
        ) : (
          <>
            <Link href="/login/" className="hover:text-brand">Log in</Link>
            <Link href="/app/" className="btn-brand px-5 py-2.5">Try it free</Link>
          </>
        )}
      </nav>
    </header>
  );
}
