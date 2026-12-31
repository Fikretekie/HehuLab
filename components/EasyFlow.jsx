"use client";

// 🍰 Dec 31 (Fik: "easy mode should be easy mode… we cannot have them confused with all these buttons… it has to be a piece of cake"):
// the Easy screens. 1 the story (one box, one button) → 2 only when our AI is not sure: one question with pictures → 3 three pictures, the price, pay →
// 4 all pictures, change any of them, "Yes, make my film". Our system chooses everything else. This is only the face: Create (app/studio/create/page.jsx)
// has the one and only set of functions, the same as for the chat and the Editor.
import { useEffect, useRef, useState } from "react";
import EditChat from "./EditChat";
import { LostPlaces } from "./PlaceMap";
import ReadyIdeas from "./ReadyIdeas";
import VoicePlay from "./VoicePlay";
import { PictureLoading } from "./PictureFix";
import { money } from "./studioApi";
import { LangPick, useWords } from "./words";

export const FLOW_KINDS = [["news", "/images/gfx/place.jpg"], ["docu", "/images/3d/map.jpg"], ["movie", "/images/3d/village-street.jpg"], ["anim", null], ["ad", null], ["voice", null]];
const ICON = { news: "📰", docu: "🎞️", movie: "📖", anim: "🎨", ad: "📣", voice: "🎙️", series: "📺" };
const clock = (min, t) => t("n_min", { n: min < 90 ? `${Math.max(1, Math.round(min))} min` : `${Math.round(min / 6) / 10} h` });

export function Steps({ at }) { // 1 · 2 · 3: nobody asks "how much is left"
  return <ol aria-hidden="true" className="mb-5 flex gap-2">{[1, 2, 3].map((n) => <li key={n} className={`h-1.5 flex-1 rounded-full ${n <= at ? "bg-brand" : "bg-line"}`} />)}</ol>;
}

export default function EasyFlow(p) {
  const [t, ui] = useWords();
  const { stage } = p;
  const top = useRef(null), was = useRef(stage);
  useEffect(() => { if (was.current !== stage) { was.current = stage; top.current?.scrollIntoView({ block: "start" }); } }, [stage]);
  return (
    <section ref={top} data-flow={stage} className="mx-auto w-full max-w-5xl scroll-mt-4">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="min-w-0 flex-1"><Steps at={stage === "story" || stage === "ask" ? 1 : stage === "reading" || stage === "look" ? 2 : 3} /></div>
        <LangPick />
      </div>
      {p.notice && <p role="status" className="mb-4 rounded-2xl border-2 border-brand bg-brand/10 px-4 py-3 font-bold">{p.notice}</p>}
      {p.error && <p role="alert" className="mb-4 rounded-2xl border-2 border-accent bg-accent/10 px-4 py-3 font-bold text-accent">⚠️ {p.error}</p>}
      {stage === "story" && <Story {...p} t={t} />}
      {stage === "ask" && <Ask {...p} t={t} />}
      {stage === "reading" && <Reading {...p} t={t} />}
      {stage === "look" && <Look {...p} t={t} ui={ui} />}
      {stage === "all" && <All {...p} t={t} />}
    </section>
  );
}

function Story({ t, text, setText, kind, setKind, onGo, busy, free, onChat, onEditor, account }) {
  const [more, setMore] = useState(false), [pick, setPick] = useState(false), box = useRef(null);
  return (
    <>
      <h1 className="text-3xl font-bold sm:text-4xl">{t("s_title")}</h1>
      <p className="mt-2 text-lg text-muted">{t("s_text")}</p>
      <textarea ref={box} data-flow-story rows={9} autoFocus value={text} onChange={(e) => setText(e.target.value)} aria-label={t("s_title")} placeholder={t("h_box")}
        className="input mt-4 block min-h-[220px] w-full resize-y rounded-2xl border-2 border-brand/60 p-4 font-geez text-lg leading-relaxed" />
      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm font-bold">
        <button type="button" data-flow-kind className="rounded-full border border-line px-3 py-1.5 hover:border-brand" aria-expanded={pick} onClick={() => setPick((v) => !v)}>{t("s_kind")}: <b className="text-brand">{kind ? `${ICON[kind] || ""} ${t(`k_${kind}`)}` : t("s_auto")}</b> ▾</button>
      </div>
      {pick && <div className="mt-2 flex flex-wrap gap-2">
        {[null, ...FLOW_KINDS.map(([k]) => k)].map((k) => <button key={k || "auto"} type="button" aria-pressed={kind === k} onClick={() => { setKind(k); setPick(false); }} className={`rounded-xl border px-3 py-2 font-bold ${kind === k ? "border-brand bg-brand/15 text-brand" : "border-line"}`}>{k ? `${ICON[k]} ${t(`k_${k}`)}` : `✨ ${t("s_auto")}`}</button>)}</div>}
      <button type="button" data-flow-go className="btn-brand mt-5 w-full rounded-2xl py-4 text-xl sm:w-auto sm:px-10" disabled={!text.trim() || Boolean(busy)} onClick={onGo}>{busy ? "⏳ …" : free ? t("s_go_free") : t("s_go")}</button>
      <p className="mt-3 text-muted">{t("s_we")}</p>
      {!account?.admin && <p className="mt-1 text-sm font-bold text-muted">✓ {t("h_free")} · ✓ {t("h_price")}</p>}
      <div className="mt-8"><ReadyIdeas onOwn={() => { box.current?.focus(); box.current?.scrollIntoView({ block: "center", behavior: "smooth" }); }} /></div>
      <div className="mt-8 border-t border-line pt-4">
        <button type="button" className="text-sm font-bold text-muted underline" aria-expanded={more} onClick={() => setMore((v) => !v)}>{t("s_more")}</button>
        {more && <div className="mt-2 flex flex-wrap gap-2"><button type="button" data-flow-chat className="btn-line py-2" onClick={onChat}>💬 {t("s_chat")}</button><button type="button" className="btn-line py-2" onClick={onEditor}>🎛️ {t("s_editor")}</button></div>}
      </div>
    </>
  );
}

function Ask({ t, ask, onAnswer }) { // only when the story really fits two kinds
  const list = [ask.kind, ...["docu", "movie", "news", "anim"].filter((k) => k !== ask.kind)].filter((k) => FLOW_KINDS.some(([x]) => x === k)).slice(0, 4);
  return (
    <>
      <h1 className="text-3xl font-bold">{t("q_title")}</h1>
      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {list.map((k) => { const pic = FLOW_KINDS.find(([x]) => x === k)[1]; return (
          <button key={k} type="button" data-flow-answer={k} onClick={() => onAnswer(k)} className="overflow-hidden rounded-2xl border-2 border-line bg-panel text-left hover:border-brand">
            <span className="flex aspect-video w-full items-center justify-center overflow-hidden bg-soft text-5xl">{pic ? <img src={pic} alt="" className="h-full w-full object-cover" /> : ICON[k]}</span>
            <b className="block px-3 py-3 text-lg">{t(`k_${k}`)}</b></button>); })}
      </div>
      <button type="button" className="btn-line mt-5 py-3 text-lg" onClick={() => onAnswer(ask.kind)}>✨ {t("s_auto")}</button>
    </>
  );
}

function Reading({ t, doing, percent, onBack }) {
  return (
    <div role="status" className="rounded-3xl border border-line bg-panel p-6 sm:p-10">
      <h1 className="text-3xl font-bold">{t("r_title")}</h1>
      <p className="mt-2 text-muted">{t("r_time")}</p>
      <div className="mt-6 h-3 overflow-hidden rounded-full bg-line"><div className="h-full rounded-full bg-brand transition-all duration-1000" style={{ width: `${Math.max(4, percent)}%` }} /></div>
      <ul className="mt-6 grid gap-3 text-lg">{doing.map((x) => <li key={x.id} className={x.state === "wait" ? "text-muted" : "font-bold"}>{x.state === "done" ? "✅" : x.state === "now" ? <span className="inline-block animate-spin">⏳</span> : "○"} <span className="ml-1">{t(x.id)}</span></li>)}</ul>
      <button type="button" className="mt-6 text-sm font-bold text-muted underline" onClick={onBack}>← {t("l_back")}</button>
    </div>
  );
}

const Row = ({ label, children }) => <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1 border-t border-line py-3"><span className="w-28 shrink-0 text-muted">{label}</span><div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">{children}</div></div>;

function Settings({ t, title, setTitle, voices, voice, setVoice, lang, kind, refreshVoices, logo, onLogo, noLogo }) {
  const [open, setOpen] = useState(false), v = voices.find((x) => x.id === voice);
  return (
    <div className="rounded-2xl border border-line bg-panel px-4 pb-1">
      <div className="flex min-w-0 items-center gap-3 py-3"><label htmlFor="flow-title" className="w-28 shrink-0 text-muted">{t("l_name")}</label><input id="flow-title" className="input min-w-0 flex-1 py-2 font-geez text-lg font-bold" maxLength={90} value={title} onChange={(e) => setTitle(e.target.value)} /></div>
      <Row label={t("l_voice")}><b className="text-lg">{v?.name || "AI"}</b>{v && <VoicePlay voice={v} lang={lang} kind={kind} refresh={refreshVoices} />}<button type="button" className="text-sm font-bold text-brand underline" aria-expanded={open} onClick={() => setOpen((x) => !x)}>{open ? t("l_close") : t("l_change")}</button></Row>
      {open && <div className="grid gap-2 pb-3 sm:grid-cols-2">{voices.map((x) => <span key={x.id} className="flex items-center gap-2"><button type="button" aria-pressed={voice === x.id} onClick={() => { setVoice(x.id); setOpen(false); }} className={`flex-1 rounded-xl border px-3 py-2 text-left font-bold ${voice === x.id ? "border-brand bg-brand/15 text-brand" : "border-line"}`}>{x.sex === "m" ? "👨" : "👩"} {x.name}</button><VoicePlay voice={x} lang={lang} kind={kind} refresh={refreshVoices} /></span>)}</div>}
      <Row label={t("l_logo")}>{logo && !noLogo ? <img src={logo} alt="" className="h-9 max-w-[120px] rounded bg-white/10 object-contain" /> : <span className="text-muted">{t("l_none")}</span>}
        <label className="cursor-pointer text-sm font-bold text-brand underline">{logo ? t("l_change") : t("l_add")}<input type="file" accept="image/*" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) onLogo(f); }} /></label>
        {logo && <button type="button" className="text-sm font-bold text-muted underline" onClick={() => onLogo(null)}>{noLogo ? "↩" : "✕"}</button>}</Row>
    </div>
  );
}

function Lost({ lost, near, found, lang, onPlace, onNoPlace }) {
  return lost.length ? <div className="mb-5"><LostPlaces lost={lost} near={near} found={found} lang={lang} onFix={onPlace} onSkip={onNoPlace} /></div> : null;
}

function Look(p) {
  const { t, firsts, scenes, trial, noFree, whole, price, priceError, onPay, paying, owner, chose, extra, onBack, mark, included } = p;
  const [see, setSee] = useState(false);
  const list = firsts.length ? firsts : scenes.slice(0, 3);
  const go = owner || (price && (!price.payments || price.to_pay <= 0)) ? t("p_go") : t("p_pay", { usd: price ? money(price.to_pay) : "…" });
  return (
    <>
      <h1 className="text-3xl font-bold">{t("l_title")}</h1>
      <p className="mt-2 text-lg text-muted">{noFree === "today" ? t("l_today") : noFree ? t("l_nofree") : t("l_three", { n: whole })}</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {list.map((x) => (
          <figure key={x.n} className="min-w-0 overflow-hidden rounded-2xl border border-line bg-panel">
            <div className="relative aspect-video bg-soft">
              {x.url ? <button type="button" className="block h-full w-full" onClick={() => p.onOpen(x.n)}><img src={x.url} alt={`${x.n}`} className="h-full w-full object-cover" /></button> : <span className="flex h-full items-center justify-center text-4xl">🎬</span>}
              {x.url && trial && mark && <span aria-hidden="true" className="pointer-events-none absolute inset-0 flex items-center justify-center font-display text-3xl font-bold text-white/60 [text-shadow:0_1px_6px_rgb(0_0_0/0.8)]">HehuLab</span>}
            </div>
            <figcaption className="line-clamp-3 px-3 py-2 font-geez text-sm">{x.text}</figcaption>
          </figure>))}
      </div>
      <div className="mt-6"><Lost {...p} /></div>
      <div className="grid gap-5 lg:grid-cols-[1.2fr_1fr]">
        <div className="min-w-0"><Settings {...p} />
          <div className="mt-3 rounded-2xl border border-line bg-panel px-4 py-3"><p className="text-muted">{t("l_we")}</p><p data-flow-chose className="mt-1 text-lg font-bold">{chose(t)}</p>
            <button type="button" data-flow-see className="mt-1 text-sm font-bold text-brand underline" aria-expanded={see} onClick={() => setSee((v) => !v)}>{see ? t("l_close") : t("l_see")}</button></div>
        </div>
        <div className="min-w-0 rounded-2xl border-2 border-brand bg-brand/10 p-5">
          <p className="text-muted">{t("p_price")}</p>
          {price ? <p data-flow-price className="font-display text-5xl font-bold">{owner ? "$0" : money(price.price_usd)}</p> : <p className="py-2 text-lg font-bold">{priceError ? `⚠️ ${priceError}` : t("p_wait")}</p>}
          {owner && price && <p className="text-sm font-bold text-muted">👑 our cost {money(price.cost_own_usd || price.cost_usd || 0)} · customers pay {money(price.price_usd)}</p>}
          {!owner && price?.credit_used > 0 && <p className="mt-1 font-bold">⭐ {t("p_credit", { usd: money(price.credit_used) })}</p>}
          <button type="button" data-flow-pay className="btn-brand mt-4 w-full rounded-2xl py-4 text-lg" disabled={!price || paying} onClick={onPay}>{paying ? "⏳ …" : go}</button>
          {!owner && <ul className="mt-4 grid gap-1.5 text-sm"><li>✓ {t("p_safe1", { n: included })}</li><li>✓ {t("p_safe2")}</li><li>✓ {t("p_safe3")}</li></ul>}
        </div>
      </div>
      {see && <div className="mt-5 grid min-w-0 grid-cols-1 gap-4">{extra}</div>}
      <button type="button" className="mt-6 text-sm font-bold text-muted underline" onClick={onBack}>← {t("l_back")}</button>
    </>
  );
}

function All(p) {
  const { t, scenes, ready, total, minutes, changes, included, paid, canMake, onMake, making, more, onOpen, onStop, chat, extra, chose, owner, cost, makeMin } = p;
  const [see, setSee] = useState(false), [all, setAll] = useState(false), [wrong, setWrong] = useState(false);
  const show = all || scenes.length <= 24 ? scenes : scenes.slice(0, 24);
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3"><h1 className="text-3xl font-bold">{t("a_title")}</h1>{paid && <span className="rounded-full bg-good px-3 py-1 text-sm font-extrabold text-white">✓ {t("a_paid")}</span>}</div>
      <p className="mt-2 text-lg text-muted">{t("a_text")}</p>
      {ready < total && <div role="status" data-flow-drawing className="mt-4"><p className="font-bold">{t("a_draw", { a: ready, b: total })} · {t("a_left", { n: minutes })}</p><div className="mt-2 h-3 overflow-hidden rounded-full bg-line"><div className="h-full rounded-full bg-brand transition-all" style={{ width: `${Math.max(3, (100 * ready) / Math.max(1, total))}%` }} /></div></div>}
      <div className="mt-4"><Lost {...p} /></div>
      <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {show.map((x) => (
          <button key={x.n} type="button" data-flow-pic={x.n} disabled={!x.url} onClick={() => onOpen(x.n)} aria-label={`${x.n}`} className="group min-w-0 overflow-hidden rounded-2xl border border-line bg-panel text-left hover:border-brand">
            <span className="relative block aspect-video bg-soft">{x.url && <img src={x.url} alt="" loading="lazy" className="h-full w-full object-cover" />}{x.busy && <PictureLoading words="" />}
              <span className="absolute left-2 top-2 rounded bg-black/70 px-1.5 text-xs font-bold text-white">{x.n}{x.is3d ? " · 3D" : x.moves ? " · ▶" : ""}</span>{x.url && !x.busy && <span className="absolute bottom-2 right-2 rounded-lg bg-black/70 px-2 py-0.5 text-xs font-bold text-white">✏️ {t("l_change")}</span>}</span>
            <span className="line-clamp-2 px-3 py-2 font-geez text-sm">{x.text}</span></button>))}
      </div>
      {show.length < scenes.length && <button type="button" className="btn-line mt-3 py-2" onClick={() => setAll(true)}>+ {scenes.length - show.length}</button>}
      {paid && <p className="mt-3 text-sm font-bold text-muted">{t("a_changes", { a: Math.min(changes, included), b: included })}</p>}
      <div className="mt-4"><button type="button" data-flow-wrong className="btn-line py-2 text-base" aria-expanded={wrong} onClick={() => setWrong((v) => !v)}>💬 {t("a_wrong")}</button>{wrong && <div className="mt-3"><EditChat {...chat} /></div>}</div>
      <div className="mt-5 grid gap-3 lg:grid-cols-2"><Settings {...p} />
        <div className="rounded-2xl border border-line bg-panel px-4 py-3"><p className="text-muted">{t("l_we")}</p><p className="mt-1 text-lg font-bold">{chose(t)}</p><button type="button" className="mt-1 text-sm font-bold text-brand underline" aria-expanded={see} onClick={() => setSee((v) => !v)}>{see ? t("l_close") : t("l_see")}</button></div></div>
      {see && <div className="mt-4 grid min-w-0 grid-cols-1 gap-4">{extra}</div>}
      <div className="sticky bottom-3 z-20 mt-6 rounded-2xl border-2 border-brand bg-panel p-4 shadow-2xl">
        <div className="flex flex-wrap items-center gap-4">
          <button type="button" data-flow-make className="btn-brand w-full rounded-2xl px-8 py-4 text-xl sm:w-auto" disabled={!canMake || making} onClick={onMake}>{making ? "⏳ …" : `🎬 ${t("a_go")}`}</button>
          <p className="min-w-0 flex-1 text-sm font-bold text-muted">{!canMake ? t("a_wait") : t("a_time", { n: clock(makeMin, (k, v) => v.n) })}{more > 0 && !owner ? <b className="block text-base text-ink">+ {t("a_more", { usd: money(more) })}</b> : null}{owner && <span className="block">👑 our cost {money(cost)}, you pay $0</span>}</p>
        </div>
      </div>
      {paid && onStop && <button type="button" data-flow-stop className="mt-6 text-sm font-bold text-muted underline" onClick={() => { if (window.confirm(t("a_stop_ask"))) onStop(); }}>{t("a_stop")}</button>}
    </>
  );
}
