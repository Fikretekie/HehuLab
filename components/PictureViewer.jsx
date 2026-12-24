"use client";

// 👁️ Dec 23 (Fik: "the pictures on the right are tiny — if there are 100, a small list, hover to see bigger, or view
// one by one"): the big picture viewer, used by Easy (the chat's side panel) and the Editor (the pictures panel).
import { useEffect } from "react";

export default function PictureViewer({ pictures, at, setAt }) {
  const list = pictures.filter((p) => p.url);
  const k = Math.max(0, list.findIndex((p) => p.n === at));
  const p = list[k];
  useEffect(() => {
    const key = (e) => {
      if (e.key === "Escape") setAt(null);
      if (e.key === "ArrowRight" && list[k + 1]) setAt(list[k + 1].n);
      if (e.key === "ArrowLeft" && list[k - 1]) setAt(list[k - 1].n);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });
  if (at === null || at === undefined || !p) return null;
  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-black/90 p-4" onClick={() => setAt(null)}>
      <button type="button" aria-label="Close" onClick={(e) => { e.stopPropagation(); setAt(null); }}
        className="absolute right-4 top-4 rounded-full bg-white px-4 py-2 text-lg font-extrabold text-ink shadow-lg hover:bg-sun">✕ Close</button>
      <div className="flex w-full max-w-6xl items-center gap-3" onClick={(e) => e.stopPropagation()}>
        <button type="button" disabled={!list[k - 1]} onClick={() => setAt(list[k - 1].n)}
          className="rounded-full bg-white/10 px-4 py-6 text-3xl font-extrabold text-white disabled:opacity-20">◀</button>
        <div className="min-w-0 flex-1">
          <img src={p.url} alt={`Scene ${p.n}`} className="max-h-[78vh] w-full rounded-2xl object-contain" />
          <p className="mt-2 text-center font-geez text-sm font-bold text-white">Scene {p.n} · {k + 1} of {list.length}{p.text ? ` · ${p.text.slice(0, 140)}` : ""}</p>
        </div>
        <button type="button" disabled={!list[k + 1]} onClick={() => setAt(list[k + 1].n)}
          className="rounded-full bg-white/10 px-4 py-6 text-3xl font-extrabold text-white disabled:opacity-20">▶</button>
      </div>
      <p className="mt-3 text-xs font-bold text-white/60">◀ ▶ keys to move · Esc or click outside to close</p>
    </div>
  );
}
