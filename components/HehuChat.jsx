"use client";

// 💬 Dec 19 (Fik): ⚡ Easy mode = a chat with "Hehu". The customer pastes the story (or an idea), Hehu asks only what it
// needs, the pictures appear on the right, fixes are typed in words, the logo is dropped in the chat, and at the end
// "✨ Make it" opens the normal Make screen (price + payment). Hehu can only ask the page for actions from a fixed
// list (HEHU_ACTIONS on the server); everything else is the same Create page and the same draft (rule 11).
import { useEffect, useRef, useState } from "react";

export const CHAT_LANGS = [
  ["en", "English"], ["ti", "ትግርኛ"], ["am", "አማርኛ"], ["sw", "Kiswahili"], ["so", "Soomaali"],
];
const HELLO = {
  en: "Selam! 👋 I'm Hehu. Paste your story here, or tell me your idea — I'll make the video with you.",
  ti: "ሰላም! 👋 ኣነ ሄሁ እየ። ዛንታኻ ኣብዚ ለጥፎ፡ ወይ ሓሳብካ ንገረኒ — ብሓባር ቪድዮ ክንሰርሕ ኢና።",
  am: "ሰላም! 👋 እኔ ሄሁ ነኝ። ታሪክህን እዚህ ለጥፍ፣ ወይም ሀሳብህን ንገረኝ — አብረን ቪዲዮውን እንሠራለን።",
  sw: "Habari! 👋 Mimi ni Hehu. Bandika hadithi yako hapa, au niambie wazo lako — tutatengeneza video pamoja.",
  so: "Salaan! 👋 Waxaan ahay Hehu. Halkan ku dheji sheekadaada, ama ii sheeg fikraddaada — si wadajir ah ayaan u samaynaynaa fiidiyowga.",
};
const START_CHIPS = ["📖 A story", "📣 An ad", "🎞️ A documentary", "📰 News", "🎨 A cartoon"];

export default function HehuChat({ chatLang, setChatLang, messages, setMessages, ask, onAction, summary, pictures,
  price, owner, cost, logoUrl, onLogoError, onLogo, showMake, onMake, onOpenEditor, modeSwitch }) {
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [logoAsk, setLogoAsk] = useState(false);
  const listRef = useRef(null);
  const fileRef = useRef(null);
  useEffect(() => { listRef.current?.scrollTo({ top: 1e9, behavior: "smooth" }); }, [messages, busy]);
  const shown = messages.length ? messages : [{ role: "assistant", content: HELLO[chatLang] || HELLO.en, chips: START_CHIPS }];

  async function tapLocal(label, act) { // 📝 a button that does one page action directly (no AI in between)
    const list = [...messages, { role: "user", content: label }];
    setMessages(list);
    setBusy(true);
    try {
      const note = await onAction(act);
      const say = typeof note === "object" ? note?.note : note;
      setMessages([...list, { role: "assistant", content: say || "OK", chips: [] }]);
    } catch (e) { setErr(e.message); }
    setBusy(false);
  }

  async function send(text) {
    const t = String(text || "").trim();
    if (!t || busy) return;
    setInput(""); setErr("");
    let toAI = t;
    // 📋 a long paste is the story itself: the page keeps it word for word, Hehu only hears that it arrived
    const pasted = t.length > 280 || t.split(/\n\s*\n/).length > 2;
    let pasteAsk = null;
    if (pasted) {
      const pn = await onAction({ do: "use_story", text: t });
      if (pn && typeof pn === "object") pasteAsk = pn.ask || null;
      toAI = `[The customer pasted their whole story: ${t.split(/\n\s*\n/).filter(Boolean).length} parts, ${t.length} letters. It is saved on the page. First words: "${t.slice(0, 120)}"]`;
    }
    const mine = { role: "user", content: t, ai: toAI };
    const list = [...messages, mine];
    setMessages(list);
    setBusy(true);
    try {
      const r = await ask(list.map((m) => ({ role: m.role, content: m.ai || m.content })), summary);
      const notes = [];
      let story = "", ask2 = pasteAsk; // 📝 Dec 22 (Fik: "what now? I'm confused"): after the story is written, show it + ask before drawing
      const acts = r.actions || [];
      const wrote = Boolean(pasteAsk) || acts.some((a) => a.do === "write_script" || a.do === "use_story");
      for (const a of acts) {
        if (a.do === "ask_logo") setLogoAsk(true);
        if (a.do === "draw_pictures" && wrote) continue; // drawing costs: never in the same answer as a new story — the customer taps first
        const note = await onAction(a);
        if (note && typeof note === "object") {
          if (note.note) notes.push(note.note);
          if (note.story) story = note.story;
          if (note.ask) ask2 = note.ask;
        } else if (note) notes.push(note);
      }
      setMessages([...list, ask2
        ? { role: "assistant", content: (r.say ? r.say + "\n\n" : "") + story + "\n\n" + ask2.text, chips: ask2.chips.map((c) => c.label), acts: Object.fromEntries(ask2.chips.map((c) => [c.label, c.act])), notes }
        : { role: "assistant", content: r.say, chips: r.chips || [], notes }]);
    } catch (e) {
      setErr(e.message);
    }
    setBusy(false);
  }

  // 🧁 Dec 20 (Fik: "the text box is hidden under the bottom — make it like Claude and ChatGPT"): the chat fills the
  // screen, the message box is always visible at the bottom, buttons are small, the side panel is narrow.
  const grow = (el) => { if (!el) return; el.style.height = "auto"; el.style.height = `${Math.min(el.scrollHeight, 220)}px`; };
  const taRef = useRef(null);
  useEffect(() => { grow(taRef.current); }, [input]);
  // the chat box always ends just above the bottom of the window, however tall the menu above it is
  const boxRef = useRef(null);
  const [boxH, setBoxH] = useState(0);
  useEffect(() => {
    const fit = () => { const el = boxRef.current; if (el) setBoxH(Math.max(440, window.innerHeight - el.getBoundingClientRect().top - 16)); };
    fit(); window.addEventListener("resize", fit);
    const t = setTimeout(fit, 400);
    return () => { window.removeEventListener("resize", fit); clearTimeout(t); };
  }, []);
  return (
    <section className="grid gap-5 lg:grid-cols-[1fr_300px]">
      <div ref={boxRef} style={boxH ? { height: boxH } : undefined} className="card flex h-[calc(100dvh-230px)] min-h-[440px] flex-col overflow-hidden p-0">
        <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-2">
          <p className="flex items-center gap-2 text-sm font-extrabold">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-brand text-xs text-white">H</span>
            Hehu <span className="hidden font-semibold text-muted sm:inline">· your video helper (AI)</span>
          </p>
          <div className="flex items-center gap-2">
            <select value={chatLang} onChange={(e) => setChatLang(e.target.value)} title="Chat language"
              className="rounded-full border border-line bg-transparent px-3 py-1 text-xs font-bold text-muted">
              {CHAT_LANGS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
            </select>
            {modeSwitch}
          </div>
        </div>
        <div ref={listRef} className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl space-y-5 px-5 py-6">
            {shown.map((m, k) => (
              <div key={k} className={m.role === "user" ? "flex justify-end" : "flex gap-3"}>
                {m.role !== "user" && <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand text-xs font-extrabold text-white">H</span>}
                <div className="min-w-0">
                  <div className={`whitespace-pre-wrap font-geez leading-relaxed ${m.role === "user" ? "max-w-[85%] ml-auto rounded-3xl bg-soft px-4 py-2.5" : "pt-1"}`}>
                    {m.role === "user" && m.content.length > 400 ? `${m.content.slice(0, 400)}… (your whole story is saved)` : m.content}
                    {(m.notes || []).map((n, i) => <p key={i} className="mt-2 text-xs font-bold text-muted">✓ {n}</p>)}
                  </div>
                  {m.role === "assistant" && k === shown.length - 1 && !busy && (m.chips || []).length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {m.chips.map((c) => <button key={c} type="button" onClick={() => (m.acts?.[c] ? (m.acts[c].do === "none" ? setInput("") : tapLocal(c, m.acts[c])) : send(c))}
                        className="rounded-full border border-line px-3 py-1 text-sm font-semibold font-geez hover:border-brand hover:text-brand">{c}</button>)}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {busy && <p className="flex items-center gap-3 text-sm font-semibold text-muted"><span className="h-7 w-7 animate-pulse rounded-full bg-brand/40" /> Hehu is thinking…</p>}
            {err && <p className="rounded-xl border border-accent px-3 py-2 text-sm font-semibold">⚠️ {err}</p>}
            {(logoAsk || logoUrl) && (
              <div className="flex items-center gap-3 rounded-2xl border border-line px-3 py-2 text-sm">
                {logoUrl ? <img src={logoUrl} alt="logo" className="h-8 w-8 rounded object-contain" onError={onLogoError} /> : <span>🏷️</span>}
                <span className="font-semibold">{logoUrl ? "Your logo is on the video." : "Add your logo (optional)"}</span>
                <button type="button" className="ml-auto text-xs font-bold text-brand underline" onClick={() => fileRef.current?.click()}>{logoUrl ? "Change" : "Upload logo"}</button>
              </div>
            )}
          </div>
        </div>
        <div className="px-4 pb-3 pt-1">
          <div className="mx-auto max-w-3xl">
            <div className="flex items-end gap-2 rounded-3xl border border-line bg-soft px-3 py-2 shadow-lg focus-within:border-brand">
              <button type="button" title="Add your logo" className="mb-1 rounded-full px-2 py-1 text-lg text-muted hover:text-brand" onClick={() => fileRef.current?.click()}>📎</button>
              <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp" className="hidden"
                onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) onLogo(f); }} />
              <textarea ref={taRef} rows={1} value={input} disabled={busy} autoFocus
                className="max-h-[220px] flex-1 resize-none bg-transparent py-2 font-geez outline-none placeholder:text-muted"
                placeholder="Paste your story, or tell Hehu your idea…"
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }} />
              <button type="button" title="Send" disabled={busy || !input.trim()} onClick={() => send(input)}
                className="mb-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand text-lg font-extrabold text-white disabled:opacity-30">↑</button>
            </div>
            <p className="mt-1.5 text-center text-[11px] text-muted">Enter = send · Shift+Enter = new line · Hehu never pays or makes anything by itself — you always press ✨ Make it.</p>
          </div>
        </div>
      </div>

      <aside className="grid content-start gap-3">
        <div className="card p-4">
          <p className="mb-1 text-sm font-extrabold">🎬 Your video</p>
          <p className="text-sm text-muted">{summary.kind ? summary.kind_name : "Not started yet"}{summary.scenes ? ` · ${summary.scenes} scenes` : ""}{summary.kind && summary.lang_name ? ` · ${summary.lang_name}` : ""}</p>
          {pictures.length > 0 && (
            <div className="mt-3 grid max-h-[40vh] grid-cols-3 gap-1.5 overflow-y-auto">
              {pictures.map((p) => (
                <a key={p.n} href={`#scene-${p.n}`} onClick={(e) => e.preventDefault()} title={`Scene ${p.n}`}
                  className="relative flex aspect-video items-center justify-center overflow-hidden rounded-md bg-soft text-xs font-bold text-muted">
                  {p.url ? <img src={p.url} alt="" className="h-full w-full object-cover" /> : p.busy ? <span className="animate-pulse">🎨</span> : p.n}
                  <span className="absolute left-1 top-1 rounded bg-ink/70 px-1 text-[10px] text-white">{p.n}</span>
                </a>
              ))}
            </div>
          )}
          {summary.drawing && <p className="mt-2 text-xs font-bold text-brand">⏳ Drawing {summary.drawn} of {summary.total} pictures…</p>}
        </div>
        {(showMake || summary.ready) && (
          <div className="card border-2 border-brand p-4">
            <p className="text-sm font-extrabold">✅ Ready to make</p>
            <p className="text-xs text-muted">{owner ? `👑 our cost about ${cost} · customers pay ${price}` : `Price: ${price} — you see everything before paying.`}</p>
            <button type="button" className="btn-brand mt-3 w-full" onClick={onMake}>✨ Make it · {price}</button>
          </div>
        )}
        <button type="button" className="text-left text-xs font-bold text-muted underline hover:text-brand" onClick={onOpenEditor}>🎛️ Open in Editor mode (every button)</button>
      </aside>
    </section>
  );
}
