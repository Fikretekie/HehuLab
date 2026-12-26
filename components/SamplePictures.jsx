"use client";

// 📷 Dec 23 (Fik, RSF: "the soldiers look like Indian or Pakistani soldiers"): sample pictures of every real group, place
// or leader in the story. Our AI searches Wikimedia Commons first (free, no account) and the customer only taps the right
// ones. Nothing there → "Find it on Google" (they copy a picture and paste it here) or their own upload. Skip always
// shows a warning first. Soldiers and places = a private guide for our AI; a real leader = the photo itself is shown.
// The same card is used in the Easy chat, on the Editor storyboard and for pictures that are drawn already.
import { useEffect, useRef, useState } from "react";
import { uploadPicture, findSamples, takeSample, reportGuide } from "./studioApi";

const ICON = { people: "👥", place: "📍", leader: "🙋" };
const HELP = {
  people: "Our AI copies the clothes, headwear and cars, with new faces. Your picture is not shown in the video.",
  place: "Our AI copies the land and the buildings. Your picture is not shown in the video.",
  leader: "Real people are never drawn by AI. This photo is shown in the video as it is.",
};
const MOST = { people: 2, place: 2, leader: 1 }; // 1 is enough
export const MAX_PICS = 5;
export const MAX_SAMPLES = 5;
const answered = (g) => (g.pics || []).length > 0 || g.skipped;
const google = (g) => `https://www.google.com/search?udm=2&q=${encodeURIComponent(g.search || g.name)}`; // the AI's words, with the country

async function shrink(file) { // a phone photo → at most 1600 px (quick to upload, enough for the AI)
  let bmp;
  try { bmp = await createImageBitmap(file); } catch (e) { throw new Error("This picture cannot be opened. Please use a JPG or PNG picture."); }
  const k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
  const x = c.getContext("2d");
  x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height);
  x.drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error("Please try another picture."))), "image/jpeg", 0.9));
}

export default function SamplePictures({ items, change, onDone, doneLabel, busy, canAdd, videoTitle, share, setShare }) {
  const [up, setUp] = useState("");    // the name of the question a picture is being added to
  const [err, setErrAt] = useState(null); // {who, text}: shown under the question it belongs to (Dec 26, Fik: "I don't know what happened")
  const setErr = (text, who = "") => setErrAt(text ? { who, text } : null);
  const errLine = (keep = "") => <p role="alert" className="mt-2 rounded-lg border-2 border-accent p-2 text-sm font-bold text-accent">⚠️ {err.text}{keep}</p>;
  const [name, setName] = useState("");
  const pasteTo = useRef("");          // the question whose "Find it on Google" was pressed last
  const asked = useRef({});
  const total = items.reduce((n, g) => n + (g.pics || []).length, 0);
  const room = (g) => (total < MAX_PICS || (g.type === "leader" && (g.pics || []).length > 0)) && (g.type === "leader" || (g.pics || []).length < MOST[g.type]);
  const set = (who, patch) => change((l) => l.map((g) => (g.name === who ? { ...g, ...(typeof patch === "function" ? patch(g) : patch) } : g)));
  const put = (who, pic, credit) => set(who, (g) => ({ skipped: false, warn: false, credit: g.type === "leader" ? credit || "" : g.credit,
    pics: g.type === "leader" ? [pic] : [...(g.pics || []), pic].slice(0, MOST[g.type]) }));

  useEffect(() => { // 🔎 our AI looks for photos by itself, one question after the other
    items.filter((g) => !g.found && !(g.pics || []).length && !g.skipped && !asked.current[g.name]).forEach((g) => {
      asked.current[g.name] = true;
      findSamples({ name: g.name, type: g.type, search: g.search || "", about: [videoTitle, ...items.map((x) => x.search || x.name)].filter(Boolean).join(" · ") })
        .then((r) => set(g.name, { found: r.pics || [], search: g.search || r.search || "" })).catch(() => set(g.name, { found: [] }));
    });
  }, [items]); // eslint-disable-line react-hooks/exhaustive-deps

  async function add(who, file) {
    if (!file) return;
    setUp(who); setErr("");
    try {
      const small = await shrink(file);
      const key = await uploadPicture(small);
      put(who, { key, url: URL.createObjectURL(small) });
    } catch (e) { setErr(e.message, who); }
    setUp("");
  }
  async function tap(g, p) { // ✓ yes, this one is right (tap again = no)
    const on = (g.pics || []).find((x) => x.from === p.title);
    if (on) return set(g.name, (o) => ({ pics: o.pics.filter((x) => x.from !== p.title) }));
    if (!room(g)) return setErr(total >= MAX_PICS ? `${MAX_PICS} pictures are enough. Tap one again to remove it.` : `${MOST[g.type]} pictures are enough here.`, g.name);
    setUp(g.name); setErr("");
    try { const r = await takeSample(p.title); put(g.name, { key: r.key, url: p.thumb, from: p.title }, r.credit); } catch (e) { setErr(e.message, g.name); }
    setUp("");
  }
  const openRef = useRef(null);
  const addRef = useRef(null);
  addRef.current = (file) => { // where a pasted picture goes: the question of the last Google search, else the first open one
    const g = items.find((x) => x.name === pasteTo.current && room(x)) || items.find((x) => !answered(x));
    if (g) add(g.name, file);
  };
  useEffect(() => { // 📋 Ctrl+V anywhere on the page
    const paste = (e) => {
      const f = [...(e.clipboardData?.items || [])].find((x) => x.type.startsWith("image/"))?.getAsFile();
      if (f) { e.preventDefault(); addRef.current(f); }
    };
    window.addEventListener("paste", paste);
    return () => window.removeEventListener("paste", paste);
  }, []);
  async function pasteButton(g) {
    pasteTo.current = g.name;
    try {
      for (const it of await navigator.clipboard.read()) {
        const t = it.types.find((x) => x.startsWith("image/"));
        if (t) return add(g.name, await it.getType(t));
      }
      setErr("No picture was copied yet. On Google, right-click a picture → Copy image, then come back.", g.name);
    } catch (e) { setErr("Press Ctrl + V now to paste your picture.", g.name); }
    return undefined;
  }
  const file = (g, cls, label) => (
    <label className={`${cls} cursor-pointer py-1.5 text-sm`}>{label}
      <input type="file" accept="image/*" className="hidden" disabled={Boolean(up)} onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; add(g.name, f); }} />
    </label>
  );
  const others = (g, main) => ( // Google (the customer searches, copies and pastes) · upload
    <div className="mt-2 flex flex-wrap items-center gap-2">
      <a href={google(g)} target="_blank" rel="noreferrer" className={`${main ? "btn-brand" : "btn-line"} py-1.5 text-sm`} onClick={() => { pasteTo.current = g.name; set(g.name, { googled: true }); }}>🔍 Find it on Google</a>
      {g.googled && <button type="button" className="btn-brand py-1.5 text-sm" disabled={Boolean(up)} onClick={() => pasteButton(g)}>📋 Paste the picture</button>}
      {file(g, "btn-line", "⬆️ Upload one")}
    </div>
  );
  const left = items.filter((g) => !answered(g)).length, firstOpen = items.find((g) => !answered(g)); // the open question has a gold frame
  return (
    <div className="grid gap-3 rounded-2xl border-2 border-brand p-4">
      <div>
        <p className="font-extrabold">📷 Sample pictures · {total} of {MAX_PICS}</p>
        <p className="text-sm text-muted">Why? With the right samples our AI draws more precisely, so fewer pictures need to be drawn again. It draws new pictures that look like these. It does not copy them, because of copyright.</p>
      </div>
      {items.map((g) => {
        const own = (g.pics || []).filter((p) => !(g.found || []).some((f) => f.title === p.from));
        const none = g.found && !g.found.length;
        return (
          <div key={`${g.type}-${g.name}`} ref={g === firstOpen ? openRef : null} className={`rounded-xl bg-soft p-3 ${g === firstOpen ? "ring-2 ring-sun" : ""}`}>
            <p className="font-geez font-bold">{ICON[g.type]} {g.q || g.name}</p>
            <p className="text-xs text-muted">{HELP[g.type]}</p>
            {g.library && (g.pics || []).length > 0 && ( // 📚 Dec 23: another customer taught HehuLab this one — checked by HehuLab
              <p className="mt-2 flex flex-wrap items-center gap-2 text-sm font-bold text-good">📚 From the HehuLab Guide Library
                <button type="button" className="rounded-full border border-line px-2 py-0.5 text-xs font-bold text-muted hover:border-accent hover:text-accent"
                  onClick={() => { reportGuide(g.type, g.name).catch(() => {}); set(g.name, { library: false, ready: false, pics: [], found: undefined }); asked.current[g.name] = false; }}>👎 Wrong picture</button>
              </p>
            )}
            {!g.found && !answered(g) && <p className="mt-2 text-sm font-bold text-brand"><span className="inline-block animate-spin">⏳</span> Searching for photos of {g.name}…</p>}
            {(g.found || []).length > 0 && (
              <>
                <p className="mt-2 text-sm font-bold">Is this right? Tap the good ones.</p>
                <div className="mt-1 grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {g.found.map((p) => {
                    const on = (g.pics || []).some((x) => x.from === p.title);
                    return (
                      <div key={p.title}>
                        <button type="button" disabled={Boolean(up)} aria-pressed={on} onClick={() => tap(g, p)}
                          className={`relative block aspect-video w-full overflow-hidden rounded-lg bg-black/30 ring-4 ${on ? "ring-good" : "ring-transparent hover:ring-line"}`}>
                          <img src={p.thumb} alt={p.title.slice(5)} className="h-full w-full object-cover" />
                          {on && <span className="absolute right-1 top-1 rounded-full bg-good px-2 text-sm font-extrabold text-white">✓</span>}
                        </button>
                        <a href={p.page} target="_blank" rel="noreferrer" className="mt-1 block truncate text-[10px] text-muted underline">{p.credit || "Wikimedia"}</a>
                      </div>
                    );
                  })}
                </div>
              </>
            )}
            {own.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-2">
                {own.map((p) => (
                  <span key={p.key} className="relative block h-20 w-28 overflow-hidden rounded-lg bg-black/30">
                    {p.url && <img src={p.url} alt={g.name} className="h-full w-full object-cover" />}
                    <button type="button" aria-label="Remove this picture" className="absolute right-1 top-1 rounded-full bg-black/70 px-2 text-sm font-bold text-white"
                      onClick={() => set(g.name, (o) => ({ pics: o.pics.filter((x) => x.key !== p.key) }))}>✕</button>
                  </span>
                ))}
              </div>
            )}
            {up === g.name && <p className="mt-2 text-sm font-bold text-brand"><span className="inline-block animate-spin">⏳</span> Adding your picture…</p>}
            {err?.who === g.name && errLine(answered(g) && !g.skipped ? " The green ✓ picture stays." : "")}
            {none && !answered(g) && !g.warn && ( // Fik: "go to Google and find me a picture, or upload one"
              <p className="mt-2 text-sm font-bold">I could not find a good photo of {g.name}. Please find one on Google: right-click it → <b>Copy image</b>, come back and paste it here. Or upload one.</p>
            )}
            {(g.found || own.length > 0) && !g.skipped && !g.warn && room(g) && (none && !answered(g) ? others(g, true)
              : <details className="mt-2"><summary className="cursor-pointer text-sm font-bold text-brand">Not here? Use another picture</summary>{others(g, false)}</details>)}
            {g.found && !answered(g) && !g.warn && <button type="button" className="mt-2 text-sm font-bold text-muted underline" onClick={() => set(g.name, { warn: true })}>Skip</button>}
            {g.skipped && !(g.pics || []).length && <p className="mt-2 text-sm font-bold text-muted">Skipped · <button type="button" className="underline" onClick={() => set(g.name, { skipped: false })}>change</button></p>}
            {g.warn && !(g.pics || []).length && ( // ⚠️ Fik: a warning before the skip
              <div className="mt-2 rounded-xl border-2 border-sun p-3 text-sm">
                <p className="font-bold">{g.type === "leader" ? `⚠️ Without a real photo, ${g.name} will not be shown. The scene shows the place instead.`
                  : `⚠️ Without a sample picture, our AI cannot draw ${g.name} precisely. It may look wrong, like another country, and drawing it again costs extra.`}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  <button type="button" className="btn-brand py-1.5" onClick={() => set(g.name, { warn: false })}>← Pick a picture</button>
                  <button type="button" className="btn-line py-1.5" onClick={() => set(g.name, { warn: false, skipped: true })}>Skip anyway</button>
                </div>
              </div>
            )}
            {g.type === "leader" && own.some((p) => !p.from) && (
              <input className="input mt-2 py-1.5 text-sm" maxLength={30} value={g.credit || ""} onChange={(e) => set(g.name, { credit: e.target.value })}
                placeholder="Who took the photo? (shown small on screen)" />
            )}
            {g.type === "leader" && own.some((p) => !p.from) && <p className="mt-1 text-xs font-bold text-accent">This photo is shown in the video, so use only a photo you have the right to use.</p>}
          </div>
        );
      })}
      {items.length < MAX_SAMPLES && total < MAX_PICS && (
        <div>
          <p className="mb-1 text-sm font-bold">Is something missing? Write it and I search for it.</p>
          <div className="flex flex-wrap gap-2">
            <input className="input min-w-0 flex-1 py-1.5 text-sm font-geez" value={name} maxLength={60} onChange={(e) => setName(e.target.value)} placeholder="e.g. RSF trucks" />
            {[["people", "👥 People / things"], ["place", "📍 Place"]].map(([type, label]) => (
              <button key={type} type="button" className="btn-line py-1.5 text-sm disabled:opacity-40" disabled={!name.trim() || items.some((g) => g.name.toLowerCase() === name.trim().toLowerCase())}
                onClick={() => { change((l) => [...l, { type, name: name.trim(), q: name.trim(), pics: [], credit: "" }]); setName(""); }}>{label}</button>
            ))}
          </div>
        </div>
      )}
      {setShare && ( // 📚 Dec 23: the customer decides whether their samples may teach the HehuLab Guide Library
        <label className="flex items-start gap-2 text-xs font-semibold text-muted">
          <input type="checkbox" className="mt-0.5" checked={share !== false} onChange={(e) => setShare(e.target.checked)} />
          <span>📚 Let my sample pictures help other HehuLab creators as a guide (never shown in their videos; HehuLab checks them first). Family photos and my own photos are never shared.</span>
        </label>
      )}
      {err && !items.some((g) => g.name === err.who) && errLine()}
      <button type="button" className="btn-brand py-2 disabled:opacity-40" disabled={busy || Boolean(up) || (!left && canAdd && !total)}
        onClick={() => (left > 0 ? openRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }) : onDone())}>{/* still open → it takes you there */}
        {left > 0 ? `👆 Still open: ${items.filter((g) => !answered(g)).map((g) => g.name).join(", ")} · tap to go there` : doneLabel}</button>
    </div>
  );
}
