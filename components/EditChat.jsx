"use client";

// 💬 Dec 30 (Fik: "can you edit a video using easy mode… the chat box"): the chatbot INSIDE an edit. The customer types what to change ("scene 5 at night"),
// Hehu does it with the page's own buttons. It never pays and never makes anything: the price and "Make it" stay on the page.
import { useEffect, useRef, useState } from "react";

const IDEAS = ["Make scene 5 at night", "Shorter words in scene 3", "Put the attack in 3D", "Change the music"];

export default function EditChat({ ask, act, state, price, note, onLook }) {
  const [list, setList] = useState([]); // {role, content, chips, acts, warn, scene}
  const [text, setText] = useState(""), [busy, setBusy] = useState("");
  const end = useRef(null), live = useRef(true);
  useEffect(() => { live.current = true; return () => { live.current = false; }; }, []);
  useEffect(() => { if (list.length) end.current?.parentElement?.scrollTo({ top: end.current.offsetTop, behavior: "smooth" }); }, [list, busy]);
  const add = (m) => { if (live.current) setList((l) => [...l.map((x) => (m.role === "assistant" && m.chips?.length ? { ...x, chips: [] } : x)), m]); };
  const show = (r, say = "") => { // the page's answer: a sentence, or {note, warn, ask: {text, chips}}
    const o = typeof r === "string" ? { note: r } : r || {}, chips = o.ask?.chips || [];
    const words = [say, o.note, o.ask?.text].filter(Boolean).join("\n\n");
    if (words || o.warn) add({ role: "assistant", content: words, warn: o.warn || (typeof r === "string" && r.startsWith("⚠️") ? r : ""), chips: chips.map((c) => c.label), acts: Object.fromEntries(chips.map((c) => [c.label, c.act])) });
  };
  const run = async (a) => { try { return await act({ ...a, onProgress: (t) => live.current && setBusy(t) }); } catch (e) { return { warn: e.message }; } };
  const tap = async (m, label) => {
    if (busy) return;
    setList((l) => [...l.map((x) => (x === m ? { ...x, chips: [] } : x)), { role: "user", content: label }]);
    setBusy("One moment…"); const r = await run(m.acts[label]); if (live.current) { setBusy(""); show(r); }
  };
  const send = async (t = text) => {
    t = String(t).trim();
    if (!t || busy) return;
    const open = [...list].reverse().find((m) => m.chips?.length), same = open?.chips.find((c) => c.replace(/^\W+/u, "").toLowerCase() === t.toLowerCase());
    setText("");
    if (same) return tap(open, same);
    const msgs = [...list, { role: "user", content: t }];
    setList(msgs); setBusy("Hehu is reading your video…");
    try {
      const r = await Promise.race([ask(msgs.slice(-12).map(({ role, content }) => ({ role, content })), state()), new Promise((_, no) => setTimeout(() => no(new Error("That took too long. Please try again.")), 35000))]);
      const acts = (r.actions || []).filter((a) => !["ready", "set_kind", "set_lang", "use_story", "write_script", "draw_pictures", "approve_samples", "ask_logo", "tap"].includes(a.do)).slice(0, 4);
      let said = r.say || "";
      if (!acts.length) add({ role: "assistant", content: said || "Tell me the number of the scene and what should change." });
      for (const a of acts) { if (live.current) setBusy(`Working on it${a.n ? `: scene ${a.n}` : ""}…`); const o = await run(a); show(o || (said ? "" : "Done"), said); said = ""; if (a.n) onLook?.(Number(a.n)); }
    } catch (e) { add({ role: "assistant", content: "", warn: e.message }); }
    if (live.current) setBusy("");
    return undefined;
  };
  return (
    <div className="card border-2 border-brand p-4" data-edit-chat>
      <p className="text-lg font-extrabold">💬 Tell Hehu what to change <span className="text-sm font-semibold text-muted">or tap a scene below</span></p>
      {list.length > 0 && (
        <div className="relative mt-3 grid max-h-96 gap-3 overflow-y-auto pr-1" aria-live="polite">
          {list.map((m, k) => (
            <div key={k} className={m.role === "user" ? "justify-self-end rounded-2xl bg-soft px-4 py-2 font-geez" : "min-w-0"}>
              {m.content && <p className="whitespace-pre-wrap font-geez">{m.content}</p>}
              {m.warn && m.warn !== m.content && <p role="alert" className="mt-1 font-bold text-accent">⚠️ {m.warn.replace(/^⚠️ /, "")}</p>}
              {m.chips?.length > 0 && <div className="mt-2 flex flex-wrap gap-2">{m.chips.map((c) => <button key={c} type="button" className="btn-line py-1.5 text-sm" disabled={Boolean(busy)} onClick={() => tap(m, c)}>{c}</button>)}</div>}
            </div>))}
          {busy && <p role="status" className="font-bold text-brand"><span className="inline-block animate-spin">⏳</span> {busy}</p>}
          <span ref={end} />
        </div>)}
      {!list.length && <div className="mt-2 flex flex-wrap gap-2">{IDEAS.map((x) => <button key={x} type="button" className="chip text-sm font-bold" onClick={() => setText(x)}>{x}</button>)}</div>}
      <div className="mt-3 flex gap-2">
        <textarea className="input min-h-0 min-w-0 flex-1 resize-none py-2 font-geez" rows={2} maxLength={1500} aria-label="What should change?" placeholder="Type it in your own words, in any language" value={text} onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
        <button type="button" className="btn-brand self-end px-4 py-2" disabled={!text.trim() || Boolean(busy)} onClick={() => send()} aria-label="Send">↑</button>
      </div>
      <p className="mt-2 text-sm font-bold text-muted">{note} {price}</p>
    </div>
  );
}
