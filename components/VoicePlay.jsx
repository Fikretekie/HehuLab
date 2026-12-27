"use client";
import { useEffect, useState } from "react";

// ▶ Dec 27 (Fik: "let them listen and pick the woman or man they want"): one small play button for every voice, in Easy and Editor.
// The samples are ready MP3s (no GPU, no cost). Only one voice plays at a time, on the whole page.
let player = null, owner = null;
const watchers = new Set();
const tell = () => watchers.forEach((f) => f());
function stop() { if (player) { player.pause(); player.src = ""; } player = null; owner = null; tell(); }

export const samplesOf = (v, lang, kind) => { // the sample in the video's language; Tigrinya also in the style of this kind of video
  const p = v?.plays || {};
  const style = kind === "news" ? "news" : kind === "ad" || kind === "anim" ? "lively" : "";
  return p[`${lang}_${style}`] || p[lang] || "";
};

export default function VoicePlay({ voice, lang, kind, refresh, big = false }) {
  const [, draw] = useState(0);
  const [state, setState] = useState(""); // "" | wait | bad
  const me = `${voice.id}|${lang}|${kind}`;
  useEffect(() => { const f = () => draw((n) => n + 1); watchers.add(f); return () => { watchers.delete(f); if (owner === me) stop(); }; }, [me]);
  const url = samplesOf(voice, lang, kind);
  if (!url) return null;
  const on = owner === me;
  const play = async (src, again) => {
    stop();
    const a = new Audio(src);
    player = a; owner = me; setState("wait"); tell();
    a.onended = () => { if (player === a) stop(); };
    a.onplaying = () => setState("");
    try { await a.play(); } catch {
      if (player !== a) return; // (another voice was tapped meanwhile)
      const list = again && refresh ? await refresh().catch(() => null) : null; // a page that stood open for hours has old links: get new ones, once
      const v = list?.find((x) => x.id === voice.id);
      if (player !== a) return;
      if (v && samplesOf(v, lang, kind)) return play(samplesOf(v, lang, kind), false);
      stop(); setState("bad");
    }
  };
  return (
    <button type="button" aria-label={on ? `Stop ${voice.name}` : `Listen to ${voice.name}`} title={state === "bad" ? "The sample could not be played. Tap to try again." : on ? "Stop" : `Listen to ${voice.name}`}
      onClick={(e) => { e.preventDefault(); e.stopPropagation(); if (on) { stop(); setState(""); } else play(url, true); }}
      className={`inline-flex shrink-0 items-center justify-center rounded-full border-2 font-extrabold ${big ? "h-11 w-11 text-base" : "h-8 w-8 text-xs"} ${on ? "border-brand bg-brand text-white" : state === "bad" ? "border-accent text-accent" : "border-brand text-brand hover:bg-brand hover:text-white"}`}>
      {on ? (state === "wait" ? "…" : "■") : state === "bad" ? "↻" : "▶"}
    </button>
  );
}
