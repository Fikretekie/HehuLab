import Link from "next/link";
import Logo from "./Logo";

// one thin line under every welcome page of the Studio
export default function StudioFooter() {
  return (
    <footer className="border-t border-line/60">
      <div className="wrap-studio flex flex-wrap items-center justify-between gap-4 py-5 text-sm text-muted">
        <span className="flex items-center gap-2.5"><Logo word="text-lg" /> <span className="font-display text-lg font-bold text-ink">Studio</span></span>
        <span>Our presenters and voices are made by AI. Every video is marked “Made with AI”.</span>
        <span>Mesob International · <Link href="/privacy/" className="underline">Privacy</Link> · <Link href="/terms/" className="underline">Terms</Link></span>
      </div>
    </footer>
  );
}
