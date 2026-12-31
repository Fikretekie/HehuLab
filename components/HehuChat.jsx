"use client";

// 💬 Dec 19 (Fik): ⚡ Easy mode = a chat with "Hehu". The customer pastes the story (or an idea), Hehu asks only what it
// needs, the pictures appear on the right, fixes are typed in words, the logo is dropped in the chat, and at the end
// "✨ Make it" opens the normal Make screen (price + payment). Hehu can only ask the page for actions from a fixed
// list (HEHU_ACTIONS on the server); everything else is the same Create page and the same draft (rule 11).
import { isVideoFile, VIDEO_ACCEPT } from "./studioApi";
import { useEffect, useRef, useState } from "react";
import PictureViewer from "./PictureViewer";
import { PictureLoading } from "./PictureFix";
import { PlayButton } from "./MusicChooser";
import { PICKS } from "./StudioShowcase";

export const CHAT_LANGS = [
  ["en", "English"], ["ti", "Tigrinya · ትግርኛ"], ["so", "Somali · Soomaali"], ["am", "Amharic · አማርኛ"], ["sw", "Swahili · Kiswahili"],
];
const CHAT_WAIT = 35000; // ⏱️ Dec 23 (Fik: "the chat froze"): never wait longer than this for Hehu
const withTime = (p, ms, msg) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error(msg)), ms))]);
// 📋 Dec 23 (Fik, RSF): "use this story word for word, documentary, Tigrinya" + the script in ONE paste → the first line is
// an instruction for Hehu, not part of the story
const ASK_LINE = /use this|word for word|make (a|me|it|this)|documentar|\bnews\b|cartoon|animation|tigrinya|english|amharic|somali|swahili|please|ዶክመንታሪ|ብትግርኛ/i;

// 📊 a small look of one screen graphic, like it pops up on the video (the chat shows them before anything is made)
function GfxCard({ g, side, off = false, onToggle = null }) {
  const x = g.gfx || {};
  const body = x.type === "place" ? <>{x.when && <p className="text-xs font-extrabold text-sun">{x.when}</p>}{x.name && <p className="font-extrabold">📍 {x.name}</p>}{x.sub && <p className="text-xs text-sun">{x.sub}</p>}</>
    : x.type === "timeline" ? <p className="text-sm font-bold">{(x.items || []).map((i) => `${i.when} ${i.what}`).join("  →  ")}</p>
    : x.type === "points" ? (x.items || []).map((i, k) => <p key={k} className="text-sm font-bold">● {i.text}</p>)
    : x.type === "steps" ? (x.items || []).map((i, k) => <p key={k} className="text-sm font-bold"><span className={`mr-1 inline-flex h-5 w-5 items-center justify-center rounded-full text-xs text-[#5a3400] ${x.metal === "silver" ? "bg-gradient-to-br from-white to-slate-400" : x.metal === "crystal" ? "bg-gradient-to-br from-white to-sky-300" : "bg-gradient-to-br from-yellow-100 to-yellow-600"}`}>{x.mark === "arrow" ? "➜" : x.mark === "dot" ? "" : k + 1}</span>{i.text}</p>)
    : x.type === "map" ? <p className="text-sm font-bold">🗺️ {(x.places || []).map((p) => p.name).join(" → ")}{x.distance ? ` · ${x.distance} ${x.unit || "km"}` : ""}</p>
    : x.type === "count" ? <p className="font-extrabold">{x.word && !x.to ? x.word : x.to}{x.unit ? ` ${x.unit}` : ""} <span className="text-xs font-bold">{x.label}</span></p>
    : x.type === "line" ? <><p className="text-xs font-bold">📈 {x.title}</p><p className="font-extrabold">{(x.points || []).map((b) => b.x).join(" → ")}</p></>
    : x.type === "ring" ? <p className="font-extrabold">⭕ {x.percent}% <span className="text-xs font-bold">{x.label}</span></p>
    : x.type === "bar" ? <p className="text-sm font-bold">📊 {x.title || (x.bars || []).map((b) => b.label).join(" · ")}</p>
    : x.type === "quote" ? <p className="text-sm font-bold">“{x.text}” {x.who ? `— ${x.who}` : ""}</p>
    : x.type === "lower" ? <p className="text-sm font-bold">🏷️ {x.name}{x.role ? ` · ${x.role}` : ""}</p> : null;
  if (x.spot === "middle" && ["ring", "count", "line", "bar"].includes(x.type)) { // 📈 Dec 26: big in the middle, like on the video
    const p = x.points || [], top = Math.max(1, ...p.map((b) => Number(b.y) || 0)), at = (b, i) => [18 + (i * 78) / Math.max(1, p.length - 1), 46 - (38 * (Number(b.y) || 0)) / top];
    return (
      <div className="relative aspect-video w-56 shrink-0 overflow-hidden rounded-lg bg-gradient-to-br from-slate-700 to-slate-900 text-white">
        {onToggle && !g.demo && <button type="button" onClick={onToggle} className={`absolute bottom-1 right-1 z-10 rounded-full px-2 py-0.5 text-xs font-extrabold ${off ? "bg-sun text-[#102542]" : "bg-white text-ink shadow-lg"}`}>{off ? "↩ Bring back" : "✕ Remove"}</button>}
        <div className={`absolute inset-x-2 top-1 flex h-[78%] flex-col items-center justify-center font-geez ${off ? "opacity-20" : ""}`}>
          {x.type === "ring" ? <div className="relative h-16 w-16"><svg viewBox="0 0 36 36" className="h-full w-full -rotate-90"><circle cx="18" cy="18" r="15" fill="none" stroke="rgba(255,255,255,.25)" strokeWidth="4" />
            <circle cx="18" cy="18" r="15" fill="none" stroke="#FF3B3B" strokeWidth="4" strokeDasharray={`${(94.2 * x.percent) / 100} 95`} /></svg><b className="absolute inset-0 flex items-center justify-center text-base">{x.percent}%</b></div>
            : x.type === "count" ? <b className="text-3xl">{x.word && !x.to ? x.word : Number(x.to || 0).toLocaleString()}{x.unit ? ` ${x.unit}` : ""}</b>
            : x.type === "bar" ? <div className="flex h-20 w-full items-end justify-center gap-2 border-b-2 border-white">{(x.bars || []).map((b, i) => (
              <div key={i} className="flex h-full min-w-0 max-w-[3rem] flex-1 flex-col items-center justify-end"><b className="text-[9px]">{Number(b.value).toLocaleString()}</b>
                <div className="w-full bg-[#FF3B3B]" style={{ height: `${(68 * (Number(b.value) || 0)) / Math.max(1, ...x.bars.map((y) => Number(y.value) || 0))}%` }} /></div>))}</div>
            : <svg viewBox="0 0 110 60" className="h-24 w-full"><path d="M14 4V48H104" fill="none" stroke="#fff" strokeWidth="1.2" /><polyline points={p.map((b, i) => at(b, i).join(",")).join(" ")} fill="none" stroke="#FF3B3B" strokeWidth="2.5" />
              {p.map((b, i) => <g key={i}><circle cx={at(b, i)[0]} cy={at(b, i)[1]} r="2" fill="#fff" /><text x={at(b, i)[0]} y="57" fontSize="7" textAnchor="middle" fill="#fff">{b.x}</text></g>)}<text x="12" y="10" fontSize="6" textAnchor="end" fill="#fff">{top >= 1000 ? `${Math.round(top / 1000)}k` : top}</text></svg>}
          {x.type === "bar" && <div className="flex w-full justify-center gap-2">{(x.bars || []).map((b, i) => <span key={i} className="min-w-0 max-w-[3rem] flex-1 truncate text-center text-[9px]">{b.label}</span>)}</div>}
          {(x.label || x.title) && <p className="max-w-full truncate text-xs font-bold">{x.label || x.title}</p>}
        </div>
        <span className="absolute bottom-1 left-1 rounded bg-black/60 px-1 text-[10px] font-bold">{g.demo ? (g.mine ? "Your graphic" : "Example") : `Scene ${g.n}`}</span>
      </div>
    );
  }
  return (
    <div className="relative aspect-video w-44 shrink-0 overflow-hidden rounded-lg bg-gradient-to-br from-slate-700 to-slate-900">
      {onToggle && <button type="button" onClick={onToggle} title={off ? "Bring this graphic back" : "Remove this graphic"}
        className={`absolute bottom-1 right-1 z-10 rounded-full px-2 py-0.5 text-xs font-extrabold ${off ? "bg-sun text-[#102542]" : "bg-white text-ink shadow-lg hover:bg-accent hover:text-white"}`}>{off ? "↩ Bring back" : "✕ Remove"}</button>}
      <div className={`absolute top-2 w-[62%] ${off ? "opacity-20" : ""} rounded border-t-4 border-sun bg-[#0b1a33]/85 px-2 py-1 font-geez text-white ${side === "left" ? "left-2" : "right-2"}`}>{body}</div>
      <span className="absolute bottom-1 left-1 rounded bg-black/60 px-1 text-[10px] font-bold text-white">Scene {g.n}</span>
    </div>
  );
}

// 💬 Dec 24 (Fik: typed "no subtitle" → the chat stopped): a typed answer = the button it means, at once and without the AI
const plain = (t) => String(t || "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ").trim();
const YES = ["continue", "go on", "go", "next", "ቀጽል", "ቀጥል", "yes", "yeah", "yep", "ok", "okay", "sure", "እወ", "ሕራይ", "አዎ", "እሺ", "haa", "ndiyo"];
const NO = ["no", "none", "nope", "no thanks", "ኣይፋል", "ኣይፋሉን", "የለን", "አይ", "የለም", "maya", "hapana"];
function typedChip(text, acts) {
  const t = plain(text), labels = Object.keys(acts || {});
  if (!t || t.length > 40 || !labels.length) return null;
  const one = (list) => (list.length === 1 ? list[0] : null);
  const same = one(labels.filter((l) => plain(l) === t));
  if (same) return same;
  if (NO.includes(t)) return one(labels.filter((l) => l.startsWith("🚫")));
  if (YES.includes(t)) return labels.find((l) => l.startsWith("✅")) || null;
  if (/^\d+$/.test(t)) return one(labels.filter((l) => acts[l].k === Number(t)));
  return t.length >= 3 ? one(labels.filter((l) => ` ${plain(l)}`.includes(` ${t}`))) : null;
}
const needsFile = (act) => ["pick_logo", "pick_clip", "none"].includes(act?.do); // (a file window opens only from a real tap)

export default function HehuChat({ chatLang, setChatLang, messages, setMessages, ask, onAction, summary, pictures,
  price, owner, cost, logoUrl, onLogoError, onLogo, showMake, onMake, onOpenEditor, modeSwitch, onApproveSamples, makeNote,
  steps = [], sampleCard = null, onFixPicture, onOwnPicture, guidesUI, sideExtra, gfxOffList = [], onGfx = null, fixPrice = "", picErr = "", onPicErr, cardUI = null, extraCard = null, voicePlay = null, gate = null, firstWords = "", start = null }) {
  const [input, setInput] = useState("");
  useEffect(() => { if (firstWords) setInput((x) => x || firstWords); }, [firstWords]); // 💬 Dec 26: typed before signing up → still in the box
  const [busy, setBusy] = useState(false);
  const [busyText, setBusyText] = useState("");
  const [fixFirst, setFixFirst] = useState(false); // ✏️ the viewer opens with its "change this picture" box
  const [look, setLook] = useState(null); // 👁️ the picture shown big
  const logoNext = useRef(false);
  const [fixN, setFixN] = useState(null); // ✏️ the sample picture the customer wants fixed
  const [fixing, setFixing] = useState([]);
  const [skipNext, setSkipNext] = useState(false);
  const yesSamples = () => {
    try { if (skipNext) localStorage.setItem("hehu-skip-samples", "1"); } catch (e) { /* fine */ }
    setFixN(null);
    onApproveSamples();
  };
  const fixOne = async (why) => {
    const n = fixN;
    setFixN(null); setFixing((l) => [...l, n]);
    try { await onFixPicture(n, why); } catch (e) { setErr(e.message); }
    setTimeout(() => setFixing((l) => l.filter((x) => x !== n)), 4000);
  }; // the logo was picked from the chat's question: go on with the next question after it
  const [err, setErr] = useState("");
  const [logoAsk, setLogoAsk] = useState(false);
  const listRef = useRef(null);
  const fileRef = useRef(null);
  const clipRef = useRef(null); // 📼 Dec 24: my own intro / outro video
  const clipPart = useRef("intro");
  useEffect(() => { listRef.current?.scrollTo({ top: messages.length ? 1e9 : 0, behavior: "smooth" }); }, [messages, busy, pictures.filter((p) => p.changing).length, summary.plan_failed, summary.drawing, Boolean(extraCard)]);
  const asMsg = (a) => ({ role: "assistant", content: a.text, q: a.text, left: a.left || 0, soon: a.next || [], typed: a.typed || "", card: a.card || "", clip: a.clip || null, thumbs: a.thumbs || null, preview: a.preview || null, chips: a.chips.map((c) => c.label), acts: Object.fromEntries(a.chips.map((c) => [c.label, c.act])) });
  const shown = messages.length ? messages : start ? [asMsg(start)] : []; // 💬 Dec 29: the page knows what is chosen already (a card was opened) and asks only the next thing
  // ✕ Dec 26 (Fik: "there is no remove button"): it stays on the graphics after the question is answered (only for the story of now)
  const storyAt = shown.map((m) => m.role === "user" && String(m.content || "").length > 280).lastIndexOf(true);

  const lastMsg = shown[shown.length - 1];
  const waiting = !busy && lastMsg?.role === "assistant" && Boolean((lastMsg.acts && (lastMsg.chips || []).length) || lastMsg.guides || lastMsg.pick);
  // 🎨 Dec 25 (Fik: "the chat should show the image is drawing, so the customer knows what's going on")
  const tell = (content, thumbs) => setMessages((m) => { // a small news line — it never covers an open question (that stays last)
    const q = m[m.length - 1];
    const open = q?.role === "assistant" && ((q.acts && (q.chips || []).length) || q.guides || q.pick);
    const line = { role: "assistant", content, thumbs };
    return open ? [...m.slice(0, -1), line, q] : [...m, line];
  });
  const changing = pictures.filter((p) => p.changing);
  const wasChanging = useRef([]);
  useEffect(() => { // finished → "✅ The new picture of scene 3 is ready", with the picture
    const now = changing.map((p) => p.n);
    const done = wasChanging.current.filter((n) => !now.includes(n)).map((n) => pictures.find((p) => p.n === n)).filter((p) => p?.url);
    wasChanging.current = now;
    if (done.length && !picErr) tell(`✅ The new picture of scene ${done.map((p) => p.n).join(", ")} is ready. Not right yet? Press ✏️ Change on the picture.`, done.map((p) => p.url));
  }, [changing.map((p) => p.n).join(",")]); // eslint-disable-line react-hooks/exhaustive-deps
  const drawingNow = !changing.length && summary.drawing && !sampleCard;
  const answer = (list, note) => { // a page action's answer → the next chat message (its question + tap answers)
    let o = note && typeof note === "object" ? note : { note };
    if (typeof o.note === "string" && o.note.startsWith("⚠️")) o = { ...o, warn: o.note.replace(/^⚠️\s*/, ""), note: "" }; // a problem never gets a ✓
    const a = o.ask;
    setMessages([...list, { role: "assistant", content: [o.note ? `✓ ${o.note}` : "", a?.text || (o.note || o.warn ? "" : "OK")].filter(Boolean).join("\n\n"),
      warn: o.warn || "", clip: o.clip || a?.clip || null, guides: Boolean(o.guides), preview: o.preview || a?.preview || null, side: o.side, pick: o.pick || null, thumbs: o.thumbs || a?.thumbs || null, q: a?.text || "", left: a?.left || 0, soon: a?.next || [], typed: a?.typed || "", card: a?.card || "", chips: a ? a.chips.map((c) => c.label) : [], acts: a ? Object.fromEntries(a.chips.map((c) => [c.label, c.act])) : undefined }]);
  };
  async function tapLocal(label, act) { // 📝 a button that does one page action directly (no AI in between)
    if (act.do === "pick_logo") { logoNext.current = true; fileRef.current?.click(); return; }
    if (act.do === "pick_clip") { clipPart.current = act.part; clipRef.current?.click(); return; }
    if (act.do === "clip_drop") {
      const q = heldClip.current?.back; heldClip.current = null;
      if (q) { setMessages([...messages, { role: "user", content: label, tap: true }, { ...q, content: `👉 ${q.q || "Please tap one:"}`, notes: [] }]); return; }
      act = { do: "next_step" };
    }
    let back = null; // 📎 a video given by the paperclip in the middle of another question: that question comes back after it
    if (act.do === "clip_held") {
      if (!heldClip.current) { clipPart.current = act.part; clipRef.current?.click(); return; }
      act = { do: "clip_done", part: act.part, file: heldClip.current.file }; back = heldClip.current.back; heldClip.current = null;
    }
    if (act.do === "clip_done") act = { ...act, onProgress: (p) => setBusyText(`Uploading your video: ${p}%`) };
    else act = { ...act, onProgress: (t) => setBusyText(t) }; // ⏳ Dec 25: long work says how far it is
    if (!messages.length && gate?.(label)) return setInput(label); // 🆓 a visitor: the free-account window, the choice stays in the box
    if (act.do === "pick_kind") { // some kinds open their own page part (ad, voice, book, season): no chat line stays behind
      const o = await onAction(act);
      if (o?.opened) return;
      return answer([...messages, { role: "user", content: label, tap: true }], o);
    }
    const list = [...messages, { role: "user", content: label, tap: true }]; // (tap = the open question is answered)
    setMessages(list);
    setBusy(true); setErr("");
    setBusyText(act.do === "clip_done" ? "Uploading your video…" : ["logo_choice", "after_logo", "use_usual", "same_look"].includes(act.do) ? "Hehu is reading your script for dates, places and numbers…"
      : ["gfx_choice", "draw_pictures"].includes(act.do) ? "Hehu is looking for real people and places in your story…" : "");
    try {
      let o = await withTime(Promise.resolve(onAction(act)), act.do === "clip_done" ? 3600000 : ["logo_choice", "after_logo", "use_usual", "same_look"].includes(act.do) ? 330000 : 150000, "That took too long — please tap it again.");
      if (!(o && typeof o === "object" && (o.ask || o.guides)) && !["draw_pictures", "open_editor_motion", "approve_samples", "motion_ok", "make_now"].includes(act.do)) { // 💬 never a silent chat
        const nx = await onAction({ do: "next_step" });
        if (nx?.ask) o = { ...nx, note: typeof o === "string" ? o : o?.note };
      }
      if (back && !o?.warn) setMessages([...list, { ...back, content: `✓ ${o.note}\n\n👉 ${back.q || "Please tap one:"}`, clip: o.clip, notes: [] }]);
      else answer(list, o);
    } catch (e) { // the question comes back with its buttons, so nobody is stuck
      setErr(e.message);
      const q = [...shown].reverse().find((m) => m.role === "assistant" && (m.acts || m.guides || m.pick));
      if (q) setMessages([...messages, { ...q, notes: [] }]);
    }
    setBusy(false); setBusyText("");
  }
  const heldClip = useRef(null);
  function videoGiven(f) { // 📎 Dec 24: a video on the paperclip → which one is it?
    const at = messages.map((m) => m.role === "assistant" && ((m.acts && (m.chips || []).length > 0) || m.guides || m.pick)).lastIndexOf(true);
    const q = at >= 0 && !messages.slice(at + 1).some((m) => m.tap) ? messages[at] : null;
    heldClip.current = { file: f, back: q && !Object.values(q.acts || {}).some((x) => ["pick_clip", "clip_held"].includes(x.do)) ? q : null };
    setMessages([...messages, { role: "user", content: `📎 ${f.name}`, tap: true }]);
    answer([...messages, { role: "user", content: `📎 ${f.name}`, tap: true }], { note: "", ask: { text: "Is this video your intro or your outro? Only use a video you made or have the rights to use.",
      chips: [{ label: "🎬 My intro (it's mine)", act: { do: "clip_held", part: "intro" } }, { label: "🏁 My outro (it's mine)", act: { do: "clip_held", part: "outro" } }, { label: "🚫 Don't use it", act: { do: "clip_drop" } }] } });
  }
  async function logoPicked(f) {
    if (isVideoFile(f)) { logoNext.current = false; return videoGiven(f); }
    if (!String(f.type || "").startsWith("image/")) return setErr("This file is not a picture or a video. For your logo, use a PNG or JPG picture.");
    await onLogo(f);
    if (!logoNext.current) return;
    logoNext.current = false;
    await tapLocal("⬆️ My logo", { do: "after_logo" });
  }

  async function send(text) {
    const t = String(text || "").trim();
    if (!t || busy) return;
    if (gate?.(t)) return setInput(t); // 🆓 a visitor: the free-account window opens, the words stay in the box
    // ⏳ the question that is still open: the page asked it and nobody tapped an answer yet (buttons, a song list or the sample card)
    const lastQ = shown.map((m) => m.role === "assistant" && ((m.acts && (m.chips || []).length > 0) || m.guides || m.pick)).lastIndexOf(true);
    const openQ = lastQ >= 0 && !shown.slice(lastQ + 1).some((m) => m.tap) ? shown[lastQ] : null;
    const hit = openQ ? typedChip(t, openQ.acts) : null;
    if (hit && !needsFile(openQ.acts[hit])) { setInput(""); await tapLocal(t, openQ.acts[hit]); return; }
    if (openQ?.typed === "idea_is" && t.length <= 600 && !/\?\s*$/.test(t)) { setInput(""); await tapLocal(t, { do: "idea_is", text: t }); return; }
    if (openQ?.typed === "script_is" && t.length <= 280 && t.split(/\n\s*\n/).length <= 2 && !(t.length < 120 && /\?\s*$/.test(t))) { // 📋 also a short script is the script (it went to the AI, which asked for the kind again)
      const k = t.length < 40 && t.split(/\s+/).length <= 3 ? await onAction({ do: "kind_of", text: t }) : null; // "no, news" typed here
      if (k?.opened) return setInput("");
      setInput("");
      if (k?.ask && k.state?.kind) return answer([...messages, { role: "user", content: t, tap: true }], { note: "", ask: k.ask });
      await tapLocal(t, { do: "script_is", text: t }); return;
    }
    if (["script_is", "idea_is"].includes(openQ?.typed)) { /* a question or a long paste: goes on below */ } else if (openQ?.typed && t.length <= (openQ.typed === "title_is" ? 110 : openQ.typed === "big_numbers" ? 200 : 60) && !/\?\s*$/.test(openQ.typed === "title_is" ? "" : t)) { setInput(""); await tapLocal(t, { do: openQ.typed, text: t }); return; } // ✏️ the page asked to type it (channel name)
    setInput(""); setErr(""); setBusyText("Hehu is reading your message…");
    let toAI = t;
    // 📋 a long paste is the story itself: the page keeps it word for word, Hehu only hears that it arrived
    const pasted = t.length > 280 || t.split(/\n\s*\n/).length > 2 // (Dec 29: a few full sentences as the very first message are a script too)
      || (openQ?.card === "kinds" && !summary.story_set && t.length >= 80 && (t.match(/[.!።]/g) || []).length >= 2 && !/^(can|could|please|i |we |make|write|create|how|what|hi|hello)\b|\babout\b|ብዛዕባ/i.test(t));
    let pasteAsk = null, pasteNote = "";
    if (pasted) {
      const lines = t.split("\n");
      const first = lines[0].trim();
      const said = lines.length > 1 && first.length < 200 && ASK_LINE.test(first) ? first : "";
      const story = said ? lines.slice(1).join("\n").trim() : t;
      const pn = await onAction({ do: "use_story", text: story, said });
      if (pn && typeof pn === "object") { pasteAsk = pn.ask || null; pasteNote = pn.note || ""; }
      if (pasteAsk && !said) { setBusyText(""); return answer([...messages, { role: "user", content: t, ai: `[My whole story is saved on the page: ${story.length} letters.]`, tap: true }], { note: pasteNote, ask: pasteAsk }); } // 💬 no AI in between: it had asked for the kind again
      toAI = `[The customer pasted their whole story: ${story.split(/\n\s*\n/).filter(Boolean).length} parts, ${story.length} letters. It is saved on the page. First words: "${story.slice(0, 120)}"${said ? ` They also wrote: "${said}"` : ""}. The page now asks ${pasteNote.includes("Narrator:") ? "" : "the narrator, "}the logo and the graphics by itself — do NOT ask those; answer in ONE short sentence.]`;
    }
    let now = summary;
    if (!pasted) { // 📣 Dec 27: "An ad" always opens the ad maker, also when the AI forgets it
      const k = await onAction({ do: "kind_of", text: t });
      if (k?.opened) { setBusyText(""); return; }
      if (k?.ask) { setBusyText(""); return answer([...messages, { role: "user", content: t, tap: true }], { note: "", ask: k.ask }); }
      if (k?.state) now = { ...summary, ...k.state };
    }
    const mine = { role: "user", content: t, ai: toAI };
    const list = [...messages, mine];
    setMessages(list);
    setBusy(true);
    try {
      const r = await withTime(ask(list.map((m) => ({ role: m.role, content: m.ai || m.content })), { ...now, waiting_for: openQ?.q || "", waiting_buttons: Object.keys(openQ?.acts || {}) }), CHAT_WAIT,
        "Hehu took too long to answer — please send your message again.");
      const notes = pasteNote ? [pasteNote] : [];
      let story = "", ask2 = pasteAsk, guides = false; // 📝 Dec 22 (Fik: "what now? I'm confused"): after the story is written, show it + ask before drawing
      let acts = r.actions || [], extra = {}, moved = Boolean(pasteAsk);
      if (openQ && !pasted) { // a typed answer the AI understood = that button; "set_subtitles" etc. answer the same question
        const at = Object.entries(openQ.acts || {});
        const byDo = (d, f = () => true) => at.find(([, x]) => x.do === d && f(x));
        const find = (a) => (a.do === "tap" ? at.find(([l]) => plain(l) === plain(a.label)) || at.find(([l]) => l === typedChip(a.label, openQ.acts))
          : a.do === "set_subtitles" ? byDo("subs_choice", (x) => x.subs === a.subs) : a.do === "set_voice" ? byDo("set_voice", (x) => x.voice === String(a.voice || "").toLowerCase())
            : a.do === "set_subscribe" ? byDo("bell_choice", (x) => x.on === (a.on !== false)) : null);
        const got = acts.map(find).find((x) => x && !needsFile(x[1]));
        if (got) {
          setBusyText("Working on it…");
          mine.tap = true;
          const o = await onAction(got[1]);
          answer([...list.slice(0, -1), mine], o);
          setBusy(false); setBusyText("");
          return;
        }
      }
      acts = acts.filter((a) => a.do !== "tap");
      // 🐞 Dec 26 (Fik: "one graphics only"): after a paste the AI (it only sees the first 120 letters) sent its own "use_story" → a 67-part script
      // became 2 lines. The story is ONLY what the customer gave: never what the AI sends back; an own new script needs their tap.
      const letters = (x) => String(x || "").replace(/[^\p{L}\p{N}]+/gu, "");
      acts = acts.filter((a) => (a.do === "use_story" ? !pasted && letters(a.text).length > 0 && letters(t).includes(letters(a.text)) && !(summary.story_set && letters(a.text).length < 40)
        : a.do === "write_script" ? !pasted : true));
      const over = summary.story_set && acts.find((a) => a.do === "write_script");
      if (over) {
        acts = acts.filter((a) => a !== over);
        ask2 = { text: `You already have a story (${summary.story_parts} parts). Shall I write a new one and replace it?`,
          chips: [{ label: "✅ Keep my story", act: { do: "next_step" } }, { label: "✍️ Write a new one, replace mine", act: over }] };
      }
      const wrote = Boolean(pasteAsk) || acts.some((a) => a.do === "write_script" || a.do === "use_story");
      for (const a of acts) {
        if (a.do === "ask_logo") setLogoAsk(true);
        if (a.do === "draw_pictures" && wrote) continue; // drawing costs: never in the same answer as a new story — the customer taps first
        const note = await onAction(a);
        if (note && typeof note === "object") {
          if (note.note) notes.push(note.note);
          if (note.story) story = note.story;
          if (note.ask) ask2 = note.ask;
          if (note.guides) guides = true;
          extra = { preview: note.preview || null, side: note.side, pick: note.pick || null };
        } else if (note) notes.push(note);
        if (["draw_pictures", "approve_samples", "ready"].includes(a.do) && !guides) moved = true; // (the page goes on by itself)
      }
      if (ask2) moved = true;
      if (!moved && ((!openQ && !(r.chips || []).length) || (!summary.story_set && !["script_is", "idea_is"].includes(openQ?.typed) && !wrote))) { // (before the script the page asks, never the AI's own list of kinds) // 💬 never a silent chat: the page asks what comes next
        const nx = await onAction({ do: "next_step" });
        if (nx?.ask) { ask2 = nx.ask; extra = { preview: nx.preview || null, side: nx.side, pick: nx.pick || null }; }
      }
      setMessages([...list, ask2
        ? { role: "assistant", content: [pasteAsk && /\?/.test(r.say || "") ? "" : r.say, story, ask2.text].filter(Boolean).join("\n\n"), chips: ask2.chips.map((c) => c.label), acts: Object.fromEntries(ask2.chips.map((c) => [c.label, c.act])), q: ask2.text, left: ask2.left || 0, soon: ask2.next || [], typed: ask2.typed || "", card: ask2.card || "", clip: ask2.clip || null, thumbs: ask2.thumbs || null, notes, guides, ...extra, preview: extra.preview || ask2.preview || null }
        : openQ && !moved // the open question comes back with its buttons (or its song list / sample card)
          ? { role: "assistant", content: [r.say, `👉 ${openQ.q || "Please tap one:"}`].filter(Boolean).join("\n\n"), chips: openQ.chips, acts: openQ.acts, q: openQ.q, left: openQ.left, soon: openQ.soon || [], typed: openQ.typed, card: openQ.card, clip: openQ.clip, thumbs: openQ.thumbs, pick: openQ.pick, guides: openQ.guides, preview: openQ.preview, side: openQ.side, notes }
          : { role: "assistant", content: r.say, chips: r.chips || [], notes }]);
    } catch (e) {
      setErr(e.message);
      if (!pasteAsk && openQ) setMessages([...list, { ...openQ, role: "assistant", content: `👉 ${openQ.q || "Please tap one:"}`, notes: [] }]); // (the question stays, also when the AI is busy)
      if (pasteAsk) setMessages([...list, { role: "assistant", content: pasteAsk.text, chips: pasteAsk.chips.map((c) => c.label), acts: Object.fromEntries(pasteAsk.chips.map((c) => [c.label, c.act])), notes: pasteNote ? [pasteNote] : [] }]);
    }
    setBusy(false); setBusyText("");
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
    <section className="grid gap-5 lg:grid-cols-[1fr_380px]">
      <div ref={boxRef} style={boxH ? { height: boxH } : undefined} className="card flex h-[calc(100dvh-230px)] min-h-[440px] flex-col overflow-hidden p-0">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-2">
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
        {steps.length > 0 && steps[0].done && ( // 🪜 Dec 23: where am I — and what comes next
          <div className="flex flex-wrap items-center gap-1.5 border-b border-line px-4 py-2 text-xs font-bold">
            {(() => { const cur = steps.findIndex((x) => !x.done); return steps.map((x, k) => (
              <span key={x.id} className={`rounded-full px-2.5 py-1 ${x.done ? "bg-good/15 text-good" : k === cur ? "bg-sun/20 text-ink ring-2 ring-sun" : "text-muted"}`}>
                {x.done ? "✓ " : k === cur ? "👉 " : ""}{x.label}
              </span>)); })()}
          </div>
        )}
        <div ref={listRef} className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl space-y-5 px-5 py-6">
            {shown.map((m, k) => (
              <div key={k} className={m.role === "user" ? "flex justify-end" : "flex gap-3"}>
                {m.role !== "user" && <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand text-xs font-extrabold text-white">H</span>}
                <div className="min-w-0">
                  {m.warn && <p role="alert" className="mb-2 rounded-2xl border-2 border-accent bg-accent/15 px-4 py-3 font-extrabold text-accent">⚠️ {m.warn}</p>}
                  <div className={`whitespace-pre-wrap font-geez leading-relaxed ${m.role === "user" ? "max-w-[85%] ml-auto rounded-3xl bg-soft px-4 py-2.5" : "pt-1"}`}>
                    {m.role === "user" && m.content.length > 400 ? `${m.content.slice(0, 400)}… (your whole story is saved)` : m.content}
                    {(m.notes || []).map((n, i) => <p key={i} className="mt-2 text-xs font-bold text-muted">✓ {n}</p>)}
                  </div>
                  {m.clip?.play && <video src={m.clip.play} controls preload="metadata" className="mt-2 aspect-video w-64 rounded-lg bg-black" />}
                  {m.thumbs?.length > 0 && ( // 📷 the sample pictures the customer gave (a guide for the drawing — not in the video)
                    <div className="mt-2 flex flex-wrap gap-2">{m.thumbs.map((u, i) => <img key={i} src={u} alt="" className="h-16 w-24 rounded-md object-contain" />)}</div>
                  )}
                  {m.pick?.tracks?.length > 0 && ( // 🎵 Dec 23 (Fik): listen and pick the song in the chat
                    <div className="mt-3 grid gap-2">
                      {m.pick.tracks.map((t) => (
                        <div key={t.id} className="flex items-center gap-2 rounded-xl border-2 border-line px-2 py-1.5">
                          <PlayButton url={t.url} />
                          <span className="min-w-0 flex-1 truncate text-sm font-bold">{t.title}</span>
                          {k === shown.length - 1 && !busy && <button type="button" className="btn-brand px-3 py-1 text-sm"
                            onClick={() => tapLocal(`🎵 ${t.title}`, { do: "set_music", part: m.pick.part, id: t.id })}>✅ Use this</button>}
                        </div>
                      ))}
                    </div>
                  )}
                  {m.preview?.length > 0 && ( // 📊 Dec 23: how the graphics will look on the video
                    <div className="mt-3 flex gap-2 overflow-x-auto pb-1">{m.preview.map((g, i) => <GfxCard key={i} g={g} side={m.side} off={gfxOffList.includes(g.n)} onToggle={onGfx && !g.demo && k > storyAt ? () => onGfx(g.n) : null} />)}</div>
                  )}
                  {m.card && k === shown.length - 1 && !busy && cardUI?.(m.card)}
                  {m.guides && k === shown.length - 1 && !busy && ( // 📷 Dec 23: the sample pictures, inside the chat
                    <div className="mt-3">{guidesUI(() => tapLocal("✅ Go on", { do: "guides_done" }))}</div>
                  )}
                  {m.role === "assistant" && k === shown.length - 1 && !busy && (m.chips || []).length > 0 && ( // 👉 Dec 25 (Fik: "nothing happens, we are stuck"): it must look like YOUR turn
                    <div className={`mt-3 ${m.acts ? "rounded-2xl border-2 border-sun bg-sun/10 p-4" : ""}`}>
                      {m.acts && <p className="mb-3 flex flex-wrap items-center gap-x-2 text-base font-extrabold"><span className="animate-bounce">👉</span> {["title_is", "motion_typed", "big_scene"].includes(m.typed) && (m.chips || []).length > 1 ? (m.typed === "title_is" ? "Your turn — tap one, or type your own below:" : "Your turn — tap one, or type any number below:") : m.typed === "script_is" ? "Your turn — paste or type your script in the box below:" : m.typed === "idea_is" ? "Your turn — type your idea below, or tap one:" : m.typed ? "Your turn — type it below:" : "Your turn — tap one:"}
                        {m.left > 0 && <span className="text-sm font-semibold text-muted">{m.left === 1 ? "last question" : `${m.left} short questions left`}{m.soon?.length > 0 ? `. Still to come: ${m.soon.join(", ")}` : ""}</span>}</p>}
                      {m.card === "kinds" ? ( // 💬 Dec 29 (Fik: "all the features should be in there"): every Studio card
                        <div className="grid gap-2 sm:grid-cols-2">
                          {m.chips.map((c) => { const p = PICKS.find((x) => `${x.pic} ${x.title}` === c); return (
                            <button key={c} type="button" onClick={() => tapLocal(c, m.acts[c])} title={p?.text} className="flex min-w-0 items-center gap-2 rounded-xl border-2 border-line bg-white px-2.5 py-1.5 text-left hover:border-sun hover:bg-sun/20 sm:gap-3">
                              <span className="text-xl sm:text-2xl">{p?.pic || "🎬"}</span>
                              <span className="min-w-0"><span className="block text-sm font-extrabold sm:text-base">{p?.title || c}{p?.tag === "New" && <span className="ml-2 rounded-full bg-sun px-2 py-0.5 text-xs text-[#102542]">New</span>}</span>
                                <span className="hidden truncate text-sm font-semibold text-muted sm:block">{p?.text}</span></span>
                            </button>); })}
                        </div>
                      ) : <div className="flex flex-wrap gap-2">
                        {m.chips.map((c) => <span key={c} className="inline-flex max-w-full items-center gap-1.5"><button type="button" onClick={() => (m.acts?.[c] ? (m.acts[c].do === "none" ? setInput("") : tapLocal(c, m.acts[c])) : send(c))}
                          className={m.acts ? "rounded-2xl border-2 border-sun bg-white px-4 py-2.5 text-base font-extrabold font-geez hover:bg-sun hover:text-[#102542]"
                            : "rounded-full border border-line px-3 py-1 text-sm font-semibold font-geez hover:border-brand hover:text-brand"}>{c}</button>{m.acts?.[c]?.do === "set_voice" && voicePlay?.(m.acts[c].voice)}</span>)}
                      </div>}
                    </div>
                  )}
                </div>
              </div>
            ))}
            {!busy && extraCard}
            {sampleCard && ( // ✅ Dec 23 (Fik: "approve the pictures is very confusing"): the check, right here in the chat
              <div className="flex gap-3">
                <span className="mt-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand text-xs font-extrabold text-white">H</span>
                <div className="min-w-0 flex-1 rounded-2xl border-2 border-sun bg-sun/5 p-4">
                  {sampleCard.ready ? <>
                    <p className="text-lg font-extrabold">{sampleCard.pics.length === 1 ? "Your first picture is ready. Does it look right?" : `Your first ${sampleCard.pics.length} pictures are ready. Do they look right?`}</p>
                    <p className="text-sm text-muted">If yes, I draw the other {sampleCard.rest}. Nothing is paid until you press ✨ Make it.</p>
                  </> : <>
                    <p className="text-lg font-extrabold">🎨 Drawing your first {sampleCard.pics.length === 1 ? "picture" : `${sampleCard.pics.length} pictures`}… about {sampleCard.eta} min</p>
                    <p className="text-sm text-muted">You check {sampleCard.pics.length === 1 ? "it" : "them"} first, before we draw the rest. You can leave this tab — it tells you when they are ready.</p>
                  </>}
                  <div className="mt-3 grid grid-cols-3 gap-2">
                    {sampleCard.pics.map((p) => (
                      <button key={p.n} type="button" onClick={() => p.url && (fixN !== null ? setFixN(p.n) : setLook(p.n))}
                        className={`relative flex aspect-video items-center justify-center overflow-hidden rounded-lg bg-soft text-xs font-bold text-muted ${fixN === p.n ? "ring-4 ring-accent" : ""}`}>
                        {p.url ? <img src={p.url} alt="" className="h-full w-full object-cover" /> : !fixing.includes(p.n) && !p.busy ? <span className="animate-pulse">🎨 drawing…</span> : null}
                        {(fixing.includes(p.n) || p.busy) && <PictureLoading words={p.url ? "Drawing the new picture…" : "Drawing…"} />}
                        <span className="absolute left-1 top-1 rounded bg-ink/70 px-1 text-[10px] text-white">Scene {p.n}</span>
                      </button>
                    ))}
                  </div>
                  {sampleCard.ready && fixN === null && (
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button type="button" className="btn-brand flex-[2] py-3 text-base" onClick={yesSamples}>✅ Yes, draw the other {sampleCard.rest}</button>
                      <button type="button" className="btn-line flex-1 py-3 text-base" onClick={() => setFixN(sampleCard.pics.find((p) => p.url)?.n ?? null)}>✏️ Fix one</button>
                    </div>
                  )}
                  {sampleCard.ready && fixN !== null && (
                    <div className="mt-4">
                      <p className="text-sm font-extrabold">Tap the picture to fix (now: scene {fixN}), then what is wrong?</p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {[["🙂 Wrong face", "the people's faces are wrong — they must look like the people of the story's real place"],
                          ["🏞️ Wrong place", "the place is wrong — it must look like the real place in the story"],
                          ["👕 Wrong clothes", "the clothes and uniforms are wrong — they must fit the story's real people and time"],
                          ["✏️ Something else", ""]].map(([label, why]) => (
                          <button key={label} type="button" className="rounded-full border border-line px-3 py-1 text-sm font-semibold hover:border-brand"
                            onClick={() => (why ? fixOne(why) : (setInput(`Fix the picture of scene ${fixN}: `), setFixN(null)))}>{label}</button>
                        ))}
                        <button type="button" className="text-sm font-bold text-muted underline" onClick={() => setFixN(null)}>Cancel</button>
                      </div>
                      {onOwnPicture && ( // 📷 Dec 24 (Fik): or use a real picture for this scene — Google, paste or upload
                        <div className="mt-3 rounded-xl bg-soft p-3">
                          <p className="text-sm font-extrabold">…or use your own picture for scene {fixN}:</p>
                          <div className="mt-2 flex flex-wrap gap-2">
                            <a className="btn-line py-1.5 text-sm" target="_blank" rel="noreferrer"
                              href={`https://www.google.com/search?udm=2&q=${encodeURIComponent(sampleCard.pics.find((p) => p.n === fixN)?.q || "")}`}>🔍 Find it on Google</a>
                            <button type="button" className="btn-line py-1.5 text-sm" onClick={async () => {
                              try {
                                for (const it of await navigator.clipboard.read()) {
                                  const t = it.types.find((x) => x.startsWith("image/"));
                                  if (t) { const b = await it.getType(t); await onOwnPicture(fixN, new File([b], "paste.png", { type: t })); setFixN(null); return; }
                                }
                                setErr("No picture copied yet. On Google: right-click a picture → Copy image, then press 📋 Paste.");
                              } catch (e) { setErr("Your browser blocked pasting — use ⬆️ Upload instead."); }
                            }}>📋 Paste the picture</button>
                            <label className="btn-line cursor-pointer py-1.5 text-sm">⬆️ Upload
                              <input type="file" accept="image/*" className="hidden" onChange={async (e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) { await onOwnPicture(fixN, f); setFixN(null); } }} />
                            </label>
                          </div>
                          <p className="mt-1 text-xs text-muted">Use only a picture you have the right to use — it is shown in your video.</p>
                        </div>
                      )}
                    </div>
                  )}
                  {sampleCard.ready && (
                    <label className="mt-3 flex items-center gap-2 text-xs font-semibold text-muted">
                      <input type="checkbox" checked={skipNext} onChange={(e) => setSkipNext(e.target.checked)} /> Skip this check next time (draw all pictures at once)
                    </label>
                  )}
                </div>
              </div>
            )}
            {!busy && (changing.length > 0 || drawingNow) && ( // 🎨 what our AI is drawing right now
              <div role="status" className="flex items-center gap-3 rounded-2xl border-2 border-sun bg-sun/10 px-4 py-3">
                <span className="h-7 w-7 shrink-0 animate-spin rounded-full border-4 border-sun border-t-transparent" />
                <span><b className="block">{changing.length ? `🎨 Drawing the new picture of scene ${changing.map((p) => p.n).join(", ")}…`
                  : summary.total ? `🎨 Drawing your pictures: ${summary.drawn} of ${summary.total} ready` : `🎨 Our AI is reading your story, then it draws your pictures…${summary.plan_percent ? ` ${summary.plan_percent}%` : ""}`}</b>
                  <span className="text-sm font-semibold text-muted">{changing.length ? "About 1 minute. You see it on the picture, and I tell you here when it is ready." : `${summary.eta_minutes ? `About ${summary.eta_minutes} min. ` : ""}Please keep this page open.`}</span></span>
              </div>
            )}
            {!busy && summary.plan_failed && ( // 🐞 Dec 25 (Fik): the reading failed but the chat kept spinning → say it here, with the button
              <div role="alert" className="rounded-2xl border-2 border-accent bg-accent/15 px-4 py-3">
                <b className="block">⚠️ Our AI could not finish reading your story. Nothing was drawn.</b>
                <span className="text-sm font-semibold text-muted">Your story and your answers are saved.</span>
                <button type="button" className="mt-3 block rounded-full bg-sun px-6 py-3 text-base font-extrabold text-[#102542]" onClick={() => { onPicErr?.(); tapLocal("🔁 Try again", { do: "draw_pictures" }); }}>🔁 Try again</button>
              </div>
            )}
            {busy && ( // ⏳ Dec 24 (Fik: "there should be a loading, please wait")
              <div role="status" className="flex items-center gap-3 rounded-2xl border-2 border-sun bg-sun/10 px-4 py-3">
                <span className="h-6 w-6 shrink-0 animate-spin rounded-full border-4 border-sun border-t-transparent" />
                <span><b className="block">Working, please wait…</b><span className="text-sm font-semibold text-muted">{busyText || "Hehu is thinking…"}</span></span>
              </div>
            )}
            {err && <p className="rounded-xl border border-accent px-3 py-2 text-sm font-semibold">⚠️ {err}</p>}
            {(logoAsk || logoUrl) && !waiting && ( // (never under an open question: it hid the buttons — the logo is also in "Your video")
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
              <button type="button" title="Add your logo, or your own intro / outro video" className="mb-1 rounded-full px-2 py-1 text-lg text-muted hover:text-brand" onClick={() => fileRef.current?.click()}>📎</button>
              <input ref={clipRef} type="file" accept={VIDEO_ACCEPT} className="hidden"
                onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) tapLocal(`📼 My own ${clipPart.current}: ${f.name}`, { do: "clip_done", part: clipPart.current, file: f }); }} />
              <input ref={fileRef} type="file" accept={`image/png,image/jpeg,image/webp,${VIDEO_ACCEPT}`} className="hidden"
                onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) logoPicked(f); else logoNext.current = false; }} />
              <textarea ref={taRef} rows={1} value={input} disabled={busy} autoFocus
                className="max-h-[220px] flex-1 resize-none bg-transparent py-2 font-geez outline-none placeholder:text-muted"
                placeholder={!waiting ? "Paste your story, or tell Hehu your idea…" : lastMsg.typed ? (lastMsg.typed === "script_is" ? "Paste your script here…" : lastMsg.typed === "idea_is" ? "Type your idea here, then press Enter…" : lastMsg.typed === "title_is" ? "Tap a title above ☝️ or type your own here, then press Enter…" : lastMsg.typed === "motion_typed" ? "Tap one ☝️ or type any number, then press Enter…" : lastMsg.typed === "big_numbers" ? "Type it like the example above ☝️, then press Enter…" : lastMsg.typed === "big_scene" ? "Tap a scene ☝️ or type its number, then press Enter…" : "Type your channel name here, then press Enter…") : "Tap an answer above ☝️ or type it here…"}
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
          {summary.samples_waiting && ( // ⏳ Dec 23 (Fik: "it looked stuck"): the other pictures wait for the customer's yes
            <div className="mt-3 rounded-xl border-2 border-sun bg-sun/10 p-3">
              <p className="text-sm font-extrabold">⏳ Waiting for you</p>
              <p className="text-xs font-semibold text-muted">The sample pictures are ready. Look at them — say yes and we draw the other {summary.waiting_for_ok}.</p>
              <button type="button" className="btn-brand mt-2 w-full py-2" onClick={onApproveSamples}>✅ Yes, draw the rest</button>
            </div>
          )}
          {logoUrl && (
            <p className="mt-2 flex items-center gap-2 text-sm font-semibold"><img src={logoUrl} alt="" className="h-7 w-7 rounded object-contain" onError={onLogoError} /> Your logo
              <button type="button" className="ml-auto text-xs font-bold text-brand underline" onClick={() => fileRef.current?.click()}>Change</button></p>
          )}
          {pictures.length > 0 && !pictures.some((p) => p.url || p.busy || p.wait) && ( // (big empty boxes looked like something broken)
            <p className="mt-3 rounded-2xl border-2 border-dashed border-line p-5 text-center text-sm font-bold text-muted">🖼️ Your {pictures.length} pictures come here {summary.drawing ? "in a few minutes" : summary.plan_failed ? "after 🔁 Try again" : "after the questions"}.</p>
          )}
          {pictures.some((p) => p.url || p.busy || p.wait) && ( // 🖼️ Dec 23 (Fik: "too tiny"): few pictures = big; many = small, bigger on hover; 👁️ one by one
            <div className={`mt-3 grid max-h-[55vh] gap-2 overflow-y-auto ${pictures.length <= 5 ? "grid-cols-1" : pictures.length <= 12 ? "grid-cols-2" : "grid-cols-4"}`}>
              {pictures.map((p) => (
                <div key={p.n} className="relative">
                <button type="button" onClick={() => p.url && setLook(p.n)} title={`Scene ${p.n}`}
                  className={`group relative flex w-full aspect-video items-center justify-center overflow-hidden rounded-md bg-soft text-xs font-bold text-muted ${p.url ? "cursor-zoom-in" : "cursor-default"}`}>
                  {p.url ? <img src={p.url} alt="" className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-125" />
                    : p.wait ? <span className="px-1 text-center text-[11px] leading-tight">⏳ waits for your yes</span>
                    : p.busy ? <span className="animate-pulse">{summary.reading ? "⏳ waiting" : "🎨 drawing…"}</span> : p.n}
                  <span className="absolute left-1 top-1 rounded bg-ink/70 px-1 text-[10px] text-white">{p.n}</span>
                </button>
                {p.url && p.busy && <PictureLoading words={pictures.length <= 12 ? "Drawing the new picture…" : ""} />}
                {p.url && !p.busy && onOwnPicture && <button type="button" title={`Change the picture of scene ${p.n}`} onClick={() => { setFixFirst(true); setLook(p.n); }}
                  className="absolute bottom-1 right-1 rounded-full bg-white px-2.5 py-1 text-xs font-extrabold text-ink shadow-lg hover:bg-sun hover:text-[#102542]">✏️{pictures.length <= 12 ? " Change" : ""}</button>}
                </div>
              ))}
            </div>
          )}
          {picErr && <p role="alert" className="mt-3 rounded-xl border-2 border-accent bg-accent/15 px-3 py-2 text-sm font-extrabold text-accent">⚠️ {picErr} <button type="button" className="ml-1 underline" onClick={onPicErr}>OK</button></p>}
          {pictures.some((p) => p.url) && <button type="button" className="mt-2 text-xs font-extrabold text-brand" onClick={() => setLook(pictures.find((p) => p.url).n)}>👁️ View pictures one by one</button>}
          {sideExtra}
          {summary.drawing && !summary.samples_waiting && <p className="mt-2 text-xs font-bold text-brand">⏳ Drawing {summary.drawn} of {summary.total} pictures{summary.eta_minutes ? ` · about ${summary.eta_minutes} min left` : ""}…</p>}
        </div>
        {(showMake || summary.ready) && (
          <div className="card border-2 border-brand p-4">
            <p className="text-sm font-extrabold">✅ Ready to make</p>
            <p className="mt-1 font-geez text-lg font-extrabold">{summary.kind_name || "Video"} · {summary.lang_name}</p>
            {makeNote && <p className="text-xs font-bold text-muted">{makeNote}</p>}
            <p className="text-xs text-muted">{owner ? `👑 our cost about ${cost} · customers pay ${price}` : `Price: ${price} — you see everything before paying.`}</p>
            <button type="button" className="btn-brand mt-3 w-full" onClick={onMake}>✨ Make it · {owner ? "👑 Free for you" : price}</button>
          </div>
        )}
        <button type="button" className="text-left text-xs font-bold text-muted underline hover:text-brand" onClick={onOpenEditor}>🎛️ Open in Editor mode (every button)</button>
      </aside>
      <PictureViewer pictures={pictures} at={look} setAt={(v) => { if (v === null) setFixFirst(false); setLook(v); }} fixFirst={fixFirst}
        fix={onOwnPicture ? { onWords: (n, w) => { onFixPicture(n, w); }, onOwn: async (n, f) => { await onOwnPicture(n, f); tell(`✅ Scene ${n} now shows your own picture.`, []); }, price: fixPrice } : null} />
    </section>
  );
}
