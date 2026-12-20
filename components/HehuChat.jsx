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
  price, owner, cost, logoUrl, onLogoError, onLogo, showMake, onMake, onOpenEditor }) {
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [logoAsk, setLogoAsk] = useState(false);
  const listRef = useRef(null);
  const fileRef = useRef(null);
  useEffect(() => { listRef.current?.scrollTo({ top: 1e9, behavior: "smooth" }); }, [messages, busy]);
  const shown = messages.length ? messages : [{ role: "assistant", content: HELLO[chatLang] || HELLO.en, chips: START_CHIPS }];

  async function send(text) {
    const t = String(text || "").trim();
    if (!t || busy) return;
    setInput(""); setErr("");
    let toAI = t;
    // 📋 a long paste is the story itself: the page keeps it word for word, Hehu only hears that it arrived
    const pasted = t.length > 280 || t.split(/\n\s*\n/).length > 2;
    if (pasted) {
      await onAction({ do: "use_story", text: t });
      toAI = `[The customer pasted their whole story: ${t.split(/\n\s*\n/).filter(Boolean).length} parts, ${t.length} letters. It is saved on the page. First words: "${t.slice(0, 120)}"]`;
    }
    const mine = { role: "user", content: t, ai: toAI };
    const list = [...messages, mine];
    setMessages(list);
    setBusy(true);
    try {
      const r = await ask(list.map((m) => ({ role: m.role, content: m.ai || m.content })), summary);
      const notes = [];
      for (const a of r.actions || []) {
        if (a.do === "ask_logo") setLogoAsk(true);
        const note = await onAction(a);
        if (note) notes.push(note);
      }
      setMessages([...list, { role: "assistant", content: r.say, chips: r.chips || [], notes }]);
    } catch (e) {
      setErr(e.message);
    }
    setBusy(false);
  }

  return (
    <section className="grid gap-6 lg:grid-cols-[1fr_380px]">
      <div className="card flex h-[72vh] min-h-[520px] flex-col p-0">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-3">
          <p className="font-extrabold">💬 Hehu <span className="text-sm font-semibold text-muted">· your video helper (AI)</span></p>
          <div className="flex flex-wrap items-center gap-1">
            {CHAT_LANGS.map(([id, name]) => (
              <button key={id} type="button" onClick={() => setChatLang(id)}
                className={`rounded-full px-3 py-1 text-xs font-extrabold ${chatLang === id ? "bg-brand text-white" : "text-muted hover:text-brand"}`}>{name}</button>
            ))}
          </div>
        </div>
        <div ref={listRef} className="flex-1 space-y-3 overflow-y-auto px-5 py-4">
          {shown.map((m, k) => (
            <div key={k} className={m.role === "user" ? "flex justify-end" : ""}>
              <div className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-3 font-geez ${m.role === "user" ? "bg-brand text-white" : "bg-soft"}`}>
                {m.role === "user" && m.content.length > 400 ? `${m.content.slice(0, 400)}… (your whole story is saved)` : m.content}
                {(m.notes || []).map((n, i) => <p key={i} className="mt-2 text-xs font-bold opacity-80">✓ {n}</p>)}
              </div>
              {m.role === "assistant" && k === shown.length - 1 && !busy && (m.chips || []).length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {m.chips.map((c) => <button key={c} type="button" className="chip font-geez" onClick={() => send(c)}>{c}</button>)}
                </div>
              )}
            </div>
          ))}
          {busy && <p className="text-sm font-bold text-muted"><span className="inline-block animate-spin">⏳</span> Hehu is thinking…</p>}
          {err && <p className="rounded-xl border-2 border-accent p-3 text-sm font-bold">⚠️ {err}</p>}
          {(logoAsk || logoUrl) && (
            <div className="flex items-center gap-3 rounded-2xl border border-line p-3 text-sm">
              {logoUrl ? <img src={logoUrl} alt="logo" className="h-10 w-10 rounded object-contain" onError={onLogoError} /> : <span>🏷️</span>}
              <span className="font-bold">{logoUrl ? "Your logo is on the video." : "Add your logo (optional)"}</span>
              <button type="button" className="btn-line ml-auto py-1.5" onClick={() => fileRef.current?.click()}>{logoUrl ? "Change" : "📎 Upload logo"}</button>
            </div>
          )}
        </div>
        <div className="border-t border-line p-3">
          <div className="flex items-end gap-2">
            <button type="button" title="Add your logo" className="btn-line px-3 py-2" onClick={() => fileRef.current?.click()}>📎</button>
            <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp" className="hidden"
              onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) onLogo(f); }} />
            <textarea className="input min-h-[52px] flex-1 resize-none font-geez" rows={2} value={input} disabled={busy}
              placeholder="Paste your story, or type a message… (Enter = send, Shift+Enter = new line)"
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }} />
            <button type="button" className="btn-brand py-3" disabled={busy || !input.trim()} onClick={() => send(input)}>Send</button>
          </div>
        </div>
      </div>

      <aside className="grid content-start gap-4">
        <div className="card p-4">
          <p className="mb-1 font-extrabold">🎬 Your video</p>
          <p className="text-sm text-muted">{summary.kind ? summary.kind_name : "Not started yet"}{summary.scenes ? ` · ${summary.scenes} scenes` : ""}{summary.kind && summary.lang_name ? ` · ${summary.lang_name}` : ""}</p>
          {pictures.length > 0 && (
            <div className="mt-3 grid max-h-[40vh] grid-cols-3 gap-2 overflow-y-auto">
              {pictures.map((p) => (
                <a key={p.n} href={`#scene-${p.n}`} onClick={(e) => e.preventDefault()} title={`Scene ${p.n}`}
                  className="relative flex aspect-video items-center justify-center overflow-hidden rounded-lg bg-soft text-xs font-bold text-muted">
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
            <p className="font-extrabold">✅ Ready to make</p>
            <p className="text-sm text-muted">{owner ? `👑 our cost about ${cost} · customers pay ${price}` : `Price: ${price} — you see everything before paying.`}</p>
            <button type="button" className="btn-brand mt-3 w-full text-lg" onClick={onMake}>✨ Make it · {price}</button>
          </div>
        )}
        <button type="button" className="btn-line" onClick={onOpenEditor}>🎛️ Open in Editor mode (every button)</button>
        <p className="text-xs text-muted">Hehu is an AI. It never pays or makes anything by itself — you always press ✨ Make it.</p>
      </aside>
    </section>
  );
}
