"use client";

// 🔁 Dec 31 (Fik: "we can say previously made with HehuLab… if we have 7 pictures of RSF soldiers, we can rotate, both of them got a different one"):
// ready-made pictures from our own films. Every tap, by anybody, shows the next one in line; the same visitor sees none twice until he saw them all.
// It costs nothing, so it has no limit. It always says that it was made earlier: we never pretend that it is drawn now.
import { useEffect, useState } from "react";
import { nextIdea, readyIdeas } from "./studioApi";
import { useWords } from "./words";

const SEEN = "hehu-ideas-seen";
const load = () => { try { return JSON.parse(localStorage.getItem(SEEN) || "{}"); } catch (e) { return {}; } };

export default function ReadyIdeas({ onOwn = null }) {
  const [t, lang] = useWords();
  const [list, setList] = useState([]), [now, setNow] = useState(null), [busy, setBusy] = useState(""), [err, setErr] = useState("");
  useEffect(() => { readyIdeas().then(setList); }, []);
  const tap = async (x) => {
    if (busy) return;
    setBusy(x.id); setErr("");
    try {
      const all = load(), seen = (all[x.id] || []).length >= x.n ? [] : all[x.id] || [], r = await nextIdea(x.id, seen), next = [...new Set([...seen, r.k])];
      try { localStorage.setItem(SEEN, JSON.stringify({ ...all, [x.id]: next })); } catch (e) { /* fine */ }
      setNow({ x, url: r.url, all: next.length >= r.n, n: r.n });
    } catch (e) { setErr(e.message); }
    setBusy("");
  };
  if (!list.length) return null;
  return (
    <section aria-label={t("i_title")} data-ideas className="min-w-0">
      <h2 className="text-2xl font-bold">{t("i_title")} <span className="text-base font-semibold text-muted">{t("i_free")}</span></h2>
      <div className="mt-3 flex flex-wrap gap-2">
        {list.map((x) => <button key={x.id} type="button" onClick={() => tap(x)} aria-pressed={now?.x.id === x.id} className={`rounded-full border px-4 py-2 font-geez text-base font-bold ${now?.x.id === x.id ? "border-brand bg-brand/15 text-brand" : "border-line bg-panel hover:border-brand"}`}>{busy === x.id ? "⏳ " : ""}{x.text[lang] || x.text.en}</button>)}
      </div>
      {err && <p role="alert" className="mt-2 font-bold text-accent">⚠️ {err}</p>}
      {now && (
        <figure className="mt-4 max-w-2xl">
          <div className="relative"><img src={now.url} alt={now.x.text[lang] || now.x.text.en} className="aspect-video w-full rounded-2xl bg-black object-cover" />
            <figcaption className="absolute left-3 top-3 rounded-lg bg-black/75 px-3 py-1 font-geez text-sm font-bold text-white">{t("i_made")}</figcaption></div>
          {now.all && now.n > 1 && <p className="mt-2 text-sm font-bold text-muted">{t("i_all", { n: now.n })}</p>}
          <div className="mt-3 flex flex-wrap gap-2">
            {now.n > 1 && <button type="button" className="btn-line py-2" disabled={Boolean(busy)} onClick={() => tap(now.x)}>🔁 {t("i_next")}</button>}
            {onOwn ? <button type="button" className="btn-brand py-2" onClick={onOwn}>{t("i_own")} →</button> : <a href="/studio/create/" className="btn-brand py-2">{t("i_own")} →</a>}
          </div>
        </figure>
      )}
    </section>
  );
}
