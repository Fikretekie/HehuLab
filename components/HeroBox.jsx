"use client";

import { useState } from "react";
import { MAKES } from "./StudioShowcase";
import { say, useWords } from "./words";

// 💬 Dec 31 (Fik's Figma design A): the first thing on the Studio page is one box. The words go to the Easy chat (its typing box is filled in;
// nothing is sent or paid by itself). Same storage as the words a visitor typed before signing up (Create, WORDS_KEY).
export default function HeroBox() {
  const [idea, setIdea] = useState(""), [t, lang] = useWords();
  const go = () => {
    const text = idea.trim();
    if (text) try { localStorage.setItem("hehu-guest-words", JSON.stringify({ at: Date.now(), text, home: true })); localStorage.setItem("hehu-ui-mode", "easy"); localStorage.setItem("hehu-easy-chat", "0"); } catch (e) { /* fine: the chat asks */ }
    window.location.href = "/studio/create/";
  };
  return (
    <div className="mx-auto w-full max-w-3xl">
      <form onSubmit={(e) => { e.preventDefault(); go(); }} className="rounded-3xl border border-brand/50 bg-panel/80 p-3 text-left shadow-[0_0_60px_rgb(77_163_255/0.22)] focus-within:border-brand">
        <label htmlFor="idea" className="sr-only">What video do you want to make?</label>
        <textarea id="idea" rows={2} value={idea} onChange={(e) => setIdea(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); go(); } }}
          placeholder={t("h_box")} className="block w-full resize-none bg-transparent px-3 pt-2 font-geez text-lg outline-none placeholder:text-muted" />
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
          <span className="px-2 text-sm font-bold text-muted">🎁 {t("h_free")}</span>
          <button type="submit" className="btn-brand rounded-xl px-4 py-2.5 text-base sm:px-6 sm:py-3 sm:text-lg">✨ {t("h_go")}</button>
        </div>
      </form>
      <nav aria-label="Kinds of videos" className="mt-4 flex flex-wrap justify-center gap-2">
        {MAKES.map((m) => <a key={m.title} href={m.href || m.link || `/studio/create/?kind=${m.kind}`} className="whitespace-nowrap rounded-full border border-line bg-panel/70 px-3 py-1.5 text-sm font-semibold hover:border-brand hover:text-brand"><span className="font-geez">{m.pic} {say(`c_${m.sample || m.kind}`, lang)}</span></a>)}
      </nav>
    </div>
  );
}
