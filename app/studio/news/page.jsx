"use client";

import { useEffect } from "react";

// 📰 Dec 13 (Fik: "news should be news, don't put it in two places"): there is ONE place to make news —
// Create → Daily news (AI voice, presenter, music, payment). Old links to /studio/news/ go there.
// The old in-browser News Builder (components/StoryBuilder.jsx) still powers the free Free try (/studio/try/#news).
export default function NewsPage() {
  useEffect(() => { window.location.replace("/studio/create/?kind=news"); }, []);
  return <p className="wrap-studio py-16 text-muted">Opening Daily news… <a href="/studio/create/?kind=news" className="text-brand">click here</a> if nothing happens.</p>;
}
