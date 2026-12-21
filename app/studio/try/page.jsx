"use client";

import { useEffect } from "react";
import SiteHeader from "../../../components/SiteHeader";

// 🆓 Dec 21 (Fik: "the free try and the Studio should look the same"): the free try IS the Create page now.
// No account: write the story and see the storyboard. Drawing, uploading or making asks for a free account
// (12 free AI pictures). The old in-browser maker (StoryBuilder) is kept in the code but no longer shown here.
// /studio/try/#news, #docu or #movie opens that kind.

export default function FreeTry() {
  useEffect(() => {
    const h = window.location.hash.slice(1);
    const kind = ["news", "docu", "movie", "ad", "anim"].includes(h) ? h : "";
    window.location.replace(`/studio/create/${kind ? `?kind=${kind}` : ""}`);
  }, []);
  return (
    <>
      <SiteHeader area="studio" />
      <main className="mx-auto max-w-6xl px-6 pb-20 pt-8"><p className="text-xl font-bold">Opening the Studio…</p></main>
    </>
  );
}
