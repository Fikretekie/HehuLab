"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import Logo from "./Logo";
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

// Dec 15 (Fik): no drop-down, one clear button: Create itself shows every kind of video.
// 🔷 Dec 31 (Fik's Figma design): one header on ONE line for every page; the open page is lit up (before: a second, quieter one only on My videos).
const ICON = { "/studio/my/": <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="M8 4v16M16 4v16M3 9h5M3 15h5M16 9h5M16 15h5" /></>, "/studio/library/": <><rect x="3" y="4" width="18" height="16" rx="2" /><path d="m3 17 5-5 4 4 3-3 6 5" /><circle cx="9" cy="9" r="1.3" /></>, "/studio/info/": <><circle cx="12" cy="12" r="9" /><path d="M9.5 9.5a2.5 2.5 0 1 1 3.4 2.3c-.6.3-.9.7-.9 1.4M12 16.5v.1" /></> };
export default function SiteHeader({ area = "edu", quiet = "" }) { // quiet = the address of the open page (My videos has its own big button)
  const studio = area === "studio" || Boolean(quiet);
  const path = usePathname() || "";
  const here = (href) => studio && path.startsWith(href);
  const seg = (on) => `rounded-lg px-3 py-1.5 ${on ? "bg-brand/15 text-brand" : "text-muted hover:text-ink"}`;
  return (
    <header className="border-b border-line/60">
      <div className="wrap-studio flex flex-wrap items-center gap-x-4 gap-y-3 py-3 text-[15px] font-semibold">
        <Link href={studio ? "/studio/" : "/education/"} className="flex items-center gap-2.5 no-underline"><Logo /></Link>
        <div className="flex rounded-xl border border-line bg-panel p-1 text-sm" aria-label="HehuLab sections">
          <Link href="/education/" className={seg(!studio)} aria-current={studio ? undefined : "true"}>Education</Link>
          <Link href="/studio/" className={seg(studio)} aria-current={studio ? "true" : undefined}>Studio</Link>
        </div>
        <nav aria-label="Main" className="order-last flex w-full items-center gap-1 overflow-x-auto lg:order-none lg:w-auto">
          {MENUS[studio ? "studio" : "edu"].map((m) => (
            <a key={m.href} href={m.href} aria-current={here(m.href) ? "page" : undefined} className={`flex items-center gap-2 whitespace-nowrap rounded-lg px-3 py-2 ${here(m.href) ? "bg-brand/15 text-brand" : "hover:text-brand"}`}>
              {ICON[m.href] && <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">{ICON[m.href]}</svg>}{m.label.replace("🎞️ ", "")}
            </a>
          ))}
        </nav>
        <div className="ml-auto flex flex-wrap items-center gap-3">
          {studio ? <StudioUser menu /> : (<>
            <Link href="/login/" className="px-2 hover:text-brand">Log in</Link>
            <Link href="/app/" className="btn-brand rounded-xl px-4 py-2 text-sm">Try it free</Link>
          </>)}
          {studio && !quiet && <a href="/studio/create/" className="btn-brand rounded-xl px-4 py-2 text-sm">✨ Make a video</a>}
        </div>
      </div>
    </header>
  );
}
