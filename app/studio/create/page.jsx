"use client";

import ChangeWords, { changeWord } from "../../../components/ChangeWords";
import EasyFlow from "../../../components/EasyFlow"; // 🍰 Dec 31: the Easy screens
import { LostPlaces } from "../../../components/PlaceMap";
import { uiLang, say as words } from "../../../components/words";
import EditChat from "../../../components/EditChat"; // 💬 Dec 30: the chatbot inside an edit
import { cutSentences, matchSentences } from "../../../components/sentences";
import { readBig, bigScenes, sayIn, noNumber, withWord, numberScenes, scenesWithNumbers } from "../../../components/bigGraphic";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { MusicParts, PlayButton, TrackSelect, MyMusicContext } from "../../../components/MusicChooser";
import MakingCard from "../../../components/MakingCard";
import VoicePlay, { samplesOf } from "../../../components/VoicePlay";
import SamplePictures from "../../../components/SamplePictures";
import AdMaker from "../../../components/AdMaker";
import MapSteps from "../../../components/MapSteps";
import HehuChat, { CHAT_LANGS } from "../../../components/HehuChat";
import { FreeClipOffer, FreeClipBox, searchClips, copyClip } from "../../../components/FreeClips";
import EndClips from "../../../components/EndClips";
import PictureViewer from "../../../components/PictureViewer";
import { PictureLoading } from "../../../components/PictureFix";
import StudioShowcase, { PICKS } from "../../../components/StudioShowcase";
import findLang from "../../../components/findLang";
import { ClockBox, clockIn, FIRST_SHOT, ShotOffers, findShots, shotsPay, shotsWait, wantsWhole, MotionGuide, MotionHelp, ShotBox, ThreeIntro, firstMap, ShotPicker, bestScene, makeShot, shotFilms, shotPoster, shotWords } from "../../../components/Shots3D"; // 🛠️ Dec 28
import SiteHeader from "../../../components/SiteHeader";
import StudioKeyBox from "../../../components/StudioKeyBox";
import { currentUser } from "../../../components/auth";
import { filmSeconds, shotsWork, guessFilm, skipPreview, prepayFilm, prepayStop, deviceId, teachPlace, shotKey, clockOf,
  editPaid, writeScript, similarScenes, picturePrice, clipPrice, pictureCost, clipCostUsd, uhdPrice, ytUhdPrice, cornerPrice, startPreview, askGuides, reportGuide, titleIdeas, translateLines, addGuides, getPreview, findPreview, retryPreview, approvePreview, askHehu, startGraphics, getGraphics, GFX_KINDS, GFX_THEMES, gfxSummary, startPicFix, getPicFix, startCheck, getCheck, pictureLinks, myPictureFixes, redrawPreview, setPreviewCard, AI_PICTURE_PRICE, OPENAI_PICTURE,
  SPEEDS,
  PRICES, MINIMUM, FAST_EXTRA, quote, readSeconds, money, minutesText, getBrand, setBrand, getKey, SIGNUP_OPEN, CARD_STATEMENT, signedIn, getMe, saveMyLook, loadPrices, promoApply, costPerMinute, startupCost, STING_SECONDS, presentersList, musicList, myMusicList, musicPlan, MUSIC_FOLDERS, voicesList, getDraftInfo, saveDraft, clearDraft, bringBackDraft, warmGpu, applyRememberedPromo, getJobForEdit, editChanges, EDIT_MINIMUM, YT_4K_EXTRA,
  profitOf, cardFee, signed, tooLong, uploadOwnClip,
  studioConfig, uploadPicture, createJob, waitForJob, libraryList, LIBRARY_GROUPS, creditPart, PLANS, PLAN_OFF,
} from "../../../components/studioApi";

// 🎬 HehuLab Studio — guided creation for people who have never edited a video (Fik, Dec 7).
// One question per screen, no timeline: the video is a list of scene cards with simple buttons.
// Screens: 1 What · 2 Your idea · 3 Your look · 4 Pictures · 5 Check the plan · 6 Make it · 7 Publish.
// The price and the ready time sit at the bottom of every screen.

// 🎼 the AI music styles (same list as the server's AI_GENRES)
const AI_GENRES = [["calm", "😌 Calm"], ["jazz", "🎷 Jazz"], ["country", "🤠 Country"], ["slowrock", "🎸 Slow rock"], ["pop", "🎤 Pop"],
  ["afrobeat", "🥁 Afrobeat"], ["reggae", "🌴 Reggae"], ["hiphop", "🎧 Hip hop (lo-fi)"], ["classical", "🎻 Classical"],
  ["cinematic", "🎬 Film score"], ["eritrean", "🪕 Eritrean (krar, kebero)"], ["kids", "🧸 Kids cartoon"],
  ["biblical", "📜 Biblical / Middle Eastern"], ["ethiopian", "🇪🇹 Ethiopian"], ["waltz", "💃 Waltz"], ["piano", "🎹 Calm piano"]]; // + Dec 18
const DATE_KINDS = ["movie", "series", "anim", "docu"]; // 📅 Dec 18: date + place caption at the top left
const POINT_KINDS = ["docu", "news", "ad"]; // 📝 points that pop up at the side

// ✍️ Dec 14 (Fik: "every service takes me to the same title and box"): the idea step now says which service
// you are making, with its own help, placeholders and example — same one maker (rule 11), its own words.
// 💡 tap-to-try ideas for the AI writer, per kind (Fik's audience: Eritrean / East African creators)
const CHIPS = {
  news: ["Today's weather and a new school opening in Keren", "A community coffee fundraiser this weekend", "Sports: our local team wins the final"],
  ad: ["My restaurant's new injera combo, 10% off this week", "A barber shop opening in our neighborhood", "Mesob Store: send groceries to family back home"],
  docu: ["The Eritrean coffee ceremony, step by step", "Asmara's art deco buildings", "How injera is made, from teff to table"],
  movie: ["A shepherd boy finds a lost camel and brings it home", "A grandmother's wise advice saves the harvest", "Two friends start a small shop together"],
  anim: ["A clever goat outsmarts a hyena", "Counting to ten with Kokob the star", "A little donkey learns to share"],
};

const EXAMPLE = `ቡና ኣብ ባህልና ዓቢ ቦታ ኣለዎ። ኣደታትና ብጀበና ቡና የፍልሑ።

ቅድሚ ቡና ምፍላሕ፡ ጥረ ቡና ይሕጸብን ይቁላዕን። ጨና ቡና ንብዘሎ ገዛ ይመልኦ።

ቡና ሰለስተ ግዜ ይፈልሕ፡ ኣቦል፡ ቶና፡ በረኸት። ኩሉ ሰብ ብሓባር ተኣኪቡ ይዛረብ።`;
const EXAMPLE_EN = `Coffee has a big place in our culture. Our mothers make it in a clay pot, the jebena.

Before it is made, the green coffee is washed and roasted. Its smell fills the whole house.

The coffee is served three times: awel, tona and bereka. Everyone sits together and talks.`;

const IDEA = {
  news: { head: "📰 Daily news — write your news", help: "Pick how many news you have today, then write each one in its own box. Each news gets its own pictures and headline.",
    title: "Bulletin name, e.g. Today's news", ph: "Today in Asmara…",
    ex: ["Today's news", "Good weather is expected in Asmara today.\n\nA new school has opened in Keren."],
    ti: ["ዜና ሎሚ · Today's news", "ሎሚ ኣብ ኣስመራ ጽቡቕ ኣየር ይጽበ።\n\nሓድሽ ቤት ትምህርቲ ኣብ ከረን ተኸፊቱ።"] },
  ad: { head: "📣 Ad — what are you selling?", help: "Your shop or event, the offer, and how to reach you. Short and clear: 2–4 lines.",
    title: "Shop or event name", ph: "A new restaurant in your city!…",
    ex: ["Mesob Restaurant · ad", "A new restaurant in your city! Tasty zigni with injera.\n\nA discount this weekend. Come and see us!"],
    ti: ["Mesob Restaurant · ad", "ሓድሽ ቤት ብልዒ ኣብ ከተማኹም! ጥዑም ዝግኒ ምስ እንጀራ።\n\nሎሚ ቀዳመ ሰንበት ቅናሽ ኣሎ። ተራኸቡና!"] },
  docu: { head: "🎞️ Documentary — your topic, chapter by chapter", help: "Tell it calmly. An empty line starts a new chapter, and each chapter gets its own pictures.",
    title: "Film title, e.g. The coffee ceremony", ph: "Coffee has a big place in our culture…", ex: ["The coffee ceremony", EXAMPLE_EN], ti: ["ቡና · The coffee ceremony", EXAMPLE] },
  movie: { head: "🎬 Short movie — tell your story", help: "Scene by scene: an empty line starts a new scene. Who is in it, where, what happens.",
    title: "Movie title", ph: "Once upon a time…",
    ex: ["Senait and the donkey", "Once upon a time, in a small village, there was a girl named Senait.\n\nOne day her donkey was lost, and she went up the hill to look for it."],
    ti: ["ሰናይትን ኣድጋን", "ሓደ ግዜ ኣብ ሓንቲ ንእሽቶ ዓዲ ሰናይት እትበሃል ጓል ነበረት።\n\nሓደ መዓልቲ ኣድጋ ጠፊኡ፡ ኣብ ጎቦ ክትደልዮ ከደት።"] },
  anim: { head: "🎨 Animation — your cartoon", help: "Every scene moves like a cartoon. An empty line starts a new scene. Use cartoon-style pictures.",
    title: "Cartoon title", ph: "A clever goat…",
    ex: ["The clever goat", "A clever goat met a hyena.\n\nShe used her wisdom and came home safely."],
    lesson_en: ["Counting to three", "Let's count together!\n\nOne, two, three!"],
    ti: ["ጥበበኛ ጤል", "ሓንቲ ጥበበኛ ጤል ምስ ዝብኢ ተራኸበት።\n\nብጥበባ ናብ ገዛኣ ብደሓን ተመልሰት።"],
    lesson: ["ሀ ሁ ሂ · Letters", "ሀ ሁ ሂ ሃ ሄ ህ ሆ።\n\nሓደ፡ ክልተ፡ ሰለስተ፡ ንቑጸር!"] },
  voice: { head: "🎙️ Voice only — what should we read?", help: "Type or paste the words our AI voice should read. You get an MP3 file.",
    title: "Name of the file", ph: "Hello and welcome…", ex: ["Greeting", "Hello and welcome. Have a wonderful day."], ti: ["ሰላምታ · Greeting", "ሰላም፡ እንቋዕ ብደሓን መጻእኩም። ሰናይ መዓልቲ ይግበረልኩም።"] },
};

const KINDS = [
  { id: "news", title: "Daily news", text: "Your news stories as a video with your logo.", example: "Today's 3 top stories" },
  { id: "movie", title: "A story", text: "A short tale told scene by scene, with subtitles.", example: "A bedtime story, a legend" },
  { id: "ad", title: "An ad for my shop", text: "15–60 seconds that make people come in.", example: "A restaurant's new menu" },
  { id: "docu", title: "A documentary", text: "A place, a tradition or a person, in chapters.", example: "The coffee ceremony" },
  { id: "anim", sub: "story", title: "Animation · cartoon story", text: "Cartoon pictures that move in every scene, a lively voice and happy music.", example: "The clever goat and the hyena" },
  { id: "anim", sub: "lesson", title: "Animation · kids lesson", text: "A cartoon that teaches: letters, numbers, colors, good manners.", example: "Counting to 10 with Kokob" },
  { id: "voice", title: "Voice only", text: "Type the words, get an MP3 in our AI voice.", example: "A voice-over for your own video" },
];

const LANGS = [ // 🌍 Dec 22 (Fik): English first (default), then Tigrinya, Somali, Amharic, Swahili
  { id: "en", name: "English", ready: true }, // Dec 15: our model's English (from its base); first test with voice_try
  { id: "ti", name: "Tigrinya · ትግርኛ", ready: true },
  { id: "so", name: "Somali · Soomaali", ready: true }, // 🌍 Dec 13: our voice model learned it (free CC BY data); Dec 15: ~83%, live
  { id: "am", name: "Amharic · አማርኛ", ready: true },
  { id: "sw", name: "Swahili · Kiswahili", ready: true },
];

// 👩 Dec 21 (Fik): Hana, Zuri, Ayana. The customer picks the girl; the kind of video picks the style (news → news
// reading, ads + animation → lively, documentary / movie / series / story → storytelling). No style box.
const VOICES = [
  { id: "hana", sex: "f", name: "Hana", note: "Warm and clear — the style follows your video (news, story, ad)" },
  { id: "zuri", sex: "f", name: "Zuri", note: "Deep and strong — the style follows your video (news, story, ad)" },
  { id: "ayana", sex: "f", name: "Ayana", note: "Soft and light — the style follows your video (news, story, ad)" },
  // 👨 Dec 23 (Fik): three men, Tigrinya only for now
  { id: "liban", sex: "m", name: "Liban", note: "A man's voice — Tigrinya", langs: ["ti"] },
  { id: "dawit", sex: "m", name: "Dawit", note: "A man's voice — Tigrinya", langs: ["ti"] },
  { id: "omari", sex: "m", name: "Omari", note: "A man's voice, very clear — Tigrinya", langs: ["ti"] },
  // more voices (and the owner's new ones to test) come from the server: Owner page → 🎙️ Voices
];

const OLD_VOICES = ["studio_same", "studio_lower", "studio_higher", "studiolively_same", "studiolively_lower", "studiolively_higher", "news_blend"];
const newVoice = (v) => (!v || OLD_VOICES.includes(v) ? "hana" : v); // a saved look with an old voice → Hana (edits keep the video's own voice)


const STEPS = ["What", "Your idea", "Your look", "Pictures", "Check the plan", "Make it", "Publish"];
// 🍰 Dec 15 (Fik: "a piece of cake"): the 7 steps live inside 3 screens — 💡 Idea · 🎬 Storyboard · ✨ Make
const SCREENS = ["💡 Idea", "🎬 Storyboard", "✨ Make"];
const screenOf = (step) => (step <= 1 ? 0 : step <= 4 ? 1 : 2);

// ✏️ change one scene with plain words ("make it funnier", "shorter", "show a market instead")
function SceneAsk({ scene, lang, kind, onChange, subsOn }) {
  const [ask, setAsk] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [open, setOpen] = useState(false); // 🧁 Dec 18: one box per scene — this one opens only when asked
  async function go() {
    setBusy(true); setErr("");
    try {
      const r = await writeScript({ mode: "scene", text: scene.text, draw: scene.draw || "", instruction: ask, lang, kind });
      onChange({ text: r.text, ...(scene.pic === null ? { draw: r.draw } : {}), ...(subsOn && r.sub ? { sub: r.sub } : {}) });
      setAsk("");
    } catch (e) { setErr(e.message); }
    setBusy(false);
  }
  if (!open) {
    return <button type="button" className="mr-4 mt-2 text-sm font-extrabold text-muted hover:text-brand" onClick={() => setOpen(true)}>🗣️ Change what the voice says</button>;
  }
  return (
    <div className="mt-2">
      <div className="flex gap-2">
        <input className="input flex-1 py-2 text-sm" autoFocus maxLength={300} value={ask} onChange={(e) => setAsk(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask.trim() && !busy && go()}
          placeholder="🗣️ How should the voice say it? e.g. make it shorter · add that he was scared · simpler words" />
        <button type="button" className="btn-line px-3 py-2 text-sm" disabled={!ask.trim() || busy} onClick={go}>{busy ? "…" : "Change"}</button>
        <button type="button" className="px-2 text-sm font-bold text-muted" onClick={() => setOpen(false)}>✕</button>
      </div>
      {err && <p className="mt-1 text-xs font-bold text-accent">{err}</p>}
    </div>
  );
}

// 🏁 Dec 24 (Fik approved the new ending): the words a closing card starts with, in the video's language
const THANKS = { ti: "ስለ ዝተኸታተልኩምና ነመስግን", en: "Thank you for watching", am: "ስለተከታተሉን እናመሰግናለን", so: "Waad ku mahadsan tihiin daawashada", sw: "Asante kwa kutazama" };
const THE_END = { ti: "መወዳእታ · The End", en: "The End", am: "ተፈጸመ · The End", so: "Dhammaad · The End", sw: "Mwisho · The End" };
const MADE_WITH = "Made with HehuLab Studio · AI voices";
const SOURCES_WORD = { ti: "ምንጭታት፡", en: "Sources:", am: "ምንጮች፡", so: "Ilaha:", sw: "Vyanzo:" };
const endWords = (kind, lang) => (kind === "docu" ? { big: THANKS[lang] || THANKS.en, small: MADE_WITH }
  : { big: THE_END[lang] || THE_END.en, small: `${THANKS[lang] || THANKS.en} · ${MADE_WITH}` });
const AUTO_BIG = new Set([...Object.values(THANKS), ...Object.values(THE_END)]);
const AUTO_SMALL = new Set([MADE_WITH, ...Object.values(THANKS).map((t) => `${t} · ${MADE_WITH}`)]);

// a folded box (open on click) — keeps screen 2 calm: the storyboard first, the rest one click away
// 🎬 Dec 17 (Fik): the film's Opening / Closing card on the storyboard — big words, a small line, a picture (upload one,
// or describe it and our AI draws it), how long, and on/off. Its music is the 🎬 Intro / 🏁 Outro folder song.
function BookendCard({ part, value, set, title, onRedraw, scenePics = [], kind, lang, channel, noDraw, seconds }) {
  const open = part === "opening";
  const [busy, setBusy] = useState(false);
  const pick = async (file) => {
    if (!file) return;
    setBusy(true);
    try { const pic = await fileToDataUrl(file); const key = await uploadPicture(pic); set((v) => ({ ...v, pic, key, fromPv: false, plain: false })); }
    catch { /* stays without a picture */ } finally { setBusy(false); }
  };
  const big = value.big || (open ? title : "");
  const auto = open ? scenePics[0] : scenePics[scenePics.length - 1]; // 🖼️ no picture of its own: the first / last scene's
  const back = value.plain ? null : value.pic || (!value.key && !value.draw ? auto?.url : null);
  return (
    <div className={`card grid gap-4 p-4 md:grid-cols-[300px_1fr] ${value.on ? "border-2 border-brand" : "opacity-60"}`}>
      <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-xl bg-[#0b1a33] text-center">
        {back && <img src={back} alt="" className={`absolute inset-0 h-full w-full object-cover ${open ? "brightness-[0.62]" : "blur-[2px] brightness-50"}`} />}
        <div className="relative px-3">
          <p className="text-2xl font-extrabold text-white drop-shadow">{big || (open ? "Your title" : "The End")}</p>
          <span className="mx-auto mt-2 block h-0.5 w-16 bg-sun" />
          {value.small && <p className="mt-2 text-xs text-white/90 drop-shadow">{value.small}</p>}
          {!open && value.sources && <p className="mt-1 text-[10px] text-white/80 drop-shadow">{value.sources}</p>}
          {channel && <p className="mt-1 text-xs font-bold text-sun drop-shadow">{channel}{open ? ` · ${new Date().getFullYear()}` : ""}</p>}
        </div>
        {!back && <span className="absolute bottom-1 right-2 text-[10px] text-white/70">{value.plain ? "plain dark blue" : value.key ? "📷 your picture" : value.draw ? "🎨 AI draws the picture" : "dark background"}</span>}
      </div>
      <div className="grid content-start gap-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-lg font-extrabold">{open ? "🎬 Opening" : "🏁 Closing"} <span className="text-sm font-bold text-muted">· plays the {open ? "🎬 Intro" : "🏁 Outro"} music · {seconds || value.seconds} s · no voice</span></p>
          <label className="flex items-center gap-2 text-sm font-bold"><input type="checkbox" checked={value.on} onChange={(e) => set((v) => ({ ...v, on: e.target.checked }))} /> Use it</label>
        </div>
        {value.on && (<>
          <input className="input" maxLength={80} value={value.big} placeholder={open ? `Big title (empty = your title${title ? ": " + title : ""})` : "Big words, e.g. The End"}
            onChange={(e) => set((v) => ({ ...v, big: e.target.value }))} />
          <textarea className="input" rows={2} maxLength={300} value={value.small}
            placeholder={open ? "Small line under it, e.g. Jeremiah 38" : "The lesson and credits, e.g. Trust in God. · Made with HehuLab Studio"}
            onChange={(e) => set((v) => ({ ...v, small: e.target.value }))} />
          {!open && kind === "docu" && ( // 📚 Dec 24: where the facts come from
            <input className="input text-sm" maxLength={300} value={value.sources || ""} placeholder={`${SOURCES_WORD[lang] || SOURCES_WORD.en} … (optional: where your facts come from)`}
              onBlur={() => { const t = (value.sources || "").trim(); if (t && !/^[^\s]{2,12}\s?[:፡]/.test(t)) set((v) => ({ ...v, sources: `${SOURCES_WORD[lang] || SOURCES_WORD.en} ${t}` })); }}
              onChange={(e) => set((v) => ({ ...v, sources: e.target.value }))} />
          )}
          <div className="flex flex-wrap items-center gap-2">
            <label className="btn-line cursor-pointer py-1.5 text-sm">{busy ? "Uploading…" : value.key ? "📷 Change picture" : "📷 Upload a picture"}
              <input type="file" accept="image/*" className="hidden" onChange={(e) => { pick(e.target.files[0]); e.target.value = ""; }} /></label>
            {value.key && <button className="btn-line py-1.5 text-sm" onClick={() => set((v) => ({ ...v, pic: null, key: null, fromPv: false, draw: "" }))}>Remove picture</button>}
            {onRedraw && <button className="btn-line py-1.5 text-sm" onClick={onRedraw}>🔄 Draw again</button>}
            {scenePics.some((x) => x.key) && ( // 🖼️ Dec 24: a picture of one of the scenes (free)
              <select className="input w-auto py-1.5 text-sm" value="" onChange={(e) => { const p = scenePics.find((x) => String(x.n) === e.target.value); if (p) set((v) => ({ ...v, pic: p.url, key: p.key, fromPv: false, plain: false })); }}>
                <option value="">🖼️ Use a scene's picture…</option>
                {scenePics.filter((x) => x.key).map((x) => <option key={x.n} value={x.n}>Scene {x.n}</option>)}
              </select>
            )}
            <button type="button" className={`btn-line py-1.5 text-sm ${value.plain ? "border-brand bg-soft" : ""}`}
              onClick={() => set((v) => (v.plain ? { ...v, plain: false } : { ...v, plain: true, pic: null, key: null, fromPv: false, draw: "" }))}>{value.plain ? "✓ " : ""}Plain dark blue</button>
            <select className="input w-auto py-1.5 text-sm" value={seconds || value.seconds} onChange={(e) => set((v) => ({ ...v, seconds: Number(e.target.value), secTouched: true }))}>
              {[3, 4, 5, 6, 8, 10].map((n) => <option key={n} value={n}>{n} seconds</option>)}
            </select>
          </div>
          {!value.key && !value.plain && !noDraw && (
            <input className="input text-sm" maxLength={300} value={value.draw}
              placeholder="…or describe the picture and our AI draws it, e.g. an old palace in Jerusalem at sunset"
              onChange={(e) => set((v) => ({ ...v, draw: e.target.value }))} />
          )}
        </>)}
      </div>
    </div>
  );
}

const FAST_READY = true; // 🚀 Dec 19: ON — AWS approved 4 GPU machines (Fast = first in line + its own machine + shorter 4K)

function Fold({ title, note, open = false, children }) {
  return (
    <details className="card mt-6 p-0" open={open}>
      <summary className="cursor-pointer list-none p-5 text-lg font-extrabold">
        {title} {note && <span className="ml-2 text-sm font-semibold text-muted">· {note}</span>} <span className="float-right text-muted">▾</span>
      </summary>
      <div className="border-t border-line p-5">{children}</div>
    </details>
  );
}

function fileToDataUrl(file) {
  return new Promise((ok, no) => {
    const r = new FileReader();
    r.onload = () => ok(r.result);
    r.onerror = no;
    r.readAsDataURL(file);
  });
}

// 📚 Dec 22 (Fik): a book → chapters. A line like "Chapter 3", "ምዕራፍ 3", "ክፍሊ 3", "# Title" starts a chapter;
// with no such lines the book is cut at paragraphs about every 12,000 letters (~8 minutes each).
const CHAPTER_LINE = /^\s*(#+\s*\S.*|(chapter|part|ምዕራፍ|ክፍሊ|ክፋል|ምዕ\.)\s*[\d\u1369-\u137c]+.*)$/i;
function splitChapters(text) {
  const lines = String(text || "").split(/\n/);
  const out = [];
  let cur = null;
  for (const ln of lines) {
    if (CHAPTER_LINE.test(ln) && ln.trim().length < 90) {
      if (cur && cur.text.trim()) out.push(cur);
      cur = { title: ln.replace(/^\s*#+\s*/, "").trim(), text: "" };
    } else {
      if (!cur) cur = { title: "", text: "" };
      cur.text += ln + "\n";
    }
  }
  if (cur && cur.text.trim()) out.push(cur);
  const big = [];
  for (const c of out) { // a chapter longer than ~40 minutes is cut in two (the server's limit per chapter)
    if (c.text.length <= 55000) { big.push(c); continue; }
    const paras = c.text.split(/\n\s*\n/);
    let part = "", k = 1;
    for (const p of paras) {
      if ((part + p).length > 12000 && part) { big.push({ title: `${c.title || "Part"} (${k++})`, text: part }); part = ""; }
      part += p + "\n\n";
    }
    if (part.trim()) big.push({ title: k > 1 ? `${c.title || "Part"} (${k})` : c.title, text: part });
  }
  if (big.length === 1 && big[0].text.length > 12000 && !big[0].title) { // no chapter lines: cut every ~12,000 letters
    const paras = big[0].text.split(/\n\s*\n/);
    const cut = [];
    let part = "";
    for (const p of paras) {
      if ((part + p).length > 12000 && part) { cut.push(part); part = ""; }
      part += p + "\n\n";
    }
    if (part.trim()) cut.push(part);
    return cut.map((t, i) => ({ title: `Part ${i + 1}`, text: t.trim() }));
  }
  return big.map((c, i) => ({ title: c.title || `Chapter ${i + 1}`, text: c.text.trim() }));
}

// 📚 the words of a Word file (.docx), read in the browser (a .docx is a zip; word/document.xml has the text)
async function readDocx(file) {
  const buf = new Uint8Array(await file.arrayBuffer());
  const dv = new DataView(buf.buffer);
  let eocd = -1;
  for (let i = buf.length - 22; i >= 0; i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error("This is not a Word file (.docx).");
  let p = dv.getUint32(eocd + 16, true);
  const n = dv.getUint16(eocd + 10, true);
  for (let k = 0; k < n; k++) {
    const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true);
    const nlen = dv.getUint16(p + 28, true), xlen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
    const local = dv.getUint32(p + 42, true);
    const name = new TextDecoder().decode(buf.slice(p + 46, p + 46 + nlen));
    p += 46 + nlen + xlen + clen;
    if (name !== "word/document.xml") continue;
    const start = local + 30 + dv.getUint16(local + 26, true) + dv.getUint16(local + 28, true);
    let data = buf.slice(start, start + csize);
    if (method === 8) data = new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
    const xml = new TextDecoder().decode(data);
    return xml.split(/<\/w:p>/).map((para) => (para.match(/<w:t[^>]*>[^<]*<\/w:t>/g) || []).map((t) => t.replace(/<[^>]+>/g, "")).join(""))
      .map((t) => t.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'"))
      .join("\n").replace(/\n{3,}/g, "\n\n").trim();
  }
  throw new Error("No text found in this Word file.");
}

// The idea text -> scenes: each paragraph is a scene; one long paragraph is cut every two sentences.
function splitScenes(text) {
  const paras = text.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean);
  const pieces = [];
  for (const p of paras.length > 1 ? paras : [text.trim()]) {
    const sentences = cutSentences(p); // (never inside ኣር. ኤስ. ኤፍ)
    if (paras.length > 1 || sentences.length <= 2) pieces.push(p);
    else for (let i = 0; i < sentences.length; i += 2) pieces.push(sentences.slice(i, i + 2).join(" "));
  }
  return pieces.filter(Boolean);
}

// Which scenes get real AI motion: about the share each kind uses (news 10%, documentary 30%, story 50%, ad all).
// A short headline for a news story: its first sentence if short, otherwise its first words (editable).
function autoHeadline(text) {
  const first = (cutSentences(text)[0] || "").replace(/[።?!፧.]$/, "").trim();
  if (first.length <= 45) return first;
  return first.split(/\s+/).slice(0, 5).join(" ") + "…";
}

// 🎥 Dec 18 (Fik): camera moves on a still picture — free, no AI video
// ⛪ Dec 19 (Fik): ready-made choices ("rules") — a customer can also save their own on the Make screen
const PRESETS = [
  { name: "⛪ Bible movie for church", kinds: ["movie"], look: "bible", subs: "both", quality: "4k", gfx: { theme: "ocean", colors: [], side: "right" } },
  { name: "🧒 Kids bedtime story", kinds: ["movie", "anim"], look: "book", subs: "spoken", quality: "hd", gfx: { theme: "bright", colors: [], side: "right" } },
  { name: "🎞️ History documentary", kinds: ["docu"], look: "photo", subs: "both", quality: "4k", gfx: { theme: "ocean", colors: [], side: "left" } },
  { name: "📰 TV news", kinds: ["news"], look: "photo", subs: "spoken", quality: "hd", gfx: { theme: "news", colors: [], side: "right" } },
  { name: "🛍️ Shop ad", kinds: ["ad"], look: "photo", subs: "spoken", quality: "hd", gfx: { theme: "bright", colors: [], side: "right" } },
  { name: "🎨 Cartoon ad", kinds: ["ad"], look: "cartoon", subs: "spoken", quality: "hd", gfx: { theme: "bright", colors: [], side: "right" } },
];
const MOVE_LABELS = { zoom_in: "🔍 Zoom in", zoom_out: "🔭 Zoom out", pan_left: "⬅️ Pan left", pan_right: "➡️ Pan right", birdseye: "🦅 Bird's-eye", still: "⏸️ Still" };
const MOVE_ORDER = Object.keys(MOVE_LABELS);
// 🤖 Dec 21 (Fik: "Extra was recommended for a quiet documentary"): the plan our AI recommends, from its action scores
function recTier(list) {
  const known = list.filter((s) => s.value);
  if (!known.length) return null;
  const action = known.filter((s) => s.value >= 4).length, gentle = known.filter((s) => s.value === 3).length;
  const share = (action + 0.5 * gentle) / known.length;
  const id = share < 0.08 ? "cheap" : share < 0.18 ? "more" : share < 0.38 ? "extra" : "best";
  const why = id === "cheap" ? "your story is calm (places, cities, talking) — slow camera moves are enough"
    : id === "more" ? `only ${action + gentle} scene${action + gentle > 1 ? "s" : ""} really move${action + gentle > 1 ? "" : "s"}`
    : id === "extra" ? `${action} scenes with action, ${gentle} with gentle movement` : "lots of action in your story";
  return { ...MOTION_TIERS.find((t) => t.id === id), why };
}
// 📰 Dec 21 (Fik): "How many news today?" — one box per news (behind it, still one text: an empty line = next news)
const NEWS_MAX = 15;
const splitNews = (t) => String(t || "").split(/\n\s*\n/).map((x) => x.trim()).filter(Boolean);
// 🆓 Dec 21 (Fik): no account yet = write and look; drawing, uploading or making asks for a free account first
const GUEST_KEY = "hehu-guest-draft";
const WORDS_KEY = "hehu-guest-words"; // 💬 what a visitor typed in the chat before signing up
const PART_SECONDS = 40 * 60; // 📏 Dec 22 (Fik): one video = up to 40 minutes; a longer story becomes Part 1, Part 2, …
const partOf = (t) => Number((String(t || "").match(/· Part (\d+)$/) || [])[1]) || 1;
const baseTitle = (t) => String(t || "").replace(/\s*· Part \d+$/, "");
// 🎭 the cast name of a video: its title without "· Part 2" / "Episode 3" (so every part and episode shares the characters)
const castOf = (t) => baseTitle(t).replace(/\s*[·:\-–]?\s*(episode|ep\.?|part|ክፋል|ክፍሊ)\s*[\d\u1369-\u137c]+\s*$/i, "").trim();
// 🎬 Dec 18 (Fik): 4 motion plans — which scenes get real AI video (the ones that gain most), the rest a camera move
const MOTION_TIERS = [
  { id: "cheap", icon: "💚", label: "Cheapest", pct: 0, note: "No AI video — every picture gets a slow camera move" },
  { id: "more", icon: "🙂", label: "More", pct: 10, note: "AI video on the 10% of scenes with the most action" },
  { id: "extra", icon: "⭐", label: "Extra", pct: 25, note: "AI video on a quarter of the scenes" },
  { id: "best", icon: "🏆", label: "Best", pct: 50, note: "AI video on half the scenes, the rest camera moves" },
];
const realPic = (s) => Boolean(s.pic === null ? /\/real-/.test(s.pv?.key || "") : s.real); // 🙋 Dec 23: a real leader's own photo — never AI video, never redrawn
// 🎞️ Dec 27 (Fik): a free real clip on a scene = its still picture (pv, a real-… key: never drawn, changed or AI video) + `footage`.
// clipWas = what the scene showed before, for "Remove the clip".
const SHOT_KINDS = ["docu", "news", "movie", "series"]; // 🛠️ 3D scenes: never cartoons
const FOOT_ASK_KINDS = ["docu", "news"]; // the Easy chat offers clips here; the Editor's button is in every kind but animation
const wholeSecs = (f) => (f?.whole ? { seconds: f.seconds } : {}); // 🗺️ Dec 30: the scene is as long as its 3D film
const withClip = (s, t) => ({ ...s, footage: { ...t.footage }, clipWas: s.footage ? s.clipWas || null : { pic: s.pic ?? null, pv: s.pv || null, real: Boolean(s.real), motion: Boolean(s.motion) }, pic: null, real: false, pv: { key: t.image, url: t.url }, motion: false, fixOpen: false, ...wholeSecs(t.footage) });
const noClip = (s) => ({ ...s, ...(s.footage?.whole ? { seconds: 5 } : {}), footage: null, clipWas: null, pic: s.clipWas?.pic ?? null, pv: s.clipWas?.pv || null, real: Boolean(s.clipWas?.real), motion: Boolean(s.clipWas?.motion) });
const plainReal = (s) => realPic(s) && !s.footage; // a leader's photo keeps its credit line; a clip has its own mark
// ✏️ Dec 23 (Fik: the sample check must be a piece of cake): the one-tap reasons to redraw a picture (Easy chat + Editor)
const FIX_REASONS = [["🙂 Wrong face", "the people's faces are wrong — they must look like the people of the story's real place"],
  ["🏞️ Wrong place", "the place is wrong — it must look like the real place in the story"],
  ["👕 Wrong clothes", "the clothes and uniforms are wrong — they must fit the story's real people and time"]];
function sceneValue(s) { // how much a scene gains from AI video (the AI's 1–5, or a guess from its mood)
  if (s.value) return s.value + (s.moment ? 1 : 0);
  return (s.moment ? 5 : 0) || { action: 4, suspense: 3, sad: 2, happy: 2 }[s.mood] || 1;
}
function tierFlags(list, pct, count = null) { // the pct% (or count) of scenes with a picture that gain most → AI video
  // 🎥 Dec 24 (Fik: "a close portrait is not good for AI video"): close-ups / portraits and real photos never move
  const close = (s) => s.shot === "close" || /\b(close-?up|portrait|headshot|head and shoulders)\b/i.test(s.pv?.draw || s.draw || "");
  const ok = list.map((s, i) => ({ i, v: sceneValue(s), can: !realPic(s) && !close(s) && Boolean(s.pic !== null || s.pv?.key || (s.draw || "").trim() || (s.prompt || "").trim()) }));
  const want = count !== null ? count : Math.round((list.length * pct) / 100);
  const pick = new Set(ok.filter((x) => x.can).sort((a, b) => b.v - a.v || a.i - b.i).slice(0, want).map((x) => x.i));
  return list.map((_, i) => pick.has(i));
}

function motionPlan(n, kind) {
  const share = PRICES[kind]?.videoShare ?? 0;
  const want = Math.max(share > 0 ? 1 : 0, Math.round(n * share));
  return Array.from({ length: n }, (_, i) => (want >= n ? true : i % Math.max(1, Math.round(n / Math.max(1, want))) === 0 && want > 0));
}

function PriceBar({ q, kind, step, onNext, nextLabel, nextDisabled, owner, onBack, creditUsed = 0 }) {
  return (
    <div className="fixed inset-x-0 bottom-0 z-30 border-t-2 border-line bg-white shadow-2xl">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
        <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1">
          <span className="text-sm text-muted">{kind ? `${PRICES[kind].icon} ${PRICES[kind].label}` : "Pick what to make"}</span>
          {kind && (
            <>
              <span className="font-display text-2xl font-bold">{owner ? `👑 ${money(q.cost)}` : money(q.price)}</span>
              {owner && <span className="text-sm font-bold text-muted">our cost{q.oregon ? " in Oregon" : ""} · you pay $0 · a customer pays {money(q.price)} · your profit {signed(profitOf(q.price, q.cost))}</span>}
              {!owner && q.discountPct > 0 && <span className="text-sm font-bold text-good">🎁 {q.discountPct}% off</span>}
              {!owner && q.promo && <span className="text-sm font-bold text-good">🎁 {q.promo}</span>}
              {!owner && creditUsed > 0 && <span className="text-sm font-bold text-good">⭐ − {money(creditUsed)} of your credit = you pay {money(q.price - creditUsed)}</span>}
              <span className="text-sm text-muted">
                {minutesText(q.edit ? q.seconds : filmSeconds(q, kind))}{q.pictures ? ` · 🎨 ${q.pictures} AI picture${q.pictures > 1 ? "s" : ""}` : ""} · ready in about {q.readyMinutes} min{q.minimumApplied ? (q.edit ? ` · an edit is at least ${money(1)}` : ` · minimum order ${money(MINIMUM)}`) : ""}
              </span>
            </>
          )}
        </div>
        <div className="flex items-center gap-3">
          {onBack && <button className="btn-line px-5" onClick={onBack}>← Back</button>}
          {onNext && (
            <button className="btn-brand px-8" onClick={onNext} disabled={nextDisabled}>
              {nextLabel || "Next →"}
            </button>
          )}
        </div>
      </div>
      <div className="h-1 bg-soft">
        <div className="h-full bg-brand transition-all" style={{ width: `${((step + 1) / STEPS.length) * 100}%` }} />
      </div>
    </div>
  );
}

export default function StudioCreate() {
  const [step, setStep] = useState(0);
  const [kind, setKind] = useState(null);
  const [animType, setAnimType] = useState("story"); // 🎨 animation: "story" or "lesson"
  const [lang, setLang] = useState("en"); // 🌍 Dec 22 (Fik): English is the default
  // ✍️ the AI writer: an idea in any language → the script in `lang`, plus a picture description per scene
  const [idea, setIdea] = useState("");
  const [ideaMin, setIdeaMin] = useState(1);
  // 💬 Dec 15 (Fik): talk with the AI writer like Claude — it suggests, asks, then gives the final script
  const [chatOpen, setChatOpen] = useState(false);
  const [chat, setChat] = useState([]); // [{role: "user"|"assistant", content, script?}]
  const [chatInput, setChatInput] = useState("");
  const [chatBusy, setChatBusy] = useState(false);
  const [chatSeries, setChatSeries] = useState(false);
  const chatEnd = useRef(null);
  useEffect(() => { chatEnd.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [chat, chatBusy]);
  const useScript = (sc) => {
    setText(sc.scenes.map((x) => x.text).join("\n\n"));
    setDraws(sc.scenes.map((x) => x.draw || ""));
    if (sc.title) setTitle(sc.title);
  };
  const sendChat = async (words) => {
    const msg = (words ?? chatInput).trim();
    if (!msg || chatBusy) return;
    const next = [...chat, { role: "user", content: msg }];
    setChat(next); setChatInput(""); setChatBusy(true); setWriteErr("");
    try {
      const r = await writeScript({ mode: "chat", lang, minutes: ideaMin, series: chatSeries,
        kind: kind === "anim" && animType === "lesson" ? "anim" : kind,
        messages: next.map((m) => ({ role: m.role, content: m.script ? `${m.content}\n[script: ${m.script.title}]\n${m.script.scenes.map((x) => x.text).join("\n")}` : m.content })) });
      setChat([...next, { role: "assistant", content: r.reply, script: r.script }]);
    } catch (e) {
      setChat([...next, { role: "assistant", content: "⚠️ " + e.message, failed: true }]);
    }
    setChatBusy(false);
  };
  const [writing, setWriting] = useState(false);
  const [writeErr, setWriteErr] = useState("");
  const [draws, setDraws] = useState([]); // AI picture descriptions, one per paragraph of `text`
  const [title, setTitle] = useState("");
  const [bookOn, setBookOn] = useState(false); // 📚 Dec 22: Voice only → "Book → audio" (chapters)
  const [bookRights, setBookRights] = useState(false);
  const [bookErr, setBookErr] = useState("");
  const [nextPart, setNextPart] = useState(null);
  const [noSplit, setNoSplit] = useState(false); // ✂️ Dec 22: "Keep my long scenes" (no automatic splitting)
  const [splitCount, setSplitCount] = useState(0); // 📏 Dec 22: the rest of a story longer than 40 minutes {text, draws, sub, from}
  const [text, setText] = useState("");
  const [brand, setBrandState] = useState({ name: "", logo: null, voice: "hana", save: true,
    intro: "", outro: "", use_intro: false, use_outro: false, use_sting: true,
    presenter: "", presenter_mode: "ends", music: "auto", music_volume: "low" }); // 🎬 saved intro/outro (logo card or the presenter) + spoken words
  const [savedBrand, setSavedBrand] = useState(null);
  const [pics, setPics] = useState([]);
  const [libKeys, setLibKeys] = useState({}); // picture URL -> library key (already uploaded, no need to upload again)
  const [lib, setLib] = useState(null); // the library picker: {items, group, error}
  const [scenes, setScenes] = useState([]);
  const [planFor, setPlanFor] = useState("");
  const [delivery, setDelivery] = useState("standard");
  const deliveryRef = useRef(delivery); // (the GPU warm-up asks it every 3 minutes)
  deliveryRef.current = delivery;
  const [quality, setQuality] = useState("hd"); // 📺 "hd" (1280x720) or "4k" (3840x2160)
  // 🔤 Dec 15 (Fik): subtitles in the spoken language, in English, or both (English lines pasted one per scene)
  const [subs, setSubs] = useState("spoken");
  const [subText, setSubText] = useState("");
  const [drawText, setDrawText] = useState(""); // 🎨 Dec 15: picture descriptions pasted once, one per scene
  const [thumbText, setThumbText] = useState(""); // 🖼️ Dec 25: the words on the thumbnails (empty = our AI shortens a long title)
  const [uprightCopy, setUprightCopy] = useState(false); // 📱 Dec 25: the whole film upright, for TikTok and Facebook (free)
  const [ytCopy, setYtCopy] = useState(false); // 📺 optional YouTube copy without burned-in subtitles
  const [logoSaid, setLogoSaid] = useState(false); // 🏷️ Dec 26 (Fik): the chat shows no logo until the customer said yes to it
  const [noLogo, setNoLogo] = useState(false); // 🚫 Dec 17 (Fik): this video without the logo (the saved logo stays for next time)
  // 🎨 Dec 17: the picture style for every AI picture of this video (empty = the kind's own: cartoon for Animation)
  const [picLook, setPicLook] = useState(""); // (draft field "picLook" — "look" in a draft is the brand/Your look)
  const pvRestoring = useRef(false);
  const [pvSets, setPvSets] = useState([]); // 🔄 Dec 18: every picture set of this video [{id, drawn}] — every drawn picture is paid
  const [drawAllAsk, setDrawAllAsk] = useState(false);
  // ⚡ Dec 19 (Fik): Easy mode (default) shows only what most people need; 🎛️ Editor mode shows every button (nothing removed)
  const [uiMode, setUiModeState] = useState("easy");
  useEffect(() => { try { const m = localStorage.getItem("hehu-ui-mode"); if (m === "editor" || m === "easy") setUiModeState(m); } catch (e) { /* fine */ } }, []);
  const setUiMode = (m) => { setUiModeState(m); try { localStorage.setItem("hehu-ui-mode", m); } catch (e) { /* fine */ } };
  const editor = uiMode === "editor";
  // 🍰 Dec 31 (Fik: "easy mode should be easy mode"): Easy = three screens (components/EasyFlow.jsx). The chat with all its questions is still there: easyChat
  const [easyChat, setEasyChatState] = useState(false);
  useEffect(() => { try { setEasyChatState(localStorage.getItem("hehu-easy-chat") === "1"); } catch (e) { /* fine */ } }, []);
  const setEasyChat = (v) => { setEasyChatState(v); try { localStorage.setItem("hehu-easy-chat", v ? "1" : "0"); } catch (e) { /* fine */ } };
  const FLOW0 = { run: "", want: null, ask: null, error: "", notice: "", wrote: false, wait3d: false, auto: false, waitPay: "" };
  const [flow, setFlowState] = useState(FLOW0);
  const flowTurn = useRef(0); // a newer start makes an older one stop
  const setFlow = (p) => setFlowState((f) => ({ ...f, ...p }));
  const [flowPrice, setFlowPrice] = useState(null), [flowPriceErr, setFlowPriceErr] = useState(""), [flowPaying, setFlowPaying] = useState(false);
  const [threeSceneAt, setThreeSceneAt] = useState(null);
  const [lostPlaces, setLostPlaces] = useState([]); // 🗺️ places of the story that no map knows [{n, name}]
  const addLost = (l) => l?.length && setLostPlaces((o) => [...o, ...l.filter((x) => !o.some((y) => y.name === x.name))].slice(0, 12));
  // ✏️ Dec 29 (Fik: "under edit the Easy mode is the same as Editor mode"): Easy edit = a short list of scenes, one opens at a time; the big cards wait under one button
  const [easyOpen, setEasyOpen] = useState(null); // the open scene
  const [easyMore, setEasyMore] = useState(false);
  // 💬 Dec 19 (Fik): ⚡ Easy mode = the chat with Hehu (draft fields "hehuChat" + "chatLang"); English first
  const [fewPics, setFewPicsState] = useState(false); // 💰 Dec 25 (Fik): fewer pictures = one picture stays for two scenes, the camera turns halfway
  const fewRef = useRef(false);
  const setFewPics = (v) => { fewRef.current = Boolean(v); setFewPicsState(Boolean(v)); };
  // 📷 Dec 25 (Fik, approved Dec 21): the customer's photos of each news story, our AI only draws where they say so
  const [boxPics, setBoxPics] = useState([]); // [news box] = its photos (the same links as in pics)
  const [newsMine, setNewsMineState] = useState(true); // 🖼️ only my photos (true) · 🎨 our AI draws the missing ones (false)
  const newsMineRef = useRef(true);
  const setNewsMine = (v) => { newsMineRef.current = Boolean(v); setNewsMineState(Boolean(v)); };
  const [aiMark, setAiMark] = useState(true); // 🤖 "AI illustration" on the AI pictures of a news video
  const [newsWarn, setNewsWarn] = useState(false);
  const [boxBusy, setBoxBusy] = useState(-1);
  const [simFix, setSimFix] = useState(null); // 🔁 after one fix: the other pictures that may have the same mistake {i, fix, about, rows, off}
  const [chatLang, setChatLang] = useState("en");
  const [voiceSaid, setVoiceSaid] = useState(false);
  const [musicBreaths, setMusicBreaths] = useState(true); // 🎵 Dec 24: music pauses after the title + between parts // 🪜 Dec 23: the step bar — the narrator was picked in the chat
  useEffect(() => { if (uiMode === "easy" && !kind && !text) setLang(chatLang); }, [uiMode]); // eslint-disable-line react-hooks/exhaustive-deps
  const [hehuChat, setHehuChat] = useState([]);
  const [hehuReady, setHehuReady] = useState(false);
  const actRef = useRef(null);
  const kindRef = useRef(null);
  const motionWant = useRef(null); // 🎬 Dec 23: how many scenes the customer wants as AI video (null = our AI picks)
  const gfxRunning = useRef(null); // 📊 the graphics reading that is still going on {sig, r}
  const titleTips = useRef([]); // 📝 Dec 25: title ideas for the pasted story
  const titleRun = useRef(0);
  const askedRef = useRef({ motion: false, music: false, subs: false }); // the chat asked these already for this story // 🎞️ Dec 23: the kind Hehu just set (same reason as langRef)
  const gfxFound = useRef([]); // 📊 Dec 23: the graphics the chat found and showed as a preview
  const langRef = useRef(null); // 🔤 the language Hehu just set (state updates arrive one render later)
  useEffect(() => { langRef.current = lang; }, [lang]);
  useEffect(() => { kindRef.current = kind; }, [kind]); // 🐞 Dec 29: "Start a new one" / another kind left the OLD kind here
  const [myPresets, setMyPresets] = useState([]); // ⭐ the customer's own saved choices (this browser)
  const [presetOn, setPresetOn] = useState("");
  useEffect(() => { try { setMyPresets(JSON.parse(localStorage.getItem("hehu-my-presets") || "[]")); } catch (e) { setMyPresets([]); } }, []);
  const applyPreset = (x) => {
    if (x.look) setPicLook(x.look);
    if (x.subs) setSubs(x.subs);
    if (x.quality) setQuality(x.quality);
    if (x.gfx) setGfxLook(x.gfx);
    setPresetOn(x.name);
  };
  const [wishAll, setWishAll] = useState(""); // 🗣️ Dec 19 (Fik): one sentence changes every picture ("make all pictures daylight")
  const [wishAsk, setWishAsk] = useState(false);
  // 🎨 Dec 18 (Fik: "all scenes as rich as scene 61"): one LOOK picture → previews, fixes, 🎨 color sync, ✨ quality sync
  const [lookPic, setLookPic] = useState(null); // {key, url, scene}
  const [lookSync, setLookSync] = useState({ color: true, refine: false });
  // 🔍 Dec 19 (Fik: "do we have to fix all one by one?"): the AI checks every picture, lists the wrong ones, fixes them
  // 📊 Dec 19 (Fik): ready-made screen graphics — the AI proposes, the customer keeps or removes (scene field "gfx")
  const [gfxLook, setGfxLook] = useState({ theme: "ocean", colors: [], side: "auto", glass: "medium", sound: true }); // (draft field "gfxLook")
  const [gfxRun, setGfxRun] = useState(null); // {busy, error, found, kinds: [...]} while the AI reads the story
  const runGfx = async (only = null) => { // (only: the graphic types the customer wants, e.g. dates & places)
    const off = gfxRun?.off || [];
    setGfxLook((g) => ({ ...g, none: false }));
    setGfxRun({ off, busy: true });
    try {
      const r = await startGraphics(lang, kind, scenes.map((x) => ({ text: x.text || "" })), only);
      let st = r;
      for (let k = 0; k < 60 && st.status === "working"; k++) {
        await new Promise((res) => setTimeout(res, 3000));
        st = await getGraphics(r.id);
      }
      if (st.status !== "done") throw new Error(st.error || "The AI could not suggest graphics right now — try again.");
      addLost(st.lost);
      const use = (st.graphics || []).filter((g) => !off.includes(g.gfx.type));
      setScenes((list) => list.map((x, i) => {
        const g = use.find((y) => y.n === i + 1);
        if (g && uiMode === "easy" && noNumber(g.gfx, g.ask)) return x.gfx ? x : { ...x, gfxOff: { gfx: g.gfx, ask: g.ask || "" } }; // ❓ no exact number: it waits in the box
        return g ? { ...x, gfx: { ...g.gfx, ...(x.gfx?.spot && x.gfx.type === g.gfx.type ? { spot: x.gfx.spot } : {}) }, gfxAsk: g.ask || "" } : only ? { ...x, gfx: null, gfxAsk: "" } : x;
      }));
      setGfxRun({ off, busy: false, found: use.length, unread: st.unread || 0 });
    } catch (e) {
      setGfxRun({ off, busy: false, error: e.message });
    }
  };
  const [chk, setChk] = useState(null); // {id, total, checked, problems, done, fixed: {n: "fixing" | "ok" | "failed"}}
  const [chkBusy, setChkBusy] = useState("");
  const picsRef = useRef([]); // the picture list right now (several fixes can finish at once — each gets its own place)
  picsRef.current = pics; // "Draw all again" asks first (price)
  const keptPv = useRef(null); // the restored pictures set, so the draft never forgets it while it loads // true while a saved draft's pictures are being loaded back (never redraw them)
  const LOOKS = [["photo", "📷 Realistic"], ["cartoon", "🎨 Cartoon"], ["bible", "📜 Bible painting"], ["book", "📖 Kids picture book"]];
  const lookNow = picLook || (kind === "anim" ? "cartoon" : "photo");
  // 🎬 Dec 17 (Fik): the film's own Opening (big title over a picture, its own opening music) and Closing (the end,
  // the lesson, credits — over a picture, its own ending music). Stories, series, documentaries, animations; not news / ads.
  const BOOKEND_KINDS = ["movie", "docu", "anim"];
  const hasBookends = BOOKEND_KINDS.includes(kind);
  const [opening, setOpening] = useState({ on: true, big: "", small: "", draw: "", pic: null, seconds: 5 });
  // 🎨 Dec 17: picture previews (OpenAI): characters drawn once, every scene drawn from them, shown before paying
  const [pv, setPv] = useState(null);       // the preview from the server: {id, stage, characters, scenes, opening, closing…}
  const [pvFor, setPvFor] = useState("");    // which story text the preview was made for
  const [pvErr, setPvErr] = useState("");
  // 📷 Dec 23 (Fik): sample pictures {sig (which story), status: reading | ask | done, items: [{type, name, q, pics: [{key, url}], skipped, credit}]}
  const [guides, setGuidesState] = useState({ sig: "", status: "", items: [] });
  const guidesRef = useRef(guides);
  const [shareGuides, setShareGuides] = useState(true); // 📚 Dec 23: my samples may teach the HehuLab Guide Library
  const setGuides = (v) => { guidesRef.current = typeof v === "function" ? v(guidesRef.current) : v; setGuidesState(guidesRef.current); };
  const [guidesLater, setGuidesLater] = useState(false); // adding samples to pictures that are drawn already
  const [guideOff, setGuideOff] = useState({}); // scenes unticked in "draw these again"
  const wantDraw = useRef(false); // 🎨 the customer tapped "Yes, draw my pictures" for a NEW story in the chat
  const pvApplied = useRef({ moment: false, lesson: false });
  const [closing, setClosing] = useState({ on: true, ...endWords("movie", "ti"), draw: "", pic: null, seconds: 6 });
  useEffect(() => { // 🏁 Dec 24: the ready words follow the kind of video and its language (never words the customer wrote)
    if (!hasBookends || editBase) return;
    const w = endWords(kind, lang);
    setClosing((c) => (AUTO_BIG.has(c.big) || AUTO_SMALL.has(c.small)
      ? { ...c, big: AUTO_BIG.has(c.big) ? w.big : c.big, small: AUTO_SMALL.has(c.small) ? w.small : c.small } : c));
  }, [kind, lang, closing.big, closing.small]); // eslint-disable-line react-hooks/exhaustive-deps
  // 📼🔔 Dec 24 (Fik): the customer's own intro / outro video and the Subscribe graphic — every kind, new + edit, Easy + Editor
  const [ownIntro, setOwnIntroState] = useState(null); // {key, name, seconds, play, rights} (draft field "ownIntro")
  const [ownOutro, setOwnOutro] = useState(null);
  const [ytSub, setYtSub] = useState(false); // (draft field "ytSub")
  const setOwnIntro = (v) => { setOwnIntroState(v); setOpening((o) => ({ ...o, on: !v })); }; // their video replaces our opening card (it can be switched on again)
  const setOwnOutroOn = (v) => { setOwnOutro(v); setClosing((o) => ({ ...o, on: !v })); };
  const lookLoaded = useRef(false);
  const keptClips = useRef({}); // "ready-made" for this video only: my own videos stay saved in my look
  const loadMyClips = (b) => { // from "my look" (once, never over a draft or an edit)
    if (!b || lookLoaded.current) return;
    lookLoaded.current = true;
    if (b.own_intro?.key) setOwnIntro(b.own_intro);
    if (b.own_outro?.key) setOwnOutroOn(b.own_outro);
    setYtSub(Boolean(b.yt_sub));
  };
  const [usual, setUsual] = useState({}); // ⚡ Dec 24: my usual settings per kind {docu: {voice, music, subs, …}}
  useEffect(() => { try { const u = JSON.parse(localStorage.getItem("hehu-usual") || "null"); if (u) setUsual((x) => ({ ...u, ...x })); } catch (e) { /* fine */ } }, []);
  // ✏️ Edit my video (Dec 15): /studio/create/?edit=<order> opens a finished video's scenes on the storyboard;
  // only new / changed scenes are made again (and paid), the voice, music and look stay as in that video
  const [editBase, setEditBase] = useState(null); // {id, job}
  const easyEdit = Boolean(editBase) && !editor;
  const [editErr, setEditErr] = useState("");
  // 💾 Dec 19 (Fik: "I have to do all this again"): an edit is saved in this browser while you work, and comes back
  const EDIT_SAVE = (jid) => `hehu-edit-${jid}`;
  const [editRestored, setEditRestored] = useState(null); // when a saved edit came back: its time
  const editLoading = useRef(false);
  const alertOk = (m) => setPvErr(`✅ ${m}`); // (shown in the message box at the top) // true while a saved edit is being brought back (never save over it meanwhile)
  const FOOT_EMPTY = { sig: "", status: "", id: "", offers: [], off: {} };
  const [foot, setFoot] = useState(FOOT_EMPTY); // 🎞️ Dec 27: the free clips our AI found for THIS story
  const footRef = useRef(FOOT_EMPTY);
  const setFootBoth = (v) => { footRef.current = typeof v === "function" ? v(footRef.current) : v; setFoot(footRef.current); };
  // 🛠️ Dec 28: the 3D scene the customer is choosing in the Easy chat; shotWait = chosen before the scenes were made
  const [shotPick, setShotPick] = useState(FIRST_SHOT);
  const [shotAt, setShotAt] = useState(0);
  const [threeOn, setThreeOn] = useState(false), threeAsk = useRef(false); // 🛠️ Dec 29: opened from the 3D card → the chat asks for the 3D scene right after the voice
  const threeHow = useRef(false); // 🛠️ Dec 31: "the whole film in 3D or only the best scenes?" was answered
  const startThree = () => { setThreeOn(true); threeAsk.current = true; threeHow.current = false; };
  const shotRef = useRef({}), shotWait = useRef([]);
  const AI3D_EMPTY = { sig: "", status: "", offers: [], off: {}, error: "", every: false };
  const [ai3d, setAi3dState] = useState(AI3D_EMPTY); // 🤖🛠️ Dec 30: the scenes our AI picked for 3D, for THIS story (nothing is added before the customer says yes)
  const ai3dRef = useRef(AI3D_EMPTY);
  const setAi3d = (v) => { ai3dRef.current = typeof v === "function" ? v(ai3dRef.current) : v; setAi3dState(ai3dRef.current); };
  shotRef.current = { shot: shotPick, at: shotAt };
  const freshClips = async (list) => { // the links of the clips (draft or edit opened again): new ones
    setScenes((cur) => (cur.some((x) => x.footage?.shot) ? cur.map((x) => (x.footage?.shot ? { ...x, pv: { ...x.pv, url: shotPoster(x.footage.shot) } } : x)) : cur)); // 🛠️ (a 3D scene's picture is part of the website)
    const l = (list || []).filter((x) => x?.footage?.key && !x.footage.shot);
    if (!l.length) return;
    try {
      const { links } = await pictureLinks(l.flatMap((x) => [x.footage.key, x.pv?.key]).filter(Boolean));
      setScenes((cur) => cur.map((x) => (x.footage?.key && links[x.footage.key] ? { ...x, footage: { ...x.footage, play: links[x.footage.key] }, pv: { ...x.pv, url: links[x.pv?.key] || x.pv?.url } } : x)));
    } catch (e) { /* the film does not need the link, only the player here */ }
  };
  const openForEdit = async (jid) => {
    editLoading.current = true;
    try {
      const j = await getJobForEdit(jid);
      if (j.pro_ad) { setKind("ad"); setLang(j.lang || "en"); setEditBase({ id: j.id, job: j }); setPendingDraft(null); setStep(1); return; } // 📣
      const urls = j.pics.map((x) => x.url);
      const idx = Object.fromEntries(j.pics.map((x, i) => [x.key, i]));
      const body = j.scenes.map((sc) => sc.text).join("\n\n");
      setKind(j.style); setLang(j.lang || "ti"); setTitle(j.title || ""); setThumbText(j.thumb_text || ""); setUprightCopy(Boolean(j.upright_copy)); setQuality(j.quality === "4k" ? "4k" : "hd");
      if (j.anim_type) setAnimType(j.anim_type);
      if (j.gfx_look) setGfxLook(j.gfx_look); // 📊 Dec 19
      setText(body); setPics(urls); setDraws([]);
      setLibKeys((k) => ({ ...k, ...Object.fromEntries(j.pics.map((x) => [x.url, x.key])) }));
      setScenes(j.scenes.map((sc) => ({ text: sc.text, pic: sc.image ? idx[sc.image] : null, draw: sc.draw || "", motion: Boolean(sc.motion),
        prompt: sc.prompt || "", seconds: sc.seconds || 5, headline: sc.headline || "", sub: sc.sub || "",
        gentle: Boolean(sc.gentle), mood: sc.mood || null, moment: Boolean(sc.moment), whatMoves: sc.what_moves || "", // ✏️ Dec 18: keep everything the video had
        real: /\/real-/.test(sc.image || ""), move: sc.move || null, points: sc.points || [], date: sc.date || "", gfx: withWord(sc.gfx, sc.text) || null, clock: sc.clock || null, people: sc.people ?? null, noCap: Boolean(sc.date), newsNo: sc.news_no || null,
        ...(sc.footage?.key ? { footage: sc.footage, pic: null, real: false, pv: { key: sc.image, url: urls[idx[sc.image]] } } : {}) }))); // 🎞️
      if (j.style === "news") setAiMark(Boolean(j.ai_mark));
      setPlanFor(body + "|" + urls.length + "||");
      setSubs(j.subtitles === false ? "none" : j.subs || "spoken"); setSubText("");
      setBrandState((b) => ({ ...b, voice: j.voice || b.voice, speed: j.speed || 1 }));
      setEditBase({ id: j.id, job: j });
      lookLoaded.current = true; // 📼🔔 an edit starts with what that video had
      setOwnIntroState(j.own_intro || null); setOwnOutro(j.own_outro || null); setYtSub(Boolean(j.yt_sub));
      const card = (b, seconds) => ({ on: Boolean(b), big: b?.big || "", small: b?.small || "", sources: b?.sources || "", plain: Boolean(b?.plain), draw: b?.image ? "" : b?.draw || "", key: b?.image || null,
        pic: null, fromPv: false, seconds: b?.seconds || seconds, secTouched: true });
      setOpening(card(j.opening, 5)); setClosing(card(j.closing, 6));
      if (j.music_breaths === false) setMusicBreaths(false);
      setPendingDraft(null);
      setStep(4);
      let saved = null;
      try { saved = JSON.parse(localStorage.getItem(EDIT_SAVE(j.id)) || "null"); } catch (e) { saved = null; }
      if (saved && Array.isArray(saved.scenes) && saved.scenes.length) {
        const keys = [...new Set(saved.scenes.map((x) => x.picKey).filter(Boolean).concat(saved.look?.key ? [saved.look.key] : []))];
        const known = Object.fromEntries(j.pics.map((x) => [x.key, x.url]));
        let links = {};
        try { links = (await pictureLinks(keys.filter((k) => !known[k]))).links || {}; } catch (e) { links = {}; }
        const all = { ...known, ...links };
        const list = [...urls];
        const at = {};
        for (const k of keys) {
          if (!all[k]) continue;
          const u = all[k];
          if (!list.includes(u)) list.push(u);
          at[k] = list.indexOf(u);
        }
        setPics(list);
        setLibKeys((m) => ({ ...m, ...Object.fromEntries(Object.entries(all).map(([k, u]) => [u, k])) }));
        setScenes(saved.scenes.map(({ picKey, ...x }) => ({ ...x, pic: picKey && at[picKey] !== undefined ? at[picKey] : null, pfBusy: false, fixOpen: false, lookBusy: false })));
        freshClips(saved.scenes);
        if (saved.look?.key && all[saved.look.key]) setLookPic({ ...saved.look, url: all[saved.look.key] });
        if (saved.sync) setLookSync(saved.sync);
        if (saved.gfxLook) setGfxLook(saved.gfxLook);
        if (saved.ends) { // 📼🔔 Dec 24
          setOwnIntroState(saved.ends.ownIntro || null); setOwnOutro(saved.ends.ownOutro || null); setYtSub(Boolean(saved.ends.ytSub));
          if (saved.ends.opening) setOpening({ ...saved.ends.opening, pic: null });
          if (saved.ends.closing) setClosing({ ...saved.ends.closing, pic: null });
        }
        if (saved.chk) setChk({ ...saved.chk, done: true });
        setEditRestored(saved.at || "");
      }
      setTimeout(() => { editLoading.current = false; }, 1500);
    } catch (e) {
      editLoading.current = false;
      setEditErr(e.message);
    }
  };
  useEffect(() => { // 💾 save the edit (pictures as server keys — every picture of an edit is on our server)
    if (!editBase || !scenes.length || editLoading.current) return undefined;
    const t = setTimeout(() => {
      if (editLoading.current) return;
      try {
        const out = scenes.map((x) => ({ ...x, picKey: x.pic !== null && x.pic !== undefined ? libKeys[pics[x.pic]] || null : null, pic: undefined, pfBusy: undefined }));
        localStorage.setItem(EDIT_SAVE(editBase.id), JSON.stringify({ at: new Date().toLocaleString(), scenes: out, look: lookPic ? { key: lookPic.key, scene: lookPic.scene } : null,
          ends: { ownIntro, ownOutro, ytSub, opening: { ...opening, pic: null }, closing: { ...closing, pic: null } },
          sync: lookSync, gfxLook, chk: chk ? { id: chk.id, total: chk.total, checked: chk.checked, problems: chk.problems, fixed: chk.fixed, skip: chk.skip } : null }));
      } catch (e) { /* the browser's storage is full or off: the edit just isn't saved */ }
    }, 800);
    return () => clearTimeout(t);
  }, [editBase, scenes, pics, libKeys, lookPic, lookSync, chk, gfxLook, ownIntro, ownOutro, ytSub, opening, closing]); // eslint-disable-line react-hooks/exhaustive-deps
  const [job, setJob] = useState(null); // {id, status, progress, message, downloads}
  const [error, setError] = useState("");
  const [adAbout, setAdAbout] = useState(""); // 📣 Dec 27: what they wrote in the chat about their ad ("an ad for my coffee shop") goes into the form
  const [adOld, setAdOld] = useState(false); // 📣 Dec 27: true = the older ad made of AI pictures; false = the ad maker
  const [signGate, setSignGate] = useState(""); // 🆓 "draw" | "make" | "upload": the free-account window is open
  const [newsBoxes, setNewsBoxes] = useState([""]); // 📰 one box per news
  const recApplied = useRef(null); // 🤖 the picture set whose recommended plan was already applied (once)
  const [server, setServer] = useState({ api: "", checked: false });
  const [account, setAccount] = useState(null); // my account from the server (waiting/approved, payments, my look)
  const [accountLogo, setAccountLogo] = useState(null); // {url, key}: the logo already saved on my account
  // 🏷️ Dec 20 (Fik: the logo showed as a broken picture): a saved logo link had run out → use the account's fresh
  // link, or no logo (so Make never tries to send a dead link)
  const logoBroke = () => setBrandState((b) => ({ ...b, logo: accountLogo?.url && b.logo !== accountLogo.url ? accountLogo.url : null }));
  const [loggedIn, setLoggedIn] = useState(false);
  const [hasUser, setHasUser] = useState(false);
  const [, setPricesTick] = useState(0); // re-draw when the owner's prices arrive
  const [presenters, setPresenters] = useState([]); // 🎤 our AI presenters (photos + names)
  useEffect(() => { presentersList().then((r) => setPresenters(r.presenters || [])); }, []);
  const [voices, setVoices] = useState(VOICES.map((v) => ({ ...v, public: true }))); // 🎙️ from Owner page → Voices
  const [voicesReal, setVoicesReal] = useState(false); // the list came from the server
  const voicesNow = voices.filter((v) => !v.langs || v.langs.includes(lang)); // only the voices that speak this video's language
  // 🎙️ Dec 27: the old six leave the list when the 10 new ones are on (server field `retired`); an old film keeps its voice in an edit
  const isOldVoice = (id) => OLD_VOICES.includes(id) || Boolean(voices.find((v) => v.id === id)?.retired) || (voicesReal && Boolean(id) && !voices.some((v) => v.id === id));
  const voicePicks = (lg) => voices.filter((v) => v.sex && !isOldVoice(v.id) && (!v.langs || v.langs.includes(lg)));
  const editVoice = editBase?.job.voice && isOldVoice(editBase.job.voice) ? [{ id: editBase.job.voice, name: `${[...voices, ...VOICES].find((v) => v.id === editBase.job.voice)?.name || "the voice"} (this film's voice)`, plays: {} }] : [];
  const voiceName = (id) => (editVoice[0]?.id === id ? editVoice[0].name : voices.find((v) => v.id === id)?.name || "AI voice");
  const loadVoices = () => voicesList().then((r) => { if (r.voices?.length) { setVoices(r.voices); setVoicesReal(true); } return r.voices || []; });
  useEffect(() => { // a voice that left the list, or does not speak this language → the first one that fits (a man stays a man)
    if (editBase || !voicesReal || new URLSearchParams(window.location.search).get("edit")) return;
    const v = voices.find((x) => x.id === brand.voice), list = voicePicks(lang);
    if (list.length && !list.some((x) => x.id === brand.voice) && !(v && !v.public)) setBrandState((b) => ({ ...b, voice: (list.find((x) => x.sex === v?.sex) || list[0]).id }));
  }, [lang, voices, voicesReal, brand.voice, editBase]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { loadVoices(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const [tracks, setTracks] = useState([]); // 🎵 the music library
  useEffect(() => { // 🎵 the library + 📤 my own songs (Dec 21)
    Promise.all([musicList(), myMusicList()]).then(([lib, mine]) => setTracks([...(mine.tracks || []), ...(lib.tracks || [])]));
  }, []);
  const addMySong = (t) => setTracks((cur) => [t, ...cur.filter((x) => x.id !== t.id)]);
  // 🎬 Dec 21 (Fik: "the closing and intro image is not there"): a saved draft keeps the opening/closing picture's KEY
  // but not its (expired) link → fetch a fresh link so the picture shows again
  useEffect(() => {
    const need = [opening, closing].filter((b) => b.key && !b.pic).map((b) => b.key);
    if (!need.length) return;
    pictureLinks(need).then((r) => {
      const l = r.links || {};
      setOpening((o) => (o.key && !o.pic && l[o.key] ? { ...o, pic: l[o.key] } : o));
      setClosing((o) => (o.key && !o.pic && l[o.key] ? { ...o, pic: l[o.key] } : o));
    }).catch(() => {});
  }, [opening.key, closing.key, Boolean(opening.pic), Boolean(closing.pic)]); // eslint-disable-line react-hooks/exhaustive-deps
  const [mplan, setMplan] = useState(null); // 🤖 the automatic music: {intro, sections, n} (n = scenes it was made for)
  const hasEnds = Boolean((brand.use_intro && brand.intro.trim()) || (brand.use_outro && brand.outro.trim())
    || (hasBookends && (opening.on || closing.on))); // 🎬 the Opening / Closing get the opening / ending songs too
  const momentSig = scenes.map((s, i) => (s && s.moment ? i : "")).filter((x) => x !== "").join(",")
    + "|" + scenes.map((s) => (s && s.mood) || "").join(","); // ⚡ moments + the AI's moods change the music plan // ⚡ which scenes
  // MUSIC_RULES: bump when the server's music rules change, so a music list saved in an old draft is made again
  // (Dec 17: Ebed-Melech kept its old 26-cue list after "Continue it")
  const MUSIC_RULES = 3; // Dec 18: 3 = never news songs in stories (old saved lists get new songs)
  const [mbusy, setMbusy] = useState(false);
  const loadMusicPlan = (seed = "") => {
    if (!tracks.length || brand.music !== "auto" || !scenes.length) return;
    setMbusy(true);
    const songs = brand.music_songs === undefined ? 3 : brand.music_songs; // 🎵 Dec 18: 3 songs by default (Fik)
    musicPlan(kind || "news", scenes, hasEnds, seed, songs).then((p) => setMplan({ ...p, n: scenes.length, ends: hasEnds, mo: momentSig, v: MUSIC_RULES, songs, no_cue: [] }))
      .catch(() => setMplan(null)).finally(() => setMbusy(false));
  };
  // 📝 the draft: saved on my account while I work (text, scenes, pictures, look) — leave, log in again, carry on
  const [draftReady, setDraftReady] = useState(false); // true once we know whether there was a draft (no saving before)
  const [draftNote, setDraftNote] = useState(null); // {saved} when an old draft was brought back
  const [savedAt, setSavedAt] = useState("");
  const [pendingDraft, setPendingDraft] = useState(null); // an unfinished video, offered (not opened) when the page opens
  const [prevDraft, setPrevDraft] = useState(null); // {title, kind, saved}: the video set aside by "Start a new one"
  const bringBack = async () => {
    try { const r = await bringBackDraft(); setPrevDraft(null); if (r.draft) restoreDraft(r.draft, account); } catch (e) { setError(e.message); }
  };
  const uploading = useRef(new Set());
  const [editUrl, setEditUrl] = useState(false), [mounted, setMounted] = useState(false); // (known only in the browser: the page waits a blink, so nobody sees the wrong screen first)
  useEffect(() => { setEditUrl(Boolean(new URLSearchParams(window.location.search).get("edit"))); setMounted(true); }, []);
  const flowOn = uiMode === "easy" && !editBase && !easyChat && step < 5 && !["voice", "ad"].includes(kind) && !editUrl; // 🍰
  // 💬 Dec 26 (Fik: a visitor's first chat message ended in "Please log in"): the free-account window opens, the words wait for them
  const [firstWords, setFirstWords] = useState("");
  const [oldKey, setOldKey] = useState(false); // 🔑 the owner's beta key box: hidden from visitors, /studio/create/?owner=1 shows it
  useEffect(() => {
    try {
      setOldKey(Boolean(getKey()) || new URLSearchParams(window.location.search).get("owner") === "1");
      const w = JSON.parse(localStorage.getItem(WORDS_KEY) || "null");
      if ((signedIn() || w?.home) && w?.text && Date.now() - w.at < 24 * 3600 * 1000) setFirstWords(w.text);
    } catch (e) { /* fine */ }
  }, []);
  const chatGate = (words) => { // true = stop, the window is open
    if (signedIn()) { try { localStorage.removeItem(WORDS_KEY); } catch (e) { /* fine */ } return false; }
    try { localStorage.setItem(WORDS_KEY, JSON.stringify({ at: Date.now(), text: words })); } catch (e) { /* fine */ }
    setSignGate("chat");
    return true;
  };
  // 🆓 Dec 21: a guest's story is kept in this browser, so after signing up they come back to it
  const guestDraft = () => ({ at: Date.now(), step, kind, adOld, lang, title, text, subs, subText, drawText, draws, delivery, fewPics: fewRef.current,
    opening: { ...opening, pic: null, key: null }, closing: { ...closing, pic: null, key: null },
    scenes: scenes.map((sc) => ({ ...sc, pic: null, pv: null, picKey: null })) });
  useEffect(() => {
    if (signedIn() || (!kind && !text.trim()) || editBase) return undefined;
    const t = setTimeout(() => { try { localStorage.setItem(GUEST_KEY, JSON.stringify({ ...guestDraft(), ...(gateWhy.current ? { want: gateWhy.current } : {}) })); } catch (e) { /* fine */ } }, 800);
    return () => clearTimeout(t);
  }, [step, kind, lang, title, text, subs, subText, drawText, draws, scenes, opening, closing]); // eslint-disable-line react-hooks/exhaustive-deps
  const gateWhy = useRef("");
  function openGate(why) {
    gateWhy.current = why;
    try { localStorage.setItem(GUEST_KEY, JSON.stringify({ ...guestDraft(), want: why })); } catch (e) { /* fine */ }
    setSignGate(why);
  }
  // 📰 the news boxes follow the text (example, AI writer, a saved draft) — and the text follows the boxes
  useEffect(() => {
    if (kind !== "news") return;
    if (newsBoxes.map((x) => x.trim()).filter(Boolean).join("\n\n") === text.trim()) return;
    const parts = splitNews(text);
    if (newsBoxes.some((x) => x.trim())) { // 📷 another text: a photo only stays with the same news
      const old = newsBoxes.map((x) => x.trim());
      setBoxPics((l) => (l.some((x) => x?.length) ? parts.map((x) => l[old.indexOf(x)] || []) : l));
    }
    setNewsBoxes(parts.length ? parts : [""]);
  }, [text, kind]); // eslint-disable-line react-hooks/exhaustive-deps
  const setNewsBox = (i, v) => {
    const next = newsBoxes.map((x, k) => (k === i ? v.replace(/\n\s*\n/g, "\n") : x));
    setNewsBoxes(next);
    setText(next.map((x) => x.trim()).filter(Boolean).join("\n\n"));
  };
  const setNewsCount = (n) => {
    n = Math.max(1, Math.min(NEWS_MAX, n));
    if (n < newsBoxes.length && newsBoxes.slice(n).some((x) => x.trim()) && !window.confirm(`Remove news ${n + 1}${newsBoxes.length > n + 1 ? "–" + newsBoxes.length : ""} with its words?`)) return;
    const next = n > newsBoxes.length ? [...newsBoxes, ...Array(n - newsBoxes.length).fill("")] : newsBoxes.slice(0, n);
    setNewsBoxes(next);
    setBoxPics((l) => l.slice(0, n));
    setText(next.map((x) => x.trim()).filter(Boolean).join("\n\n"));
  };
  // 🤖 the recommended plan: applied once when our AI has scored a NEW story's scenes (never on a saved draft)
  const rec = recTier(scenes);
  const recFlags = rec ? tierFlags(scenes, rec.pct) : null;
  useEffect(() => {
    if ((!rec && motionWant.current === null) || !pv?.id || recApplied.current === pv.id || editBase || isVoice) return;
    if (!scenes.length || scenes.some((x) => !x.value)) return;
    recApplied.current = pv.id;
    if (motionWant.current !== null) { // 🎬 Dec 23 (Fik): the customer said how many scenes move — not our AI's pick
      const f = tierFlags(scenes, 0, Math.min(scenes.length, motionWant.current));
      setScenes((cur) => cur.map((x, i) => ({ ...x, motion: f[i] })));
      const picked = scenes.map((x, i) => (f[i] ? `${i + 1}${x.whatMoves || x.pickWhy ? ` (${(x.whatMoves || x.pickWhy).split(/[,.;]/)[0].slice(0, 40)})` : ""}` : null)).filter(Boolean);
      if (uiMode === "easy" && picked.length) { // 🎥 Dec 24 (Fik): say which scenes move, so the customer can change it
        setHehuChat((m) => [...m, { role: "assistant", content: `🎥 These scenes will move: ${picked.join(" · ")}. Close-ups and real photos stay still pictures.`,
          chips: ["✅ Continue", "✏️ Choose them myself"], acts: { "✅ Continue": { do: "motion_ok" }, "✏️ Choose them myself": { do: "open_editor_motion" } } }]);
      }
    } else applyTier(rec.pct);
  }, [pv?.id, rec?.id, scenes.length]); // eslint-disable-line react-hooks/exhaustive-deps
  const useAllPicks = () => setScenes((cur) => cur.map((x, i) => ({ ...x, move: x.aiMove || x.move, motion: recFlags ? recFlags[i] : x.motion })));

  const restoreDraft = (d, m) => {
    setAdOld(d.kind === "ad" && Boolean((d.text || "").trim()));
    const urls = d.pic_urls || [];
    setKind(d.kind || null); setLang(d.lang || "ti"); setTitle(d.title || ""); setThumbText(d.thumbText || ""); setText(d.text || "");
    setSubs(d.subs || "spoken"); setSubText(d.subText || ""); setDrawText(d.drawText || "");
    if (d.opening) setOpening((o) => ({ ...o, ...d.opening, pic: null }));
    if ("ytSub" in d) { lookLoaded.current = true; setYtSub(Boolean(d.ytSub)); setOwnIntroState(d.ownIntro?.key ? d.ownIntro : null); setOwnOutro(d.ownOutro?.key ? d.ownOutro : null); } // 📼🔔 Dec 24
    const savedLook = typeof d.picLook === "string" ? d.picLook : ""; // (old drafts kept the brand under "look": never a picture style)
    if (savedLook) setPicLook(savedLook);
    setFewPics(Boolean(d.fewPics)); setNewsMine(d.newsMine !== false); setAiMark(d.aiMark !== false);
    setBoxPics(Array.isArray(d.boxPics) ? d.boxPics.map((l) => (Array.isArray(l) ? l.map((n) => urls[n]).filter(Boolean) : [])) : []);
    if (CHAT_LANGS.some(([id]) => id === d.chatLang)) setChatLang(d.chatLang);
    if (Array.isArray(d.hehuChat) && d.hehuChat.length > 2) setEasyChatState(true); // 💬 it was being made in the chat: it goes on there
    if (Array.isArray(d.hehuChat)) setHehuChat(d.hehuChat.filter((m) => m && typeof m.content === "string"));
    if (d.gfxLook && typeof d.gfxLook === "object") setGfxLook({ theme: d.gfxLook.theme || "ocean", colors: Array.isArray(d.gfxLook.colors) ? d.gfxLook.colors : [], side: ["left", "right"].includes(d.gfxLook.side) ? d.gfxLook.side : "auto",
      glass: ["light", "medium", "solid"].includes(d.gfxLook.glass) ? d.gfxLook.glass : "medium", sound: d.gfxLook.sound !== false });
    if (d.guides && Array.isArray(d.guides.items)) { // 📷 the sample pictures come back too (fresh links)
      const items = d.guides.items.filter((g) => g && g.name && g.type).map((g) => ({ ...g, pics: (g.pics || []).filter((p) => p?.key) }));
      setGuides({ sig: String(d.guides.sig || ""), status: d.guides.status === "done" ? "done" : "ask", items });
      const keys = items.flatMap((g) => g.pics.map((p) => p.key));
      if (keys.length) pictureLinks(keys).then(({ links }) => setGuides((o) => ({ ...o, items: o.items.map((g) => ({ ...g, pics: g.pics.map((p) => ({ ...p, url: p.url || links[p.key] })) })) }))).catch(() => {});
    } else setGuides({ sig: "", status: "", items: [] });
    setPvSets(Array.isArray(d.pvSets) ? d.pvSets.filter((x) => x && typeof x.id === "string") : []);
    // 🎨 the pictures drawn before: fresh links, and the characters panel again — never drawn again.
    // Dec 18: if the draft lost its pvId (saved while the page was broken), find it from a scene picture's name
    const fromKey = (d.scenes || []).map((x) => /prev-(\d{4}-\d{6}-[0-9a-f]{6})-/.exec(x.pv?.key || "")).find(Boolean);
    const pvId = d.pvId || (fromKey ? fromKey[1] : null);
    const pvTexts = d.pvTexts || (pvId ? (d.scenes || []).map((x) => x.text) : null);
    keptPv.current = pvId ? { id: pvId, texts: pvTexts } : null;
    if (pvId) recApplied.current = pvId; // 🤖 never change the plan of a saved draft by itself
    if ((d.step >= 4 && !d.guest) || pvId) { // (no pvId and no picture names: ask the server for my newest set of this story)
      pvRestoring.current = true;
      (pvId ? Promise.resolve({ id: pvId, texts: pvTexts }) : findPreview(d.title)).then((f) => {
        keptPv.current = { id: f.id, texts: f.texts };
        return getPreview(f.id).then((v) => ({ v, texts: f.texts }));
      }).then(({ v, texts: pvTexts }) => {
        const style = savedLook || (typeof v.look === "string" ? v.look : "") || (d.kind === "anim" ? "cartoon" : "photo");
        if (!savedLook && typeof v.look === "string") setPicLook(v.look);
        setPv({ ...v, texts: pvTexts }); setPvFor(pvTexts.join("\n") + "|" + style);
        if (v.id) setPvSets((l) => [...l.filter((x) => x.id !== v.id), { id: v.id, drawn: Number(v.drawn) || 0 }]);
        if (v.stage === "drawing") applyPreview(v, pvTexts);
      }).catch(() => {}).finally(() => { pvRestoring.current = false; });
    }
    if (d.closing) setClosing((c) => ({ ...c, ...d.closing, pic: null }));
    setScenes(d.scenes || []); freshClips(d.scenes); setFootBoth(d.foot?.status === "done" ? { ...FOOT_EMPTY, ...d.foot } : FOOT_EMPTY); setDelivery(FAST_READY && d.delivery === "fast" ? "fast" : d.delivery === "nohurry" ? "nohurry" : "standard"); setMplan(d.mplan || null); setPlanFor(d.planFor || ""); setDraws(d.draws || []);
    setPics(urls);
    setLibKeys((k) => ({ ...k, ...Object.fromEntries(urls.map((u, i) => [u, d.pics[i]])) }));
    if (d.brand) {
      const logo = d.logo_url || (d.brand.logo === "account" ? m?.brand?.logo_url : null) || null;
      setBrandState((b) => ({ ...b, ...d.brand, voice: newVoice(d.brand.voice), logo, save: true }));
      if (d.logo && d.logo_url) setAccountLogo({ url: d.logo_url, key: d.logo });
    }
    setStep(Math.min(4, d.step || 0)); // back to the storyboard at most, so they see their video first
    setDraftNote({ saved: d.saved });
  };
  const startNew = () => {
    clearDraft(true).then(() => getDraftInfo()).then((r) => setPrevDraft(r.previous));
    setLogoSaid(false); setDraftNote(null); setFewPics(false); setBoxPics([]); setNewsMine(true); setNewsWarn(false); setSimFix(null); setHehuReady(false); setStep(0); setKind(null); setText(""); setTitle(""); setThumbText(""); setScenes([]); setPics([]); setMplan(null); setPlanFor("");
    setGuides({ sig: "", status: "", items: [] }); setGuidesLater(false);
    setHehuChat([]); setVoiceSaid(false); setAnimType("story"); setThreeOn(false); threeAsk.current = false; setBookOn(false); // 💬 Dec 29: a new video = a new chat (the old one stayed)
    flowTurn.current += 1; setFlowState(FLOW0); setFlowPrice(null); setLostPlaces([]); setPv(null); setPvFor(""); setPvSets([]); keptPv.current = null; autoGfx.current = false; setGfxRun(null);
    kindRef.current = null; voiceEarly.current = null; askedRef.current = { motion: false, music: false, subs: false }; motionWant.current = null; setFootBoth(FOOT_EMPTY); setAi3d(AI3D_EMPTY); shotWait.current = [];
  };
  const [promoCode, setPromoCode] = useState("");
  const [promoMsg, setPromoMsg] = useState("");
  const usePromo = async () => {
    setPromoMsg("");
    try {
      const r = await promoApply(promoCode);
      setPromoMsg(`✅ ${r.code}: ${r.text}`);
      setAccount(await getMe());
    } catch (e) {
      setPromoMsg(`⚠️ ${e.message}`);
    }
  }; // logged in with an account (not only the owner key)

  const openLib = async () => {
    setLib({ items: null, group: "" });
    try {
      setLib({ items: (await libraryList()).items || [], group: "" });
    } catch (e) {
      setLib({ items: null, group: "", error: e.message });
    }
  };
  const pickLib = (it) => {
    if (pics.includes(it.url)) return setPics(pics.filter((p) => p !== it.url));
    if (pics.length >= 40) return;
    setLibKeys((k) => ({ ...k, [it.url]: it.key }));
    setPics([...pics, it.url]);
  };
  const isVoice = kind === "voice";

  useEffect(() => {
    const b = signedIn() ? getBrand() : null; // 🏷️ Dec 26 (Fik): a visitor starts with NO logo — a saved look belongs to an account
    if (b) {
      setSavedBrand(b);
      setBrandState({ ...b, voice: newVoice(b.voice), save: true });
    }
    loadPrices().then((ok) => ok && setPricesTick((t) => t + 1));
    const want = new URLSearchParams(window.location.search).get("kind"); // from the Studio home page "Make this"
    if (["news", "movie", "ad", "docu", "voice", "anim"].includes(want)) { setKind(want); setStep(1); }
    if (want === "docu" && new URLSearchParams(window.location.search).get("three") === "1") startThree();
    if (want === "voice" && new URLSearchParams(window.location.search).get("book") === "1") setBookOn(true); // 📚
    const wantPresenter = new URLSearchParams(window.location.search).get("presenter"); // 🎤 picked on the News Builder
    if (want === "news" && wantPresenter) setBrandState((b) => ({ ...b, presenter: wantPresenter, use_intro: true }));
    const wantEdit = new URLSearchParams(window.location.search).get("edit"); // ✏️ Edit my video
    studioConfig().then((c) => {
      setServer({ api: c.api, checked: true });
      setLoggedIn(signedIn());
      setHasUser(Boolean(currentUser()));
      if (c.api && signedIn() && wantEdit) {
        const wantUhd = new URLSearchParams(window.location.search).get("uhd") === "1"; // 📺 Dec 19: "Make the final 4K"
        openForEdit(wantEdit).then(() => { if (wantUhd) { setQuality("4k"); setStep(5); } });
        const wantScene = Number(new URLSearchParams(window.location.search).get("scene")); // 🎞️ Dec 18: "✏️ Fix this scene"
        if (wantScene > 0) {
          setEasyOpen(wantScene - 1); // ✏️ Easy edit: this one is open
          let tries = 0;
          const go = () => { const el = document.getElementById(`scene-${wantScene}`); if (el) { el.scrollIntoView({ behavior: "smooth", block: "center" }); el.classList.add("ring-4", "ring-sun"); } else if (tries++ < 40) setTimeout(go, 500); };
          setTimeout(go, 800);
        }
      }
      if (c.api && signedIn()) {
        applyRememberedPromo()
          .then(() => getMe())
          .then((m) => {
            setAccount(m);
            // my look saved on my account (works on any computer), used when this browser has none
            if (m.brand && !b) {
              // ✏️ Dec 27: in an edit the FILM's voice and speed stay (this answer often comes after the film is loaded and changed them: everything would be read and paid again)
              setBrandState((was) => ({ name: m.brand.name || "", logo: m.brand.logo_url || null, voice: wantEdit ? was.voice : newVoice(m.brand.voice), ...(wantEdit && was.speed ? { speed: was.speed } : {}), save: true,
                intro: m.brand.intro || "", outro: m.brand.outro || "", use_intro: Boolean(m.brand.use_intro), use_outro: Boolean(m.brand.use_outro),
                use_sting: m.brand.use_sting !== false, presenter: (want === "news" && wantPresenter) || m.brand.presenter || "", presenter_mode: m.brand.presenter_mode || "ends",
                music: m.brand.music ?? "auto", music_volume: m.brand.music_volume || "low" }));
              setSavedBrand(m.brand);
            }
            if (m.brand?.logo) setAccountLogo({ url: m.brand.logo_url, key: m.brand.logo });
            if (m.brand?.usual) setUsual((x) => ({ ...x, ...m.brand.usual }));
            if (!wantEdit) loadMyClips(m.brand); // 📼🔔
            return getDraftInfo().then((r) => {
              // Dec 15 (Fik: "Make a video jumped to the make page"): never jump into an old draft by itself —
              // the chooser (or the kind asked for) opens, with a "continue your unfinished video" choice on top
              if (wantEdit) return; // ✏️ editing a finished video: leave the draft alone
              let g = null;
              try { g = JSON.parse(localStorage.getItem(GUEST_KEY) || "null"); localStorage.removeItem(GUEST_KEY); } catch (e) { g = null; }
              if (g?.kind === "ad" && !g.adOld && g.want && Date.now() - (g.at || 0) < 24 * 3600 * 1000) { setKind("ad"); setStep(1); return; } // 📣 back from sign-up: the ad maker keeps its own words
              if (g && (g.kind || g.want === "draw") && (g.text || "").trim() && Date.now() - (g.at || 0) < 24 * 3600 * 1000) { // 🆓 Dec 21: back from sign-up
                const back = () => restoreDraft({ ...g, guest: true, pics: [], pic_urls: [], step: g.want ? Math.max(4, g.step || 0) : Math.min(2, g.step || 0) }, m);
                if (g.want === "draw") setFlow({ auto: true }); // 🍰 he asked for his pictures before he signed up: they start now
                if (r.draft && r.draft.kind) return clearDraft(true).then(() => getDraftInfo()).then((x) => { setPrevDraft(x.previous); back(); }).catch(back);
                return back();
              }
              const paidFor = new URLSearchParams(window.location.search).get("paid"), notPaid = new URLSearchParams(window.location.search).get("unpaid");
              if ((paidFor || notPaid) && r.draft?.kind) { // 💳 back from the payment page: straight into his film
                window.history.replaceState(null, "", "/studio/create/");
                setFlow(paidFor ? { waitPay: paidFor, notice: "p_waiting" } : { notice: "p_not" });
                return restoreDraft(r.draft, m);
              }
              if (r.draft && r.draft.kind) setPendingDraft({ draft: r.draft, me: m });
              else if (r.previous) setPrevDraft(r.previous);
            });
          })
          .catch(() => {})
          .finally(() => setDraftReady(true));
      }
    });
  }, []);

  // 📝 save the draft 1.5 s after every change (pictures are uploaded once, then only their keys are saved)
  const saveNow = useRef(null);
  useEffect(() => {
    saveNow.current = null;
    if (!draftReady || !signedIn() || !kind || (job && job.status !== "failed") || step === 6 || editBase || (kind === "ad" && !adOld)) return; // ✏️ an edit is not a draft
    const save = async () => {
      const keyOf = { ...libKeys };
      if (account?.can_order) {
        for (const p of pics) {
          if (keyOf[p] || uploading.current.has(p)) continue;
          uploading.current.add(p);
          try { keyOf[p] = await uploadPicture(p); setLibKeys((k) => ({ ...k, [p]: keyOf[p] })); } catch { /* kept in this browser only */ }
          uploading.current.delete(p);
        }
      }
      // pictures that could not be uploaded are left out (and the scenes that used them lose their picture)
      const keep = pics.map((p, i) => (keyOf[p] ? i : -1)).filter((i) => i >= 0);
      const newIndex = Object.fromEntries(keep.map((old, k) => [old, k]));
      let logo = null;
      if (brand.logo && accountLogo && brand.logo === accountLogo.url) logo = accountLogo.key;
      else if (brand.logo && account?.can_order) {
        try { logo = keyOf[brand.logo] || (await uploadPicture(brand.logo)); setLibKeys((k) => ({ ...k, [brand.logo]: logo })); setAccountLogo({ url: brand.logo, key: logo }); } catch { /* */ }
      }
      const { logo: _l, save: _s, ...look } = brand;
      // an unfinished video is still offered on top: keep it safe — save the new one only once they write
      // something, and first set the old one aside (it can be brought back with "Bring it back")
      if (pendingDraft) {
        if (!title && !text && !scenes.length) return;
        try { await clearDraft(true); } catch { return; }
        setPendingDraft(null);
      }
      try {
        await saveDraft({ step, kind, lang, title, thumbText, text, draws, subs, subText, drawText, opening: { ...opening, pic: null }, closing: { ...closing, pic: null }, pvId: pv?.id || keptPv.current?.id || null, pvTexts: pv?.texts || keptPv.current?.texts || null, picLook, pvSets, gfxLook, chatLang, fewPics, newsMine, aiMark, boxPics: kind === "news" ? boxPics.map((l) => (l || []).map((u) => newIndex[pics.indexOf(u)]).filter((n) => n !== undefined)) : [], ytSub, ownIntro, ownOutro,
          guides: ["ask", "done"].includes(guides.status) ? { ...guides, items: guides.items.map((g) => ({ ...g, warn: false, found: undefined, pics: (g.pics || []).map((p) => ({ key: p.key, from: p.from })) })) } : null, hehuChat: hehuChat.slice(-40).map((m) => ({ ...m, content: String(m.content || "").slice(0, 3000) })), delivery, planFor, mplan, logo, brand: look, foot: foot.status === "done" ? foot : null,
          pics: keep.map((i) => keyOf[pics[i]]),
          scenes: scenes.map((sc) => ({ ...sc, pic: sc.pic !== null && sc.pic !== undefined && newIndex[sc.pic] !== undefined ? newIndex[sc.pic] : null })) });
        setSavedAt(new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }));
      } catch { /* try again on the next change */ }
    };
    saveNow.current = save; // (before the payment page opens: saved at once)
    const t = setTimeout(save, 1500);
    return () => clearTimeout(t);
  }, [draftReady, step, kind, lang, title, text, draws, subs, subText, drawText, opening, closing, pv?.id, picLook, pvSets, gfxLook, ytSub, ownIntro, ownOutro, guides, chatLang, fewPics, newsMine, aiMark, boxPics, hehuChat, foot, scenes, pics, delivery, mplan, brand, planFor, job, account, pendingDraft, editBase]); // eslint-disable-line react-hooks/exhaustive-deps

  // 🔥 start the GPU while the creator is on Pictures / Check the plan / Make it, so it is ready when they press Make.
  // Repeated every 3 minutes while the page is open and visible; the GPU switches off 10 minutes after the last one.
  useEffect(() => {
    // Dec 17: not while the picture previews are still drawing (a long story = ~20 minutes of an idle GPU)
    if (flowOn && !(pv?.approved && pvDone(pv))) return; // 🍰 no machine starts for somebody who only looks
    if (!(step === 5 || (step === 4 && (!pv || pv.stage === "failed" || pvDone(pv)))) || isVoice || !account?.can_order || (job && job.status !== "failed")) return;
    const ping = () => document.visibilityState === "visible" && warmGpu(deliveryRef.current);
    ping();
    const t = setInterval(ping, 3 * 60 * 1000);
    return () => clearInterval(t);
  }, [step, account, job, isVoice, pv?.stage, pv && pvDone(pv)]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (step === 4 && (!mplan || mplan.v !== MUSIC_RULES || mplan.n !== scenes.length || Boolean(mplan.ends) !== hasEnds || (mplan.mo || "") !== momentSig)) loadMusicPlan();
  }, [step, scenes.length, tracks.length, brand.music, hasEnds, momentSig]); // eslint-disable-line react-hooks/exhaustive-deps

  // 🧮 Dec 19: the job the price is worked out for — a function of the scene list, so the 4 motion plans are priced
  // exactly like the bar at the bottom (they were priced on the wrong scenes in edit mode)
  // ⏱️ Dec 24: a video under 1 minute gets a short opening (3 s) and ending (4 s), unless the customer picked the seconds
  const cardSecs = (part, sc = scenes) => {
    const b = part === "opening" ? opening : closing;
    if (b.secTouched) return b.seconds;
    const total = sc.reduce((n, x) => n + Math.max(Number(x.seconds) || 0, x.text ? readSeconds(x.text, kind || "news", brand.speed || 1) : 0, 3), 0);
    return total < 60 ? (part === "opening" ? 3 : 4) : b.seconds;
  };
  const quoteJobFor = (sc) => {
      if (isVoice) return { kind: "voice", text, speed: brand.speed || 1 };
      // the saved intro / outro count in the price and length like one more scene each (no AI motion)
      const ends = (on, words) => (on ? [{ text: words, seconds: 4, motion: false }] : []);
      const body = sc.length ? sc : splitScenes(text || " ").map((t) => ({ text: t })); // before step 5: a guess from the text
      const stings = (kind === "news" && brand.use_sting !== false && body.length > 1 ? (body.filter((x, i) => i === 0 || !x.newsNo || x.newsNo !== body[i - 1].newsNo).length - 1) * STING_SECONDS : 0)
        + (hasBookends && !editBase ? (opening.on ? cardSecs("opening", sc) : 0) + (closing.on ? cardSecs("closing", sc) : 0) : 0); // 🎬 opening / closing
      const presenter = brand.presenter && kind === "news" ? { id: brand.presenter, mode: brand.presenter_mode || "ends" } : null; // 🎤 the AI presenter is for NEWS only (Fik, Dec 12): not stories, ads, documentaries or series
      if (editBase) { // ✏️ an edit pays only for the new / changed scenes (at least $1)
        const now = sc.map((s) => ({ what_moves: s.motion ? s.whatMoves || "" : "", text: (s.text || "").trim(), prompt: s.prompt || (s.pic === null && s.pv?.key && s.motion ? s.draw || "" : ""), image: s.pic !== null && s.pic !== undefined ? libKeys[pics[s.pic]] || "new" : s.pv?.key || null,
          draw: (s.pic !== null && s.pic !== undefined) || s.pv?.key ? "" : s.draw || "", motion: Boolean(s.motion), seconds: s.seconds, headline: kind === "news" ? (s.headline || "").trim() : "",
          gentle: Boolean(s.motion && s.gentle), move: s.motion ? null : s.move || null, // (same as the job, so unchanged scenes aren't paid again)
          points: POINT_KINDS.includes(kind) ? (s.points || []).map((x) => x.trim()).filter(Boolean).slice(0, 5) : [], date: DATE_KINDS.includes(kind) ? (s.date || "").trim() : "",
          gfx: s.gfx || null, footage: s.footage || null, clock: clockOf(s) }));
        const voiceNew = (brand.voice || editBase.job.voice) !== editBase.job.voice; // 👩 Dec 21: a new voice re-reads every scene
        const changed = voiceNew ? sc.map((_, i) => i) : editChanges(now, editBase.job.scenes);
        const keptSecs = sc.reduce((n, x, i) => (changed.includes(i) ? n : n + Math.max(Number(x.seconds) || 0, x.text ? readSeconds(x.text, kind || "news", editBase.job.speed || 1) : 0, 3)), 0);
        return { kind: "video", ownRate: account?.own_rate || 0, style: kind || "news", delivery, quality, minimum: EDIT_MINIMUM, speed: editBase.job.speed || 1, youtubeCopy: ytCopy,
          scenes: editPaid(changed, now, sc, editBase.job), changed, changedCount: changed.length, uhdKeptSeconds: quality === "4k" ? keptSecs : 0 };
      }
      const extraDraws = hasBookends && !editBase ? [opening, closing].filter((b) => b.on && !b.plain && (b.fromPv || (!b.key && (b.draw || "").trim()))).length : 0;
      return { kind: "video", ownRate: account?.own_rate || 0, style: kind || "news", delivery, quality, extraSeconds: stings, presenter, speed: brand.speed || 1, youtubeCopy: ytCopy, extraDraws, drawnTotal: Math.max(pvSets.reduce((n, x) => n + (Number(x.drawn) || 0), 0), pv?.prepaid ? Number(pv.whole) || 0 : 0),
        scenes: [...ends(brand.use_intro, brand.intro), ...body, ...ends(brand.use_outro, brand.outro)] };
  };
  const jobForQuote = useMemo(
    () => quoteJobFor(scenes),
    [isVoice, text, kind, scenes, delivery, quality, brand.use_intro, brand.intro, brand.use_outro, brand.outro, brand.use_sting, brand.presenter, brand.presenter_mode, brand.speed, kind, editBase, libKeys, pics, ytCopy, hasBookends, opening.on, opening.seconds, closing.on, closing.seconds, opening.draw, opening.key, closing.draw, closing.key, pvSets, pv?.prepaid, pv?.whole, account?.own_rate],
  );
  const editedSet = new Set(editBase ? (jobForQuote.changed || []).map((i) => scenes[i]) : []); // the scenes that are made again
  const editWork = editBase && !isVoice ? { // ✏️ Dec 30: said BEFORE Make: what is made new, what stays
    again: jobForQuote.changedCount || 0, clipsNew: (jobForQuote.scenes || []).filter((x) => x.motion).length, clipsKept: (jobForQuote.scenes || []).filter((x) => x.clipKept).length + scenes.filter((x) => x.motion && !editedSet.has(x)).length } : null;
  const editWorkWords = editWork ? [`${editWork.again} of ${scenes.length} scenes are made again`, editWork.clipsKept ? `🎥 ${editWork.clipsKept} AI clip${editWork.clipsKept > 1 ? "s stay" : " stays"} (not made again, not paid)` : "", editWork.clipsNew ? `🎥 ${editWork.clipsNew} AI clip${editWork.clipsNew > 1 ? "s are" : " is"} made new` : ""].filter(Boolean).join(" · ") : "";
  const q = quote(jobForQuote,
    account?.admin ? 0 : account?.discount_pct || 0, account?.admin ? null : account?.promo);
  // ⭐ Dec 26: the plan's credit always counts; what waits on an unfinished payment comes back with the next order
  const prepaidHere = (account?.prepaid || []).find((x) => x.set === pv?.id)?.usd || 0; // 💳 Dec 31: this film is paid already
  const creditUsed = account?.admin || !account ? 0 : creditPart(q.price, (account.credit_usd || 0) + (account.credit_waiting_usd || 0) + prepaidHere);
  const toPay = Math.round((q.price - creditUsed) * 100) / 100;
  // 🐢 Dec 26: "No hurry" is offered only when it really saves money (long videos: no helping machines)
  const slowSaves = isVoice ? 0 : Math.round((quote({ ...jobForQuote, delivery: "standard" }).price - quote({ ...jobForQuote, delivery: "nohurry" }).price) * 100) / 100;
  useEffect(() => { if (delivery === "nohurry" && scenes.length && slowSaves <= 0) setDelivery("standard"); }, [delivery, slowSaves, scenes.length]);
  const owner = Boolean(account?.admin); // owner/admin: made at our cost, never charged
  const [sampleZoom, setSampleZoom] = useState(null);
  const [fixAt, setFixAt] = useState(false); // ✏️ the viewer opens with "change this picture"
  const [lookAt, setLookAt] = useState(null); // 👁️ Dec 23: the picture viewer (Editor)
  const [samplePop, setSamplePop] = useState(false); // 🪟 Dec 21: the samples pop-up // 🔍 Dec 21: the sample picture shown big (index in pv.samples)
  const [tierAsk, setTierAsk] = useState(true); // 🎬 the 4 motion plans are open (Dec 20, Fik: open by default — our selling point)
  const [gfxOpen, setGfxOpen] = useState(false); // 📊 Dec 20 (Fik): screen graphics folded by default
  const introN = !isVoice && brand.use_intro ? 1 : 0;
  const tierQuote = (flags) => quote(quoteJobFor(scenes.map((x, k) => ({ ...x, motion: Boolean(flags[k]) }))),
    account?.admin ? 0 : account?.discount_pct || 0, account?.admin ? null : account?.promo);
  const applyTier = (pct) => { const f = tierFlags(scenes, pct); setScenes((cur) => cur.map((x, i) => ({ ...x, motion: f[i] }))); };

  // the steps a voice-only job skips
  const order = isVoice ? [0, 1, 2, 5, 6] : [0, 1, 2, 3, 4, 5, 6];
  const pos = order.indexOf(step);
  const screen = screenOf(step);
  // next / back move a whole screen: Idea → Storyboard (the plan is built) → Make
  const next = () => (screen === 0 && kind === "news" && newsGaps().length ? setNewsWarn(true) : screen === 0 ? (isVoice ? setStep(2) : goPlan()) : setStep(5));
  const back = () => (screen === 0 ? (setKind(null), setStep(0)) : setStep(screen === 2 ? (isVoice ? 2 : 4) : 1));

  // ---------- 🎨 picture previews (Dec 17) ----------
  const storySig = scenes.map((x) => x.text).join("\n") + "|" + lookNow; // the story + the picture style
  const pvNeeded = !isVoice && !editBase && scenes.some((x) => x.pic === null && !x.pv?.key); // a scene still without a picture
  const pvShow = !isVoice && !editBase && (Boolean(pv) || scenes.some((x) => x.pic === null));
  function pvDone(v) { // (a function, so the GPU warm-up above can use it)
    const first = v?.quick && !v.approved; // 🍰 only the first 3 pictures, without character cards
    return v && v.stage === "drawing" && !v.hold && (first || (v.characters || []).every((c) => ["done", "failed"].includes(c.status)))
    && (v.scenes || []).every((x, k) => !x.draw || ["done", "failed"].includes(x.status) || (v.approved === false && !(v.samples || []).includes(k)))
    && ["opening", "closing"].every((b) => first || !v[b]?.draw || !(hasBookends && (b === "opening" ? opening.on : closing.on)) || ["done", "failed"].includes(v[b].status));
  }
  const pvBusyFor = (i) => {
    if (!pv || pv.stage === "failed" || pvFor !== storySig) return false;
    const j = (pv.texts || []).indexOf(scenes[i]?.text);
    const st = j >= 0 ? pv.scenes?.[j]?.status : null;
    return pv.stage === "describing" || st === "drawing" || (st === "waiting" && Boolean(pv.scenes?.[j]?.draw));
  };
  // ---------- 📷 sample pictures (Dec 23) ----------
  const guideSig = `${text.trim().length}|${text.trim().slice(0, 60)}|${text.trim().slice(-60)}`;
  const guideBody = () => guidesRef.current.items.map((g) => ({ type: g.type, name: g.name, credit: g.credit || "", keys: (g.pics || []).map((p) => p.key) }));
  async function loadGuides(texts, force = false) { // the AI reads the story: which real group, place or leader needs a sample? -> items
    const old = guidesRef.current;
    if ((kindRef.current || kind) === "anim" && !guidesLater && !force) { // 🎨 Dec 24 (Fik): a cartoon never asks for sample pictures (the "Add sample pictures" button still works)
      setGuides({ sig: guideSig, status: "done", items: old.sig === guideSig ? old.items : [], known: false });
      return [];
    }
    if (!force && old.sig === guideSig && ["ask", "done"].includes(old.status)) return old.items;
    if (old.sig === guideSig && old.status === "reading") return null; // already asking
    setGuides({ sig: guideSig, status: "reading", items: old.items });
    let found = [];
    try { found = (await askGuides({ title, lang, kind: kindRef.current || kind, chat_lang: chatLang, cast: castOf(title), scenes: texts })).items || []; }
    catch (e) { /* the drawing never waits for this question */ }
    if (guidesRef.current.sig !== guideSig) return null; // another story by now
    const items = found.map((g) => {
      const had = old.items.find((x) => x.type === g.type && x.name.toLowerCase() === g.name.toLowerCase());
      return had && (had.pics || []).length ? { ...g, pics: had.pics, credit: had.credit } : g;
    });
    items.forEach((g) => { g.ready = (g.pics || []).length > 0; }); // 📚 Dec 24 (Fik: "it keeps asking"): known already → never on the question card
    // 📚 Dec 23 (Fik): every name is known already (the Guide Library or this video's own samples) → no question at all
    const known = items.length > 0 && items.every((g) => (g.pics || []).length > 0);
    setGuides({ sig: guideSig, status: items.length && !known ? "ask" : "done", items, known });
    return items;
  }
  async function startDrawing() { // the samples first (or skipped), then the drawing
    const g = guidesRef.current;
    if (!(g.sig === guideSig && g.status === "done")) {
      const items = await loadGuides(scenes.map((x) => x.text));
      if (items === null || items.length) return; // the card is on the page: its button starts the drawing
    }
    makePreview();
  }
  const guidesDone = () => setGuides((g) => ({ ...g, status: "done" }));
  const askItems = guides.items.filter((g) => !g.ready); // only what we don't know yet
  const changeGuides = (fn) => setGuides((g) => ({ ...g, items: fn(g.items) }));
  async function samplesLater() { // pictures are drawn already: which scenes show these samples?
    setPvErr("");
    try {
      await addGuides(pv.id, { guides: guideBody().filter((g) => g.type === "leader" || g.keys.length) });
      guidesDone(); setGuidesLater(false); setGuideOff({});
      setPv((o) => ({ ...o, guide_fix: { status: "looking" } }));
    } catch (e) { setPvErr(e.message); }
  }
  const guideRows = (pv?.guide_fix?.scenes || []).map((r) => ({ ...r, i: scenes.findIndex((x) => x.text === (pv.texts || [])[r.n - 1]) }))
    .filter((r) => r.i >= 0 && scenes[r.i].pic === null);
  async function redrawGuided() { // only the ticked scenes; the good pictures stay
    const pick = guideRows.filter((r) => !guideOff[r.n]);
    try {
      const ok = pick.length ? (await addGuides(pv.id, { redraw: pick.map((r) => r.n) })).scenes : (await addGuides(pv.id, { redraw: [] })).scenes;
      const at = new Set(pick.filter((r) => ok.includes(r.n)).map((r) => r.i));
      setScenes((cur) => cur.map((x, i) => (at.has(i) ? { ...x, draw: "" } : x)));
      setPv((o) => ({ ...o, guide_fix: null, scenes: o.scenes.map((x, k) => (ok.includes(k + 1) ? { ...x, status: "drawing" } : x)) }));
      if (ok.length < pick.length) setPvErr("Some of these pictures were drawn again 3 times already — upload your own picture for them.");
    } catch (e) { setPvErr(e.message); }
  }
  function guidesPanel() { // on the storyboard and beside the chat
    if (editBase || isVoice || !signedIn()) return null;
    const mine = guides.sig === guideSig;
    const drawn = pv?.stage === "drawing" && pvFor === storySig;
    if (mine && guides.status === "reading" && (step === 4 || guidesLater)) return <p className="mt-3 text-sm font-bold text-brand">⏳ Looking for real people and places in your story…</p>;
    if (guidesLater && drawn) return <div className="mt-3"><SamplePictures videoTitle={title} items={guides.items} change={changeGuides} share={shareGuides} setShare={setShareGuides} canAdd onDone={samplesLater} doneLabel="🔍 Find the scenes that need them" /></div>;
    if (mine && guides.status === "ask" && step === 4 && !drawn && !(uiMode === "easy" && hehuChat[hehuChat.length - 1]?.guides)) return <div className="mt-3"><SamplePictures videoTitle={title} items={askItems} change={changeGuides} share={shareGuides} setShare={setShareGuides} onDone={() => { guidesDone(); makePreview(); }} doneLabel="🎨 Draw my pictures" /></div>;
    if (mine && guides.known && guides.items.some((g) => g.library) && step === 4 && !drawn && uiMode !== "easy") return ( // 📚 Dec 23 (Editor)
      <p className="mt-3 flex flex-wrap items-center gap-2 rounded-xl bg-soft px-3 py-2 text-sm font-bold">📚 Using HehuLab guide pictures for {guides.items.filter((g) => g.library).map((g) => g.name).join(", ")} — new drawings that look like them.
        {guides.items.filter((g) => g.library).map((g) => (
          <button key={g.name} type="button" className="rounded-full border border-line px-2 py-0.5 text-xs text-muted hover:border-accent hover:text-accent"
            onClick={() => { reportGuide(g.type, g.name).catch(() => {}); setGuides((x) => ({ ...x, status: "ask", known: false, items: x.items.map((y) => (y.name === g.name ? { ...y, library: false, ready: false, pics: [], found: undefined } : y)) })); }}>👎 Wrong: {g.name}</button>
        ))}
      </p>
    );
    if (!drawn || !pvDone(pv)) return null;
    if (pv.guide_fix?.status === "looking") return <p className="mt-3 text-sm font-bold text-brand">⏳ Finding the scenes that show your samples… (about 1 minute)</p>;
    if (pv.guide_fix?.status === "ready") {
      const n = guideRows.filter((r) => !guideOff[r.n]);
      const paid = n.filter((r) => !r.photo).length;
      return (
        <div className="mt-3 rounded-2xl border-2 border-sun p-3 text-sm">
          <p className="font-extrabold">{guideRows.length ? "📷 These scenes need your samples" : "📷 No scene shows your samples, so nothing changes."}</p>
          {guideRows.length > 0 && <p className="text-muted">Untick a picture you like. All other pictures stay.</p>}
          {guideRows.map((r) => (
            <label key={r.n} className="mt-2 flex items-center gap-2">
              <input type="checkbox" checked={!guideOff[r.n]} onChange={() => setGuideOff((o) => ({ ...o, [r.n]: !o[r.n] }))} />
              {scenes[r.i].pv?.url && <img src={scenes[r.i].pv.url} alt="" className="h-10 w-16 rounded object-cover" />}
              <span className="line-clamp-2 font-geez"><b>Scene {r.i + 1}</b>{r.photo ? " · 🙋 your real photo" : ""} · {scenes[r.i].text}</span>
            </label>
          ))}
          <div className="mt-3 flex flex-wrap gap-2">
            {guideRows.length > 0 && <button type="button" className="btn-brand py-2" disabled={!n.length} onClick={redrawGuided}>🎨 Change {n.length} picture{n.length === 1 ? "" : "s"}{paid ? ` · ${money(paid * picturePrice(kind))}` : ""}</button>}
            <button type="button" className="btn-line py-2" onClick={() => { setGuideOff({}); addGuides(pv.id, { redraw: [] }).catch(() => {}); setPv((o) => ({ ...o, guide_fix: null })); }}>{guideRows.length ? "Keep my pictures" : "OK"}</button>
          </div>
          {owner && paid > 0 && <p className="mt-1 text-xs font-bold text-muted">👑 our cost {money(paid * pictureCost())} · profit {money(paid * (picturePrice(kind) - pictureCost()))}</p>}
        </div>
      );
    }
    return (
      <>
        {pv.guide_fix?.status === "failed" && <p className="mt-3 text-sm font-bold text-accent">⚠️ Our AI could not check your scenes. Please try again.</p>}
        <button type="button" className="mt-3 block text-left text-sm font-extrabold text-brand" onClick={async () => { setGuidesLater(true); await loadGuides(scenes.map((x) => x.text), kind === "anim" && !guidesRef.current.items.length); }}>
          📷 People or places look wrong? Add sample pictures</button>
      </>
    );
  }
  async function makePreview(again, wish = "") {
    setPvErr(""); setDrawAllAsk(false); setWishAsk(false);
    if (again === true && !drawText.trim()) setScenes((cur) => cur.map((x) => (x.pic === null ? { ...x, draw: "" } : x))); // fresh words from the AI
    pvApplied.current = { moment: false, lesson: false };
    const texts = scenes.map((x) => x.text);
    try {
      let skipCheck = false; // ✅ Dec 23 (Fik): a returning customer can skip the sample check ("Skip the check next time")
      try { skipCheck = localStorage.getItem("hehu-skip-samples") === "1"; } catch (e) { /* fine */ }
      const r = await startPreview({ title, lang, kind, look: lookNow, scenes: texts, skip: scenes.map((x) => x.pic !== null || Boolean(x.footage)), samples: !skipCheck,
        draws: scenes.map((x) => (drawText.trim() ? x.draw || "" : "")), bookends: hasBookends && (opening.on || closing.on),
        opening: opening.draw || "", closing: closing.draw || "", look_ref: lookPic?.key || "", wish: wish || "", fewer: fewRef.current, big: scenes.map((x, i) => (x.gfx?.spot === "middle" ? i + 1 : 0)).filter(Boolean), // 📈 nobody stands behind a big graphic
        guides: guidesRef.current.sig === guideSig ? guideBody() : [], share_guides: shareGuides,
        cast: castOf(title), new_cast: again === true && !wish }); // 🎭 Dec 22: same characters in every part / episode of this video
      setPv({ id: r.id, stage: "describing", texts });
      setPvSets((l) => [...l.filter((x) => x.id !== r.id), { id: r.id, drawn: 0 }]);
      setPvFor(texts.join("\n") + "|" + lookNow);
    } catch (e) { setPvErr(e.message); }
  }
  function applyPreview(v, texts) {
    if (v?.id && v.drawn !== undefined) setPvSets((l) => l.map((x) => (x.id === v.id ? { ...x, drawn: Number(v.drawn) || 0 } : x)));
    const at = (t) => texts.indexOf(t);
    setScenes((cur) => cur.map((x) => {
      const j = at(x.text);
      const ps = j >= 0 ? v.scenes?.[j] : null;
      if (!ps) return x;
      const keep = { ...x, draw: x.draw || ps.draw || ps.own_draw || "", mood: x.mood || ps.mood || null, // 🎵 the AI's mood → the music
        ...(ps.turn && x.turnOf !== v.id ? { move: ps.move, turnOf: v.id, value: ps.value } : { move: x.move || ps.move || null, value: x.value || ps.value || null }), // 💰 (the two halves of one picture need their own camera moves)
        // 🎥 the AI's camera move + how much AI video helps
        aiMove: ps.move || x.aiMove || null, pickWhy: ps.pick_why || x.pickWhy || "", // 🤖 Dec 21: "Our pick" + its reason
        whatMoves: x.whatMoves || ps.what_moves || "", // 🎥 Dec 22: what really moves in this scene's AI video
        people: typeof ps.people === "boolean" ? ps.people : x.people ?? null, // 📈 Dec 25: nobody in the picture → graphics in the middle
        shot: ps.shot || x.shot || "", pickWhy: ps.pick_why || x.pickWhy || "", // 🎥 Dec 24: close-ups never get AI video
        date: x.date || (DATE_KINDS.includes(kind) ? ps.credit || ps.caption || "" : ""),
        ...(ps.photo && x.pic === null && !x.footage ? { motion: false } : {}),
        // 📷 the photographer's name must be seen: news and ads have no date line, so it goes on the name strip
        ...(ps.photo && ps.credit && !x.gfx && !DATE_KINDS.includes(kind) ? { gfx: { type: "lower", name: ps.photo_of || "", role: ps.credit, say: "" } } : {}) }; // 🙋 a real person's photo never becomes AI video // 📅 the AI's place/time caption
      return ps.status === "done" && ps.key && x.pic === null && !x.footage ? { ...keep, pv: { key: ps.key, url: ps.url, left: ps.redraws_left, reused: ps.reused || null } } : keep;
    }));
    if (hasBookends) {
      const put = (b, setB) => {
        const pb = v[b];
        if (pb?.status === "done" && pb.key) setB((o) => (o.key && !o.fromPv ? o : { ...o, pic: pb.url, key: pb.key, fromPv: true, draw: o.draw || pb.draw || "" }));
      };
      put("opening", setOpening);
      put("closing", setClosing);
      if (!pvApplied.current.moment && v.moment !== null && v.moment !== undefined) { // ⚡ the AI picks the most exciting scene
        pvApplied.current.moment = true;
        setScenes((cur) => (cur.some((x) => x.moment) ? cur : cur.map((x) => (at(x.text) === v.moment ? { ...x, moment: true } : x))));
      }
      if (!pvApplied.current.lesson && v.lesson) { // 🏁 the story's lesson on the Closing (only if they didn't write their own)
        pvApplied.current.lesson = true;
        setClosing((c) => (AUTO_SMALL.has(c.small) || !c.small ? { ...c, small: v.lesson } : c));
      }
    }
  }
  useEffect(() => { // start once when the storyboard opens — ONLY for a brand-new story (no pictures drawn yet)
    // Dec 18: a restored draft that already has pictures is never drawn again by itself (Ebed-Melech: 134 pictures)
    const hasPics = scenes.some((x) => (x.pv?.key || x.pv) && !x.footage);
    if (!flowOn && step === 4 && pvNeeded && signedIn() && !pv && !pvRestoring.current && !hasPics && scenes.length) { wantDraw.current = false; startDrawing(); }
  }, [step, scenes.length]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // 🎨 Dec 23: "Yes, draw my pictures" in the chat for a new story, while an older story's pictures are still here
    if (!wantDraw.current || step !== 4 || !scenes.length || pvRestoring.current) return;
    wantDraw.current = false;
    if (!pv || pvFor !== storySig || pv.stage === "failed") startDrawing(); // 🐞 Dec 25: "draw" after a failed reading did nothing
  }); // eslint-disable-line react-hooks/exhaustive-deps
  const autoGfx = useRef(false); // ⚡ Dec 19: in Easy mode the AI adds screen graphics by itself (text only, about 1 cent) — once
  useEffect(() => {
    if (flowOn || autoGfx.current || editBase || uiMode !== "easy" || step !== 4 || !POINT_KINDS.includes(kind) || !scenes.length) return;
    if (scenes.some((x) => x.gfx) || gfxRun) return;
    if (pv && !(pv.stage === "drawing" && pvDone(pv))) return; // after the pictures, so the page stays calm
    autoGfx.current = true;
    runGfx();
  }, [step, pv, scenes.length, uiMode]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // poll every 4 seconds until every picture is drawn
    if (!pv?.id || pv.stage === "failed" || (pvDone(pv) && pv.guide_fix?.status !== "looking")) return undefined;
    const t = setTimeout(async () => {
      try {
        const v = await getPreview(pv.id);
        setPvErr((m) => (m.endsWith("still trying…") ? "" : m));
        setPv((old) => ({ ...v, texts: old?.texts || [] }));
        if (v.stage === "failed") setPvErr(`Our AI could not plan the pictures this time. Nothing was drawn. ${uiMode === "easy" ? "Tap 🔁 Try again" : "Press 🎨 Draw the pictures again, or add your own pictures"}.${owner && v.error ? ` (👑 ${v.error})` : ""}`);
        if (v.stage === "drawing") applyPreview(v, pv.texts || []);
      } catch (e) { // 🔁 Dec 18: one failed check stopped the checking forever (stuck at 105) — keep checking
        setPvErr(`${e.message} — still trying…`);
        setTimeout(() => setPv((o) => (o ? { ...o } : o)), 6000);
      }
    }, 4000);
    return () => clearTimeout(t);
  }, [pv]); // eslint-disable-line react-hooks/exhaustive-deps
  // ✏️ Dec 25 (Fik): "change this picture" — the same box on every picture, Easy + Editor, new video + edit
  const picSearch = (x) => [title, String(x.pv?.draw || x.draw || x.text || "").split(/[,.]/)[0]].filter(Boolean).join(" ").slice(0, 90);
  const pictureFix = { price: owner ? "👑 free for you" : editBase ? "free" : `${money(picturePrice(kind))} for a new drawing`,
    onWords: (n, what) => { actRef.current({ do: "fix_picture", n, what }); }, onOwn: (n, file) => ownPicture(n - 1, file) };
  useEffect(() => { // 🛟 Dec 25: the new drawing failed → the old picture comes back (never an empty scene)
    if (!pv || pv.stage !== "drawing") return;
    scenes.forEach((x, i) => {
      if (x.pic !== null || x.pv || !x.wasPv?.key) return;
      const j = (pv.texts || []).indexOf(x.text);
      if (j >= 0 && pv.scenes?.[j]?.status === "failed") { setPvErr(`Scene ${i + 1}: the new picture could not be drawn, so your old one is back. Please try again, or use your own picture.`); setScene(i, { pv: x.wasPv, wasPv: null }); }
    });
  }, [pv]); // eslint-disable-line react-hooks/exhaustive-deps
  async function redrawItem(item, draw, fix, sceneAt) {
    setPvErr("");
    try {
      const r = await redrawPreview(pv.id, item, draw, fix);
      if (fix && r?.draw && sceneAt !== undefined) setScene(sceneAt, { draw: r.draw }); // the AI's new picture words
      setPv((o) => {
        const n = { ...o, stage: "drawing" };
        const mark = (x) => ({ ...x, status: "drawing", ...("own_draw" in x ? { draw: x.draw || x.own_draw || "picture" } : {}) });
        if (item.startsWith("pic_")) n.scenes = o.scenes.map((x, k) => (k === Number(item.slice(4)) ? mark(x) : x));
        else if (item.startsWith("char_")) n.characters = o.characters.map((x, k) => (k === Number(item.slice(5)) ? mark(x) : x));
        else n[item === "open" ? "opening" : "closing"] = mark(o[item === "open" ? "opening" : "closing"]);
        return n;
      });
      return true;
    } catch (e) { setPvErr(e.message); return false; }
  }
  const sceneKey = async (s) => { // the S3 key of a scene's picture (uploads it first if it is only on this computer)
    if (s.pic === null) return s.pv?.key || null;
    const url = pics[s.pic];
    return libKeys[url] || (await uploadPicture(url));
  };
  async function useAsLook(i) {
    setScene(i, { lookBusy: true, lookErr: "" });
    try {
      const s = scenes[i];
      const key = await sceneKey(s);
      if (!key) throw new Error("This scene has no picture yet.");
      setLookPic({ key, url: s.pic === null ? s.pv?.url : pics[s.pic], scene: i + 1 });
      setScene(i, { lookBusy: false });
    } catch (e) { setScene(i, { lookBusy: false, lookErr: e.message || "Could not save it — try again." }); }
  }
  async function checkAll(only = null) { // only = the scene numbers (from 0) to look at
    setChkBusy("Getting the pictures ready…");
    try {
      const items = [];
      for (let i = 0; i < scenes.length; i++) {
        const s = scenes[i];
        if ((s.pic === null && !s.pv?.key) || realPic(s) || (Array.isArray(only) && !only.includes(i))) continue;
        const key = await sceneKey(s);
        const near = [i - 1, i + 1].filter((k) => k >= 0 && k < scenes.length).map((k) => `scene ${k + 1}: ${scenes[k].text}`).join(" | ");
        if (key) items.push({ n: i + 1, key, text: s.text, near });
      }
      setChkBusy("");
      setChk({ ...(await startCheck(items)), fixed: {} });
    } catch (e) { setChkBusy(""); setPvErr(e.message); }
  }
  useEffect(() => { // keep asking until every picture is checked
    if (!chk || chk.done) return undefined;
    const t = setTimeout(async () => {
      try { const g = await getCheck(chk.id); setChk((o) => ({ ...g, fixed: o?.fixed || {}, skip: o?.skip || {} })); } catch (e) { setChk((o) => ({ ...o })); }
    }, 4000);
    return () => clearTimeout(t);
  }, [chk]); // eslint-disable-line react-hooks/exhaustive-deps
  // 🖼️ Dec 30 (Fik about his edited film: "the voice talks about something, the picture is another thing"): scenes with really new words and the OLD picture
  const wordsOf = (t) => new Set((t || "").toLowerCase().split(/[^\p{L}\p{N}]+/u).filter((w) => w.length > 1));
  const newTalk = (now, was) => { const a = wordsOf(now), b = wordsOf(was); return a.size > 2 && [...a].filter((w) => b.has(w)).length / a.size < 0.6; }; // (one changed name is not a new story)
  const [talkSeen, setTalkSeen] = useState({}); // "scene words" that were checked or kept
  const picId = (x) => (x.pic !== null && x.pic !== undefined ? libKeys[pics[x.pic]] || pics[x.pic] : x.pv?.key || "");
  const oldPicture = () => scenes.map((x, i) => ({ x, i })).filter(({ x }) => {
    const id = picId(x);
    if (!id || realPic(x) || x.footage || talkSeen[`${id}|${x.text}`]) return false;
    if (!editBase && (pv?.texts || []).includes(x.text)) return false; // 🐞 Dec 31: these words are the ones the pictures were drawn for (a picture shared by two scenes knew only the first one's)
    const was = editBase ? (editBase.job.scenes || []).filter((y) => y.image === id).map((y) => y.text) : x.pic === null && pv?.stage === "drawing" && x.pv?.key && pvTextOf.current[id] ? [pvTextOf.current[id]] : [];
    return was.length > 0 && was.every((t) => newTalk(x.text, t));
  }).map(({ i }) => i);
  const pvTextOf = useRef({}); // the words each picture was drawn for
  useEffect(() => { if (!editBase) scenes.forEach((x) => { if (x.pic === null && x.pv?.key && !pvTextOf.current[x.pv.key]) pvTextOf.current[x.pv.key] = x.text; }); }, [scenes, editBase]);
  const talkPanel = () => {
    const l = isVoice || kind === "ad" ? [] : oldPicture();
    if (!l.length) return null;
    const seen = () => setTalkSeen((o) => ({ ...o, ...Object.fromEntries(l.map((i) => [`${picId(scenes[i])}|${scenes[i].text}`, true])) }));
    return (
      <div className="rounded-2xl border-2 border-sun p-4" data-old-pictures>
        <p className="text-lg font-extrabold">🖼️ {l.length === 1 ? `Scene ${l[0] + 1} has new words, but its old picture` : `${l.length} scenes have new words, but their old pictures`}</p>
        <p className="mt-1 text-sm font-semibold text-muted">{l.length > 1 ? `Scenes ${l.map((i) => i + 1).join(", ")}. ` : ""}Our AI looks if the picture still fits what the narrator says now. Checking is free.</p>
        <div className="mt-3 flex flex-wrap gap-2"><button type="button" className="btn-brand py-2" disabled={Boolean(chkBusy) || Boolean(chk && !chk.done)} onClick={() => { seen(); checkAll(l); }}>🔍 Check {l.length === 1 ? "this picture" : `these ${l.length} pictures`}</button>
          <button type="button" className="btn-line py-2" onClick={seen}>They are right, keep them</button></div>
      </div>
    );
  };
  const borrow = (i, k) => { // ↔ the picture of the scene before / after
    const from = scenes[k];
    setScene(i, { pic: from.pic ?? null, pv: from.pv ? { ...from.pv } : null, real: Boolean(from.real), motion: false, move: from.move === "pan_left" ? "pan_right" : "pan_left" });
    setChk((o) => (o ? { ...o, fixed: { ...o.fixed, [i + 1]: "ok" } } : o));
  };
  const canBorrow = (k) => scenes[k] && !scenes[k].footage && (scenes[k].pic !== null && scenes[k].pic !== undefined ? true : Boolean(scenes[k].pv?.key));
  async function fixProblems(list) { // 🔄 3 at a time
    const queue = [...list];
    const one = async () => {
      while (queue.length) {
        const p = queue.shift();
        const i = p.n - 1;
        setChk((o) => ({ ...o, fixed: { ...o.fixed, [p.n]: "fixing" } }));
        const ok = scenes[i].pic !== null ? await fixOwnPicture(i, p.why, false, true) : (redrawScene(i, p.why, true), true);
        setChk((o) => ({ ...o, fixed: { ...o.fixed, [p.n]: ok === false ? "failed" : "ok" } }));
      }
    };
    await Promise.all([one(), one(), one()]);
  }
  async function fixOwnPicture(i, ask, fresh = false, quiet = false) { // 🔄 Dec 18: fix ANY scene picture (edit mode, uploads); 🆕 fresh = new from the story
    const s = scenes[i];
    if (!quiet) lookSimilar(i, ask);
    setScene(i, { pfBusy: true, pfErr: "", fixOpen: false, fixAsk: "" });
    try {
      const key = await sceneKey(s);
      const r = await startPicFix({ key, fix: ask, text: s.text, style: lookNow, look_ref: lookPic?.key || "", fresh, cast: castOf(title) });
      for (let k = 0; k < 60; k++) {
        await new Promise((ok) => setTimeout(ok, 4000));
        const g = await getPicFix(r.id);
        if (g.status === "done") {
          const at = picsRef.current.length;
          picsRef.current = [...picsRef.current, g.url];
          setPics((p) => [...p, g.url]);
          setLibKeys((m) => ({ ...m, [g.url]: g.key }));
          setScene(i, { pic: at, pfBusy: false });
          return true;
        }
        if (g.status === "failed") throw new Error(g.error);
      }
      throw new Error("It took too long. Please try again.");
    } catch (e) { setScene(i, { pfBusy: false, pfErr: e.message }); setPvErr(`Scene ${i + 1}: ${e.message}`); return false; }
  }
  const redrawScene = (i, fix, quiet = false) => {
    const j0 = (pv?.texts || []).indexOf(scenes[i].text);
    const j = j0 >= 0 ? j0 : (pv?.texts || []).length === scenes.length ? i : -1; // (the scene's words were changed after drawing)
    if (j < 0) { setPvErr("This scene changed after the pictures were drawn — upload a picture, or draw the pictures again."); return; }
    const before = scenes[i].pv, clip = scenes[i].footage ? { footage: scenes[i].footage, clipWas: scenes[i].clipWas } : {}; // (refused, e.g. drawn again 3 times already → the old picture comes back)
    setScene(i, { pv: null, wasPv: before || null, fixOpen: false, fixAsk: "" }); // (wasPv: the old picture stays visible under the loading)
    if (fix && !quiet) lookSimilar(i, fix);
    return redrawItem(`pic_${j}`, fix ? "" : scenes[i].draw || pv.scenes?.[j]?.own_draw || "", fix, i).then((ok) => { if (!ok) setScene(i, { pv: before, ...clip }); });
  };
  // 📷 Dec 25: the photos of one news story (Editor: under its box · Easy: in the chat)
  async function addBoxPics(i, files) {
    if (!signedIn()) return openGate("upload");
    const good = [...(files || [])].filter((f) => /^image\//.test(f.type));
    if (!good.length) { if (files?.length) setPvErr("Only pictures here (JPG, PNG or WEBP)."); return undefined; }
    setBoxBusy(i); setPvErr("");
    const urls = [];
    let bad = 0;
    for (const f of good.slice(0, 10)) { try { urls.push(await fileToDataUrl(f)); } catch (e) { bad += 1; } }
    if (bad) setPvErr(`${bad} picture${bad > 1 ? "s" : ""} could not be opened. Please save ${bad > 1 ? "them" : "it"} as JPG and try again.`);
    picsRef.current = [...picsRef.current, ...urls.filter((u) => !picsRef.current.includes(u))].slice(0, 120);
    setPics(picsRef.current);
    setBoxPics((l) => newsBoxes.map((_, k) => (k === i ? [...new Set([...(l[k] || []), ...urls])].slice(0, 10) : l[k] || [])));
    setBoxBusy(-1); setNewsWarn(false);
    return undefined;
  }
  const newsPhotoRow = (i) => (
    <div className="mt-2 flex flex-wrap items-center gap-2">
      {(boxPics[i] || []).map((u) => (
        <span key={u} className="relative block h-16 w-24 overflow-hidden rounded-lg border-2 border-line">
          <img src={u} alt="" className="h-full w-full object-cover" />
          <button type="button" aria-label="Remove this photo" className="absolute right-0.5 top-0.5 rounded-full bg-black/70 px-1.5 text-sm font-bold text-white" onClick={() => setBoxPics((l) => l.map((x, k) => (k === i ? x.filter((y) => y !== u) : x)))}>✕</button>
        </span>
      ))}
      <label className={`btn-line cursor-pointer py-2 text-sm ${newsWarn && !(boxPics[i] || []).length ? "border-accent text-accent" : ""}`}>{boxBusy === i ? "⏳ Adding…" : (boxPics[i] || []).length ? "📷 Add more" : "📷 Add my photos"}
        <input type="file" accept="image/*" multiple className="hidden" onChange={(e) => { const f = [...e.target.files]; e.target.value = ""; addBoxPics(i, f); }} />
      </label>
    </div>
  );
  const newsPhotosCard = () => ( // the same, for the Easy chat
    <div className="mt-3 grid gap-3">
      {newsBoxes.map((b, i) => b.trim() && (
        <div key={i} className="rounded-2xl border-2 border-line p-3">
          <p className="line-clamp-2 font-geez text-sm font-bold">📰 News {i + 1} · {b.trim().slice(0, 90)}</p>
          {newsPhotoRow(i)}
        </div>
      ))}
    </div>
  );
  const newsDrawPay = () => { const l = storyPics(), n = l.some((x) => x.length) ? l.filter((x) => !x.length).length : toDraw(); return owner ? `👑 our cost about ${money(n * pictureCost())}, customers pay ${money(n * picturePrice(kind))}` : account?.free_left > 0 ? "free" : `about ${money(n * picturePrice(kind))}`; };

  // 🔁 Dec 25 (Fik): one picture fixed → the others with the same people, place or thing: "fix them too?" (ticks + price, nothing by itself)
  const aiPic = (s) => (s.pic === null || s.pic === undefined ? Boolean(s.pv?.key) : /\/(prev|fix)-/.test(libKeys[pics[s.pic]] || ""));
  const picIs = (s) => (s.pic === null || s.pic === undefined ? s.pv?.key : libKeys[pics[s.pic]]) || "";
  async function lookSimilar(i, fix) {
    setSimFix(null);
    const was = picIs(scenes[i]); // (a shared picture is fixed together with its twin)
    const can = scenes.map((s, k) => ({ s, k })).filter(({ s, k }) => k !== i && aiPic(s) && !realPic(s) && picIs(s) !== was);
    if (!can.length) return;
    try {
      const g = await similarScenes({ n: i + 1, fix, scenes: scenes.map((s, k) => ({ n: k + 1, text: s.text, draw: s.draw || s.pv?.draw || "" })) });
      const seen = new Set();
      const rows = can.filter(({ s, k }) => { const key = picIs(s); if (!(g.scenes || []).includes(k + 1) || seen.has(key)) return false; seen.add(key); return true; }).map(({ k }) => k);
      if (rows.length) setSimFix({ i, fix, about: g.about || "", rows, off: {} });
    } catch (e) { /* only a help: the fix itself goes on */ }
  }
  async function fixSimilar() {
    const { fix, rows, off } = simFix;
    const queue = rows.filter((k) => !off[k]);
    setSimFix(null);
    const ask = `${fix.slice(0, 220)} (the same mistake as in another picture; keep everything else)`;
    const one = async () => { while (queue.length) { const k = queue.shift(); if (scenes[k].pic === null || scenes[k].pic === undefined) await redrawScene(k, ask, true); else await fixOwnPicture(k, ask, false, true); } };
    await Promise.all([one(), one(), one()]); // 3 at a time
  }
  function simPanel() {
    const s = simFix && scenes[simFix.i];
    if (!s || s.pfBusy || !picIs(s)) return null; // first the fixed picture, so they see that the fix is good
    const go = simFix.rows.filter((k) => !simFix.off[k] && scenes[k]);
    const paid = go.filter((k) => scenes[k].pic === null || scenes[k].pic === undefined).length;
    return (
      <div className="rounded-2xl border-2 border-sun bg-sun/5 p-4">
        <p className="text-lg font-extrabold">🔁 {simFix.rows.length} other picture{simFix.rows.length > 1 ? "s" : ""} may have the same problem{simFix.about ? ` (${simFix.about})` : ""}. Fix {simFix.rows.length > 1 ? "them" : "it"} too?</p>
        <p className="text-sm text-muted">First look at the new picture of scene {simFix.i + 1}. Then tap a picture that is good already, to leave it as it is.</p>
        <div className="mt-3 grid max-h-80 grid-cols-2 gap-2 overflow-y-auto sm:grid-cols-4">
          {simFix.rows.filter((k) => scenes[k]).map((k) => (
            <button key={k} type="button" aria-pressed={!simFix.off[k]} onClick={() => setSimFix((o) => ({ ...o, off: { ...o.off, [k]: !o.off[k] } }))}
              className={`relative aspect-video overflow-hidden rounded-lg border-4 ${simFix.off[k] ? "border-line opacity-50" : "border-sun"}`}>
              <img src={scenes[k].pic === null || scenes[k].pic === undefined ? scenes[k].pv?.url : pics[scenes[k].pic]} alt={`Scene ${k + 1}`} className="h-full w-full object-cover" />
              <span className="absolute left-1 top-1 rounded bg-black/70 px-1 text-xs font-bold text-white">{simFix.off[k] ? "keep" : "✅ fix"} · scene {k + 1}</span>
            </button>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" className="btn-brand py-2" disabled={!go.length} onClick={fixSimilar}>🔁 Yes, fix {go.length} picture{go.length === 1 ? "" : "s"} · {owner ? "👑 free for you" : paid ? money(paid * picturePrice(kind)) : "free"}</button>
          <button type="button" className="btn-line py-2" onClick={() => setSimFix(null)}>No, they are fine</button>
        </div>
        {owner && go.length > 0 && <p className="mt-1 text-xs font-bold text-muted">👑 our cost {money(go.length * pictureCost())} · customers pay {money(paid * picturePrice(kind))}</p>}
      </div>
    );
  }
  // 💰 Dec 25 (Fik): all pictures, or fewer — how many are drawn and what they cost, before anything is drawn
  const toDraw = () => (planSame() ? scenes.filter((x) => (x.pic === null || x.pic === undefined) && !x.footage).length : planParts().own.some(Boolean) ? planParts().own.filter((x) => !x).length : planParts().parts.filter((x) => !shotWait.current.some((w) => w.text === (x.text ?? x))).length);
  const all3d = () => toDraw() === 0 && (scenes.some((x) => x.footage?.shot) || shotWait.current.length > 0); // 🛠️ Dec 31: nothing to draw, every scene is 3D (or has a clip / photo)
  // // (scenes with an own photo cost nothing)
  function picCount(few, n = toDraw()) { return n - (few ? Math.floor(n / 3) : 0) + 3 + (hasBookends ? Number(Boolean(opening.on)) + Number(Boolean(closing.on)) : 0); } // (+ about 3 character / place cards, + opening and ending)
  const picPay = (few, n) => { const k = picCount(few, n); return owner ? `👑 our cost ${money(k * pictureCost())}, customers pay ${money(k * picturePrice(kind))}` : account?.free_left > 0 ? "free" : money(k * picturePrice(kind)); };
  function picAmount() {
    const n = toDraw();
    if (n < 4 || isVoice || editBase || (kind === "news" && newsMine && step < 4)) return null;
    return (
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {[[false, "🖼️ All pictures"], [true, "💰 Fewer pictures"]].map(([few, name]) => (
          <button key={name} type="button" className={`chip ${fewPics === few ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setFewPics(few)}>
            {fewPics === few ? "✅ " : ""}{name} · about {picCount(few, n)} · {picPay(few, n)}</button>
        ))}
        <span className="w-full text-xs text-muted">Fewer: a picture can stay for two scenes, and the camera turns halfway. It never comes back later.</span>
      </div>
    );
  }
  const pvFailed = pv?.stage === "drawing" ? (pv.scenes || []).filter((x) => x.draw && x.status === "failed").length + (pv.characters || []).filter((c) => c.status === "failed").length : 0;
  const pvReady = pv?.scenes ? pv.scenes.filter((x) => x.status === "done").length + (pv.characters || []).filter((c) => c.status === "done").length : 0;
  const pvPay = (pv?.scenes ? pv.scenes.filter((x) => x.draw).length + (pv.characters || []).length : 0) - (pv?.shared || 0); // 💰 really drawn (a shared picture once)
  const pvAgain = scenes.length >= 4 && Boolean(pv?.fewer) !== fewPics ? picCount(fewPics) : pvPay + (hasBookends ? 2 : 0); // 🔄 what "Draw all again" draws now
  const pvTotal = pv?.scenes ? pv.scenes.filter((x) => x.draw).length + (pv.characters || []).length : 0;
  // ⏳ Dec 21 (Fik: "is it changing or done? add a loading"): what is drawn RIGHT NOW (only the samples until the OK)
  const pvNow = pv?.scenes ? pv.scenes.map((x, k) => ({ ...x, k })).filter((x) => x.draw && !(pv.approved === false && !(pv.samples || []).includes(x.k))) : [];
  const pvFirst = Boolean(pv?.quick && !pv.approved), pvNowTotal = pvNow.length + (pvFirst ? 0 : (pv?.characters || []).length);
  const pvNowReady = pvNow.filter((x) => ["done", "failed"].includes(x.status)).length + (pvFirst ? 0 : (pv?.characters || []).filter((c) => ["done", "failed"].includes(c.status)).length);
  // 🖼️ Dec 23 (Fik, RSF: the video came out with NO pictures): scenes without any picture for THIS story
  const noPicture = isVoice || editBase ? 0 : scenes.filter((x) => (x.pic === null || x.pic === undefined) && !x.pv?.key && !(x.draw || "").trim()).length;
  const pvWorking = Boolean(pv) && pvFor === storySig && (pv.stage === "describing" || (pv.stage === "drawing" && !pvDone(pv)));
  // 🧁 Dec 21 (Fik): the sample pictures in one place (box on the storyboard + the pop-up that opens by itself)
  async function approveSamples() {
    try { await approvePreview(pv.id); setPv((o) => ({ ...o, approved: true, scenes: [...o.scenes] })); setSamplePop(false); } catch (e) { setPvErr(e.message); }
  }
  function renderSamples() {
    return (
          <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-3">
        {(pv.samples || []).map((j, k) => {
          const i = scenes.findIndex((x) => x.text === (pv.texts || [])[j]);
          const sc = scenes[i];
          const url = sc ? (sc.pic !== null && sc.pic !== undefined ? pics[sc.pic] : sc.pv?.url) : null;
          return (
            <div key={j} className="rounded-xl border border-line p-2">
              <button type="button" className="relative block aspect-video w-full overflow-hidden rounded-lg bg-soft" onClick={() => url && setSampleZoom(k)}>
                {url && ["drawing", "waiting"].includes(pv.scenes?.[j]?.status) && <span className="absolute inset-x-0 bottom-0 z-10 bg-black/70 py-1 text-center text-xs font-extrabold text-sun">⏳ New picture coming…</span>}
                {url ? <img src={url} alt={`Scene ${j + 1}`} className="h-full w-full object-cover" /> : <span className="text-sm font-bold text-brand">⏳ Drawing…</span>}
              </button>
              <p className="mt-1 line-clamp-2 font-geez text-xs"><b>Scene {j + 1}</b> · {sc?.text}</p>
              {i >= 0 && url && <button type="button" className="mt-1 text-xs font-extrabold text-brand"
                onClick={() => { setSampleZoom(null); setSamplePop(false); setScene(i, { fixOpen: true }); setTimeout(() => document.getElementById(`scene-${i + 1}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 50); }}>🔄 Fix this one</button>}
              {i >= 0 && url && sc.pic === null && sc.pv?.key && ( // ✏️ Dec 23 (Easy + Editor): what is wrong — one tap, only this picture is redrawn
                <div className="mt-1 flex flex-wrap gap-1">
                  {FIX_REASONS.map(([label, why]) => (
                    <button key={label} type="button" className="rounded-full border border-line px-2 py-0.5 text-[11px] font-bold hover:border-brand" onClick={() => redrawScene(i, why)}>{label}</button>
                  ))}
                  <label className="cursor-pointer rounded-full border border-line px-2 py-0.5 text-[11px] font-bold hover:border-brand">📷 My own picture
                    <input type="file" accept="image/*" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; ownPicture(i, f); }} />
                  </label>
                </div>
              )}
            </div>
          );
        })}
      </div>
    );
  }
  // 🔔 Dec 23 (Fik): samples ready while the customer looks at another tab → the tab title says so + a soft sound (Easy + Editor)
  const samplesReady = Boolean(pv?.id && pv.approved === false && pvFor === storySig && pvDone(pv));
  useEffect(() => {
    if (!samplesReady || typeof document === "undefined") return undefined;
    const old = document.title;
    if (document.hidden) {
      document.title = "✅ Your pictures are ready — HehuLab";
      try {
        const ac = new (window.AudioContext || window.webkitAudioContext)();
        [660, 880].forEach((f, k) => { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f; g.gain.value = 0.06;
          o.connect(g); g.connect(ac.destination); o.start(ac.currentTime + k * 0.18); o.stop(ac.currentTime + k * 0.18 + 0.15); });
      } catch (e) { /* no sound: fine */ }
    }
    const back = () => { if (!document.hidden) document.title = old; };
    document.addEventListener("visibilitychange", back);
    return () => { document.removeEventListener("visibilitychange", back); document.title = old; };
  }, [samplesReady]);
  // 🪟 Dec 21 (Fik: "a first-time user must SEE the first step"): when the samples are ready, they open by themselves once
  const samplePopShown = useRef({});
  useEffect(() => {
    if (!flowOn && pv?.id && pv.approved === false && pvFor === storySig && pvDone(pv) && !samplePopShown.current[pv.id]) {
      samplePopShown.current[pv.id] = true;
      setSamplePop(true);
    }
  }); // eslint-disable-line react-hooks/exhaustive-deps
  const pvPanel = pvShow && signedIn() ? (
    <div className="card p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <p className="text-lg font-extrabold">👥 Your characters <span className="text-sm font-bold text-muted">· every picture is drawn from them, so they look the same in every scene</span></p>
        {pv && pvFor !== storySig && <button className="btn-brand py-2" onClick={() => startDrawing()}>🎨 Draw the pictures for my new story</button>}
        {pv?.stage === "failed" && pvFor === storySig && <button className="btn-brand py-2" onClick={() => startDrawing()}>🎨 Draw the pictures again</button>}
        {!pv && !(guides.sig === guideSig && ["ask", "reading"].includes(guides.status)) && <button className="btn-brand py-2" onClick={() => startDrawing()}>🎨 Draw my pictures</button>}
        {scenes.some((x) => x.pv?.url || (x.pic !== null && x.pic !== undefined)) && ( // 👁️ Dec 23: every picture big, one by one
          <button className="btn-line py-2" onClick={() => setLookAt(scenes.findIndex((x) => x.pv?.url || (x.pic !== null && x.pic !== undefined)) + 1)}>👁️ View pictures one by one</button>
        )}
      </div>
      {(!pv || pvFor !== storySig || pv.stage === "failed") && picAmount()}
      {guidesPanel()}
      {pv?.stage === "describing" && <p className="text-muted"><span className="inline-block animate-spin">⏳</span> Our AI is reading your story and meeting your characters…</p>}
      {pv?.characters?.length > 0 && (
        <div className="flex flex-wrap gap-4">
          {pv.characters.map((c, k) => (
            <div key={c.id} className="w-40 text-center">
              <div className="flex aspect-square items-center justify-center overflow-hidden rounded-2xl bg-soft">
                {c.url ? <img src={c.url} alt={c.name} className="h-full w-full object-cover" />
                  : <span className="text-sm text-muted">{c.status === "failed" ? "could not draw" : <><span className="inline-block animate-spin">⏳</span> drawing…</>}</span>}
              </div>
              <p className="mt-1 font-extrabold">{c.kind === "place" ? "📍 " : c.kind === "thing" ? "🧺 " : ""}{c.name}</p>
              {c.cast && <p className="text-xs font-bold text-good">🎭 same as in your earlier part</p>}
              {c.status === "done" && <button className="text-xs font-extrabold text-brand" onClick={() => redrawItem(`char_${k}`)}>🔄 Draw again</button>}
              {c.status === "done" && pv?.id && ( // 🎭 Dec 22: the customer's own photo as this card
                <label className="block cursor-pointer text-xs font-extrabold text-brand">📷 Use my photo
                  <input type="file" accept="image/*" className="hidden" onChange={async (e) => {
                    const f = e.target.files?.[0];
                    if (!f) return;
                    try { const key = await uploadPicture(f); const v = await setPreviewCard(pv.id, `char_${k}`, key); setPv((o) => ({ ...o, characters: v.characters || o.characters })); }
                    catch (err) { setPvErr(err.message); }
                  }} />
                </label>
              )}
            </div>
          ))}
        </div>
      )}
      {pv?.stage === "drawing" && pv.characters?.length === 0 && <p className="text-sm text-muted">No repeating characters in this story — each scene is drawn on its own.</p>}
      {pv?.stage === "drawing" && (
        <p className={`mt-3 font-bold ${pvDone(pv) && pv.approved === false ? "rounded-xl border-2 border-sun bg-sun/10 p-3 text-base text-ink" : "text-sm text-muted"}`}>{pvDone(pv) ? (pv.approved === false ? `⏳ Waiting for you — confirm the ${(pv.samples || []).length} sample pictures below (✅ Yes), so we draw the other ${Math.max(0, (pv.scenes || []).filter((x) => x.draw).length - (pv.samples || []).length)}.` : "✅ All pictures are drawn — check each scene below. Not right? Press 🔄 Fix the picture under it.")
          : `🎨 Drawing your pictures… ${pvReady} of ${pvTotal} ready (about ${Math.max(1, Math.ceil(((pvTotal - pvReady) / 5) * 0.7))} more minute(s) — you can leave this page and come back)`}
          {owner && pv.cost_usd !== undefined ? <span className="ml-2">👑 our picture cost so far ${pv.cost_usd.toFixed(2)}</span> : null}</p>
      )}
      {pv?.stage === "drawing" && pv.approved === false && ( // ✅ Dec 18: approve the look on the sample scenes first
        <div className="mt-3 rounded-2xl border-2 border-sun p-3">
          <p className="font-bold">✅ First, {(pv.samples || []).length} sample scenes ({(pv.samples || []).map((x) => x + 1).join(", ")}) — check that the people, places and look are right.</p>
          <p className="text-sm text-muted">Click a picture to see it big. Not right? Press 🔄 Fix under it. Only when you say yes are the other {Math.max(0, scenes.length - (pv.shared || 0) - (pv.samples || []).length)} drawn.</p>
          {/* 🧁 Dec 21 (Fik: "the samples are hidden between the scenes — let me check them one by one in one place") */}
          {renderSamples()}
          {samplePop && sampleZoom === null && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6" onClick={() => setSamplePop(false)}>
              <div className="max-h-[92vh] w-full max-w-5xl overflow-y-auto rounded-2xl bg-[#111c33] p-6" onClick={(e) => e.stopPropagation()}>
                <p className="text-2xl font-extrabold text-white">✅ Step 1 · Check your first {(pv.samples || []).length} pictures</p>
                <p className="mt-1 text-sm text-white/80">These samples show how your whole video will look. Click a picture to see it big.
                  All good? Press <b>Yes</b> and we draw the other {Math.max(0, scenes.length - (pv.shared || 0) - (pv.samples || []).length)}. Not right? Press 🔄 Fix under it.</p>
                {renderSamples()}
                <div className="mt-4 flex flex-wrap gap-2">
                  <button className="btn-brand py-2" onClick={approveSamples}>✅ Yes, these look right — draw the rest</button>
                  <button className="btn-line bg-white py-2" onClick={() => setSamplePop(false)}>I'll check them on the page first</button>
                </div>
                <label className="mt-3 flex items-center gap-2 text-xs font-semibold text-white/70">
                  <input type="checkbox" defaultChecked={(() => { try { return localStorage.getItem("hehu-skip-samples") === "1"; } catch (e) { return false; } })()}
                    onChange={(e) => { try { localStorage.setItem("hehu-skip-samples", e.target.checked ? "1" : "0"); } catch (x) { /* fine */ } }} />
                  Skip this check next time (draw all pictures at once)
                </label>
              </div>
            </div>
          )}
          {sampleZoom !== null && (() => { // 🔍 one sample big, ← → to the next
            const list = pv.samples || [];
            const j = list[sampleZoom];
            const i = scenes.findIndex((x) => x.text === (pv.texts || [])[j]);
            const sc = scenes[i];
            const url = sc ? (sc.pic !== null && sc.pic !== undefined ? pics[sc.pic] : sc.pv?.url) : null;
            return (
              <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6" onClick={() => setSampleZoom(null)}>
                <div className="w-full max-w-5xl" onClick={(e) => e.stopPropagation()}>
                  {url && <img src={url} alt="" className="max-h-[70vh] w-full rounded-xl object-contain" />}
                  <p className="mt-3 font-geez text-lg text-white"><b>Scene {j + 1}</b> · {sc?.text} <span className="text-sm text-white/60">({sampleZoom + 1} of {list.length})</span></p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <button className="btn-line bg-white py-2" disabled={sampleZoom === 0} onClick={() => setSampleZoom(sampleZoom - 1)}>← Back</button>
                    <button className="btn-line bg-white py-2" disabled={sampleZoom === list.length - 1} onClick={() => setSampleZoom(sampleZoom + 1)}>Next →</button>
                    {i >= 0 && <button className="btn-brand py-2" onClick={() => { setSampleZoom(null); setSamplePop(false); setScene(i, { fixOpen: true }); setTimeout(() => document.getElementById(`scene-${i + 1}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 50); }}>🔄 Fix this one</button>}
                    <button className="btn-line bg-white py-2" onClick={() => setSampleZoom(null)}>✕ Close</button>
                  </div>
                </div>
              </div>
            );
          })()}
          <button className="btn-brand mt-3 py-2" onClick={approveSamples}>
            ✅ Yes, this look is right — draw the rest</button>
        </div>
      )}
      {pv?.stage === "drawing" && pvDone(pv) && pvFailed > 0 && !pv.free_limit && ( // 🔁 Dec 18: some could not be drawn (e.g. the AI credit ran out) — free, once more
        <p className="mt-3 text-sm font-bold text-accent">⚠️ {pvFailed} picture{pvFailed > 1 ? "s" : ""} could not be drawn (those scenes keep their old picture).{" "}
          <button className="font-extrabold text-brand underline" onClick={async () => { try { await retryPreview(pv.id); setPv((o) => ({ ...o, scenes: o.scenes.map((x) => (x.status === "failed" ? { ...x, status: "drawing" } : x)), characters: (o.characters || []).map((x) => (x.status === "failed" ? { ...x, status: "drawing" } : x)) })); } catch (e) { setPvErr(e.message); } }}>🔁 Try them again (free)</button></p>
      )}
      {pv?.stage === "drawing" && pvDone(pv) && pvFor === storySig && !drawAllAsk && ( // 🔄 Dec 18: not happy with all of them? draw everything again
        <button className="mt-3 text-sm font-extrabold text-brand" onClick={() => setDrawAllAsk(true)}>🔄 Draw all pictures again (new characters too)</button>
      )}
      {drawAllAsk && (
        <div className="mt-3 rounded-2xl border-2 border-sun p-3">
          <p className="font-bold">Draw all {pvAgain} pictures again? It adds {money(pvAgain * picturePrice(kind))} to this video
            {owner ? <span className="text-muted"> · 👑 our cost {money(pvAgain * pictureCost())}</span> : null}.
            Your pictures now stay until each new one is ready.</p>
          {picAmount()}
          <div className="mt-2 flex gap-2">
            <button className="btn-brand py-2" onClick={() => makePreview(true)}>Yes, draw them again</button>
            <button className="btn-line py-2" onClick={() => setDrawAllAsk(false)}>Cancel</button>
          </div>
        </div>
      )}
      {pv?.stage === "drawing" && pvDone(pv) && pvFor === storySig && ( // 🗣️ Dec 19: change ALL pictures with one sentence
        <div className="mt-3 rounded-2xl border border-line p-3">
          <p className="text-sm font-extrabold">🗣️ Change all pictures with one sentence</p>
          <div className="mt-2 flex flex-wrap gap-2">
            <input className="input flex-1 py-2 font-geez" value={wishAll} maxLength={300} onChange={(e) => setWishAll(e.target.value)}
              placeholder="e.g. make every picture daylight · the king wears a red robe · less golden, more natural" />
            <button className="btn-brand py-2" disabled={!wishAll.trim()} onClick={() => setWishAsk(true)}>Change them all</button>
          </div>
          {wishAsk && (
            <div className="mt-2 rounded-xl border-2 border-sun p-3 text-sm">
              <p className="font-bold">Draw all {pvAgain} pictures again with “{wishAll.trim()}”? It adds {money(pvAgain * picturePrice(kind))} to this video
                {owner ? <span className="text-muted"> · 👑 our cost {money(pvAgain * pictureCost())}</span> : null}. Your pictures now stay until each new one is ready.</p>
              <div className="mt-2 flex gap-2">
                <button className="btn-brand py-2" onClick={() => makePreview(true, wishAll.trim())}>Yes, change them all</button>
                <button className="btn-line py-2" onClick={() => setWishAsk(false)}>Cancel</button>
              </div>
            </div>
          )}
        </div>
      )}
      {pvErr && <p className="mt-2 text-sm font-bold text-accent">{pvErr}</p>}
    </div>
  ) : null;

  function buildPlan(keepLong = noSplit) {
    const { parts, drawsNow, nSplit, np, story, own } = planParts(keepLong);
    const mine = own.some(Boolean); // 📷 news with photos of its own
    setNextPart(np);
    setSplitCount(nSplit);
    // 🎥 Dec 24: the number of moving scenes picked in the chat also counts with own pictures ("None" still made one AI video)
    const motion = motionWant.current === null ? motionPlan(parts.length, kind) : parts.map((_, i) => i < motionWant.current);
    const aiDraw = (i) => drawsNow[i] || "";
    setScenes(parts.map((t, i) => ({
      text: t,
      pic: mine ? (own[i] ? pics.indexOf(own[i]) : null) : pics.length ? i % pics.length : null,
      draw: mine ? (own[i] ? "" : aiDraw(i)) : pics.length ? "" : aiDraw(i), // 🎨 no pictures of their own: our AI draws this one
      motion: motion[i] && (mine ? (own[i] ? motionWant.current !== null : Boolean(aiDraw(i))) : pics.length > 0 || Boolean(aiDraw(i))), // (a real news photo never moves by itself)
      ...(mine && own[i] && (own[i] === own[i - 1] || own[i] === own[i + 1]) ? { move: parts.slice(0, i).filter((_, k) => own[k] === own[i]).length % 2 ? "pan_left" : "pan_right" } : {}), // one photo for several scenes: the camera turns
      prompt: "",
      seconds: 5,
      headline: kind === "news" && story[i] !== story[i - 1] ? autoHeadline(t) : "",
      newsNo: kind === "news" ? story[i] : null,
      sub: splitScenes(subText || "")[i] || "", // 🔤 the English line for this scene
    })).map((x) => { const c = scenes.find((y) => y.footage && y.text === x.text); const w = !c && shotWait.current.find((y) => y.text === x.text); return c ? withClip(x, { footage: c.footage, image: c.pv.key, url: c.pv.url }) : w ? withClip(x, w.t) : x; }).map((x) => { const k = scenes.find((y) => y.clock && y.text === x.text); return k ? { ...x, clock: k.clock } : x; })); // 🎞️ a clip stays with its words
    setPlanFor(text + "|" + pics.length + "|" + subText + "|" + drawText + newsSig());
  }
  // 📷 the photos of each written news, in the order of the stories
  function storyPics() { return ((kindRef.current || kind) === "news" ? newsBoxes.map((b, i) => [b, (boxPics[i] || []).filter((u) => pics.includes(u))]).filter(([b]) => b.trim()).map(([, l]) => l) : []); }
  function newsSig() { const l = storyPics(); return l.some((x) => x.length) ? `|news:${l.map((x) => x.map((u) => pics.indexOf(u)).join(".")).join(",")}:${newsMineRef.current ? 1 : 0}` : ""; }
  function newsGaps() { const l = storyPics(); return (l.some((x) => x.length) || !pics.length) && newsMineRef.current ? l.map((x, i) => (x.length ? 0 : i + 1)).filter(Boolean) : []; } // news without a photo
  // 🐞 Dec 25: a picture added to ONE scene is no reason to build all scenes again (the drawn pictures were lost on "Make it")
  function planSame() { return scenes.length > 0 && planFor.startsWith(text + "|") && planFor.endsWith("|" + subText + "|" + drawText + newsSig()) && (Boolean(newsSig()) || !/\|news:[\d.,]*:[01]$/.test(planFor)); }
  function planParts(keepLong = noSplit) { // 📏 the scenes the story becomes (Dec 23: the chat's graphics use the same ones)
    const all = splitScenes(text);
    let cut = all.length; // 📏 Dec 22: stop at 40 minutes — the rest is kept for the next part
    for (let i = 0, acc = 0; i < all.length; i++) {
      acc += Math.max(readSeconds(all[i], kind || "movie", brand.speed || 1), 3);
      if (acc > PART_SECONDS && i > 0) { cut = i; break; }
    }
    const subAll = splitScenes(subText || "");
    const np = (cut < all.length ? { text: all.slice(cut).join("\n\n"), draws: draws.length === all.length ? draws.slice(cut) : [],
      sub: subAll.length === all.length ? subAll.slice(cut).join("\n\n") : "", from: cut + 1, total: all.length } : null);
    let parts = all.slice(0, cut);
    let drawsNow = draws.length === all.length ? draws.slice(0, cut) : [];
    // ✂️ Dec 22 (approved Dec 21): a scene whose voice is longer than ~10 s is cut at a sentence into 2–3 scenes, so
    // every picture stays on screen a good time (each new scene gets its own picture). Undo: "Keep long scenes".
    let nSplit = 0;
    const photos = storyPics();
    const oneEach = photos.length === all.length; // (one long news without empty lines is cut into pieces: all the same story)
    let story = parts.map((_, i) => (oneEach ? i + 1 : 1));
    if (!keepLong && !subText.trim() && !isVoice) {
      const p2 = [], d2 = [], s2 = [];
      parts.forEach((t, i) => {
        const secs = readSeconds(t, kind || "movie", brand.speed || 1);
        const found = matchSentences(t), sents = found.length ? found : [t];
        const want = Math.ceil((photos[story[i] - 1]?.length || 0) / (oneEach ? 1 : parts.length)); // 📷 more photos than scenes: the news gets more scenes
        if ((secs <= 12 && want < 2) || sents.length < 2) { p2.push(t); d2.push(drawsNow[i] || ""); s2.push(story[i]); return; }
        const pieces = Math.min(sents.length, Math.max(want, secs > 12 ? Math.min(3, Math.ceil(secs / 10)) : 1));
        const per = Math.ceil(sents.length / pieces);
        for (let k = 0; k < sents.length; k += per) { p2.push(sents.slice(k, k + per).join(" ")); d2.push(k === 0 ? drawsNow[i] || "" : ""); s2.push(story[i]); }
        if (secs > 12) nSplit += 1;
      });
      parts = p2; drawsNow = draws.length ? d2 : []; story = s2;
    }
    const own = parts.map((_, i) => { // 📷 which photo shows on which scene
      const l = photos[story[i] - 1] || [], k = story.slice(0, i).filter((x) => x === story[i]).length, n = story.filter((x) => x === story[i]).length;
      return !l.length ? null : l.length >= n ? l[k] : newsMineRef.current ? l[Math.floor((k * l.length) / n)] : l[k] || null;
    });
    return { parts, drawsNow, nSplit, np, story, own };
  }

  // 💬 Dec 23 (Fik): the Easy chat asks, one by one: 1 the script · 2 a woman or a man narrates · 3 the logo ·
  // 4 the graphics it found (a preview, left/right) · 5 draw the pictures. Every step is a tap; nothing pays by itself.
  const KIND_WORDS = [["docu", /documentar|ዶክመንታሪ|ዶኩመንታሪ|ዘጋቢ/i], ["news", /\bnews\b|ዜና/i], ["anim", /cartoon|animation|ካርቱን|ኣኒሜሽን/i],
    ["ad", /\badvert|\bads?\b|commercial|ምልክታ|ማስታወቂያ/i], ["movie", /\bstory\b|\bmovie\b|ዛንታ|ፊልም/i]];
  // 🐞 Dec 28 (Fik chose Documentary, tapped "I'll type the story" → the film became a Story): the word "story" or "movie" alone never changes a kind that is
  // already chosen; "make it a story instead" does.
  const kindSaid = (t) => KIND_WORDS.filter(([, re]) => re.test(t)).map(([id]) => id)
    .filter((id) => id !== "movie" || !(kindRef.current || kind) || /\b(change|switch|instead|rather|make (it|this) (a|an|into))\b/i.test(t));
  const LANG_WORDS = [["ti", /tigrinya|ትግርኛ/i], ["am", /amharic|ኣምሓርኛ|አማርኛ/i], ["so", /somali|soomaali/i], ["sw", /swahili|kiswahili/i], ["en", /\benglish\b/i]];
  // 🎬🎵 Dec 23 (Fik): before drawing, the chat asks how many scenes move and which music (intro / outro too)
  // 📝 Dec 25: the title is the big text on the thumbnails and the Short — a pasted story had none
  const titleAsk = () => ({ text: "What is the title? It is the big text on your thumbnails and your Short.", typed: "title_is",
    chips: [...(title.trim() ? [{ label: `✅ Keep “${title.trim()}”`, act: { do: "title_is", text: title.trim() } }] : []),
      ...titleTips.current.filter((x) => x !== title.trim()).map((x) => ({ label: x, act: { do: "title_is", text: x } })),
      { label: "🚫 Go on without a title", act: { do: "title_is", text: "" } }] });
  function findTitles(t, lg, kd) { // asked for in the background: ready long before the question comes
    titleTips.current = [];
    const mine = (titleRun.current += 1);
    titleIdeas(lg, kd, t).then((r) => { if (mine === titleRun.current) titleTips.current = r.titles || []; }).catch(() => {});
  }
  function isNews() { return (kindRef.current || kind) === "news"; }
  const allMine = () => { const o = planParts().own; return o.length > 0 && o.every(Boolean); }; // 📷 every scene has a photo of the customer
  const newsPicsAsk = (price = true) => ({ text: "📷 Do you have photos for your news? Add them here, under each news.", card: "newsPhotos",
    chips: [{ label: "✅ Go on with my photos", act: { do: "news_pics", mine: true } }, { label: `🎨 AI draws the missing ones${price ? ` · ${newsDrawPay()}` : ""}`, act: { do: "news_pics", mine: false } }] });
  // 📈 Dec 26 (Fik: "the big graphic in the center… ask us on the prompt: numbers, or X and Y"): its own question, with a picture of each
  const BIG = { ring: ["⭕", "circle with %"], count: ["🔢", "counting number"], line: ["📈", "graph with X and Y"], bar: ["📊", "bar chart to compare"] };
  const BIG_DEMO = [{ type: "ring", percent: 67 }, { type: "count", to: 250 }, { type: "line", points: [{ x: "2023", y: 10 }, { x: "2024", y: 25 }, { x: "2025", y: 45 }] }, { type: "bar", bars: [{ label: "A", value: 40 }, { label: "B", value: 25 }, { label: "C", value: 12 }] }].map((g) => ({ demo: true, gfx: { ...g, spot: "middle" } }));
  const bigOnes = (list) => (list.some((x) => x.gfx) ? list.map((x, i) => ({ n: i + 1, gfx: x.gfx, ask: x.gfxAsk })) : gfxFound.current).filter((x) => BIG[x.gfx?.type] && !noNumber(x.gfx, x.ask));
  const bigAsk = (list = scenes) => {
    const l = bigOnes(list), kinds = Object.keys(BIG).filter((k) => l.some((x) => x.gfx.type === k)), it = l.length === 1 ? "it" : `all ${l.length}`;
    return { text: l.length ? `📈 BIG moving graphic in the MIDDLE of the picture: your video has ${kinds.map((k) => `${l.filter((x) => x.gfx.type === k).length} ${k === "count" && l.every((x) => x.gfx.type !== k || x.gfx.word) ? "big word" : BIG[k][1]}`).join(" + ")}. Show ${it} big in the middle?`
      : "📈 Do you want a BIG moving graphic in the MIDDLE of the picture? I found no numbers for one in your script, so you give me the numbers. This is how they look:",
      preview: l.length ? l.map((x) => ({ ...x, gfx: { ...x.gfx, spot: "middle" } })) : BIG_DEMO,
      chips: [...(l.length ? [{ label: `✅ Yes, show ${it} in the middle`, act: { do: "big_choice", pick: "middle" } }] : []),
        ...(kinds.length > 1 ? kinds.map((k) => ({ label: `${BIG[k][0]} Only the ${BIG[k][1]} in the middle`, act: { do: "big_choice", pick: k } })) : []),
        ...Object.keys(BIG).map((k) => ({ label: `➕ ${BIG[k][0]} Add a ${BIG[k][1]}`, act: { do: "big_add", type: k } })),
        l.length ? { label: "◥ Small, in the corner", act: { do: "big_choice", pick: "corner" } } : { label: "🚫 No big graphic", act: { do: "big_choice", pick: "none" } }] };
  };
  const bigNumbersAsk = (type) => ({ typed: "big_numbers", text: type === "ring" ? "⭕ What percent, and what is it? Type it like this:\n67 ሰራዊት ሱዳን" : type === "count" ? "🔢 Which number, and what is it? Type it like this:\n250 ተሽከርከርቲ\nNo exact number? Type the word: ኣማኢት በረራታት" : type === "bar" ? "📊 Type 2 to 6 names with their numbers, then what it is. Type it like this:\nሱዳን = 40, ግብጺ = 25, ኢትዮጵያ = 12, ነፈርቲ"
    : "📈 Type 2 to 6 years with their numbers, then what it is. Type it like this:\n2023 = 10, 2024 = 25, 2025 = 45, ስደተኛታት", chips: [{ label: "← Back", act: { do: "big_back" } }] });
  const bigSceneAsk = (g) => { // (nobody has to know a scene number: whole sentences to tap)
    const what = g.type === "count" ? g.word || g.to : g.type === "ring" ? `${g.percent}%` : "", said = what ? scenesWithNumbers(scenes).slice(0, 6) : [], l = said.length ? said : bigScenes(g, scenes);
    return { typed: "big_scene", text: `${what ? `Your voice never says ${what}. ${said.length ? "These sentences of your story have a number." : ""}` : ""} Tap the sentence where it should show.`.trim(), preview: [{ demo: true, mine: true, gfx: g }],
      chips: [...l.map((x) => ({ label: `“${x.text}”`, act: { do: "big_scene", text: String(x.i + 1), k: x.i + 1 } })), { label: "🚫 Leave it out", act: { do: "big_back" } }] };
  };
  const bigNew = useRef(null); // the graphic the customer is typing right now
  // 🎞️ Dec 27 (Fik: "can the AI find and ask the customer: I found free footage, do you want to add or decline?"): nothing found = no question
  function footOpen() { const f = footRef.current; return FOOT_ASK_KINDS.includes(kindRef.current || kind) && f.sig === footSig() && (f.status === "working" || (f.status === "done" && f.offers.length > 0)); }
  function footSig() { return `${kindRef.current || kind}|${scenes.map((x) => x.text).join("|")}`; }
  const footAsk = () => {
    const f = footRef.current, k = f.offers.length;
    if (f.status === "working") return { text: "🎞️ I am looking for free real clips for your film…", wait: true, chips: [{ label: "➡️ Go on without real clips", act: { do: "footage_no" } }] };
    return { text: `🎞️ I found ${k} free real clip${k === 1 ? "" : "s"} for your film. Do you want to add ${k === 1 ? "it" : "them"}? Play ${k === 1 ? "it" : "them"} first. A scene with a real clip needs no AI picture, so it costs nothing.`, card: "footage",
      chips: [{ label: k === 1 ? "✅ Yes, add it" : "✅ Yes, add the clips", act: { do: "footage_add" } }, { label: "🚫 No thanks, only AI pictures", act: { do: "footage_no" } }] };
  };
  const ASKS = [...(POINT_KINDS.includes(kindRef.current || kind) && !gfxLook.none ? [["big", () => bigAsk()]] : []), ["title", () => titleAsk()], ...(ai3dOpen() ? [["ai3d", () => ai3dAsk()]] : []), ["motion", () => motionAsk()], ["music", () => musicAsk()], ["subs", () => subsAsk()], ["bell", () => bellAsk()], ["openClose", () => openCloseAsk()],
    ...(footOpen() ? [["footage", () => footAsk()]] : [])];
  const ASK_NAMES = { big: "big graphic", title: "title", ai3d: "3D scenes", motion: "moving scenes", music: "music", subs: "subtitles", bell: "Subscribe", openClose: "opening and ending", footage: "free clips" }; // 🍰 Dec 31: he thought the title was forgotten
  const drawAsk = () => { // the next question that is still open + how many are left (Dec 25)
    if (threeAsk.current && (kindRef.current || kind) === "docu") { threeAsk.current = "draw"; return threeStart(); } // (the logo question was skipped: "my usual settings")
    const open = ASKS.filter(([k]) => !askedRef.current[k]);
    return open.length ? { ...open[0][1](), left: open.length, next: open.slice(1).map(([k]) => ASK_NAMES[k]).filter(Boolean) } : drawAskNow();
  };
  const subsAsk = () => { // 🔤 Dec 24 (Fik: "it never asked about subtitles")
    const sp = LANGS.find((x) => x.id === (langRef.current || lang))?.name || "the spoken language";
    return { text: "Which subtitles on the video?", chips: [
      { label: `🔤 ${sp}`, act: { do: "subs_choice", subs: "spoken" } }, ...((langRef.current || lang) !== "en" ? [
        { label: "🇬🇧 English", act: { do: "subs_choice", subs: "en" } }, { label: `🔤 Both (${sp} + English)`, act: { do: "subs_choice", subs: "both" } }] : []),
      { label: "🚫 No subtitles", act: { do: "subs_choice", subs: "none" } }] };
  };
  const bellAsk = () => ({ text: "Add a small YouTube “Subscribe” graphic? (6 seconds, near the start — free)",
    chips: [{ label: brand.name.trim() ? `✅ Yes, with “${brand.name.trim()}”` : "✅ Yes", act: { do: "bell_choice", on: true } },
      { label: brand.name.trim() ? "✏️ Another channel name" : "✅ Yes, with my channel name", act: { do: "bell_name_ask" } }, { label: "🚫 No", act: { do: "bell_choice", on: false } }] });
  const openCloseAsk = () => { // 🎬 Dec 24: the ready-made opening + ending, or the customer's own videos
    const cards = BOOKEND_KINDS.includes(kindRef.current || kind);
    const si = savedClip("intro"), so = savedClip("outro");
    const saved = [si && "intro", so && "outro"].filter(Boolean).join(" and ");
    return { text: `${saved ? `Use the same ${saved} as last time?` : "How should the video open and close?"}\nOnly upload a video you made or have the rights to use (up to 1 minute; 5–10 seconds works best).`, ...(saved ? { clip: { play: (si || so).play, name: (si || so).name } } : {}),
      chips: [...(saved ? [{ label: `✅ Yes, the same ${saved}`, act: { do: "open_close", pick: "own" } }] : []),
        { label: cards ? "✨ Ready-made opening + thank-you ending" : "✨ Start right away", act: { do: "open_close", pick: "ready" } },
        { label: "📼 Upload my own intro (it's mine)", act: { do: "pick_clip", part: "intro" } }, { label: "📼 Upload my own outro (it's mine)", act: { do: "pick_clip", part: "outro" } },
        ...(cards ? [{ label: "🚫 No opening, no ending", act: { do: "open_close", pick: "none" } }] : [])] };
  };
  // ⚡ Dec 24: one tap = the voice, logo, music, subtitles, graphics, Subscribe and intro / outro of my last video of this kind
  const usualOf = (kd, lg) => {
    const u = usual[kd];
    const v = u && voices.find((x) => x.id === u.voice && !isOldVoice(x.id));
    return v && (!v.langs || v.langs.includes(lg)) ? { ...u, voiceName: v.name } : null;
  };
  const usualWords = (u) => [`🎙️ ${u.voiceName}`, u.no_logo || !brand.logo ? "no logo" : "🏷️ logo", !u.music ? "no music" : u.music === "auto" ? "🎵 AI picks the music" : u.music === "ai" ? "🎼 new AI music" : "🎵 my song",
    u.subs === "none" ? "no subtitles" : u.subs === "both" ? "🔤 both subtitles" : u.subs === "en" ? "🔤 English subtitles" : "🔤 subtitles", u.yt_sub ? "🔔 Subscribe" : ""].filter(Boolean).join(" · ");
  const applyUsual = (u) => {
    setBrandState((b) => ({ ...b, voice: u.voice, music: ["", "auto", "ai"].includes(u.music) || tracks.some((t) => t.id === u.music) ? u.music : "auto", music_volume: u.music_volume || "low" }));
    setLogoSaid(true); setSubs(u.subs || "spoken"); setNoLogo(Boolean(u.no_logo)); setYtCopy(Boolean(u.youtube_copy)); setUprightCopy(Boolean(u.upright_copy)); setYtSub(Boolean(u.yt_sub)); setVoiceSaid(true);
  };
  const clipCost = account?.own_rate && delivery !== "fast" ? clipCostUsd(account.own_rate) : clipCostUsd(); // 🏔️ the owner's films are made in Oregon while it is tested
  // 🎥 Dec 25 (Fik: "what if there are 1000 pictures? 10, 50, 100… it should adjust"): the buttons grow with the film; any number can be typed
  const motionSteps = (n) => (n <= 10 ? [1, 3, 5] : n <= 50 ? [3, 5, 10, 20] : n <= 150 ? [5, 10, 25, 50] : [10, 25, 50, 100]).filter((k) => k < n);
  const motionWait = (k) => { // about 4 minutes a clip; other GPU machines help a film with much work (like helpers_worth on the server)
    const mach = k * 4 < 10 ? 1 : k * 4 < 18 ? 2 : k * 4 < 28 ? 3 : 4, m = (k * 4) / mach + (mach > 1 ? 3 : 0);
    return m < 90 ? `~${Math.round(m)} min` : `~${Math.round(m / 6) / 10} hours`; };
  // 🛠️ Dec 28 (Fik): one scene in real 3D (a military column, a border gate): picked here, or under any scene in the Editor
  const shotTexts = () => (scenes.length ? scenes.map((x) => x.text) : planParts().parts.map((x) => x.text ?? x));
  const shotAsk = () => ({ text: "🛠️ Pick your 3D scene. It moves in your finished film.", card: "shot3d", chips: [{ label: "✅ Add this 3D scene", act: { do: "shot_add" } }, { label: "← Back", act: { do: "shot_back" } }] });
  // 🤖🛠️ Dec 30 (Fik: "after they got all the information, they can create everything automated"): our AI picks the 3D scenes, the customer says yes once
  function ai3dSig() { return `${kindRef.current || kind}|${langRef.current || lang}|${scenes.length ? scenes.map((x) => x.text).join("|") : text}`; }
  function ai3dOpen() { // is there something to ask? (not started yet = it starts with the question)
    if (askedRef.current.ai3d || editBase || !SHOT_KINDS.includes(kindRef.current || kind) || !signedIn() || scenes.some((x) => x.footage?.shot) || shotWait.current.length) return false;
    const f = ai3dRef.current;
    return f.sig !== ai3dSig() || f.status === "working" || (f.status === "done" && f.offers.length > 0);
  }
  // 🛠️ Dec 31 (Fik: "if a customer wants every scene to be a 3D model, we have to give that option"): every = one 3D scene for EVERY scene of the film
  const ai3dRun = async (more = false, every = false) => {
    const sig = ai3dSig(), t = shotTexts(), mine = () => ai3dRef.current.sig === sig;
    setAi3d({ ...AI3D_EMPTY, sig, every, status: "working" });
    try {
      const l = await findShots(langRef.current || lang, kindRef.current || kind, t.map((x, i) => ({ text: x, skip: Boolean(scenes[i]?.footage || scenes[i]?.real) })), more, mine, every);
      if (mine()) { setAi3d({ ...AI3D_EMPTY, sig, every, status: "done", offers: l, texts: t }); addLost(l.lost); }
    } catch (e) { if (mine()) setAi3d({ ...AI3D_EMPTY, sig, every, status: "failed", error: e.message }); }
  };
  const ai3dOn = () => ai3dRef.current.offers.filter((x) => !ai3dRef.current.off[x.n]);
  const ai3dHoles = () => { const f = ai3dRef.current; return (f.texts || []).filter((t, i) => String(t || "").trim() && !scenes[i]?.footage && !scenes[i]?.real && !f.offers.some((x) => x.n === i + 1 && !f.off[x.n])).length; }; // scenes that stay without 3D
  const ai3dAsk = (more = false, every = false) => {
    if (ai3dRef.current.sig !== ai3dSig() || ai3dRef.current.status === "failed") setTimeout(() => ai3dRun(more, every), 0);
    if (ai3dRef.current.sig !== ai3dSig() || ai3dRef.current.status !== "done") return { text: every ? "🛠️ I am reading every scene of your story, to show the whole film in 3D…" : "🛠️ I am reading your story to find the scenes for 3D…", wait: "ai3d", chips: [{ label: "➡️ Go on without 3D", act: { do: "ai3d_no" } }] };
    const l = ai3dOn(), kd = kindRef.current || kind, top = [...l].sort((a, b) => b.best - a.best).slice(0, 1);
    if (ai3dRef.current.every) {
      const films = shotFilms(l).length, holes = ai3dHoles();
      return { text: `🛠️ Your film in 3D: ${l.length} scene${l.length === 1 ? "" : "s"}, made from ${films} different 3D film${films === 1 ? "" : "s"}.${films < l.length ? " A 3D film can show another moment on a second scene: that costs nothing more." : ""} When the words are about talks, people or numbers, we show the real place on the map.${holes ? ` ${holes} scene${holes === 1 ? " names" : "s name"} no place we can show, so ${holes === 1 ? "it gets an AI picture" : "they get AI pictures"}.` : ""}\nLook at them: is every place right? You can change or remove each one.`, card: "ai3d",
        chips: [{ label: holes ? "✅ Yes, add them" : "✅ Yes, the whole film in 3D", act: { do: "ai3d_yes" } }, { label: "⭐ Only the best scenes", act: { do: "ai3d_best" } }, { label: "🚫 No 3D", act: { do: "ai3d_no" } }] };
    }
    return { text: `🛠️ I read your story and picked ${l.length} scene${l.length === 1 ? "" : "s"} for real 3D. Look at ${l.length === 1 ? "it" : "them"}: is every place and every vehicle right? You can change or remove ${l.length === 1 ? "it" : "each one"}.`, card: "ai3d",
      chips: [{ label: l.length === 1 ? "✅ Yes, add it" : "✅ Yes, add them", act: { do: "ai3d_yes" } }, ...(l.length > 1 ? [{ label: `⭐ Only the best one (scene ${top[0].n})`, act: { do: "ai3d_yes", only: top[0].n } }] : []),
        { label: "🛠️ Every scene in 3D", act: { do: "ai3d_all" } }, { label: "✋ I pick one myself", act: { do: "shot_open" } }, { label: "🚫 No 3D", act: { do: "ai3d_no" } }] };
  };
  const ai3dAdd = async (list, say, words_ = null) => { // -> {done: [n], bad: [n], thumbs, error}
    const t = words_ || ai3dRef.current.texts || shotTexts(), got = {}, done = [], bad = [], thumbs = [], L = langRef.current || lang, cache = new Map();
    let error = "";
    for (const x of list) {
      say?.(`Adding the 3D scenes: ${done.length + bad.length + 1} of ${list.length}`);
      try { got[t[x.n - 1]] = await makeShot(x.shot, x.whole ?? wantsWhole(x.shot, t[x.n - 1], L), { lang: L, text: t[x.n - 1], part: x.part, cache }); if (x.maybe) got[t[x.n - 1]].footage.maybe = true; done.push(x.n); if (!thumbs.includes(got[t[x.n - 1]].url)) thumbs.push(got[t[x.n - 1]].url); } catch (e) { bad.push(x.n); error = e.message; }
    }
    if (scenes.length) setScenes((l) => l.map((y) => (got[y.text] && !y.footage ? withClip(y, got[y.text]) : y)));
    else shotWait.current = [...shotWait.current.filter((w) => !got[w.text]), ...Object.entries(got).map(([text_, t_]) => ({ text: text_, t: t_ }))];
    return { done, bad, thumbs, error };
  };
  const ai3dCard = () => <ShotOffers offers={ai3d.offers} off={ai3d.off} setOff={(f) => setAi3d((o) => ({ ...o, off: f(o.off) }))} onShot={(n, shot) => setAi3d((o) => ({ ...o, offers: o.offers.map((x) => (x.n === n ? { ...x, shot } : x)) }))} onWhole={(n, whole) => setAi3d((o) => ({ ...o, offers: o.offers.map((x) => (x.n === n ? { ...x, whole } : x)) }))}
    texts={ai3d.texts || []} kind={kind || "docu"} owner={owner} lang={lang} easy={!editor} />;
  const ai3dTotal = () => { const l = ai3d.offers.filter((x) => !ai3d.off[x.n]); const films = shotFilms(l).length; return l.length ? <p className="mt-3 text-base font-extrabold">{l.length} scene{l.length === 1 ? "" : "s"} in 3D{films < l.length ? ` (${films} different 3D films)` : ""}: {shotsPay(l, kind || "docu", owner)} · {shotsWait(l)}</p> : null; };
  const ai3dPanel = () => { // 🎛️ Editor + every edit: one button on top of the scenes
    if (isVoice || !SHOT_KINDS.includes(kind) || !scenes.length) return null;
    const on = ai3d.offers.filter((x) => !ai3d.off[x.n]), here = scenes.filter((x) => x.footage?.shot).length, fresh = ai3d.status === "done" && ai3d.sig === ai3dSig();
    return (
      <div className="card border-2 border-line p-5" data-ai3d>
        <p className="text-lg font-extrabold">🛠️ 3D scenes <span className="text-sm font-semibold text-muted">{here ? `${here} in your film` : "maps, attacks, vehicles, planes, ships"}</span></p>
        {ai3d.status === "working" ? <p className="mt-2 font-bold" role="status">⏳ Our AI is reading your {scenes.length} scenes… (up to 1 minute)</p>
          : !fresh || !ai3d.offers.length ? <div className="mt-2 flex flex-wrap gap-2"><button type="button" className="btn-line py-2" onClick={() => { if (!upGate()) ai3dRun(true); }}>🤖 Pick the scenes for me</button>
            <button type="button" className="btn-line py-2" onClick={() => { if (!upGate()) ai3dRun(true, true); }}>🛠️ Every scene in 3D</button></div> : null}
        {ai3d.status === "failed" && <p role="alert" className="mt-2 font-bold text-accent">⚠️ {ai3d.error}</p>}
        {fresh && !ai3d.offers.length && <p className="mt-2 font-bold">No scene clearly fits our 3D scenes. You can still add one yourself: open a scene and tap “🛠️ Use a 3D scene”.</p>}
        {fresh && ai3d.offers.length > 0 && <>
          <p className="mt-1 font-bold">Is every place and every vehicle right? Nothing is added before you tap the button.{scenes.some((x) => x.pv?.key) ? " A 3D scene replaces the picture that is there now." : ""}</p>
          {ai3d.every && <p className="mt-1 text-sm text-muted">The whole film: scenes about talks, people or numbers show the real place on the map.{ai3dHoles() ? ` ${ai3dHoles()} scene${ai3dHoles() === 1 ? " names" : "s name"} no place we can show and ${ai3dHoles() === 1 ? "keeps its" : "keep their"} picture.` : ""}</p>}
          {ai3dCard()}{ai3dTotal()}
          <div className="mt-3 flex flex-wrap gap-2"><button type="button" className="btn-brand py-2" disabled={!on.length || Boolean(ai3d.adding)} onClick={async () => { setAi3d((o) => ({ ...o, adding: true })); const r = await ai3dAdd(on); setAi3d(r.bad.length ? (o) => ({ ...o, adding: false, offers: o.offers.filter((x) => r.bad.includes(x.n)), error: "", warn: r.error }) : AI3D_EMPTY); }}>{ai3d.adding ? "⏳ Adding…" : `✅ Add ${on.length === 1 ? "this 3D scene" : `these ${on.length} 3D scenes`}`}</button>
            <button type="button" className="btn-line py-2" onClick={() => setAi3d(AI3D_EMPTY)}>Not now</button></div>
          {ai3d.warn && <p role="alert" className="mt-2 font-bold text-accent">⚠️ {ai3d.warn}</p>}
        </>}
      </div>
    );
  };
  const threeStart = () => { // the 3D question of the 3D card (once): 🤖 our AI picks first (Dec 30); nothing found = the map picker, as before
    const t = shotTexts(), f = ai3dRef.current;
    if (!threeHow.current && !askedRef.current.ai3d && signedIn()) return { text: "🛠️ How much of your film should be in 3D? You see every scene and the price before anything is made.", chips: [{ label: "🛠️ Every scene in 3D", act: { do: "ai3d_all" } }, { label: "⭐ Only the best scenes, the others get AI pictures", act: { do: "ai3d_best" } }, { label: "✋ I pick one myself", act: { do: "shot_open" } }] };
    if (!askedRef.current.ai3d && signedIn() && (f.sig !== ai3dSig() || f.status === "working" || (f.status === "done" && f.offers.length))) return ai3dAsk(true);
    setShotPick(firstMap(langRef.current || lang, t)); setShotAt(bestScene(t));
    return { ...shotAsk(), text: `${f.status === "done" && !f.offers.length ? "I read your story: no scene clearly fits our 3D scenes by itself. " : f.status === "failed" ? "I could not read your story for 3D right now. " : ""}🛠️ Now your 3D scene. The map is ready to fill in: write the places. Or pick another one: vehicles, a city street, a plane or a ship.` };
  };
  // 🔤 Dec 31 (Fik: "every map in the film's language"): the film gets another language → the names on its 3D maps too (a language the customer picked for a map stays)
  const mapTry = useRef("");
  useEffect(() => {
    const l = scenes.filter((x) => x.footage?.shot?.id === "map" && !x.footage.own_lang && (x.footage.shot.lang || "en") !== lang);
    const sig = l.length ? `${lang}|${l.map((x) => x.footage.key).join("|")}` : "";
    if (!sig || editBase || mapTry.current === sig || !signedIn()) return;
    mapTry.current = sig; // (once: when it fails, the server writes the names at the order)
    (async () => {
      const cache = new Map(), got = {};
      for (const x of l) { try { got[x.footage.key] = await makeShot(x.footage.shot, Boolean(x.footage.whole), { lang, text: x.text, part: x.footage.part, cache }); } catch { /* stays */ } }
      if (langRef.current && langRef.current !== lang) return;
      setScenes((cur) => cur.map((y) => (y.footage?.shot?.id === "map" && got[y.footage.key] ? { ...y, footage: got[y.footage.key].footage, pv: { key: got[y.footage.key].image, url: got[y.footage.key].url } } : y)));
    })();
  }, [lang, scenes, editBase]); // eslint-disable-line react-hooks/exhaustive-deps
  const threeNext = () => { if (!threeAsk.current) return null; const to = threeAsk.current; threeAsk.current = false; return to === "draw" ? drawAsk() : logoAsk(); }; // after it the normal questions go on
  const motionAsk = () => {
    const n = planParts().parts.length;
    const pay = (k) => (owner ? `👑 ${money(k * clipCost)}` : money(k * clipPrice(kind)));
    const no3d = !askedRef.current.ai3d && ai3dRef.current.status === "done" && !ai3dRef.current.offers.length && ai3dRef.current.sig === ai3dSig() ? "🛠️ I read your story: no scene clearly fits our 3D scenes, so there is no 3D.\n\n" : "";
    const in3d = scenes.filter((x) => x.footage?.shot).length || shotWait.current.length, rest = n - in3d, pickK = motionSteps(n).find((k) => k >= (n > 50 ? 10 : n > 20 ? 5 : 3)) || motionSteps(n)[0];
    return { text: `${no3d}${in3d ? `✅ Your ${in3d} scene${in3d === 1 ? "" : "s"} in 3D ${in3d === 1 ? "is" : "are"} saved. Now the other ${rest} picture${rest === 1 ? "" : "s"}: how many should MOVE (AI video)?` : `How many of your ${n} scenes should really MOVE (AI video)?`} The other scenes get a free slow camera move. Most people pick ${n > 50 ? "5 to 10" : "3"}. More moving scenes = more waiting.`, typed: "motion_typed",
      chips: [{ label: "🚫 None · free", act: { do: "motion_choice", k: 0 } }, ...motionSteps(n).map((k) => ({ label: `${k === pickK ? "⭐ " : "🎥 "}${k} · ${pay(k)} · ${motionWait(k)}${k === pickK ? " · our pick" : ""}`, act: { do: "motion_choice", k } })),
        { label: `🎬 All ${rest} · ${pay(rest)} · ${motionWait(rest)}`, act: { do: "motion_choice", k: rest } },
        ...(SHOT_KINDS.includes(kindRef.current || kind) ? [{ label: "🛠️ Add a 3D scene", act: { do: "shot_open" } }, ...(signedIn() && !askedRef.current.ai3d && !in3d ? [{ label: "🛠️ Every scene in 3D", act: { do: "ai3d_all" } }] : []), { label: "❓ AI video or 3D?", act: { do: "motion_help" } }] : [])] };
  };
  const musicAsk = () => ({ text: "Which background music?",
    chips: [{ label: "🤖 Let AI pick (by the mood)", act: { do: "music_choice", mode: "auto" } }, { label: "🎵 I'll pick the song", act: { do: "music_choice", mode: "one" } },
      { label: "🎼 New AI music", act: { do: "music_choice", mode: "ai" } }, { label: "🚫 No music", act: { do: "music_choice", mode: "none" } }] });
  const breathNote = () => (["docu", "movie", "series", "anim"].includes(kindRef.current || kind) && musicBreaths
    ? " · 🎵 with music pauses after the title and between parts, like documentaries" : "");
  const endsAsk = () => ({ text: "And the opening and ending songs (intro / outro)?",
    chips: [{ label: "🤖 Let AI pick them", act: { do: "ends_choice", pick: false } }, { label: "🎵 I'll pick them", act: { do: "ends_choice", pick: true } }] });
  const trackPick = (part) => {
    const kd = kindRef.current || kind;
    const want = part === "intro" ? ["intro", kd === "news" ? "news_intro" : ""] : part === "outro" ? ["outro", kd === "news" ? "news_outro" : ""] : [];
    const ok = tracks.filter((t) => (kd === "news" || !String(t.folders?.[0] || "").startsWith("news")));
    const first = ok.filter((t) => t.mine || want.includes(t.folders?.[0]) || (part === "bg" && (t.folders?.[0] || "").startsWith(kd === "docu" ? "docu" : kd === "ad" ? "ad" : "movie")));
    const list = [...first, ...ok.filter((t) => !first.includes(t))].slice(0, 8).map((t) => ({ id: t.id, title: t.title, url: t.url }));
    return { pick: { part, tracks: list }, ask: { text: `${part === "intro" ? "The opening song" : part === "outro" ? "The ending song" : "The background song"}: tap ▶ to listen, then ✅ Use this.`, chips: [] } };
  };
  const drawAskNow = () => {
    if (isNews() && allMine()) return { text: "Your photos are on every scene, so there is nothing to draw.", chips: [{ label: "✅ Show me my video", act: { do: "news_ready" } }] };
    if (all3d()) return { text: "🛠️ Every scene is in 3D, so there are no pictures to draw.", chips: [{ label: "✅ Show me my video", act: { do: "news_ready" } }] };
    const n = toDraw(), nPics = picCount(false, n); // the scenes + about 3 character / place cards
    const ff = footRef.current, noClips = FOOT_ASK_KINDS.includes(kindRef.current || kind) && ff.sig === footSig() && !scenes.some((x) => x.footage && !x.footage.shot) && !ff.offers.length ? (ff.status === "done" ? "🎞️ I looked for free real clips: nothing really shows your story.\n\n" : ff.status === "failed" ? "🎞️ I could not search for free real clips right now. You find “🎞️ Find a free real clip” under each scene.\n\n" : "") : "";
    const old = noClips + (pv ? "Your earlier pictures were for the earlier story, so this story gets new ones. " : "");
    const free = owner ? "👑 free for you" : signedIn() && account?.free_left > 0 ? `free — ${account.free_left} free pictures left` : "";
    if (n < 4) return { text: `${old}Shall I draw the pictures now? (about ${nPics} pictures · ${free || money(nPics * picturePrice(kind))})`,
      chips: [{ label: "🎨 Yes, draw my pictures", act: { do: "draw_pictures", few: false } }, { label: "✏️ Change something first", act: { do: "none" } }] };
    const one = (few, name) => ({ label: `${name} · about ${picCount(few, n)} · ${picPay(few, n)}`, act: { do: "draw_pictures", few } });
    return { text: `${old}Shall I draw the pictures now?${free ? ` (${free})` : ""}\nFewer pictures costs less: a picture can stay for two scenes, and the camera turns halfway.`,
      chips: [one(false, "🎨 Yes, all pictures"), one(true, "💰 Fewer pictures"), { label: "✏️ Change something first", act: { do: "none" } }] };
  };
  async function guideStep() { // 📷 Dec 23 (Fik): real soldiers, places, leaders → sample pictures, before the drawing
    if ((isNews() && allMine()) || all3d()) return { ask: drawAsk() }; // (nothing is drawn: no samples needed)
    if (!signedIn()) return { ask: drawAsk() };
    const items = await loadGuides(planParts().parts);
    if (items?.length && guidesRef.current.known) { // 📚 the library knew them all: say so, offer 👎 if one is wrong
      const lib = items.filter((g) => g.library);
      const ask = drawAsk();
      return { note: lib.length ? `📚 Using our guide pictures for ${lib.map((g) => g.name).join(", ")} — new drawings that look like them` : "Using your sample pictures from before",
        thumbs: items.flatMap((g) => (g.pics || []).map((p) => p.url)).filter(Boolean).slice(0, 6),
        ask: { ...ask, chips: [...ask.chips, ...lib.map((g) => ({ label: `👎 Wrong picture: ${g.name}`, act: { do: "guide_wrong", type: g.type, name: g.name } }))] } };
    }
    if (!items?.length || guidesRef.current.status === "done") return { ask: drawAsk() };
    const have = items.filter((g) => g.ready).map((g) => g.name);
    return { guides: true, note: have.length ? `📚 I already have pictures of ${have.join(", ")}` : "", ask: { text: "Your story has real people or places, so I need a few sample pictures before I draw. They help me draw precisely, so fewer pictures need to be drawn again.\n\nI searched for you. Tap the pictures that are right. If I could not find one, find it on Google and paste it here, or upload one.", chips: [] } };
  }
  // 👩 Dec 26 (Fik: "I selected Zuri, again got asked"): a narrator picked in the chat BEFORE the story counts — the page goes on to the next question
  const voiceEarly = useRef(null);
  const afterStory = (lg, kd) => { // {ask, note}
    const v = voiceEarly.current ? voices.find((x) => x.id === voiceEarly.current && !isOldVoice(x.id) && (!x.langs || x.langs.includes(lg))) : null;
    voiceEarly.current = null; // only for this story, the next one asks again
    if (!v) return { ask: voiceAsk(lg), note: "" };
    setVoiceSaid(true);
    return { ask: kd === "news" ? newsPicsAsk(false) : threeAsk.current && kd === "docu" ? threeStart() : logoAsk(), note: `Narrator: ${v.name}` }; // (news: no price yet, the story is only just saved; the draw question shows it before anything is paid)
  };
  // 💬 Dec 29 (Fik: "I select documentary, I enter my text, and again it asks me: a documentary?… you should remember"): kind → script → narrator are
  // questions of the PAGE, not of the AI. What is said once is never asked again. Kind: PICKS (all Studio cards) · language: read from the script.
  const pickNow = () => PICKS.find((m) => m.kind === (kindRef.current || kind) && (m.kind === "anim" ? m.sub === animType : threeOn ? m.sub === "3d" : !m.sub));
  const kindAsk = (hello = "") => ({ text: `${hello ? `${hello}\n\n` : ""}What do you want to make?`, card: "kinds",
    chips: PICKS.map((m) => ({ label: `${m.pic} ${m.title}`, act: { do: "pick_kind", kind: m.kind, sub: m.sub || "", href: m.href || "" } })) });
  const scriptAsk = (hello = "") => {
    const m = pickNow(), news = isNews();
    return { typed: "script_is", text: [hello, `${m ? `${m.pic} ${m.title}. ` : ""}${news ? "Now paste your news here. Leave one empty line between two news." : "Now paste your script here."} I keep it word for word.`].filter(Boolean).join("\n\n"),
      chips: [{ label: "✍️ I have no script, write it for me", act: { do: "script_help" } }, { label: "↩ Make something else", act: { do: "kind_again" } }] };
  };
  const langAsk = (next = "", idea = "") => ({ text: next ? "In which language should I write it?" : "Which language is your script?",
    chips: LANGS.map((x) => ({ label: x.name, act: { do: "lang_is", lang: x.id, next, idea } })) });
  const ideaAsk = () => ({ typed: "idea_is", text: "What is it about? Write a few words. I write about 1 minute; for more, add for example “3 minutes” (3 is the most).",
    chips: (CHIPS[kindRef.current || kind] || CHIPS.movie).map((t) => ({ label: `💡 ${t}`, act: { do: "idea_is", text: t } })) });
  const writeAsk = (idea) => ({ text: `Shall I write it in ${LANGS.find((x) => x.id === (langRef.current || lang))?.name}?`,
    chips: [{ label: "✅ Yes, write it", act: { do: "idea_is", text: idea } }, { label: "🌍 Another language", act: { do: "lang_other", next: "write", idea } }, { label: "📋 No, I have my own script", act: { do: "script_own" } }] });
  const chatStart = () => { // the first message of an empty chat: only what is not known yet
    const hello = { ti: "ሰላም! 👋 ኣነ ሄሁ እየ። ብሓባር ቪድዮ ክንሰርሕ ኢና።", am: "ሰላም! 👋 እኔ ሄሁ ነኝ። አብረን ቪዲዮውን እንሠራለን።", sw: "Habari! 👋 Mimi ni Hehu. Tutatengeneza video pamoja.",
      so: "Salaan! 👋 Waxaan ahay Hehu. Si wadajir ah ayaan u samaynaynaa fiidiyowga." }[chatLang] || "Hello! 👋 I'm Hehu. I'll make the video with you.";
    if (!text.trim()) return kind ? scriptAsk(hello) : kindAsk(hello);
    return { text: `${hello}\n\nYour story is saved.`, chips: pvReady > 0 || hehuSummary.drawing ? [] : [{ label: "➡️ Go on", act: { do: "next_step" } }] };
  };
  const voiceAsk = (lg) => {
    const list = voicePicks(lg);
    const men = list.filter((v) => v.sex === "m");
    return { text: (men.length ? "Who should narrate — 👩 a woman or 👨 a man?" : "Which voice should narrate?") + (list.some((v) => samplesOf(v, lg, kindRef.current || kind)) ? "\nTap ▶ to listen, then tap the name you like." : ""),
      chips: [...(usualOf(kindRef.current || kind, lg) ? [{ label: `⚡ My usual settings: ${usualWords(usualOf(kindRef.current || kind, lg))}`, act: { do: "use_usual" } }] : []),
        ...list.map((v) => ({ label: `${v.sex === "m" ? "👨" : "👩"} ${v.name}`, act: { do: "set_voice", voice: v.id, next: "logo" } })), { label: `🌍 Not ${(LANGS.find((x) => x.id === lg)?.name || "this language").split(" · ")[0]}? Change the language`, act: { do: "lang_other" } }] };
  };
  // 💾 Dec 25 (Fik: "the same logo and the same intro: just ask me, I say yes — no uploading over and over"): the logo, the own intro /
  // outro and the channel name are kept on the account the moment they are given, not only after "Make"
  const lookSaved = useRef(null);
  const saveLookNow = (over) => {
    if (!signedIn() || !account || editBase) return;
    const base = lookSaved.current || account.brand || { name: brand.name, voice: brand.voice, intro: brand.intro, outro: brand.outro, use_intro: brand.use_intro, use_outro: brand.use_outro,
      use_sting: brand.use_sting, presenter: brand.presenter, presenter_mode: brand.presenter_mode, music: brand.music, music_volume: brand.music_volume };
    lookSaved.current = { ...base, ...over };
    setAccount((a) => (a ? { ...a, brand: { ...(a.brand || {}), ...lookSaved.current } } : a));
    saveMyLook(lookSaved.current).catch(() => {});
  };
  const keepLogo = async (url) => { // (uploaded once, right away)
    if (!signedIn() || editBase) return;
    try {
      const key = await uploadPicture(url);
      setLibKeys((k) => ({ ...k, [url]: key })); setAccountLogo({ url, key });
      saveLookNow({ logo: key, logo_url: url });
    } catch (e) { /* it is uploaded again at Make */ }
  };
  const savedClip = (part) => {
    const now = part === "intro" ? ownIntro : ownOutro;
    const acc = account?.brand?.[`own_${part}`];
    return (acc?.key && (!now || now.key === acc.key) ? acc : now) || keptClips.current[part] || null; // (the account's one has a fresh ▶ link)
  };
  const sameAsk = () => { // one question for all of it
    const vi = savedClip("intro"), vo = savedClip("outro");
    const what = ["logo", vi && "intro", vo && "outro"].filter(Boolean);
    const words = what.length > 1 ? `${what.slice(0, -1).join(", ")} and ${what[what.length - 1]}` : what[0];
    return { text: `Use the same ${words} as last time?`, thumbs: [brand.logo], clip: { play: (vi || vo).play, name: (vi || vo).name },
      chips: [{ label: `✅ Yes, the same ${words}`, act: { do: "same_look", on: true } }, { label: "🏷️ Only the logo", act: { do: "logo_choice", on: true } },
        { label: "✏️ Change them", act: { do: "same_look", on: false } }, { label: "🚫 No logo, no intro", act: { do: "same_look", none: true } }] };
  };
  const logoAsk = (one = false) => (!one && brand.logo && (savedClip("intro") || savedClip("outro")) ? sameAsk() : brand.logo
    ? { text: "Shall I put your logo on this video?", chips: [{ label: "✅ Yes, my logo", act: { do: "logo_choice", on: true } },
      { label: "⬆️ A new logo", act: { do: "pick_logo" } }, { label: "🚫 No logo", act: { do: "logo_choice", on: false } }] }
    : { text: "Do you want to add your logo?", chips: [{ label: "⬆️ Upload my logo", act: { do: "pick_logo" } }, { label: "🚫 No logo", act: { do: "logo_choice", on: false } }] });
  const gfxAskNow = (side, again = false) => ({ text: `Shall I put these graphics on your video? They pop up when the narrator says it — on the ${side === "left" ? "left" : side === "right" ? "right" : "side without faces (auto)"}.`,
    chips: [{ label: "✅ Yes, add these", act: { do: "gfx_choice", pick: "all" } }, { label: "📅 Only dates & places", act: { do: "gfx_choice", pick: "dp" } },
      { label: "◀ Left side", act: { do: "gfx_side", side: "left" } }, { label: "Right side ▶", act: { do: "gfx_side", side: "right" } },
      { label: "🚫 No graphics", act: { do: "gfx_choice", pick: "none" } }, ...(again ? [{ label: "🔁 Read my story again", act: { do: "gfx_again" } }] : [])] }); // (📊 Dec 26: only when a part could not be read or very few were found)
  async function gfxStep(yes = false, say = null) { // 📊 read the script, find dates / places / numbers, show them before anything is drawn
    const kd = kindRef.current || kind;
    if (!POINT_KINDS.includes(kd)) return guideStep();
    buildPlan(); // the same scenes the pictures will use
    const { parts } = planParts();
    autoGfx.current = true; // the chat decides — no second automatic run
    setGfxRun({ off: [], busy: true });
    try {
      const sig = [langRef.current || lang, kd, ...parts].join("|");
      const r = gfxRunning.current?.sig === sig ? gfxRunning.current.r : await startGraphics(langRef.current || lang, kd, parts.map((t) => ({ text: t })), null); // (tapped again: the same reading goes on)
      gfxRunning.current = { sig, r };
      let st = { status: "working" }, lost = 0;
      for (let k = 0; k < 80 && st.status === "working"; k++) { // ⏳ Dec 25 (Fik, 93 scenes: "still loading"): up to 4 minutes, with a percent
        await new Promise((res) => setTimeout(res, 3000));
        try { st = await getGraphics(r.id); lost = 0; } catch (e) { if ((lost += 1) > 4) throw e; } // (a short lost connection is no failure)
        if (st.status === "working") say?.(`Hehu is reading your ${parts.length} scenes for dates, places and numbers… ${st.parts ? Math.round((100 * (st.part || 0)) / st.parts) : 0}%${parts.length > 40 ? " (a long film takes 1–3 minutes)" : ""}`);
      }
      gfxRunning.current = null;
      if (st.status !== "done") throw new Error(st.error || "no graphics");
      const blank = (st.graphics || []).filter((g) => noNumber(g.gfx, g.ask)), found = (st.graphics || []).filter((g) => !blank.includes(g)); // ❓ Dec 26: "hundreds of flights" has no number → no big "0" on the film
      gfxFound.current = found;
      addLost(st.lost);
      setScenes((list) => list.map((x, i) => { const e = blank.find((y) => y.n === i + 1); if (e) return { ...x, gfx: null, gfxAsk: "", gfxOff: { gfx: e.gfx, ask: e.ask || "" } }; const g = found.find((y) => y.n === i + 1); return g ? { ...x, gfx: g.gfx, gfxAsk: g.ask || "" } : x; }));
      setGfxRun({ off: [], busy: false, found: found.length, unread: st.unread || 0 });
      const missed = (blank.length ? ` · left out scene ${blank.map((g) => g.n).join(", ")}: your story gives no exact number there` : "") + (st.unread ? ` · ⚠️ ${st.unread} scenes could not be read` : "");
      const few = Boolean(st.unread) || (["docu", "news"].includes(kd) && found.length < Math.floor(parts.length / 10));
      if (!found.length && st.unread) return { note: `No graphics yet${missed}`, preview: [], side: gfxLook.side, ask: { text: "Our AI could not read a part of your story. Read it again?", chips: [{ label: "🔁 Read my story again", act: { do: "gfx_again" } }, { label: "🚫 No graphics", act: { do: "gfx_choice", pick: "none" } }] } };
      if (!found.length) return { note: "No dates, places or numbers to show as graphics", ...(await guideStep()) };
      if (yes) return { note: `📊 ${found.length} graphics added${missed}`, ...(await guideStep()) }; // ⚡ my usual settings: no question
      return { note: `Found ${found.length} graphic${found.length === 1 ? "" : "s"} in your ${parts.length} scenes${missed}`, preview: found, side: gfxLook.side, ask: gfxAskNow(gfxLook.side, few) };
    } catch (e) {
      gfxRunning.current = null;
      setGfxRun({ off: [], busy: false, error: e.message });
      return { note: "Graphics: the AI could not read them right now — you can add them later in the Editor", ...(await guideStep()) };
    }
  }

  // 🎞️ Dec 27: the search starts by itself while the customer answers the other questions (Easy chat, documentaries + news, a new story)
  useEffect(() => {
    if (uiMode !== "easy" || editBase || !FOOT_ASK_KINDS.includes(kind) || !scenes.length || !signedIn() || pv || step >= 4 || pvRestoring.current) return;
    const sig = footSig();
    if (footRef.current.sig === sig || scenes.some((x) => x.footage && !x.footage.shot)) return;
    const own = kind === "news" ? planParts().own : [];
    const skip = scenes.map((x, i) => (own[i] || (x.pic !== null && x.pic !== undefined) ? i + 1 : 0)).filter(Boolean);
    if (skip.length === scenes.length) return; // every scene has a photo of the customer
    setFootBoth({ ...FOOT_EMPTY, sig, status: "working" });
    askedRef.current.footage = false;
    const mine = () => footRef.current.sig === sig;
    searchClips({ kind, title, scenes: scenes.map((x) => x.text), skip }, mine)
      .then((r) => { if (mine()) setFootBoth({ ...FOOT_EMPTY, sig, status: "done", id: r.id, offers: r.offers, libs: r.libs || null }); })
      .catch(() => { if (mine()) setFootBoth({ ...FOOT_EMPTY, sig, status: "failed" }); }); // (only an extra: the film goes on)
  }, [uiMode, kind, scenes, step, pv, account, editBase]); // eslint-disable-line react-hooks/exhaustive-deps
  const chatAct = async (a) => { // the last question may have to wait a moment for the search
    const r = await actRef.current(a);
    if (r?.ask?.wait === "ai3d") { // 🛠️ Dec 30: the AI reads the story for 3D scenes
      a.onProgress?.(a.do === "ai3d_all" || a.all ? "🛠️ Reading every scene of your story for 3D… (1 to 3 minutes)" : "🛠️ Reading your story to find the scenes for 3D… (up to 1 minute)");
      await new Promise((ok) => setTimeout(ok, 80));
      for (let k = 0; k < (ai3dRef.current.every ? 380 : 150) && ai3dRef.current.status === "working" && !askedRef.current.ai3d; k++) await new Promise((ok) => setTimeout(ok, 600));
      if (ai3dRef.current.status !== "done" && !threeAsk.current) askedRef.current.ai3d = true; // too slow or failed: go on, 3D can be added later
      const late = ai3dRef.current.status !== "done";
      if (late && ai3dRef.current.status === "working") setAi3d((o) => ({ ...o, status: "failed", error: "too slow" }));
      await new Promise((ok) => setTimeout(ok, 60));
      const nx = await actRef.current({ do: "ai3d_next" });
      return { ...r, ask: nx?.ask?.wait ? drawAskNow() : nx?.ask || r.ask, ...(late && !nx?.ask?.card ? { warn: "I could not read your story for 3D scenes right now. You can still add one with “🛠️ Add a 3D scene”." } : {}) };
    }
    if (!r?.ask?.wait) return r;
    a.onProgress?.("🎞️ Looking for free real clips for your film… (up to 1 minute)");
    for (let k = 0; k < 70 && footRef.current.status === "working"; k++) await new Promise((ok) => setTimeout(ok, 1000));
    if (footRef.current.status === "working") askedRef.current.footage = true; // too slow: go on without
    await new Promise((ok) => setTimeout(ok, 60));
    const nx = await actRef.current({ do: "next_step" });
    return { ...r, ask: nx?.ask || r.ask };
  };
  const footPanel = () => { // the clips on this film, beside the chat: always there to see, play and remove
    const l = scenes.map((x, i) => ({ x, i })).filter(({ x }) => x.footage);
    return l.length ? (
      <details className="mt-3 rounded-2xl border-2 border-line p-3">
        <summary className="cursor-pointer text-sm font-extrabold">{l.every(({ x }) => x.footage.shot) ? "🛠️ 3D scenes" : l.some(({ x }) => x.footage.shot) ? "🎞️ Free real clips and 3D scenes" : "🎞️ Free real clips"} ({l.length})</summary>
        {l.map(({ x, i }) => <div key={i} className="mt-2"><p className="text-xs font-bold text-muted">Scene {i + 1}</p>{clipBox(x, i)}</div>)}
      </details>
    ) : null;
  };
  const clockPanel = () => { // 🕔 Dec 30: the clocks of this film, beside the Easy chat
    if (!scenes.length || isVoice) return null;
    const l = scenes.map((x, i) => ({ x, i })).filter(({ x }) => x.clock);
    return (
      <details className="mt-3 rounded-2xl border-2 border-line p-3">
        <summary className="cursor-pointer text-sm font-extrabold">🕔 Clock on the screen{l.length ? ` (${l.length})` : ""}</summary>
        {l.map(({ x, i }) => <div key={i} className="mt-2"><p className="text-xs font-bold text-muted">Scene {i + 1}: <span className="font-geez">{(x.text || "").slice(0, 60)}</span></p>{clockBox(x, i)}</div>)}
        <label className="mt-3 block text-sm font-bold text-muted">Add a clock to a scene<select className="input mt-1 block w-full py-2 text-base text-ink" value="" onChange={(e) => { if (e.target.value !== "") setScene(Number(e.target.value), { clock: { time: clockIn(scenes[Number(e.target.value)].text), label: "" } }); }}>
          <option value="">Choose the scene…</option>{scenes.map((x, i) => (x.clock ? null : <option key={i} value={i}>{i + 1}. {(x.text || "").slice(0, 38)}</option>))}</select></label>
      </details>);
  };
  const clipsAdd = async (list, say) => { // our own copy of each clip, then it is the scene's picture -> {got, bad}
    const got = [], bad = [];
    await Promise.all(list.map(async (x) => {
      try { got.push({ n: x.n, t: await copyClip(footRef.current.id, x.clip.id) }); } catch (e) { bad.push(x.n); }
      say?.(`Adding the real clips: ${got.length + bad.length} of ${list.length}`);
    }));
    got.sort((x, y) => x.n - y.n); bad.sort((x, y) => x - y);
    const words = Object.fromEntries(got.map((x) => [scenes[x.n - 1]?.text, x.t]));
    setScenes((l) => l.map((x) => (words[x.text] && !x.footage?.shot ? withClip(x, words[x.text]) : x)));
    return { got, bad };
  };
  const clipsFind = () => { // 🎞️ look for the whole film (Editor + every edit: only when tapped)
    const sig = footSig(), mine = () => footRef.current.sig === sig;
    setFootBoth({ ...FOOT_EMPTY, sig, status: "working" });
    const skip = scenes.map((x, i) => (x.footage || realPic(x) || x.motion ? i + 1 : 0)).filter(Boolean); // (never over an AI video or a real photo)
    searchClips({ kind, title, scenes: scenes.map((x) => x.text), skip }, mine)
      .then((r) => { if (mine()) setFootBoth({ ...FOOT_EMPTY, sig, status: "done", id: r.id, offers: r.offers, libs: r.libs || null }); })
      .catch((e) => { if (mine()) setFootBoth({ ...FOOT_EMPTY, sig, status: "failed", error: e.message }); });
  };
  const [clipsBusy, setClipsBusy] = useState("");
  const clipsPanel = () => { // 🎞️ Dec 30 (Fik: "I didn't find that it says I found free footage… put it somewhere noticeable"): always there, also when nothing was found
    if (isVoice || !scenes.length || kind === "anim") return null;
    const f = foot, here = scenes.filter((x) => x.footage && !x.footage.shot).length, fresh = f.sig === footSig(), on = f.offers.filter((x) => !f.off[x.clip.id]);
    return (
      <div className={`card border-2 p-5 ${fresh && f.status === "done" && on.length ? "border-sun" : "border-line"}`} data-free-clips>
        <p className="text-lg font-extrabold">🎞️ Free real clips <span className="text-sm font-semibold text-muted">{here ? `${here} in your film` : "real film from free libraries, no cost"}</span></p>
        {fresh && f.status === "working" ? <p role="status" className="mt-2 font-bold"><span className="inline-block animate-spin">⏳</span> Searching the free libraries for your story… (up to 1 minute)</p>
          : fresh && f.status === "done" && f.offers.length ? <>
            <p className="mt-1 font-bold">I found {f.offers.length} for your film. Play {f.offers.length === 1 ? "it" : "them"} first: {f.offers.length === 1 ? "it" : "they"} must really show what your story says.{editBase ? " A scene that gets a clip is made again." : ""}</p>
            <FreeClipOffer offers={f.offers} off={f.off} setOff={(g) => setFootBoth((o) => ({ ...o, off: g(o.off) }))} scenes={scenes} />
            <div className="mt-3 flex flex-wrap gap-2"><button type="button" className="btn-brand py-2" disabled={!on.length || Boolean(clipsBusy)} onClick={async () => { if (upGate()) return; setClipsBusy("⏳ Adding…"); const r = await clipsAdd(on, (t) => setClipsBusy(`⏳ ${t}`)); setClipsBusy(""); setFootBoth((o) => ({ ...o, offers: o.offers.filter((x) => r.bad.includes(x.n)), sig: footSig(), note: r.bad.length ? `Scene ${r.bad.join(", ")} could not be copied.` : "" })); askedRef.current.footage = true; }}>{clipsBusy || `✅ Add ${on.length === 1 ? "this clip" : `these ${on.length} clips`} · free`}</button>
              <button type="button" className="btn-line py-2" onClick={() => { askedRef.current.footage = true; setFootBoth((o) => ({ ...o, offers: [], status: "", sig: "" })); }}>🚫 No, thanks</button></div></>
          : <>
            {fresh && f.status === "done" && <p className="mt-2 font-bold">{f.note || (here ? "Your clips are in the film." : "Nothing found that really shows your story.")} You can search with your own words: open a scene and tap “🎞️ Find a free real clip”.</p>}
            {fresh && f.status === "failed" && <p role="alert" className="mt-2 font-bold text-accent">⚠️ The free libraries did not answer. Please try again.</p>}
            <button type="button" className="btn-line mt-2 py-2" onClick={() => { if (!upGate()) clipsFind(); }}>{fresh && f.status ? "🔁 Search again" : "🔍 Look for free real clips"}</button></>}
        {owner && fresh && f.libs && <p className="mt-2 text-xs font-bold text-muted">👑 searched: {f.libs.join(", ")}</p>}
      </div>
    );
  };
  const clipGone = (x, i) => {
    const bare = !x.clipWas?.pv?.key && (x.clipWas?.pic ?? null) === null; // (nothing was there before the clip)
    const draw = bare && !editBase && pv?.stage === "drawing" && (pv.texts || []).includes(x.text);
    if (bare && (draw || editBase) && !window.confirm(draw ? `Remove it? Our AI then draws a picture for scene ${i + 1} (${owner ? "👑 free for you" : account?.free_left > 0 ? "free" : money(picturePrice(kind))}).` : `Remove it? Scene ${i + 1} then needs a picture from you.`)) return;
    setScenes((l) => l.map((y, k) => (k === i ? noClip(y) : y)));
    if (draw) redrawScene(i, "");
  };
  const upGate = () => { if (signedIn()) return false; openGate("upload"); return true; };
  const clipBox = (x, i) => (<>
    {!x.footage?.shot && <FreeClipBox n={i + 1} scene={x} owner={owner} gate={() => { if (signedIn()) return false; openGate("upload"); return true; }}
      search={() => ({ kind, title, scenes: scenes.map((y) => y.text) })} onAdd={(t) => setScenes((l) => l.map((y, k) => (k === i ? withClip(y, t) : y)))}
      onRemove={() => clipGone(x, i)}
      onStart={(from) => setScene(i, { footage: { ...x.footage, from } })} />}
    {(!x.footage || x.footage.shot) && <ShotBox scene={x} kind={kind} owner={owner} lang={lang} easy={!editor} twins={x.footage?.shot ? scenes.map((y, k) => (k !== i && y.footage?.shot && shotKey(y.footage.shot) === shotKey(x.footage.shot) ? k + 1 : 0)).filter(Boolean) : []} gate={upGate} onChange={(t) => setScenes((l) => l.map((y, k) => (k === i ? withClip(y.footage?.whole ? { ...y, seconds: 5 } : y, t) : y)))} onWhole={(v) => setScene(i, { footage: { ...x.footage, whole: v, part: undefined }, seconds: v ? x.footage.seconds : 5 })} onSound={(v) => setScene(i, { footage: { ...x.footage, sound: v } })} onMaybe={(v) => setScene(i, { footage: { ...x.footage, maybe: v || undefined } })} onRemove={() => clipGone(x, i)} />}
  </>);
  const clockBox = (x, i) => <ClockBox scene={x} onClock={(c) => setScene(i, { clock: c })} />; // 🕔 Dec 30: every kind, new + edit

  // 💬 Dec 19: what Hehu (the Easy-mode chat) may do — each action uses the page's own buttons, nothing that pays
  actRef.current = async (a) => {
    const n = Number(a.n) - 1;
    const langNow = langRef.current || lang; // 🔤 Dec 22: set_lang + write_script in ONE answer — the new language, not the old one
    try {
      switch (a.do) {
        // 📣 Dec 27 (Fik tapped "An ad", the AI forgot set_kind and the old chat went on): a short message that names the kind or the
        // language sets it HERE, never only by the AI. "opened" = the ad maker took over, the chat stops.
        case "kind_of": {
          const t = String(a.text || "").trim();
          if (editBase || t.length > 200 || text.trim() || (scenes || []).length) return "";
          if (/^\W*(voice only|only (a |the )?voice|just (a |the )?voice|ድምጺ ጥራይ|ድምፅ ብቻ|sauti tu|cod kaliya)\W*$/iu.test(t)) { // 🎙️ Dec 29 (Fik: "no voice only")
            if (chatLang !== "en") { setLang(chatLang); langRef.current = chatLang; }
            setKind("voice"); kindRef.current = "voice"; setStep(1);
            return { opened: true };
          }
          let kds = kindSaid(t); if (kds.length > 1) kds = kds.filter((x) => x !== "movie");
          const about = /\babout\b|ብዛዕባ|ስለ|\bkuhusu\b|\bku saabsan\b/i.test(t) && t.split(/\s+/).length > 3; // "a documentary about Keren" = the kind AND the idea
          const kd = kds.length === 1 && (kds[0] === "ad" || t.length < 40 || about) ? kds[0] : "", lg = t.length < 24 || (kd && about) ? (LANG_WORDS.find(([, re]) => re.test(t)) || [])[0] : "";
          if (lg) { setLang(lg); langRef.current = lg; }
          if (kd) {
            if (kd === "ad") { setAdOld(false); setAdAbout(t.length > 24 ? t : ""); }
            const same = (kindRef.current || kind) === kd;
            setKind(kd); kindRef.current = kd; if (kd === "anim" && !same) setAnimType(/lesson|ትምህርቲ|ትምህርት/i.test(t) ? "lesson" : "story"); if (step === 0) setStep(1);
            if (kd === "docu" && /\b3 ?d\b/i.test(t)) startThree();
          }
          return { opened: kd === "ad", ask: !kd || kd === "ad" ? null : about ? (lg ? writeAsk(t) : langAsk("write", t)) : t.length < 40 ? scriptAsk() : null, state: { ...(kd ? { kind: kd, kind_name: PRICES[kd]?.label || kd } : {}), ...(lg ? { lang: lg, lang_name: LANGS.find((x) => x.id === lg)?.name } : {}) } };
        }
        case "set_kind": {
          if (a.kind === "ad" && !text.trim()) setAdOld(false);
          if (["news", "movie", "ad", "docu", "anim"].includes(a.kind)) { if (a.kind === "anim" && (kindRef.current || kind) !== "anim") setAnimType("story"); setKind(a.kind); kindRef.current = a.kind; if (step === 0) setStep(1); }
          return `Video kind: ${PRICES[a.kind]?.label || a.kind}`;
        }
        case "pick_kind": { // 💬 Dec 29: a tap on one of ALL the Studio cards
          if (a.href) { window.location.href = a.href; return { opened: true }; } // (a season has its own plan page)
          setKind(a.kind); kindRef.current = a.kind; if (step === 0) setStep(1);
          if (a.kind === "anim") setAnimType(a.sub || "story");
          if (a.sub === "3d") startThree(); else { setThreeOn(false); threeAsk.current = false; }
          setBookOn(a.kind === "voice" && a.sub === "book");
          if (a.kind === "ad") { setAdOld(false); if (!text.trim()) setAdAbout(""); }
          if (a.kind === "voice" || (a.kind === "ad" && !text.trim())) return { opened: true }; // their own page part takes over
          const m = PICKS.find((x) => x.kind === a.kind && (x.sub || "") === (a.sub || ""));
          if (!text.trim()) return { ask: { ...scriptAsk(), text: `${m.pic} ${m.title}. ${a.kind === "news" ? "Now paste your news here. Leave one empty line between two news." : "Now paste your script here."} I keep it word for word.` } };
          return { note: m.title, ask: voiceSaid ? drawAsk() : (() => { const x = afterStory(langNow, a.kind); return x.ask; })() }; // (the script was there first)
        }
        case "kind_again": return { ask: kindAsk() };
        case "script_help": return { ask: langAsk("idea") };
        case "script_own": return { ask: scriptAsk() };
        case "lang_other": return { ask: langAsk(a.next, a.idea) };
        case "lang_is": {
          if (!LANGS.some((x) => x.id === a.lang)) return { ask: langAsk(a.next, a.idea) };
          setLang(a.lang); langRef.current = a.lang;
          if (a.next === "idea") return { note: LANGS.find((x) => x.id === a.lang).name, ask: ideaAsk() };
          if (a.next === "write") return actRef.current({ do: "idea_is", text: a.idea, onProgress: a.onProgress });
          findTitles(text, a.lang, kindRef.current || kind || "movie");
          return { note: LANGS.find((x) => x.id === a.lang).name, ask: kindRef.current || kind ? afterStory(a.lang, kindRef.current || kind).ask : kindAsk() };
        }
        case "idea_is": {
          const t = String(a.text || "").trim();
          if (t.length < 4) return { ask: ideaAsk() };
          a.onProgress?.("Hehu is writing your script… (up to 1 minute)");
          const min = Number((t.match(/(\d+(?:[.,]\d+)?)\s*[- ]?\s*(?:min|ደቒቕ|ደቓይቕ|ደቂቃ|dakika|daqiiqo)/i) || [])[1]?.replace(",", ".")) || 1;
          const r = await actRef.current({ do: "write_script", idea: t, minutes: min });
          return typeof r === "string" ? { warn: r.replace(/^⚠️\s*/, ""), ask: writeAsk(t) } : r; // (the writer is busy: one tap tries again)
        }
        case "script_is": { // typed under "paste your script": a script of any length, or only an idea?
          const t = String(a.text || "").trim(), words = t.split(/\s+/).length;
          if (!a.sure && (words < 4 || (words < 30 && (/^(please )?(can you |could you )?(write|make|create|tell)\b|^(about|on)\b|\babout\b|ጽሓፈለይ|ጸሓፈለይ|ጻፍልኝ|ብዛዕባ/i.test(t) || !/[.!?።፧፤]/.test(t)))))
            return { ask: { text: "Is this your finished script, or an idea that I should write?", chips: [{ label: "📋 It is my script, word for word", act: { do: "script_is", text: t, sure: true } },
              { label: "✍️ It is an idea, write it for me", act: { do: "idea_lang", idea: t } }] } };
          return actRef.current({ do: "use_story", text: t, said: "" });
        }
        case "idea_lang": { // the idea names or shows its language → one tap; else the language question
          const lg = (LANG_WORDS.find(([, re]) => re.test(a.idea)) || [])[0];
          if (lg) { setLang(lg); langRef.current = lg; return { ask: writeAsk(a.idea) }; }
          return { ask: langAsk("write", a.idea) };
        }
        case "set_lang":
          if (LANGS.some((x) => x.id === a.lang)) { setLang(a.lang); langRef.current = a.lang; return `Voice language: ${LANGS.find((x) => x.id === a.lang).name}`; }
          return "";
        case "use_story": {
          const t = String(a.text || "").trim();
          if (!t) return "";
          setText(t); setDraws([]); setHehuReady(false);
          askedRef.current = { motion: false, music: false, subs: false }; motionWant.current = null; recApplied.current = null;
          // 🎞️ Dec 23 (Fik, RSF: "documentary" + "Tigrinya" were written, the video came out a Story in English)
          const said = String(a.said || "");
          const kd = kindSaid(said)[0];
          const lg = (LANG_WORDS.find(([, re]) => re.test(said)) || [])[0];
          const notes = [];
          if (kd) { setKind(kd); kindRef.current = kd; if (kd === "anim") setAnimType("story"); notes.push(`Video kind: ${PRICES[kd]?.label || kd}`); }
          const heard = lg || findLang(t); // 🌍 the script itself says its language (an English voice never reads a Tigrinya script)
          if (heard) { setLang(heard); langRef.current = heard; notes.push(`Voice language: ${LANGS.find((x) => x.id === heard)?.name}`); }
          if (step === 0) setStep(1);
          if (heard) findTitles(t, heard, kindRef.current || kind || "movie");
          setVoiceSaid(false);
          const nxt = !heard ? { ask: langAsk() } : !(kindRef.current || kind) ? { ask: { ...kindAsk(), text: "What should I make from it?" } } : afterStory(heard, kindRef.current || kind); if (nxt.note) notes.push(nxt.note);
          return { note: [`Story saved (${splitScenes(t).length} parts)`, ...notes].join(" · "), // then the narrator, logo, graphics, pictures
            ask: nxt.ask, said: Boolean(said) };
        }
        case "write_script": {
          const r = await writeScript({ idea: String(a.idea || "").slice(0, 600), kind: kindRef.current || kind || "movie", lang: langNow, minutes: Math.min(3, Math.max(0.5, Number(a.minutes) || 1)) });
          setText(r.scenes.map((x) => x.text).join("\n\n")); setDraws(r.scenes.map((x) => x.draw || ""));
          askedRef.current = { motion: false, music: false, subs: false }; motionWant.current = null; recApplied.current = null;
          if (r.title) { setTitle(r.title); askedRef.current.title = true; } else findTitles(r.scenes.map((x) => x.text).join("\n"), langNow, kind || "movie");
          if (!(kindRef.current || kind)) { setKind("movie"); kindRef.current = "movie"; if (step === 0) setStep(1); }
          const nxt = afterStory(langNow, kindRef.current || kind);
          return { note: [`Script written: ${r.scenes.length} scenes${r.title ? ` · “${r.title}”` : ""}`, nxt.note].filter(Boolean).join(" · "),
            story: (r.title ? `📖 ${r.title}\n\n` : "") + r.scenes.map((x, i) => `${i + 1}. ${x.text}`).join("\n"),
            ask: nxt.ask }; // 📝 Dec 23: then the narrator, logo, graphics, pictures
        }
        case "set_voice": { // 👩 Dec 21: Hana / Zuri / Ayana in the chat too
          const v = [(x) => x.id, (x) => (x.name || "").toLowerCase()].map((f) => voicesNow.find((x) => f(x) === String(a.voice || "").trim().toLowerCase() && !isOldVoice(x.id))).find(Boolean); // the button sends the id, the chat AI the name
          if (v) {
            setBrandState((b) => ({ ...b, voice: v.id }));
            setVoiceSaid(true);
            voiceEarly.current = a.next === "logo" ? null : v.id;
            if (a.next === "logo") return { note: `Narrator: ${v.name}`, ask: isNews() && !askedRef.current.newsPics ? newsPicsAsk() : threeAsk.current && (kindRef.current || kind) === "docu" ? threeStart() : logoAsk() }; // 📷 photos first: they decide how many scenes there are
            return `Voice: ${v.name}`;
          }
          return "";
        }
        case "news_pics": { // 📷 Dec 25
          setNewsMine(a.mine);
          const gaps = newsGaps();
          if (a.mine && gaps.length) return { note: `⚠️ News ${gaps.join(", ")} ${gaps.length > 1 ? "have" : "has"} no photo yet. Add one, or let our AI draw ${gaps.length > 1 ? "them" : "it"}.`, ask: newsPicsAsk() };
          askedRef.current.newsPics = true;
          if (allMine()) { askedRef.current.motion = true; motionWant.current = 0; } // (real news photos stay real)
          const u = askedRef.current.usualNext && usualOf("news", langNow);
          if (u) { const g = u.gfx === "no" ? await guideStep() : await gfxStep(true, a.onProgress); return { ...g, note: ["Your photos are in", g.note].filter(Boolean).join(" · ") }; }
          return { note: a.mine ? "Your photos are in" : "Our AI draws the missing pictures", ask: logoAsk() };
        }
        case "news_ready": goPlan(); setHehuReady(true); return { note: "Your video is ready to make", ask: makeAsk() };
        case "use_usual": { // ⚡ Dec 24
          const u = usualOf(kindRef.current || kind, langNow);
          if (!u) return { note: "", ask: voiceAsk(langNow) };
          applyUsual(u);
          if (savedClip("intro")) setOwnIntro(savedClip("intro"));
          if (savedClip("outro")) setOwnOutroOn(savedClip("outro"));
          askedRef.current = { ...askedRef.current, music: true, subs: true, bell: true, openClose: true };
          if (u.gfx === "no") { askedRef.current.big = true; setGfxLook((x) => ({ ...x, none: true })); }
          if (isNews() && !askedRef.current.newsPics) { askedRef.current.usualNext = true; return { note: "Your usual settings are on", ask: newsPicsAsk() }; }
          const g = u.gfx === "no" ? await guideStep() : await gfxStep(true, a.onProgress);
          return { ...g, note: ["Your usual settings are on", g.note].filter(Boolean).join(" · ") };
        }
        case "title_is": { // 📝 Dec 25
          const nm = String(a.text || "").replace(/\s+/g, " ").trim().slice(0, 110);
          askedRef.current.title = true;
          setTitle(nm);
          return { note: nm ? `📝 Title: “${nm}”` : "No title: the thumbnails show the first words of your story", ask: drawAsk() };
        }
        case "bell_name_ask": // ✏️ Dec 25 (Fik: the logo says Nakfa Press, the box said HehuLab)
          return { note: "", ask: { text: "What is your channel name? It shows on the Subscribe box, the opening and the ending.", typed: "bell_name", left: ASKS.filter(([k]) => !askedRef.current[k]).length,
            chips: [{ label: brand.name.trim() ? `Keep “${brand.name.trim()}”` : "Go on without a name", act: { do: "bell_choice", on: true } }] } };
        case "bell_name": {
          const nm = String(a.text || "").replace(/\s+/g, " ").trim().slice(0, 40);
          askedRef.current.bell = true; setYtSub(true); setBrandState((b) => ({ ...b, name: nm })); saveLookNow({ name: nm });
          return { note: `🔔 Subscribe graphic with “${nm}”`, ask: drawAsk() };
        }
        case "bell_choice": { // 🔔 Dec 24
          askedRef.current.bell = true;
          setYtSub(Boolean(a.on));
          return { note: a.on ? "🔔 Subscribe graphic: on" : "No Subscribe graphic", ask: drawAsk() };
        }
        case "set_subscribe": setYtSub(a.on !== false); return a.on !== false ? "🔔 Subscribe graphic: on" : "No Subscribe graphic";
        case "same_look": { // 💾 Dec 25: one tap = my logo + my own intro / outro
          setLogoSaid(true);
          if (!a.on && !a.none) return { note: "", ask: logoAsk(true) }; // ✏️ change: the separate questions
          setNoLogo(Boolean(a.none));
          askedRef.current.openClose = !a.none;
          const vi = a.none ? null : savedClip("intro"), vo = a.none ? null : savedClip("outro");
          if (a.none) keptClips.current = { intro: savedClip("intro"), outro: savedClip("outro") };
          setOwnIntro(vi); setOwnOutroOn(vo);
          const g = await gfxStep(false, a.onProgress);
          return { ...g, note: [a.none ? "No logo, no own intro" : `Your logo${vi ? " and your intro" : ""}${vo ? " and your outro" : ""} are on the video${vo ? "" : " · it ends with our thank-you card"}`, g.note].filter(Boolean).join(" · ") };
        }
        case "open_close": // 🎬 Dec 24
          askedRef.current.openClose = true;
          if (a.pick === "own") { if (savedClip("intro")) setOwnIntro(savedClip("intro")); if (savedClip("outro")) setOwnOutroOn(savedClip("outro")); }
          if (a.pick === "ready" || a.pick === "none") keptClips.current = { intro: ownIntro || keptClips.current.intro, outro: ownOutro || keptClips.current.outro };
          if (a.pick === "ready") { setOwnIntro(null); setOwnOutroOn(null); }
          if (a.pick === "none") { setOwnIntroState(null); setOwnOutro(null); setOpening((o) => ({ ...o, on: false })); setClosing((o) => ({ ...o, on: false })); }
          return { note: a.pick === "ready" ? (BOOKEND_KINDS.includes(kindRef.current || kind) ? "Ready-made opening and thank-you ending" : "No intro video") : a.pick === "none" ? "No opening, no ending" : "Your own video opens / closes it", ask: drawAsk() };
        case "clip_done": { // 📼 the chat uploaded my own intro / outro (they tapped "it's mine")
          let v;
          try { v = await uploadOwnClip(a.file, a.onProgress); } catch (e) { return { warn: e.message, ask: openCloseAsk() }; }
          if (a.part === "intro") setOwnIntro(v); else setOwnOutroOn(v);
          keptClips.current[a.part] = v; saveLookNow({ [`own_${a.part}`]: v });
          const both = a.part === "intro" ? ownOutro : ownIntro;
          if (both) askedRef.current.openClose = true;
          return { note: `Your own ${a.part} is saved (${v.seconds} s, plays with its own sound)${v.cut ? ` — it is ${v.cut} s long, so we use its first minute` : ""}`, clip: { play: v.play, name: v.name }, ask: both ? drawAsk()
            : { text: `Do you also have your own ${a.part === "intro" ? "outro" : "intro"} video?`, chips: [{ label: `📼 Upload my own ${a.part === "intro" ? "outro" : "intro"} (it's mine)`, act: { do: "pick_clip", part: a.part === "intro" ? "outro" : "intro" } },
              { label: "➡️ No, go on", act: { do: "open_close", pick: "own" } }] } };
        }
        case "logo_choice": // 🏷️ Dec 23: the logo question in the chat
          setLogoSaid(true); setNoLogo(!a.on);
          { const g = await gfxStep(false, a.onProgress); return { ...g, note: [a.on ? "Your logo is on the video" : "No logo on this video", g.note].filter(Boolean).join(" · ") }; }
        case "after_logo": { const g = await gfxStep(false, a.onProgress); return { ...g, note: ["Your logo is on the video", g.note].filter(Boolean).join(" · ") }; }
        case "gfx_choice": {
          setGfxLook((g) => ({ ...g, none: a.pick === "none" }));
          if (a.pick !== "all") askedRef.current.big = true; // (no graphics, or only dates & places: no question about a big one)
          if (a.pick === "none") { setScenes((l) => l.map((x) => ({ ...x, gfx: null, gfxAsk: "" }))); return { note: "No graphics", ...(await guideStep()) }; }
          if (a.pick === "dp") setScenes((l) => l.map((x) => (x.gfx && !["place", "timeline"].includes(x.gfx.type) ? { ...x, gfx: null, gfxAsk: "" } : x)));
          const hours = ["docu", "news"].includes(kindRef.current || kind) ? scenes.filter((x) => !x.clock && clockIn(x.text)).length : 0; // 🕔 Dec 30: an hour that stands in the words ("05:00") comes as a clock with the other graphics
          if (hours) setScenes((l) => l.map((x) => (!x.clock && clockIn(x.text) ? { ...x, clock: { time: clockIn(x.text), label: "" } } : x)));
          return { note: `${a.pick === "dp" ? "Graphics: only dates & places" : `Graphics: ${scenes.filter((x) => x.gfx).length} on the video`}${hours ? ` · 🕔 a clock on ${hours} scene${hours === 1 ? "" : "s"}` : ""}`, ...(await guideStep()) };
        }
        case "guide_wrong": { // 📚 👎 a library picture is wrong → tell HehuLab, ask this one again
          reportGuide(a.type, a.name).catch(() => {});
          setGuides((g) => ({ ...g, status: "ask", known: false, items: g.items.map((x) => (x.name === a.name ? { ...x, library: false, ready: false, pics: [], found: undefined } : x)) }));
          return { note: `Thanks — I told HehuLab. Please add the right picture for ${a.name}.`, guides: true, ask: { text: "Pick or add the right picture:", chips: [] } };
        }
        case "guides_done": {
          guidesDone();
          const n = guidesRef.current.items.reduce((k, g) => k + (g.pics || []).length, 0);
          return { note: n ? `${n} sample picture${n === 1 ? "" : "s"} saved — a guide for the drawing (they are not shown in the video). Nothing is drawn yet: first two quick questions.` : "No sample pictures",
            thumbs: guidesRef.current.items.flatMap((g) => (g.pics || []).map((p) => p.url)).filter(Boolean).slice(0, 8), ask: drawAsk() };
        }
        case "big_choice": { // 📈 Dec 26: which moving numbers come big in the middle
          askedRef.current.big = true;
          if (a.pick === "none") return { note: "No big graphic in the middle", ask: drawAsk() };
          const mid = (t) => a.pick === "middle" || a.pick === t;
          setScenes((l) => l.map((x) => (BIG[x.gfx?.type] ? { ...x, gfx: { ...x.gfx, spot: mid(x.gfx.type) ? "middle" : "corner" } } : x)));
          const on = bigOnes(scenes).filter((x) => mid(x.gfx.type));
          return { note: on.length ? `📈 Big in the middle: scene ${on.map((x) => x.n).join(", ")}` : "The numbers stay small, in the corner", ask: drawAsk() };
        }
        case "big_back": bigNew.current = null; return { note: "", ask: bigAsk() };
        case "big_add": return { note: "", ask: bigNumbersAsk((bigNew.current = { type: a.type }).type) };
        case "big_numbers": {
          const type = bigNew.current?.type || "count", g = readBig(type, a.text);
          if (!g) return { warn: `I could not read this: “${String(a.text || "").slice(0, 60)}”. Please type it like the example.`, ask: bigNumbersAsk(type) };
          bigNew.current = g;
          const at = numberScenes(g, scenes), hit = at.find((x) => !scenes[x.i].gfx) || at[0]; // 📈 Dec 31: the voice says this number → it goes there by itself, at that moment
          if (hit) {
            const put = (l) => l.map((x, k) => (k !== hit.i ? x : { ...x, gfx: { ...g, say: hit.say }, gfxAsk: "", ...(x.gfx ? { gfxOff: { gfx: x.gfx, ask: x.gfxAsk || "" } } : {}) }));
            setScenes(put); bigNew.current = null;
            return { note: `${BIG[type][0]} ${gfxSummary(g)}: it comes on scene ${hit.i + 1}, exactly when the voice says “${hit.say}”.${scenes[hit.i].gfx ? " (The graphic that was there is in “Removed graphics”.)" : ""}`, ask: bigAsk(put(scenes)) };
          }
          return { note: `${BIG[type][0]} ${gfxSummary(g)}`, ask: bigSceneAsk(g) };
        }
        case "big_scene": {
          const g = bigNew.current, i = Number((String(a.text || "").match(/\d+/) || [])[0]) - 1;
          if (!g?.spot) return { note: "", ask: bigAsk() };
          if (!scenes[i]) return { warn: `This film has scenes 1 to ${scenes.length}.`, ask: bigSceneAsk(g) };
          const put = (l) => l.map((x, k) => (k !== i ? x : { ...x, gfx: { ...g, say: sayIn(g, x.text) }, gfxAsk: "", ...(x.gfx ? { gfxOff: { gfx: x.gfx, ask: x.gfxAsk || "" } } : {}) }));
          setScenes(put); bigNew.current = null;
          return { note: `${BIG[g.type][0]} is on scene ${i + 1}, big in the middle${scenes[i].gfx ? " (the graphic that was there is in “Removed graphics”)" : ""}`, ask: bigAsk(put(scenes)) };
        }
        case "gfx_again": return gfxStep(false, a.onProgress); // 🔁 Dec 26 (Fik: "why only one graphics?")
        case "gfx_side": {
          const side = a.side === "left" ? "left" : "right";
          setGfxLook((g) => ({ ...g, side }));
          return { note: `Graphics on the ${side}`, preview: gfxFound.current, side, ask: gfxAskNow(side) };
        }
        case "ai3d_next": {
          const f = ai3dRef.current;
          if (!askedRef.current.ai3d && f.status === "done" && f.offers.length) return { ask: ai3dAsk() };
          if (hehuSummary.total && !threeAsk.current) { const nx = await actRef.current({ do: "next_step" }); return { ...nx, note: "🛠️ No scene clearly fits our 3D scenes" }; }
          return { ask: threeAsk.current && (kindRef.current || kind) === "docu" ? threeStart() : drawAsk() };
        }
        case "ai3d_no": { askedRef.current.ai3d = true; if (ai3dRef.current.status === "working") setAi3d(AI3D_EMPTY); const nx = await actRef.current({ do: "ai3d_go" }); return { note: "No 3D scenes", ask: nx?.ask }; }
        case "ai3d_all": case "ai3d_best": // 🛠️ Dec 31: the whole film in 3D, or only the scenes that fit best
          if (upGate()) return { note: "", ask: threeAsk.current ? threeStart() : motionAsk() };
          threeHow.current = true; askedRef.current.ai3d = false; setAi3d(AI3D_EMPTY);
          return { note: a.do === "ai3d_all" ? "Every scene in 3D" : "Only the best scenes in 3D", ask: ai3dAsk(true, a.do === "ai3d_all") };
        case "ai3d_yes": { // 🤖🛠️ the customer looked at them and said yes
          if (upGate()) return { note: "", ask: ai3dAsk() };
          const want = ai3dOn().filter((x) => !a.only || x.n === a.only), every = ai3dRef.current.every;
          askedRef.current.ai3d = true;
          if (!want.length) { const nx = await actRef.current({ do: "ai3d_go" }); return { note: "No 3D scenes: you removed them all", ask: nx?.ask }; }
          const r = await ai3dAdd(want, a.onProgress);
          if (every) { askedRef.current.motion = true; motionWant.current = 0; } // (the film moves already: no question about AI video)
          await new Promise((z) => setTimeout(z, 60)); // (the next question counts the pictures that are still needed)
          const nx = await actRef.current({ do: "ai3d_go" });
          return { note: r.done.length ? `${every && r.done.length > 6 ? `🛠️ ${r.done.length} scenes in 3D` : `🛠️ 3D on scene ${r.done.join(", ")}`} · ${shotsPay(want.filter((x) => r.done.includes(x.n)), kindRef.current || kind, owner)}` : "", thumbs: r.thumbs.slice(0, 6), ...(r.bad.length ? { warn: `Scene ${r.bad.join(", ")}: ${r.error} It gets an AI picture.` } : {}), ask: nx?.ask };
        }
        case "ai3d_go": return threeAsk.current ? { ask: threeNext() } : actRef.current({ do: "next_step" }); // (also right when the pictures are drawn already)
        case "pick_3d": { // the customer typed "add 3D", "make the attack in 3D"…
          if (!SHOT_KINDS.includes(kindRef.current || kind)) return "3D scenes are for documentaries, news, short movies and series";
          if (!shotTexts().some((x) => String(x || "").trim())) return "First I need your story. Then I pick the 3D scenes for you";
          if (editBase || !chatOn) { ai3dRun(true, a.all === true); setTimeout(() => document.querySelector("[data-ai3d]")?.scrollIntoView({ behavior: "smooth", block: "center" }), 120); return "🛠️ I am reading your scenes for 3D. Look at the box “3D scenes” in a moment: you say yes there"; }
          askedRef.current.ai3d = false; setAi3d(AI3D_EMPTY); ai3dRef.current = AI3D_EMPTY;
          threeHow.current = true;
          return { note: "", ask: ai3dAsk(true, a.all === true) };
        }
        case "motion_help": return { note: "", ask: { text: "AI video or 3D? This is the difference:", card: "motionHelp", chips: [{ label: "🛠️ Add a 3D scene", act: { do: "shot_open" } }, { label: "← Back", act: { do: "shot_back" } }] } };
        case "shot_open": askedRef.current.ai3d = true; setShotAt(bestScene(shotTexts())); setTimeout(() => document.getElementById("shot-picker")?.scrollIntoView({ behavior: "smooth", block: "start" }), 500); return { note: "", ask: shotAsk() };
        case "shot_back": return { note: "", ask: threeNext() || motionAsk() };
        case "shot_add": {
          const x = shotRef.current, texts = shotTexts(), i = Math.min(x.at, texts.length - 1);
          if (upGate()) return { note: "", ask: shotAsk() };
          let t;
          try { t = await makeShot(x.shot, wantsWhole(x.shot, texts[i], langRef.current || lang), { lang: langRef.current || lang, text: texts[i] }); } catch (e) { return { warn: `The 3D scene could not be added: ${e.message}`, ask: shotAsk() }; }
          if (scenes.length) setScenes((l) => l.map((y, k) => (k === i ? withClip(y, t) : y)));
          else shotWait.current = [...shotWait.current.filter((w) => w.text !== texts[i]), { text: texts[i], t }]; // (the scenes are made in the next step)
          await new Promise((z) => setTimeout(z, 60));
          const nx = threeNext();
          if (nx) return { note: `🛠️ 3D on scene ${i + 1}: ${shotWords(x.shot)}`, thumbs: [t.url], ask: nx };
          return { note: `🛠️ 3D on scene ${i + 1}: ${shotWords(x.shot)}`, thumbs: [t.url], ask: { ...motionAsk(), text: `✅ Your 3D scene is in. Now the other scenes: ${motionAsk().text}` } };
        }
        case "footage_no": askedRef.current.footage = true; return { note: "No real clips: AI pictures only", ask: drawAsk() };
        case "footage_add": { // 🎞️ the customer said yes → our own copy of each clip, then it is the scene's picture
          const f = footRef.current, want = f.offers.filter((x) => !f.off[x.clip.id]);
          askedRef.current.footage = true;
          if (!want.length) return { note: "No real clips: you removed them all", ask: drawAsk() };
          const { got, bad } = await clipsAdd(want, a.onProgress);
          await new Promise((r) => setTimeout(r, 60)); // (the next question counts the pictures that are still needed)
          const nx = await actRef.current({ do: "next_step" });
          return { note: got.length ? `🎞️ Real clip${got.length === 1 ? "" : "s"} on scene ${got.map((x) => x.n).join(", ")}${bad.length ? ` · scene ${bad.join(", ")} could not be copied and gets an AI picture` : ""}` : "",
            ...(got.length ? {} : { warn: "The clips could not be copied right now. Those scenes get AI pictures." }), thumbs: got.map((x) => x.t.url), ask: nx?.ask || drawAsk() };
        }
        case "motion_ok": // ✅ Dec 25 (Fik: "this is confusing, it should show continue")
          return canMakeNow ? { note: "These scenes will move", ask: makeAsk() }
            : hehuSummary.samples_waiting ? { note: "These scenes will move. Now look at the sample pictures below and say yes 👇" }
            : { note: "These scenes will move. I am still working on your pictures — I will tell you here when everything is ready." };
        case "make_now": goMake(); return { note: "Here is the Make screen" };
        case "open_editor_motion": // 🎥 the Editor's storyboard: each scene has its own 🎥 AI video switch
          setUiMode("editor");
          setTimeout(() => document.getElementById("scene-1")?.scrollIntoView({ behavior: "smooth", block: "start" }), 200);
          return "The Editor is open — switch 🎥 AI video on or off under each scene";
        case "subs_choice":
          askedRef.current.subs = true;
          if (["spoken", "en", "both", "none"].includes(a.subs)) setSubs(a.subs);
          return { note: a.subs === "none" ? "No subtitles" : a.subs === "spoken" ? "Subtitles in the spoken language"
            : a.subs === "en" ? "English subtitles — our AI writes the English lines (you can fix them in the Editor)" : "Both subtitles — the English lines are written by our AI", ask: drawAsk() };
        case "motion_typed":
        case "motion_choice": {
          const n = planParts().parts.length;
          const typed = a.do === "motion_typed" ? String(a.text || "").match(/\d+/)?.[0] : null;
          if (a.do === "motion_typed" && !typed) return { note: `⚠️ Please type a number from 0 to ${n}, or tap a button.`, ask: motionAsk() };
          const k = Math.min(n, Math.max(0, Number(typed ?? a.k) || 0));
          motionWant.current = k; askedRef.current.motion = true;
          if (scenes.length && scenes.some((x) => x.pv?.key || x.pic !== null)) { // pictures already there: apply now
            const f = tierFlags(scenes, 0, Math.min(scenes.length, k)); setScenes((cur) => cur.map((x, i) => ({ ...x, motion: f[i] })));
          }
          return { note: k ? `${k} scene${k === 1 ? "" : "s"} with AI video (our AI picks the ones with the most action)` : "No AI video — free camera moves", ask: drawAsk() };
        }
        case "music_choice": {
          askedRef.current.music = true;
          if (a.mode === "none") { setBrandState((b) => ({ ...b, music: "", pick_intro: "", pick_outro: "" })); return { note: "No music", ask: drawAsk() }; }
          if (a.mode === "ai") { setBrandState((b) => ({ ...b, music: "ai", pick_intro: "", pick_outro: "" })); return { note: "New AI music, made for this video", ask: drawAsk() }; }
          if (a.mode === "one") return { note: "", ...trackPick("bg") };
          setBrandState((b) => ({ ...b, music: "auto" }));
          return { note: "Music: AI picks it by the mood" + breathNote(), ask: hasEnds ? endsAsk() : drawAsk() };
        }
        case "ends_choice":
          if (!a.pick) { setBrandState((b) => ({ ...b, pick_intro: "", pick_outro: "" })); return { note: "AI picks the intro and outro songs", ask: drawAsk() }; }
          return { note: "", ...trackPick("intro") };
        case "set_music": {
          const t = tracks.find((x) => x.id === a.id);
          if (!t) return "";
          if (a.part === "bg") { setBrandState((b) => ({ ...b, music: t.id })); return { note: `Music: ${t.title}` + breathNote(), ask: hasEnds ? endsAsk() : drawAsk() }; }
          if (a.part === "intro") { setBrandState((b) => ({ ...b, pick_intro: t.id })); return { note: `Opening song: ${t.title}`, ...trackPick("outro") }; }
          setBrandState((b) => ({ ...b, pick_outro: t.id }));
          return { note: `Ending song: ${t.title}`, ask: drawAsk() };
        }
        case "set_style":
          if (["photo", "cartoon", "bible", "book"].includes(a.look)) { setPicLook(a.look); return `Picture style: ${a.look}`; }
          return "";
        case "draw_pictures":
          if (typeof a.few === "boolean") setFewPics(a.few); // 💰 Dec 25: all or fewer pictures
          if (!text.trim()) return "First the story, then the pictures.";
          if (!signedIn()) { openGate("draw"); return "Please make a free account first, so our AI can draw your pictures."; }
          { const g = await guideStep(); if (g.guides) return g; } // (when the AI helper asks to draw before the samples were asked)
          wantDraw.current = true;
          goPlan();
          // 📐 Dec 23 (Fik): on a split / narrow screen the pictures are BELOW the chat, not on the right
          return typeof window !== "undefined" && window.matchMedia("(min-width: 1024px)").matches
            ? "Drawing your pictures — they appear on the right" : "Drawing your pictures — scroll down to see them below the chat";
        case "approve_samples":
          if (pv?.id && pv.approved === false) { await approvePreview(pv.id); setPv((o) => ({ ...o, approved: true, scenes: [...o.scenes] })); return "Drawing the rest of the pictures"; }
          return "";
        case "fix_picture": {
          const sc = scenes[n];
          if (!sc || !String(a.what || "").trim()) return "";
          if (sc.pic === null && sc.pv?.key && pv?.id) redrawScene(n, String(a.what).trim());
          else await fixOwnPicture(n, String(a.what).trim());
          return `Fixing the picture of scene ${n + 1}`;
        }
        case "change_words": {
          const sc = scenes[n];
          if (!sc) return "";
          const r = await writeScript({ mode: "scene", text: sc.text, draw: sc.draw || "", instruction: String(a.how || "").slice(0, 300), lang, kind });
          setScene(n, { text: r.text, ...(sc.pic === null ? { draw: r.draw } : {}), ...((subs === "en" || subs === "both") && r.sub ? { sub: r.sub } : {}) });
          return `New words for scene ${n + 1}`;
        }
        case "change_word": { // 🔤 Dec 29: "write X as Y everywhere": first how many scenes, then the tap
          const k = (scenes.length ? scenes : splitScenes(text).map((x) => ({ text: x }))).filter((x) => changeWord(x, a.from, a.to)).length, w = String(a.from || "").trim(), t = String(a.to || "").trim();
          if (!w || !t) return "";
          if (!k) return `⚠️ “${w}” is not in your scenes. Please check the spelling, or paste the word from your story.`;
          return { ask: { text: `Change “${w}” to “${t}” in ${k} scene${k > 1 ? "s" : ""}? Your pictures stay.`, chips: [{ label: `✅ Yes, change ${k} scene${k > 1 ? "s" : ""}`, act: { do: "change_word_yes", from: w, to: t } }, { label: "No, leave it", act: { do: "next_step" } }] } };
        }
        case "change_word_yes": {
          if (!scenes.length) { setText(changeWord({ text }, a.from, a.to)?.text || text); return `“${a.from}” is now “${a.to}” in your story`; } // (no scenes yet: the story itself)
           const l = scenes.map((x) => changeWord(x, a.from, a.to) || x); newWords(l); return `“${a.from}” is now “${a.to}” in ${l.filter((x, i) => x !== scenes[i]).length} scenes`; }
        case "add_graphics": if (kind === "anim") return "Screen graphics are not used in animation"; runGfx(Array.isArray(a.only) ? a.only : null);
          return Array.isArray(a.only) && a.only.length ? `Adding screen graphics (${a.only.join(", ")})` : "Adding screen graphics (points, numbers, charts)";
        case "set_subtitles": if (["spoken", "en", "both", "none"].includes(a.subs)) { setSubs(a.subs); return `Subtitles: ${a.subs}`; } return "";
        case "set_quality": if (["hd", "4k"].includes(a.quality)) { setQuality(a.quality); return a.quality === "4k" ? "Quality: 4K" : "Quality: HD"; } return "";
        case "next_step": // 💬 Dec 24 (Fik: "how does the customer know the next step?"): the chat never stops without a next question
          if (!text.trim() && step < 5 && kind !== "voice") return { note: "", ask: kindRef.current || kind ? scriptAsk() : kindAsk() };
          if (!text.trim() || step >= 5 || hehuSummary.drawing || pvReady > 0 || kind === "voice") return "";
          if (!(kindRef.current || kind)) return { note: "", ask: kindAsk() };
          return { note: "", ask: !voiceSaid ? voiceAsk(langNow) : drawAsk() };
        case "set_music_mode": {
          if (!["auto", "ai", "none"].includes(a.mode)) return "";
          setBrandState((b) => ({ ...b, music: a.mode === "none" ? "" : a.mode, ...(a.mode === "none" ? { pick_intro: "", pick_outro: "" } : {}) }));
          return a.mode === "none" ? "No music now" : a.mode === "ai" ? "🎼 Our AI makes new music for this film" : "🎵 Our AI picks other songs by the mood. You can choose each song yourself in the 🎵 Music box below";
        }
        case "open_scene": {
          if (!scenes[n]) return `This film has scenes 1 to ${scenes.length}`;
          if (easyEdit) setEasyOpen(n); else setScene(n, { shut: false });
          setTimeout(() => document.getElementById(`scene-${n + 1}`)?.scrollIntoView({ behavior: "smooth", block: "start" }), 120);
          return `Scene ${n + 1} is open`;
        }
        case "set_clock": { // 🕔 Dec 30: "show 05:00 on scene 3"
          if (!scenes[n]) return `This film has scenes 1 to ${scenes.length}`;
          const c = clockOf({ clock: { time: String(a.time || ""), label: String(a.label || "") } });
          setScene(n, { clock: a.time ? c : null });
          return a.time && !c ? "" : c ? `🕔 A clock with ${c.time} is on scene ${n + 1}` : `No clock on scene ${n + 1} now`;
        }
        case "find_clips": clipsFind(); setTimeout(() => document.querySelector("[data-free-clips]")?.scrollIntoView({ behavior: "smooth", block: "center" }), 120); return "🎞️ I am searching the free libraries. Look at the box “Free real clips”";
        case "ready": setHehuReady(true); return "";
        default: return "";
      }
    } catch (e) {
      return `⚠️ ${e.message}`;
    }
  };
  const adOn = kind === "ad" && (editBase ? Boolean(editBase.job.pro_ad) : !adOld && step < 5); // 📣 Dec 27: the ad maker (its own page part, Easy + Editor)
  const chatOn = uiMode === "easy" && !editBase && step < 5 && kind !== "voice" && !flowOn;
  const hehuSummary = {
    kind, kind_name: kind ? PRICES[kind]?.label : "", lang, lang_name: LANGS.find((x) => x.id === lang)?.name || "",
    title, story_set: Boolean(text.trim()), story_parts: text.trim() ? splitScenes(text).length : 0, scenes: scenes.length,
    style: lookNow, subtitles: subs, quality, logo: Boolean(brand.logo), voice: brand.voice, graphics: scenes.filter((x) => x.gfx).length,
    signed_in: signedIn(), drawing: Boolean(pv && pv.stage !== "failed" && !(pv.stage === "drawing" && pvDone(pv))),
    plan_failed: Boolean(pv?.stage === "failed" && pvFor === storySig), plan_percent: pv?.stage === "describing" && pv.plan_total ? Math.round((100 * (pv.planned || 0)) / pv.plan_total) : 0, drawn: pvReady, total: pvTotal, reading: pv?.stage === "describing",
    pictures_done: Boolean(pv && pv.stage === "drawing" && pvDone(pv) && pvFor === storySig && pv.approved !== false && !noPicture),
    samples_waiting: Boolean(pv?.approved === false && pv?.stage === "drawing" && pvDone(pv) && pvFor === storySig),
    waiting_for_ok: pv?.approved === false ? Math.max(0, (pv.scenes || []).filter((x) => x.draw).length - (pv.shared || 0) - (pv.samples || []).length) : 0,
    eta_minutes: pv && pv.stage === "drawing" && !pvDone(pv) ? Math.max(1, Math.ceil(((pvNowTotal - pvNowReady) / 5) * 0.7)) : 0,
    ready: hehuReady,
  };
  const canMakeNow = (hehuReady || hehuSummary.pictures_done) && !noPicture && !pvWorking;
  const goMake = () => { if (!planSame()) buildPlan(); setStep(5); };
  const makeAsk = () => { const l = `✨ Make it · ${owner ? "👑 Free for you" : creditUsed ? `${money(toPay)} (+ ${money(creditUsed)} credit)` : money(q.price)}`;
    return { text: `Everything is ready: ${hehuSummary.kind_name || "your video"} · ${hehuSummary.lang_name} · ${scenes.length} scenes${gfxList.length ? ` · ${gfxList.length} graphics` : ""}. Shall we make it?`, chips: [{ label: l, act: { do: "make_now" } }] }; };
  const saidReady = useRef("");
  useEffect(() => { // ✨ Dec 25: the Make button comes IN the chat, not only beside it
    const last = hehuChat[hehuChat.length - 1];
    const open = last?.role === "assistant" && ((last.acts && (last.chips || []).length) || last.guides || last.pick);
    if (!chatOn || !canMakeNow || !hehuSummary.pictures_done || !pv?.id || open || saidReady.current === pv.id) return;
    saidReady.current = pv.id;
    const a = makeAsk();
    setHehuChat((m) => [...m, { role: "assistant", content: `✅ All your pictures are ready.\n\n${a.text}`, q: a.text, chips: a.chips.map((c) => c.label), acts: Object.fromEntries(a.chips.map((c) => [c.label, c.act])) }]);
  }, [canMakeNow, pv?.id, hehuChat.length]); // eslint-disable-line react-hooks/exhaustive-deps
  function startNextPart() { // 📏 Dec 22: the rest of the story opens as the next part (same language, voice and look)
    if (!nextPart) return;
    const no = partOf(title) + 1;
    try {
      localStorage.setItem(GUEST_KEY, JSON.stringify({ at: Date.now(), step: 1, fewPics, kind, lang, title: `${baseTitle(title) || "My video"} · Part ${no}`,
        text: nextPart.text, subs, subText: nextPart.sub, drawText: "", draws: nextPart.draws, delivery, scenes: [] }));
    } catch (e) { /* fine */ }
    window.location.href = `/studio/create/?kind=${kind}`;
  }

  function goPlan() {
    if (!planSame()) buildPlan();
    setNewsWarn(false);
    setStep(4);
  }

  const setScene = (i, patch) => setScenes((cur) => cur.map((s, k) => (k === i ? { ...s, ...(s.footage && !("footage" in patch) && ("pic" in patch || "pv" in patch) ? { footage: null, clipWas: null } : {}), ...patch } : s))); // (Dec 25: on the newest list — two pictures changing at once no longer undo each other)
  // 🔤 Dec 29: new words in many scenes at once. The drawn pictures belong to their scene by its words, so those are renamed too (nothing is drawn or paid again)
  function newWords(list, undo) {
    const was = new Map(scenes.map((x, i) => [x.text, list[i]?.text ?? x.text]));
    if (pv?.texts) {
      const texts = pv.texts.map((t) => was.get(t) ?? t);
      if (keptPv.current) keptPv.current = { ...keptPv.current, texts };
      setPv((v) => (v ? { ...v, texts } : v));
      if (pvFor === storySig) setPvFor(list.map((x) => x.text).join("\n") + "|" + lookNow);
    }
    // only the words: a picture that became ready meanwhile stays
    setScenes((cur) => (cur.length !== list.length ? cur : cur.map((x, i) => ({ ...x, text: list[i].text, sub: list[i].sub, headline: list[i].headline, ...(undo || list[i] !== scenes[i] ? { gfx: list[i].gfx, gfxOff: list[i].gfxOff } : {}) }))));
  }
  const wordsBox = () => scenes.length > 0 && !isVoice && (
    <ChangeWords scenes={scenes} onApply={newWords} priceOf={editBase ? (list) => { const n = quote(quoteJobFor(list), account?.admin ? 0 : account?.discount_pct || 0, account?.admin ? null : account?.promo), k = quoteJobFor(list).changedCount;
      return owner ? `👑 ${k} scenes are made again: free for you · our cost about ${money(n.cost)} · customers pay ${money(n.price)}` : `${k} scenes are made again: ${money(n.price)} for this edit. You pay only when you press Make it.`; } : null} />);
  const moveScene = (i, d) => {
    const j = i + d;
    if (j < 0 || j >= scenes.length) return;
    const s = [...scenes];
    [s[i], s[j]] = [s[j], s[i]];
    setScenes(s);
    setEasyOpen((v) => (v === i ? j : v));
  };

  async function addPics(files) {
    if (!signedIn()) return openGate("upload");
    const urls = await Promise.all([...files].filter((f) => f.type.startsWith("image/")).map(fileToDataUrl));
    setPics((p) => [...p, ...urls].slice(0, 40));
  }

  // 📅 Dec 23 (Fik, RSF: the old plain "ዳርፉር · 2003" box at the top left): the place/time caption becomes the new sliding
  // place + date card (not in 🎨 animation — no graphics there; a real photo's credit line stays as it is)
  // 📍 Dec 25 (Fik: "the graphic is a lot"): only when the place or the year is NEW, never beside another graphic, and never
  // where he pressed ✕ (gfxOff)
  function capOf(s) {
    if (!DATE_KINDS.includes(kind) || kind === "anim" || s.noCap || plainReal(s)) return null;
    const d = (s.date || "").trim();
    if (!d) return null;
    const parts = d.split(/\s*[·|•]\s*/).filter(Boolean);
    const when = parts.filter((x) => /\d/.test(x)).join(" · ");
    const name = parts.filter((x) => !/\d/.test(x)).join(", ");
    return { type: "place", name, sub: "", when, say: "" };
  }
  const capCards = (() => {
    const out = [];
    let name = "", when = "", last = -9;
    if (gfxLook.none) return out; // 🚫 "No graphics" also means no place cards
    scenes.forEach((s, i) => {
      if (s.gfx) {
        if (s.gfx.type === "place") { name = s.gfx.name || name; when = s.gfx.when || when; }
        last = i;
        return;
      }
      const c = capOf(s);
      if (!c || !((c.name && c.name !== name) || (c.when && c.when !== when))) return;
      name = c.name || name; when = c.when || when;
      if (s.gfxOff || i - last < 2 || scenes[i + 1]?.gfx) return;
      out[i] = c; last = i;
    });
    return out;
  })();
  const capCard = (s) => capCards[scenes.indexOf(s)] || null;
  // ✕ ↩ Dec 25 (Fik): take one graphic off the video — it waits in "Removed graphics" and can come back
  const gfxRemove = (i) => setScenes((l) => l.map((x, k) => { const g = x.gfx || capCards[k]; return k === i && g ? { ...x, gfx: null, gfxAsk: "", gfxOff: { gfx: g, ask: x.gfxAsk || "" } } : !x.gfx && !capCards[k] && !x.noCap ? { ...x, noCap: true } : x; })); // (Dec 31: taking one off brought small place cards on other scenes)
  // 🔴 Dec 31 (his 49-scene film): a moving map fills the whole screen, so on a 3D scene, a real clip or an AI video it would hide a film that is paid → it waits in "Removed graphics"
  const mapHides = (x) => x.gfx?.type === "map" && (Boolean(x.footage) || Boolean(x.motion)) && !(editBase?.job.scenes || []).some((y) => y.text === x.text && y.gfx?.type === "map" && Boolean(y.motion) === Boolean(x.motion) && (y.footage?.key || "") === (x.footage?.key || ""));
  useEffect(() => { if (scenes.some(mapHides)) setScenes((l) => l.map((x) => (mapHides(x) ? { ...x, gfx: null, gfxAsk: "", gfxOff: { gfx: x.gfx, ask: x.gfxAsk || "" }, noCap: true } : x.gfx || capCards[l.indexOf(x)] || x.noCap ? x : { ...x, noCap: true }))); }, [scenes]); // eslint-disable-line react-hooks/exhaustive-deps
  const gfxSpot = (i, spot) => setScenes((l) => l.map((x, k) => (k === i && x.gfx ? { ...x, gfx: { ...x.gfx, spot } } : x)));
  const gfxBack = (i) => setScenes((l) => l.map((x, k) => (k === i && x.gfxOff && !mapHides({ ...x, gfx: x.gfxOff.gfx }) ? { ...x, gfx: x.gfxOff.gfx, gfxAsk: x.gfxOff.ask, gfxOff: null } : x)));
  const gfxList = scenes.map((x, i) => ({ i, gfx: x.gfx || capCards[i] || null, own: Boolean(x.gfx), ask: x.gfxAsk || "" })).filter((x) => x.gfx);
  const gfxGone = scenes.map((x, i) => ({ i, gfx: x.gfxOff?.gfx, ask: noNumber(x.gfxOff?.gfx, x.gfxOff?.ask) ? x.gfxOff.ask || "The number is missing" : "" })).filter((x) => x.gfx);
  const [gfxAt, setGfxAt] = useState(1); // ➕ Dec 27: steps or a map, added by hand to one scene
  const gfxAdd = (type) => { const i = Math.min(scenes.length, Math.max(1, gfxAt)) - 1; setScene(i, { gfx: type === "steps" ? { type, title: "", mark: "number", metal: "gold", items: [{ text: "", say: "" }, { text: "", say: "" }, { text: "", say: "" }] } : { type, title: "", places: [], distance: null, unit: "km", say: "" }, gfxAsk: "" }); };
  const gfxAddBox = () => scenes.length > 0 && kind !== "anim" && (
    <p className="mt-3 flex flex-wrap items-center gap-2 text-sm font-bold">➕ Add to scene <input className="input w-20 py-1" type="number" min={1} max={scenes.length} aria-label="Scene number" value={gfxAt} onChange={(e) => setGfxAt(Number(e.target.value) || 1)} />
      <button type="button" className="chip" onClick={() => gfxAdd("steps")}>🥇 Steps 1, 2, 3</button><button type="button" className="chip" onClick={() => gfxAdd("map")}>🗺️ A map</button></p>);
  const removedBox = () => gfxGone.length > 0 && (
    <details className="mt-3 rounded-xl border-2 border-dashed border-line p-3">
      <summary className="cursor-pointer text-sm font-extrabold">🗑️ Removed graphics ({gfxGone.length}) — not in the video</summary>
      <ul className="mt-2 grid gap-2">{gfxGone.map((x) => (
        <li key={x.i} className="flex items-start gap-2 text-sm"><b className="shrink-0">Scene {x.i + 1}</b><span className="min-w-0 flex-1 break-words font-geez text-muted">{GFX_KINDS.find((g) => g.id === x.gfx.type)?.icon} {gfxSummary(x.gfx)}{x.ask && <b className="block font-body text-accent">❓ {x.ask} Bring it back, then type the number in the 🎛️ Editor.</b>}</span>
          <button type="button" className="shrink-0 font-extrabold text-brand" onClick={() => gfxBack(x.i)}>↩ Bring back</button></li>))}</ul>
    </details>
  );
  const gfxPanel = () => (gfxList.length + gfxGone.length > 0 || (scenes.length > 0 && POINT_KINDS.includes(kind))) && ( // 📊 Easy: every graphic with its ✕, beside the chat
    <details className="mt-3 rounded-2xl border-2 border-line p-3">
      <summary className="cursor-pointer text-sm font-extrabold">📊 Graphics on the video ({gfxList.length}) — ✕ takes one off</summary>
      <ul className="mt-2 grid max-h-72 gap-2 overflow-y-auto">{gfxList.map((x) => (
        <li key={x.i} className="flex items-start gap-2 text-sm"><b className="shrink-0">Scene {x.i + 1}</b><span className="min-w-0 flex-1 break-words font-geez">{GFX_KINDS.find((g) => g.id === x.gfx.type)?.icon} {gfxSummary(x.gfx)}{x.ask && <b className="block text-accent">❓ {x.ask} (✏️ in the Editor)</b>}
          {["line", "ring", "count", "bar"].includes(x.gfx.type) && <span className="mt-1 flex gap-1 font-body">{[["auto", "Auto"], ["middle", "Middle"], ["corner", "Corner"]].map(([id, nm]) => (
            <button key={id} type="button" title="Where it shows on the picture" className={`rounded-full border px-2 text-xs font-bold ${(x.gfx.spot || "auto") === id ? "border-brand text-brand" : "border-line text-muted"}`} onClick={() => gfxSpot(x.i, id)}>{nm}</button>))}</span>}{["steps", "map"].includes(x.gfx.type) && <details className="mt-1 font-body"><summary className="cursor-pointer font-bold text-brand">✏️ Change · ▶ see it</summary><MapSteps g={x.gfx} lang={lang} easy={!editor} color={gfxLook.colors?.[0]} onChange={(v) => setScene(x.i, { gfx: { ...x.gfx, ...v } })} /></details>}</span>
          <button type="button" aria-label={`Remove the graphic of scene ${x.i + 1}`} className="shrink-0 rounded-full border-2 border-line px-2 font-extrabold hover:border-accent hover:text-accent" onClick={() => gfxRemove(x.i)}>✕</button></li>))}</ul>
      {gfxAddBox()}
      {gfxRun?.unread > 0 && !gfxRun.busy && <p className="mt-2 text-sm font-bold text-accent">⚠️ {gfxRun.unread} scenes could not be read.</p>}
      <button type="button" className="btn-line mt-2 text-sm" disabled={gfxRun?.busy} onClick={() => runGfx()}>{gfxRun?.busy ? "⏳ Reading your story…" : "🔁 Read my story again for more"}</button>
      {gfxRun?.error && !gfxRun.busy && <p className="mt-2 text-sm font-bold text-accent">⚠️ {gfxRun.error}</p>}
      {removedBox()}
    </details>
  );
  // 📷 Dec 18 / Dec 24 (Fik: "an edit, Google or upload before approve"): the customer's own picture for one scene —
  // the storyboard, the Editor's sample check and the Easy chat's check card all use this
  async function ownPicture(i, f) {
    if (!f || !String(f.type || "").startsWith("image/")) return;
    const url = await fileToDataUrl(f);
    const at = picsRef.current.length;
    picsRef.current = [...picsRef.current, url];
    setPics((p) => [...p, url]);
    setScene(i, { pic: at, fixOpen: false, real: false });
    if (editBase) { // 💾 Dec 19: in an edit the picture goes to our server right away, so the edit can be saved
      try { const key = await uploadPicture(url); setLibKeys((m) => ({ ...m, [url]: key })); } catch (e2) { setPvErr(e2.message); }
    }
  }
  async function fillEnglish() { // 🔤 the English line of every scene that has none yet (Easy + Editor)
    const need = scenes.map((x, i) => (!(x.sub || "").trim() && (x.text || "").trim() ? i : -1)).filter((i) => i >= 0);
    if (!need.length) return {};
    const r = await translateLines(lang, need.map((i) => scenes[i].text));
    const fix = Object.fromEntries(need.map((i, k) => [i, r.lines[k] || ""]));
    setScenes((l) => l.map((x, i) => (fix[i] ? { ...x, sub: fix[i] } : x)));
    return fix;
  }
  async function make(only = "") { // only = "order": 🍰 just the order, for its price or for paying before the pictures are drawn
    // 🎵 Dec 23 (Fik): the opening / ending songs the customer picked (chat or Editor); empty = our AI picks
    const musicPicks = { ...(brand.pick_intro ? { pick_intro: brand.pick_intro } : {}), ...(brand.pick_outro ? { pick_outro: brand.pick_outro } : {}) };
    setError("");
    if (!server.api) return setError("The Studio server is not connected yet. Run studio_deploy.sh first.");
    if (!signedIn()) return openGate("make");
    if (!only) {
    if (account && !account.can_order) return setError("You are on the waiting list. We will email you when your account can make videos.");
    if (!isVoice && !editBase && pvWorking) return setError("⏳ Your pictures are still being drawn — wait until every picture is ready, then press Make.");
    let subFix = {}; // 🔤 Dec 24: English subtitles asked for but not written → our AI writes them now (one quick call)
    if (!only && !isVoice && (subs === "en" || subs === "both") && scenes.some((x) => !(x.sub || "").trim() && (x.text || "").trim())) {
      try { subFix = await fillEnglish(); } catch (e) { return setError(e.message); }
    }
    if (!isVoice && !editBase && pv?.approved === false && pvFor === storySig) return setError("⏳ Waiting for you: say ✅ Yes to the sample pictures first, so the other pictures are drawn.");
    if (!isVoice && tooLong(q)) return setError(`⏳ ${tooLong(q)}`); // Dec 24: said before paying
    if (noPicture) return setError(`🖼️ ${noPicture} scene${noPicture === 1 ? " has" : "s have"} no picture for this story yet — press 🎨 Draw my pictures (or upload your own) first. We never make a video without pictures.`);
    }
    if (brand.save && !only) {
      const { save, ...b } = brand;
      setBrand(b);
    }
    try {
      if (!only) setJob({ status: "uploading", progress: 0, message: "Uploading your pictures", started: Date.now() });
      let body;
      let logoKey = brand.logo && accountLogo && brand.logo === accountLogo.url ? accountLogo.key : null;
      let keepLogo = logoKey; // the saved logo (kept for next time even when this video has 🚫 no logo)
      if (isVoice) {
        body = { kind: "voice", voice: brand.voice, text, title, speed: brand.speed || 1, lang };
        if (bookOn) { // 📚 a book: one MP3 per chapter + the whole book
          if (!bookRights) { setJob(null); return setError("Please tick “I own the rights to this book” first."); }
          const ch = splitChapters(text);
          body = { kind: "voice", voice: brand.voice, title, speed: brand.speed || 1, lang, audiobook: true, rights: true,
            texts: ch.map((c) => c.text), chapters: ch.map((c) => c.title) };
        }
      } else {
        const keys = {};
        for (const i of new Set(scenes.map((s) => s.pic).filter((x) => x !== null))) keys[i] = libKeys[pics[i]] || (await uploadPicture(pics[i]));
        if (brand.logo && !logoKey && !noLogo) logoKey = await uploadPicture(brand.logo);
        keepLogo = logoKey;
        if (noLogo) logoKey = null; // 🚫 no logo on this video
        const bookend = async (b, fallback, part) => (!hasBookends || !b.on || !(b.big || fallback || b.small) ? null
          : { big: (b.big || fallback || "").trim(), small: (b.small || "").trim(), image: b.key || null,
            draw: b.key || b.plain ? "" : (b.draw || "").trim(), seconds: cardSecs(part), plain: Boolean(b.plain && !b.key),
            ...(part === "closing" && kind === "docu" && (b.sources || "").trim() ? { sources: b.sources.trim() } : {}),
            ...(brand.name.trim() ? { channel: brand.name.trim() + (part === "opening" ? ` · ${new Date().getFullYear()}` : "") } : {}) });
        body = {
          kind: "video", style: kind, voice: brand.voice, title: nextPart && partOf(title) === 1 && !/· Part \d+$/.test(title) ? `${title || "My video"} · Part 1` : title, logo: logoKey, pv_ids: pvSets.map((x) => x.id),
          ...(lookPic?.key && (lookSync.color || lookSync.refine) ? { look_sync: { key: lookPic.key, color: lookSync.color, refine: lookSync.refine } } : {}),
          ...(scenes.some((s) => s.gfx || capCard(s)) ? { gfx_look: gfxLook } : {}), delivery, quality, subtitles: subs !== "none", speed: brand.speed || 1, lang,
          intro: brand.use_intro && (brand.intro.trim() || logoKey) ? { text: brand.intro.trim(), name: brand.name } : null,
          outro: brand.use_outro && (brand.outro.trim() || logoKey) ? { text: brand.outro.trim(), name: brand.name } : null,
          transitions: kind === "news" && brand.use_sting !== false,
          anim_type: kind === "anim" ? animType : undefined,
          presenter: brand.presenter && kind === "news" ? { id: brand.presenter, mode: brand.presenter_mode || "ends" } : null,
          music: brand.music === "ai" ? { mode: "ai", genre: brand.ai_genre || "calm", idea: brand.ai_idea || "", volume: brand.music_volume || "low",
            season: brand.ai_season_on && (brand.ai_season || "").trim() ? brand.ai_season.trim() : "" } // 📺 one theme song for the season
            : !tracks.length || !brand.music ? null
            : brand.music === "auto"
              ? (mplan && mplan.n === scenes.length && mplan.sections.length
                ? { sections: mplan.sections.map(({ from, to, mood, id }) => ({ from, to, mood, id })), intro: mplan.intro?.id || null, outro: mplan.outro?.id || null,
                  moments: Object.fromEntries((mplan.moments || []).map((m) => [String(m.at), m.id])), volume: brand.music_volume || "low",
                  songs: mplan.songs || null, no_cue: mplan.no_cue || [], ...musicPicks }
                : { mode: "auto", volume: brand.music_volume || "low", songs: brand.music_songs === undefined ? 3 : brand.music_songs || null, ...musicPicks })
              : tracks.some((t) => t.id === brand.music) ? { id: brand.music, volume: brand.music_volume || "low", ...musicPicks } : null,
          // 🎥 a drawn preview picture: its description still guides the AI motion, so the animals don't change while moving
          scenes: scenes.map((s) => (s.gfx ? { ...s, gfx: withWord(s.gfx, s.text) } : s)).map((s, i) => ({ text: s.text, prompt: s.prompt || (s.pic === null && s.pv?.key ? s.draw || "" : ""), image: s.pic !== null ? keys[s.pic] : s.pv?.key || null,
            draw: s.pic !== null || s.pv?.key ? "" : s.draw || "", motion: s.motion, seconds: s.seconds,
            headline: kind === "news" ? (s.headline || "").trim() : "", sub: subs === "en" || subs === "both" ? (s.sub || subFix[i] || "").trim() : "",
            moment: hasBookends && Boolean(s.moment), mood: s.mood || null, gentle: Boolean(s.motion && s.gentle), what_moves: s.motion ? s.whatMoves || "" : "",
            move: s.motion ? null : s.move || null, // 🎥 Dec 18: camera move on the still picture
            ...(POINT_KINDS.includes(kind) ? { points: (s.points || []).map((x) => x.trim()).filter(Boolean).slice(0, 5) } : {}),
            // 📅 Dec 24 (Fik: the old "ዳርፉር · 2017" box still showed next to the new card): a scene with a screen graphic
            // never gets the old caption too (a real photo keeps its credit line)
            ...(DATE_KINDS.includes(kind) ? { date: kind !== "anim" && !plainReal(s) && !s.noCap ? "" : (s.date || "").trim() } : {}),
            ...(clockOf(s) ? { clock: clockOf(s) } : {}), // 🕔
            people: s.people ?? null, ...(kind === "news" && s.newsNo ? { news_no: s.newsNo } : {}),
            ...(s.footage?.key && kind !== "anim" ? { footage: { key: s.footage.key, from: s.footage.from || 0, seconds: s.footage.seconds, credit: s.footage.credit, title: s.footage.title || "", page: s.footage.page || "", library: s.footage.library || "", ...(s.footage.shot ? { shot: s.footage.shot, ...(s.footage.whole ? { whole: true } : s.footage.part ? { part: s.footage.part } : {}), ...(s.footage.maybe ? { maybe: true } : {}), ...(s.footage.own_lang ? { own_lang: true } : {}), ...(s.footage.sound ? { sound: true } : {}) } : {}) } } : {}), // 🎞️
            ...((s.gfx && !noNumber(s.gfx, s.gfxAsk)) || capCard(s) ? { gfx: noNumber(s.gfx, s.gfxAsk) ? capCard(s) : s.gfx || capCard(s) } : {}) })), // 📊 Dec 19: a screen graphic (📅 Dec 23: the caption = the new card)
          subs: subs === "none" ? "spoken" : subs, // (No subtitles = subtitles: false)
          ...(kind === "news" && aiMark ? { ai_mark: true } : {}),
          youtube_copy: ytCopy, upright_copy: uprightCopy, thumb_text: thumbText.trim(),
          music_breaths: musicBreaths && ["docu", "movie", "series", "anim"].includes(kind),
          look: lookNow,
          opening: await bookend(opening, title, "opening"),
          closing: await bookend(closing, "", "closing"),
          // 📼🔔 Dec 24
          own_intro: ownIntro ? { key: ownIntro.key, seconds: ownIntro.seconds, rights: true } : null,
          own_outro: ownOutro ? { key: ownOutro.key, seconds: ownOutro.seconds, rights: true } : null,
          yt_sub: ytSub ? { channel: brand.name.trim() } : null,
        };
        if (editBase) { // ✏️ same voice, music and look as the video being edited, so its unchanged scenes are reused
          const b0 = editBase.job;
          body = { ...body, base: editBase.id, style: b0.style, voice: brand.voice || b0.voice, // 👩 Dec 21: the voice can change in an edit (every scene is read again)
             speed: b0.speed || 1, lang: b0.lang, logo: noLogo ? null : b0.logo, // 🚫 Dec 19: No logo works in edits too
            intro: b0.intro, outro: b0.outro, presenter: b0.presenter ? { id: b0.presenter.id, mode: b0.presenter.mode } : null,
            transitions: b0.transitions, anim_type: b0.anim_type || undefined }; // 🎵 Dec 19: the music chosen on this page (was always the old one)
        }
      }
      if (only) return body;
      const usualNow = isVoice || editBase ? usual : { ...usual, [kind]: { voice: brand.voice, music: brand.music || "", music_volume: brand.music_volume, subs, yt_sub: ytSub, no_logo: noLogo, youtube_copy: ytCopy, upright_copy: uprightCopy,
        gfx: POINT_KINDS.includes(kind) ? (scenes.some((x) => x.gfx) ? "yes" : "no") : "" } };
      if (brand.save) try { localStorage.setItem("hehu-usual", JSON.stringify(usualNow)); } catch (e) { /* fine */ }
      // keep my look on my account too (logo, name, voice), so it is there on any computer
      if (brand.save && account) {
        saveMyLook({ name: brand.name, logo: keepLogo || (brand.logo ? accountLogo?.key : null) || null, voice: brand.voice,
          intro: brand.intro, outro: brand.outro, use_intro: brand.use_intro, use_outro: brand.use_outro, use_sting: brand.use_sting,
          presenter: brand.presenter, presenter_mode: brand.presenter_mode, music: brand.music, music_volume: brand.music_volume,
          // 📼🔔⚡ Dec 24 (an edit of an old video never changes what I usually use)
          ...(editBase || isVoice ? { own_intro: account.brand?.own_intro || null, own_outro: account.brand?.own_outro || null, yt_sub: Boolean(account.brand?.yt_sub) }
            : { own_intro: ownIntro || savedClip("intro"), own_outro: ownOutro || savedClip("outro"), yt_sub: ytSub,
              usual: usualNow }) }).catch(() => {});
      }
      const r = await createJob(body);
      // 💾 (the saved edit is KEPT after Make — Dec 19: the video failed and the work was gone; "↺ Start again" clears it)
      clearDraft(false); // ordered: the draft is done
      if (r.checkout_url) {
        // pay first (Stripe); after paying, "My videos" shows the job being made
        setJob({ id: r.id, status: "paying", progress: 0, message: "Opening the secure payment page (Stripe)…" });
        window.location.href = r.checkout_url;
        return;
      }
      // 🎞️ every video has its own page that shows the progress live (and the player when it's ready)
      window.location.href = `/studio/video/?id=${r.id}`;
    } catch (e) {
      if (only) throw e;
      setJob((j) => ({ ...(j || {}), status: "failed", message: e.message }));
    }
  }

  const canNext =
    (screen === 0 && kind && text.trim().length > 0) ||
    (screen === 1 && (isVoice || (scenes.length > 0 &&
      scenes.every((s) => !s.motion || s.pic !== null || s.pv?.key || s.prompt.trim() || (s.draw || "").trim()))));

  const result = job?.downloads?.[0];

  const gateWindow = signGate && ( // 🆓 Dec 21 (Fik): drawing, uploading or making asks for a free account; the story stays
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6" onClick={() => setSignGate("")}>
              <div className="w-full max-w-md rounded-2xl bg-[#111c33] p-6 text-white" onClick={(e) => e.stopPropagation()}>
                <p className="text-2xl font-extrabold">{signGate === "ad" ? "📣 Your ad" : signGate === "chat" ? "💬 Let's make your video" : signGate === "make" ? "🎬 Almost there!" : signGate === "upload" ? "📷 Add your pictures" : "🎨 See your pictures"}</p>
                <p className="mt-2 text-white/80">Make a free account to {signGate === "ad" ? "let our AI write your ad and see it moving" : signGate === "chat" ? "talk with Hehu, our AI video helper" : signGate === "make" ? "make your video" : signGate === "upload" ? "upload your pictures" : "let our AI draw your pictures"}:
                  {SIGNUP_OPEN ? <b> 3 free pictures, no card needed.</b> : <b> no card needed. We approve new accounts by hand, usually within 1 day, and email you.</b>} {signGate === "chat" ? "Your words stay right here." : "Your story stays right here."}</p>
                <div className="mt-4 grid gap-2">
                  <Link href="/studio/signup/?product=studio" className="btn-brand py-2 text-center">✨ Sign up free (Google, Apple or email)</Link>
                  <Link href="/studio/login/" className="btn-line bg-white py-2 text-center text-ink">I have an account · Log in</Link>
                  {signGate === "chat"
                    ? <button className="text-sm font-bold text-white/70" onClick={() => { setSignGate(""); setUiMode("editor"); }}>Just look around first (no account)</button>
                    : <button className="text-sm font-bold text-white/70" onClick={() => setSignGate("")}>Not now</button>}
                </div>
              </div>
            </div>
          );
  const goMode = (id) => { if (id !== "editor") setEasyChat(id === "chat"); setUiMode(id === "editor" ? "editor" : "easy"); }; // 🍰 three steps · 💬 the chat · 🎛️ every button
  // ---------- 🍰 Dec 31: the Easy screens. They only press the buttons that Create has already (one place per thing) ----------
  const clipFoot = (x) => Boolean(x.footage) || (x.pic !== null && x.pic !== undefined); // nothing is drawn for this scene
  async function flowGo() { // 1 → our AI reads the text: what is it?
    if (!text.trim() || flow.run) return;
    if (!signedIn()) { openGate("draw"); return; }
    const turn = (flowTurn.current += 1);
    setFlowPrice(null); setFlowPriceErr(""); setLostPlaces([]);
    setFlow({ ...FLOW0, run: "guess" });
    let g;
    try { g = await guessFilm(text, uiLang()); } catch (e) { if (turn === flowTurn.current) setFlow({ run: "", error: e.message }); return; }
    if (turn !== flowTurn.current) return;
    if (!kind && !g.sure) { setFlow({ run: "", ask: g }); return; }
    flowWith(kind || g.kind, g);
  }
  async function flowWith(kd, g) { // 2 → the kind is known: the words, then the scenes
    const turn = (flowTurn.current += 1);
    if (kd === "ad") { setFlow(FLOW0); setAdAbout(text); setKind("ad"); setStep(1); return; } // 📣 the ad maker asks its own few questions
    if (kd === "voice") { setFlow(FLOW0); setLang(g.lang); setKind("voice"); setStep(1); return; }
    setFlow({ ask: null, wrote: g.idea, run: g.idea ? "write" : "plan" });
    let t = text.trim(), d = [], ttl = title.trim() || g.title || "";
    if (g.idea) {
      try { const w = await writeScript({ idea: t.slice(0, 600), kind: kd, lang: g.lang, minutes: g.minutes }); t = w.scenes.map((x) => x.text).join("\n\n"); d = w.scenes.map((x) => x.draw || ""); ttl = title.trim() || w.title || ttl; } catch (e) { if (turn === flowTurn.current) setFlow({ run: "", error: e.message }); return; }
      if (turn !== flowTurn.current) return;
    }
    motionWant.current = null; recApplied.current = null; shotWait.current = []; autoGfx.current = true; langRef.current = g.lang; kindRef.current = kd; keptPv.current = null;
    askedRef.current = { motion: true, music: true, subs: true, title: true, ai3d: true, footage: true, newsPics: true };
    setPv(null); setPvFor(""); setPvSets([]); setScenes([]); setPlanFor(""); setPvErr(""); setAi3d(AI3D_EMPTY); setGfxRun(null);
    setText(t); setDraws(d); setTitle(ttl); setLang(g.lang); setKind(kd); setNewsMine(false); setLogoSaid(true); setVoiceSaid(true);
    if (kd !== "anim" && brand.name.trim()) setYtSub(true); // 🔔 a channel name = a channel
    if (!title.trim()) findTitles(t, g.lang, kd);
    setFlow({ run: "plan", want: { text: t, kind: kd, lang: g.lang } });
  }
  useEffect(() => { // 3 → the scenes stand: pictures, 3D and graphics are prepared at the same time
    const w = flow.want;
    if (flow.run !== "plan" || !w || text.trim() !== w.text.trim() || kind !== w.kind || lang !== w.lang) return;
    if (!scenes.length || !planSame()) { buildPlan(); setStep(4); return; }
    setFlow({ run: "busy", want: null });
    flowStart();
  }); // eslint-disable-line react-hooks/exhaustive-deps
  async function flowStart() {
    const turn = flowTurn.current, texts = scenes.map((x) => x.text), mine = () => turn === flowTurn.current;
    pvApplied.current = { moment: false, lesson: false };
    try {
      if (POINT_KINDS.includes(kind)) runGfx(); // 📊 dates, places, numbers (its own errors never stop the film)
      const r = await startPreview({ title, lang, kind, look: lookNow, scenes: texts, skip: scenes.map(clipFoot), quick: true, hold: true, device: deviceId(), samples: true, draws: scenes.map((x) => x.draw || ""),
        bookends: hasBookends && (opening.on || closing.on), opening: opening.draw || "", closing: closing.draw || "", fewer: fewRef.current, guides: [], share_guides: shareGuides, cast: castOf(title) });
      if (!mine()) return;
      setPv({ id: r.id, stage: "describing", texts, hold: true }); setPvSets([{ id: r.id, drawn: 0 }]); setPvFor(texts.join("\n") + "|" + lookNow);
      let done = [];
      if (SHOT_KINDS.includes(kind)) { // 🛠️ our AI picks the 3D scenes and they go in by themselves; "See or change it" shows every one
        setFlow({ wait3d: true });
        try {
          const l = await findShots(lang, kind, texts.map((x, i) => ({ text: x, skip: clipFoot(scenes[i]) })), threeOn, mine);
          if (!mine()) return;
          addLost(l.lost);
          setAi3d({ ...AI3D_EMPTY, sig: "flow", texts });
          if (l.length) done = (await ai3dAdd(l, null, texts)).done;
          setAi3d(AI3D_EMPTY);
        } catch (e) { /* no 3D today: the scenes get pictures */ }
        if (!mine()) return;
        setFlow({ wait3d: false });
      }
      await skipPreview(r.id, [...scenes.map((x, i) => (clipFoot(x) ? i + 1 : 0)).filter(Boolean), ...done]);
      if (mine()) setFlow({ run: "" });
    } catch (e) { if (mine()) { setPv(null); setFlow({ run: "", wait3d: false, error: e.message }); } }
  }
  const flowStage = !flowOn ? "" : flow.ask ? "ask" : flow.run ? "reading" : !pv || !scenes.length || pv.stage === "failed" ? "story"
    : pv.stage !== "drawing" || pv.hold || (!pv.approved && !pvDone(pv)) ? "reading" : !pv.approved ? "look" : "all";
  useEffect(() => { if (flow.auto && flowOn && signedIn() && draftReady && text.trim() && !flow.run && !pv && server.api) { setFlow({ auto: false }); flowGo(); } }); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (flowOn && firstWords && !text.trim() && !kind) { setText(firstWords); setFirstWords(""); try { localStorage.removeItem(WORDS_KEY); } catch (e) { /* fine */ } } }, [flowOn, firstWords]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { // the page was closed while the 3D scenes were chosen: go on without them
    if (!flowOn || flow.run || pv?.stage !== "drawing" || !pv.hold) return;
    skipPreview(pv.id, scenes.map((x, i) => (clipFoot(x) ? i + 1 : 0)).filter(Boolean)).then(() => setPv((o) => ({ ...o, hold: false }))).catch(() => {});
  }, [flowOn, flow.run, pv?.stage, pv?.hold]); // eslint-disable-line react-hooks/exhaustive-deps
  const priceOf = [flowStage, pv?.id, scenes.map((x) => `${x.text.length}${x.motion ? "m" : ""}${x.footage?.key || ""}${x.gfx ? "g" : ""}${x.pic ?? ""}`).join("|"), delivery, quality, opening.on, closing.on, Boolean(title.trim()), ytSub, ytCopy, uprightCopy, brand.speed, account?.credit_usd].join("~");
  useEffect(() => { // 💲 the exact price comes from the server: the same rule that takes the money
    if (flowStage !== "look") return undefined;
    let live = true;
    const t = setTimeout(async () => {
      try { const x = await prepayFilm(pv.id, await make("order"), true); if (live) { setFlowPrice(x); setFlowPriceErr(""); } } catch (e) { if (live) { setFlowPrice(null); setFlowPriceErr(e.message); } }
    }, 400);
    return () => { live = false; clearTimeout(t); };
  }, [priceOf]); // eslint-disable-line react-hooks/exhaustive-deps
  const flowPay = async () => {
    setFlowPaying(true); setFlow({ error: "", notice: "" });
    try {
      const body = await make("order");
      await saveNow.current?.(); // (his film is here again after the payment page)
      const x = await prepayFilm(pv.id, body);
      if (x.checkout_url) { window.location.href = x.checkout_url; return; }
      setPv((o) => ({ ...o, approved: true, prepaid: !owner }));
      getMe().then(setAccount).catch(() => {});
    } catch (e) { setFlow({ error: e.message }); }
    setFlowPaying(false);
  };
  useEffect(() => { // 💳 back from the payment page: Stripe tells our server, we look every 3 seconds
    if (!flow.waitPay || !pv?.id) return undefined;
    if (pv.approved && pv.stage === "drawing") { setFlow({ waitPay: "", notice: "" }); getMe().then(setAccount).catch(() => {}); return undefined; }
    const t = setTimeout(async () => { try { const v = await getPreview(pv.id); setPv((o) => ({ ...v, texts: o?.texts || [] })); } catch (e) { setPv((o) => ({ ...o })); } }, 3000);
    return () => clearTimeout(t);
  }, [flow.waitPay, pv]); // eslint-disable-line react-hooks/exhaustive-deps
  const flowStop = async (pid = pv?.id) => {
    try { const x = await prepayStop(pid); getMe().then(setAccount).catch(() => {}); if (pid === pv?.id) startNew(); setTimeout(() => setFlow({ notice: words("a_stopped", uiLang(), { usd: money(x.back_usd) }) }), 0); } catch (e) { setFlow({ error: e.message }); }
  };
  const flowBack = () => { flowTurn.current += 1; setFlowState(FLOW0); setPv(null); setPvFor(""); setPvSets([]); setScenes([]); setPlanFor(""); setAi3d(AI3D_EMPTY); setGfxRun(null); setFlowPrice(null); setLostPlaces([]); keptPv.current = null; setStep(kind ? 1 : 0); };
  // 🗺️ a place no map knows: the customer showed it → on the map of that scene
  const nearPlaces = () => [...new Map(scenes.flatMap((x) => [...(x.footage?.shot?.places || []), ...(x.gfx?.type === "map" ? x.gfx.places || [] : [])]).filter((p) => p.name && Number.isFinite(p.lat)).map((p) => [p.name, p])).values()];
  const dropLost = (x) => setLostPlaces((l) => l.filter((y) => y.name !== x.name));
  const fixLost = async (x, p) => {
    teachPlace(p);
    const i = x.n - 1, sc = scenes[i], shot = sc?.footage?.shot;
    if (shot?.id === "map") { const m = await makeShot({ ...shot, places: [...shot.places, { ...p, role: "name" }].slice(0, 8) }, Boolean(sc.footage.whole), { lang, text: sc.text, part: sc.footage.part }); setScenes((l) => l.map((y, k) => (k === i ? { ...y, footage: { ...m.footage, ...(sc.footage.maybe ? { maybe: true } : {}) }, pv: { key: m.image, url: m.url } } : y))); }
    else if (sc?.gfx?.type === "map") setScene(i, { gfx: { ...sc.gfx, places: [...sc.gfx.places, p].slice(0, 5) } });
    else if (sc && !sc.footage && !sc.motion && !sc.gfx && kind !== "anim") setScene(i, { gfx: { type: "map", places: [p], distance: null, unit: "km" } });
    dropLost(x);
  };
  const lostBox = () => (lostPlaces.length ? <LostPlaces lost={lostPlaces} near={nearPlaces()} found={nearPlaces().length} lang={lang} onFix={fixLost} onSkip={dropLost} /> : null);
  const threeAdd = () => { // 🛠️ Dec 31: a 3D scene (or a real clip) on any scene that has none, also in Easy: before, only the Editor could
    const free = scenes.map((x, i) => ({ x, i })).filter(({ x }) => !x.footage);
    if (kind === "anim" || !free.length || isVoice) return null;
    const at = free.find(({ i }) => i === threeSceneAt) || null;
    return (
      <div className="card p-5" data-three-add><label className="text-lg font-extrabold">🛠️ Put 3D or a real clip on a scene<select className="input mt-2 block w-full py-2 font-geez text-base font-normal" value={at ? at.i : ""} onChange={(e) => setThreeSceneAt(e.target.value === "" ? null : Number(e.target.value))}>
        <option value="">Choose the scene</option>{free.map(({ x, i }) => <option key={i} value={i}>{i + 1}. {(x.text || "").slice(0, 60)}</option>)}</select></label>{at && clipBox(at.x, at.i)}</div>);
  };
  const flowExtra = () => ( // "See or change it": everything our system chose
    <>
      <div className="card p-5">
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="font-bold">🎥 Moving scenes (AI video)<select className="input mt-1 block py-2" value={scenes.filter((x) => x.motion).length} onChange={(e) => { const f = tierFlags(scenes, 0, Number(e.target.value)); setScenes((l) => l.map((x, i) => ({ ...x, motion: f[i] && !x.footage }))); }}>
            {[...new Set([0, ...motionSteps(scenes.length), scenes.filter((x) => x.motion).length])].sort((a, b) => a - b).map((n) => <option key={n} value={n}>{n === 0 ? "None" : n}{n ? ` · ${owner ? `👑 ${money(n * clipCost)}` : money(n * clipPrice(kind))}` : ""}</option>)}</select></label>
          <label className="font-bold">🎵 Music<select className="input mt-1 block py-2" value={brand.music === "ai" ? "ai" : brand.music ? "auto" : ""} onChange={(e) => setBrandState((b) => ({ ...b, music: e.target.value }))}><option value="auto">Fits the story</option><option value="ai">New music made by our AI</option><option value="">No music</option></select></label>
          <label className="font-bold">🔤 Subtitles<select className="input mt-1 block py-2" value={subs} onChange={(e) => setSubs(e.target.value)}><option value="spoken">In the film&apos;s language</option>{lang !== "en" && <><option value="en">English</option><option value="both">Both</option></>}<option value="none">None</option></select></label>
          <label className="font-bold">📺 Quality<select className="input mt-1 block py-2" value={quality} onChange={(e) => setQuality(e.target.value)}><option value="hd">Full HD</option><option value="4k">4K (costs more)</option></select></label>
          <label className="flex items-center gap-2 font-bold"><input type="checkbox" className="h-5 w-5" checked={ytSub} onChange={(e) => setYtSub(e.target.checked)} /> 🔔 Show “Subscribe”</label>
          {hasBookends && <label className="flex items-center gap-2 font-bold"><input type="checkbox" className="h-5 w-5" checked={Boolean(opening.on)} onChange={(e) => { setOpening((o) => ({ ...o, on: e.target.checked })); setClosing((o) => ({ ...o, on: e.target.checked })); }} /> 🎬 Title at the start, words at the end</label>}
          <label className="flex items-center gap-2 font-bold"><input type="checkbox" className="h-5 w-5" checked={uprightCopy} onChange={(e) => setUprightCopy(e.target.checked)} /> 📱 Also upright, for TikTok (free)</label>
          {slowSaves > 0 && <label className="flex items-center gap-2 font-bold"><input type="checkbox" className="h-5 w-5" checked={delivery === "nohurry"} onChange={(e) => setDelivery(e.target.checked ? "nohurry" : "standard")} /> 🐢 No hurry: {money(slowSaves)} less</label>}
        </div>
      </div>
      {scenes.some((x) => x.footage) && <div className="card p-5" data-flow-3d><p className="text-lg font-extrabold">🛠️ 3D scenes and real clips</p>
        <div className="mt-2 grid gap-4 md:grid-cols-2">{scenes.map((x, i) => (x.footage ? <div key={x.text + i} className="min-w-0 border-t border-line pt-2"><p className="line-clamp-2 font-geez text-sm"><b>{i + 1}.</b> {x.text}</p>{clipBox(x, i)}</div> : null))}</div></div>}
      {ai3dPanel()}
      {threeAdd()}
      {gfxPanel()}
      {clipsPanel()}
    </>
  );
  const flowScenes = scenes.map((x, i) => ({ n: i + 1, text: x.text, url: x.pic !== null && x.pic !== undefined ? pics[x.pic] : x.pv?.url || x.wasPv?.url || null, busy: !x.footage && (x.pic === null || x.pic === undefined) && pvBusyFor(i), is3d: Boolean(x.footage?.shot), moves: Boolean(x.motion) || Boolean(x.footage) }));
  const flowChose = (t) => [t("n_min", { n: minutesText(filmSeconds(q, kind)) }), t("n_scenes", { n: scenes.length }), ...[["n_3d", scenes.filter((x) => x.footage?.shot).length], ["n_move", scenes.filter((x) => x.motion).length], ["n_gfx", gfxList.length]].filter(([, n]) => n).map(([k, n]) => t(k, { n })), ...(brand.music ? [t("n_music")] : []), ...(subs !== "none" ? [t("n_subs")] : [])].join(" · ");
  const flowDoing = (() => {
    const at = (done, on) => (done ? "done" : on ? "now" : "wait"), plan = pv?.stage === "drawing", threeNow = SHOT_KINDS.includes(kind), n = pvNowReady;
    const l = [...(flow.wrote ? [{ id: "r_write", state: at(!["guess", "write"].includes(flow.run), true) }] : []), { id: "r_scenes", state: at(plan, true) }, ...(kind && threeNow ? [{ id: "r_3d", state: at(plan && !flow.run, Boolean(pv)) }] : []), ...(kind && POINT_KINDS.includes(kind) ? [{ id: "r_gfx", state: at(Boolean(gfxRun && !gfxRun.busy), Boolean(gfxRun)) }] : []), { id: "r_draw", state: at(false, plan && !pv?.hold) }];
    const part = pv?.stage === "describing" && pv.plan_total ? (pv.planned || 0) / pv.plan_total : 0;
    return { l, percent: Math.round((100 * (l.filter((x) => x.state === "done").length + part * 0.8 + (plan ? n / 4 : 0) + 0.15)) / l.length) };
  })();
  const flowPage = flowOn && (
    <>
      <SiteHeader area="studio" />
      <PictureViewer pictures={scenes.map((x, i) => ({ n: i + 1, text: x.text, q: picSearch(x), url: flowScenes[i].url }))} at={lookAt} setAt={(v) => { if (v === null) setFixAt(false); setLookAt(v); }} fixFirst={fixAt} fix={flowStage === "all" ? pictureFix : null} />
      {gateWindow}
      <main className="mx-auto max-w-7xl px-4 pb-24 pt-6 sm:px-6">
        {pendingDraft && !draftNote && flowStage === "story" && (
          <div data-draft-offer className="mx-auto mb-5 flex max-w-5xl flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-brand bg-soft px-5 py-3">
            <p className="font-bold">📝 You have an unfinished film: “{pendingDraft.draft.title || (pendingDraft.draft.text || "").slice(0, 40) || "untitled"}”{(account?.prepaid || []).some((x) => x.set === pendingDraft.draft.pvId) ? " · ✓ paid" : ""}</p>
            <div className="flex gap-2"><button className="btn-brand py-1.5" onClick={() => { restoreDraft(pendingDraft.draft, pendingDraft.me); setPendingDraft(null); }}>Continue it</button><button className="btn-line py-1.5" onClick={() => { setPendingDraft(null); startNew(); }}>Start a new one</button></div>
          </div>)}
        {(account?.prepaid || []).filter((x) => x.set !== pv?.id && x.set !== pendingDraft?.draft.pvId).map((x) => ( // 💳 paid money is never forgotten
          <div key={x.set} data-prepaid-left className="mx-auto mb-5 flex max-w-5xl flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-panel px-5 py-3">
            <p className="font-bold">💳 “{x.title || "Your film"}” is paid ({money(x.usd)}) and not made yet.</p><button className="btn-line py-1.5" onClick={() => { if (window.confirm(words("a_stop_ask", uiLang()))) flowStop(x.set); }}>{words("a_stop", uiLang())}</button></div>))}
        <EasyFlow stage={flowStage} notice={["p_waiting", "p_not"].includes(flow.notice) ? words(flow.notice, uiLang()) : flow.notice}
          error={flow.error || (pv?.stage === "failed" ? words("r_fail", uiLang()) + (owner && pv.error ? ` (👑 ${pv.error})` : "") : "") || (pvErr && !pvErr.startsWith("✅") && !pvErr.startsWith("Our AI could not plan") ? pvErr : "") || (job?.status === "failed" ? job.message : "") || error}
          text={text} setText={setText} kind={kind} setKind={(k) => { setKind(k); kindRef.current = k; setStep(k ? 1 : 0); if (k === "anim") setAnimType("story"); }} onGo={flowGo} busy={flow.run} free={!owner && (account ? account.free_left > 0 : !loggedIn)}
          onChat={() => setEasyChat(true)} onEditor={() => setUiMode("editor")} account={account}
          ask={flow.ask} onAnswer={(k) => flowWith(k, flow.ask)} doing={flowDoing.l} percent={flowDoing.percent} onBack={flowBack}
          firsts={(pv?.firsts || []).map((k) => flowScenes[k]).filter(Boolean)} scenes={flowScenes} trial={pv?.free_left !== undefined} mark noFree={pv?.no_free || ""} whole={pv?.whole || scenes.length}
          price={flowPrice} priceError={flowPriceErr} onPay={flowPay} paying={flowPaying} owner={owner} chose={flowChose} extra={flowExtra()} included={pv?.changes_included || 10}
          title={title} setTitle={setTitle} voices={voicePicks(lang)} voice={brand.voice} setVoice={(id) => setBrandState((b) => ({ ...b, voice: id }))} lang={lang} refreshVoices={loadVoices}
          logo={brand.logo} noLogo={noLogo} onLogo={async (f) => { if (!f) { setNoLogo((v) => !v); return; } const url = await fileToDataUrl(f); setNoLogo(false); setBrandState((b) => ({ ...b, logo: url })); keepLogo(url); }}
          lost={lostPlaces} near={nearPlaces()} found={nearPlaces().length} onPlace={fixLost} onNoPlace={dropLost} onOpen={(n) => { setFixAt(flowStage === "all"); setLookAt(n); }}
          ready={pvNowReady} total={pvNowTotal} minutes={hehuSummary.eta_minutes || 1} changes={pv?.changes || 0} paid={Boolean(pv?.prepaid) && prepaidHere > 0} canMake={Boolean(pv?.approved) && pvDone(pv) && !pvWorking && !noPicture} onMake={() => make()} making={Boolean(job) && job.status !== "failed"}
          more={toPay} cost={account?.own_rate ? q.cost : q.cost} makeMin={q.readyMinutes} onStop={pv?.prepaid && prepaidHere > 0 ? () => flowStop() : null}
          chat={{ ask: (m, st) => askHehu(m, st, chatLang), act: (a) => actRef.current(a), note: "", price: "", state: () => ({ editing: true, kind, language: lang, title, voice: brand.voice, subtitles: subs, scene_words: scenes.map((x, i) => `${i + 1}${x.footage?.shot ? " [3D]" : x.footage ? " [real clip]" : x.motion ? " [AI video]" : ""}: ${(x.text || "").slice(0, scenes.length > 90 ? 60 : 110)}`) }), onLook: () => {} }} />
      </main>
    </>
  );
  if (flowOn) return flowPage;
  if (!mounted) return (<><SiteHeader area="studio" /><main className="min-h-screen" /></>);
  if (adOn) return (
    <>
      <SiteHeader area="studio" />
      {gateWindow}
      <main className="mx-auto max-w-7xl px-4 pb-24 pt-6 sm:px-6">
        <AdMaker key={editBase?.id || "new"} easy={uiMode === "easy"} modeSwitch={editBase ? null : (
    <div className="flex rounded-full border-2 border-line p-1">
      {[["easy", "💬 Easy"], ["editor", "🎛️ Editor"]].map(([id, name]) => (
        <button key={id} type="button" onClick={() => setUiMode(id)} className={`rounded-full px-3 py-1 text-sm font-extrabold ${uiMode === id ? "bg-brand text-white" : "text-muted"}`}>{name}</button>
      ))}
    </div>)}
          account={account} owner={owner} discountPct={account?.discount_pct || 0} voices={voices} refreshVoices={loadVoices} lang={lang} setLang={setLang} langs={LANGS}
          logoUrl={editBase && !brand.logo ? editBase.job.links?.[editBase.job.logo] || null : brand.logo || null} logoKey={editBase && !brand.logo ? editBase.job.logo : brand.logo && accountLogo && brand.logo === accountLogo.url ? accountLogo.key : null} brandName={brand.name || ""}
          onLogo={async (f) => { const url = await fileToDataUrl(f); setBrandState((b) => ({ ...b, logo: url })); if (!editBase) keepLogo(url); }}
          gate={(why) => openGate(why === "draw" ? "ad" : why)} onOld={() => setAdOld(true)} onKind={() => { setKind(null); setStep(0); }} edit={editBase} startText={text} startAbout={adAbout}
          want4k={typeof window !== "undefined" && new URLSearchParams(window.location.search).get("uhd") === "1"} />
      </main>
    </>
  );

  return (
    <MyMusicContext.Provider value={addMySong}>
      <SiteHeader area="studio" />
      <PictureViewer pictures={scenes.map((x, i) => ({ n: i + 1, text: x.text, q: picSearch(x), url: x.pic !== null && x.pic !== undefined ? pics[x.pic] : x.pv?.url || null }))} at={lookAt} setAt={(v) => { if (v === null) setFixAt(false); setLookAt(v); }}
        fixFirst={fixAt} fix={pictureFix} />
          {gateWindow}

      <main className={`mx-auto max-w-7xl px-6 ${chatOn ? "pb-4 pt-4" : "pb-40 pt-8"}`}>
        {draftNote && step !== 6 && !job && (
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-brand bg-soft px-5 py-3">
            <p className="font-bold">📝 Welcome back! We kept your unfinished video{draftNote.saved ? ` (saved ${new Date(draftNote.saved).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })})` : ""}. Carry on where you stopped.</p>
            <div className="flex gap-2">
              <button className="btn-line py-1.5" onClick={() => setDraftNote(null)}>OK</button>
              <button className="btn-line py-1.5" onClick={() => startNew()}>Start a new one</button>
            </div>
          </div>
        )}
        {kind === "ad" && adOld && !editBase && step < 5 && (
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line px-4 py-2"><span className="font-bold">🎨 This ad is made of AI pictures.</span>
            <button type="button" className="btn-brand py-1.5" onClick={() => setAdOld(false)}>📣 Moving ad with numbers and a presenter</button></div>
        )}
        {editErr && <div className="mb-5 rounded-2xl border-2 border-accent px-5 py-3 font-bold">✏️ {editErr}</div>}
        {editBase && (
          <div className="mb-5 rounded-2xl border-2 border-brand bg-soft px-5 py-3">
            <p className="font-bold">✏️ You are editing “{editBase.job.title || "your video"}”. Change words or pictures, add or delete scenes anywhere.</p>
            <div className="mt-2 flex flex-wrap items-center gap-2 text-sm font-bold">
              🎙️ Voice:
              {[...voicesNow.filter((v) => !isOldVoice(v.id)), ...editVoice].map((v) => (
                <span key={v.id} className="inline-flex items-center gap-1"><button type="button" onClick={() => setBrandState({ ...brand, voice: v.id })}
                  className={`rounded-full border-2 px-3 py-1 ${(brand.voice || editBase.job.voice) === v.id ? "border-brand bg-brand text-white" : "border-line"}`}>{v.sex === "m" ? "👨 " : v.sex === "f" ? "👩 " : ""}{v.name}</button><VoicePlay voice={v} lang={lang} kind={kind} refresh={loadVoices} /></span>
              ))}
              {(brand.voice || editBase.job.voice) !== editBase.job.voice && <span className="text-xs text-accent">The whole video is read again in the new voice (your pictures stay). The price below counts every scene.</span>}
            </div>
            <p className="text-xs font-bold text-muted">💾 Your changes are saved in this browser as you work — a reload or a deploy brings them back.
              {" "}<button className="underline" onClick={async () => { // ♻️ Dec 19: today's 🔄 fixes back on their scenes (matched by the scene's words)
                try {
                  const { fixes } = await myPictureFixes();
                  let n = 0;
                  const list = [...picsRef.current];
                  const keysFor = {};
                  const next = scenes.map((x) => {
                    const f = fixes.find((y) => y.text === x.text);
                    if (!f) return x;
                    n += 1;
                    if (!list.includes(f.url)) list.push(f.url);
                    keysFor[f.url] = f.key;
                    return { ...x, pic: list.indexOf(f.url) };
                  });
                  picsRef.current = list;
                  setPics(list); setLibKeys((m) => ({ ...m, ...keysFor })); setScenes(next);
                  setPvErr(n ? "" : "No picture fixes from today or yesterday were found.");
                  if (n) alertOk(`♻️ ${n} fixed picture(s) are back on their scenes.`);
                } catch (e) { setPvErr(e.message); }
              }}>♻️ Bring back my picture fixes from today</button>
              {editRestored !== null && <> Your changes from {editRestored} came back. <button className="underline" onClick={() => { try { localStorage.removeItem(EDIT_SAVE(editBase.id)); } catch (e) { /* fine */ } window.location.reload(); }}>↺ Start again from the video</button></>}</p>
            <p className="text-sm font-semibold text-muted">
              {editWorkWords}. Only what you change is paid: new words = a new voice, the same picture and the same AI clip.{editBase.job.scenes.some((x) => x.motion) && !(editBase.job.clips_kept || []).length ? " (This video was made before our update of Dec 30, so its raw AI clips were not kept: an AI video scene you change gets a new clip this one time.)" : ""}
              The voice, music and look stay as in your video. The video you have now is kept.
            </p>
          </div>
        )}
        {pendingDraft && !draftNote && step <= 1 && (
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-brand bg-soft px-5 py-3">
            <p className="font-bold">📝 You have an unfinished video: “{pendingDraft.draft.title || "untitled"}”{pendingDraft.draft.saved ? ` (${new Date(pendingDraft.draft.saved).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })})` : ""}.</p>
            <div className="flex gap-2">
              <button className="btn-brand py-1.5" onClick={() => { restoreDraft(pendingDraft.draft, pendingDraft.me); setPendingDraft(null); }}>Continue it</button>
              <button className="btn-line py-1.5" onClick={() => { setPendingDraft(null); startNew(); }}>Start a new one</button>
            </div>
          </div>
        )}
        {!chatOn && !editBase && step < 5 && kind !== "voice" && ( // ⚡ Easy (chat) · 🎛️ Editor — remembered in this browser (in chat: inside the chat's top bar)
          <div className="mb-4 flex justify-end">
            <div className="flex rounded-full border-2 border-line p-1">
              {[["flow", "🍰 Easy"], ["chat", "💬 Chat"], ["editor", "🎛️ Editor"]].map(([id, name]) => (
                <button key={id} type="button" onClick={() => goMode(id)}
                  className={`rounded-full px-4 py-1.5 text-sm font-extrabold ${id === "editor" ? "bg-brand text-white" : "text-muted"}`}>{name}</button>
              ))}
            </div>
          </div>
        )}
        {threeOn && kind === "docu" && !editBase && (step < 4 || (chatOn && !scenes.length)) && <ThreeIntro />}
        {chatOn && (
          <HehuChat start={chatStart()} gate={chatGate} firstWords={firstWords} modeSwitch={(
              <div className="flex rounded-full border border-line p-0.5">
                {[...(kind === "ad" ? [] : [["flow", "🍰 Easy"]]), ["chat", "💬 Chat"], ["editor", "🎛️ Editor"]].map(([id, name]) => (
                  <button key={id} type="button" onClick={() => goMode(id)}
                    className={`rounded-full px-3 py-1 text-xs font-extrabold ${id === "chat" ? "bg-brand text-white" : "text-muted"}`}>{name}</button>
                ))}
              </div>
            )} chatLang={chatLang} setChatLang={(c) => { setChatLang(c); if (!text.trim()) setLang(c); }} messages={hehuChat} setMessages={setHehuChat}
            ask={(msgs, state) => askHehu(msgs, state, chatLang)} onAction={chatAct} summary={hehuSummary}
            pictures={scenes.map((x, i) => ({ n: i + 1, text: x.text, url: x.pic !== null && x.pic !== undefined ? pics[x.pic] : x.pv?.url || (pvBusyFor(i) && x.wasPv?.url) || null, busy: (pvBusyFor(i) && (x.pic === null || x.pic === undefined)) || Boolean(x.pfBusy), changing: Boolean(x.pfBusy) || Boolean(pvBusyFor(i) && x.wasPv?.url && x.pic === null), q: picSearch(x),
              wait: pvBusyFor(i) && pv?.approved === false && !(pv.samples || []).includes((pv.texts || []).indexOf(x.text)) }))}
            onApproveSamples={approveSamples}
            steps={[ // 🪜 Dec 23 (Fik: "make it a piece of cake"): where am I, what comes next
              { id: "script", label: "Script", done: Boolean(text.trim()) },
              { id: "voice", label: "Voice", done: voiceSaid || Boolean(pv) },
              { id: "music", label: "Questions", done: ASKS.every(([k]) => askedRef.current[k]) || Boolean(pv) },
              { id: "check", label: "Check 3 pictures", done: Boolean(pv?.stage === "drawing" && pvFor === storySig && pv.approved !== false) },
              { id: "draw", label: "Draw the rest", done: hehuSummary.pictures_done },
              { id: "make", label: "Make video", done: false }]}
            sampleCard={(() => { // ✅ the sample check, in the chat itself
              if (!pv || pvFor !== storySig || pv.approved !== false) return null;
              const idx = scenes.map((x, i) => ((pv.samples || []).includes((pv.texts || []).indexOf(x.text)) ? i : -1)).filter((i) => i >= 0);
              const cardPics = idx.map((i) => ({ n: i + 1, url: scenes[i].pic !== null && scenes[i].pic !== undefined ? pics[scenes[i].pic] : scenes[i].pv?.url || (pvBusyFor(i) && scenes[i].wasPv?.url) || null,
                busy: pvBusyFor(i), q: [title, (scenes[i].pv?.draw || scenes[i].text || "").split(/[,.]/)[0]].filter(Boolean).join(" ").slice(0, 90) }));
              return { ready: hehuSummary.samples_waiting, pics: cardPics, rest: hehuSummary.waiting_for_ok, eta: Math.max(1, Math.ceil(cardPics.filter((p) => !p.url).length * 0.4)) };
            })()}
            onFixPicture={(n, why) => actRef.current({ do: "fix_picture", n, what: why })}
            onOwnPicture={(n, file) => ownPicture(n - 1, file)} fixPrice={pictureFix.price} picErr={pvErr && !pvErr.startsWith("✅") ? pvErr : ""} onPicErr={() => setPvErr("")} gfxOffList={gfxGone.map((x) => x.i + 1)} onGfx={(n) => (scenes[n - 1]?.gfxOff ? gfxBack(n - 1) : gfxRemove(n - 1))} sideExtra={<>{gfxPanel()}{scenes.length > 0 && <div className="mt-3">{wordsBox()}</div>}{lostPlaces.length > 0 && <div className="mt-3">{lostBox()}</div>}{footPanel()}{scenes.length > 0 && <div className="mt-3">{threeAdd()}</div>}{clockPanel()}{scenes.length > 0 && <div className="mt-3">{clipsPanel()}</div>}{talkPanel() && <div className="mt-3">{talkPanel()}</div>}{guidesPanel()}{(ownIntro || ownOutro) && ( // 📼 Dec 24 (Fik: "I uploaded my intro but nothing happened"): always there to see and play
              <div className="mt-3 grid gap-3">{[["📼 Your own intro", ownIntro], ["📼 Your own outro", ownOutro]].filter(([, v]) => v).map(([t, v]) => (
                <div key={t} className="rounded-2xl border-2 border-line p-3">
                  <p className="text-sm font-extrabold">{t} ✅ <span className="font-semibold text-muted">{v.seconds} s</span></p>
                  {v.play && <video src={v.play} controls preload="metadata" className="mt-2 aspect-video w-full rounded-lg bg-black" />}
                </div>))}</div>)}</>}
            cardUI={(c) => (c === "newsPhotos" ? newsPhotosCard() : c === "footage" && foot.offers.length ? <FreeClipOffer offers={foot.offers} off={foot.off} setOff={(f) => setFootBoth((o) => ({ ...o, off: f(o.off) }))} scenes={scenes} /> : c === "ai3d" && ai3d.offers.length ? <>{ai3dCard()}{ai3dTotal()}</> : c === "motionHelp" ? <div className="mt-3"><MotionGuide kind={kind || "docu"} /></div> : c === "shot3d" ? <div className="mt-3"><ShotPicker value={shotPick} onChange={setShotPick} texts={shotTexts()} at={shotAt} onAt={setShotAt} kind={kind || "docu"} owner={owner} lang={lang} /></div> : null)} extraCard={simPanel()}
            guidesUI={(next) => <SamplePictures videoTitle={title} items={askItems} change={changeGuides} share={shareGuides} setShare={setShareGuides} onDone={next} doneLabel="✅ Go on" />}
            makeNote={[`🎙️ ${voiceName(brand.voice)}`, gfxList.length ? `📊 ${gfxList.length} graphics` : "no graphics", noLogo || !brand.logo ? "no logo" : "🏷️ logo", ytSub ? "🔔 Subscribe" : "", ownIntro || ownOutro ? "📼 your own intro/outro" : ""].filter(Boolean).join(" · ")}
            price={creditUsed && !owner ? `${money(q.price)} − ⭐ ${money(creditUsed)} credit = ${money(toPay)}` : money(q.price)} owner={owner} cost={money(q.cost)} logoUrl={(logoSaid || scenes.length > 0) && !noLogo ? brand.logo : null} onLogoError={logoBroke}
            onLogo={async (f) => { const url = await fileToDataUrl(f); setLogoSaid(true); setBrandState((b) => ({ ...b, logo: url })); setNoLogo(false); keepLogo(url); }}
            voicePlay={(id) => { const v = voices.find((x) => x.id === id); return v ? <VoicePlay voice={v} lang={langRef.current || lang} kind={kind} refresh={loadVoices} big /> : null; }}
            showMake={canMakeNow} onMake={goMake}
            onOpenEditor={() => { setUiMode("editor"); if (text.trim() && kind) goPlan(); }} />
        )}
        {prevDraft && !draftNote && step === 0 && (
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-line bg-soft px-5 py-3">
            <p className="font-bold">↩️ You set aside “{prevDraft.title}”{prevDraft.saved ? ` (${new Date(prevDraft.saved).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })})` : ""}.</p>
            <button className="btn-brand py-1.5" onClick={bringBack}>Bring it back</button>
          </div>
        )}
        {savedAt && !draftNote && step < 5 && !chatOn && <p className="mb-2 text-right text-xs font-bold text-muted">💾 Saved {savedAt} — you can leave and come back</p>}
        {/* top: the steps + the beta key */}
        <div className={`flex flex-wrap items-center justify-between gap-4 ${chatOn ? "mt-3" : "mb-8"}`}>
          <ol className={`flex flex-wrap gap-2 ${chatOn ? "hidden" : ""}`}>
            {SCREENS.map((name, k) => (
              <li key={name}>
                <button
                  className={`rounded-full px-4 py-2 text-base font-extrabold ${k === screen ? "bg-brand text-white" : k < screen ? "bg-soft text-ink" : "text-muted"}`}
                  onClick={() => k < screen && setStep(k === 0 ? 1 : isVoice ? 2 : 4)}
                  disabled={k > screen}
                >
                  {k + 1}. {name}
                </button>
              </li>
            ))}
          </ol>
          {!hasUser && oldKey && <StudioKeyBox />}
        </div>

        {/* 1. What */}
        {!chatOn && screen === 0 && !kind && (
          <section>
            <h1 className="mb-2 text-4xl font-bold">What would you like to make?</h1>
            <p className="mb-8 text-lg text-muted">Pick one. We guide you the rest of the way — no editing skills needed.</p>
            {/* Dec 17 (Fik): the SAME cards as the Studio home page — example videos, words, prices (+ 👑 our cost) */}
            <StudioShowcase withLesson owner={owner}
              onPick={(k, sub) => { setKind(k); if (sub === "3d") startThree(); else { setThreeOn(false); threeAsk.current = false; } if (k === "anim") setAnimType(sub || "story"); setBookOn(k === "voice" && sub === "book"); setStep(1); }} />
            <p className="mt-6 text-sm text-muted">
              {owner
                ? `👑 Owner: you are never charged. Our cost is the GPU time, plus about ${money(startupCost())} when the GPU has to start (it was off).`
                : `Every order is at least ${money(MINIMUM)}. You always see the price before anything is made.`}
            </p>
          </section>
        )}

        {/* 2. Your idea */}
        {!chatOn && screen === 0 && kind && (
          <section className="grid gap-8 lg:grid-cols-[1fr_280px]">
            <div>
              <p className="mb-2 text-sm font-bold text-muted">
                {PRICES[kind]?.icon} {PRICES[kind]?.label}{kind === "anim" ? (animType === "lesson" ? " · kids lesson" : " · cartoon story") : ""} ·{" "}
                <button type="button" className="text-brand hover:underline" onClick={() => { setKind(null); setStep(0); }}>change</button>
              </p>
              <h1 className="mb-2 text-4xl font-bold">{IDEA[kind]?.head || "Tell us your idea"}</h1>
              {kind !== "voice" && ( // ⛪ Dec 19 (Fik): ready-made choices (presets) — one click sets the style, subtitles, 4K and graphics colors
                <div className="mb-4 rounded-2xl border border-line p-3">
                  <p className="mb-2 text-sm font-extrabold">⚡ Quick start <span className="font-semibold text-muted">— one click sets the picture style, subtitles, quality and graphics colors</span></p>
                  <div className="flex flex-wrap gap-2">
                    {[...PRESETS.filter((x) => x.kinds.includes(kind)), ...myPresets.filter((x) => x.kind === kind)].map((x) => (
                      <button key={x.name} type="button" className={`chip ${presetOn === x.name ? "border-brand bg-soft text-brand" : ""}`} onClick={() => applyPreset(x)}>{x.name}</button>
                    ))}
                  </div>
                </div>
              )}
              {kind === "ad" && ( // 🎨 Dec 19 (Fik): an animated (cartoon) ad in one click
                <div className="mb-4 flex flex-wrap gap-2">
                  {[["photo", "📷 Real-looking ad"], ["cartoon", "🎨 Animated ad (cartoon)"]].map(([id, name]) => (
                    <button key={id} type="button" className={`chip ${lookNow === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setPicLook(id)}>{name}</button>
                  ))}
                </div>
              )}
              <p className="mb-6 text-lg text-muted">
                {IDEA[kind]?.help || (isVoice ? "Type or paste the words our AI voice should read." : "Type or paste your text. An empty line starts a new scene.")}
              </p>
              {isVoice && (
                <div className="mb-5 rounded-2xl border-2 border-line p-4">
                  <div className="flex flex-wrap gap-2">
                    <button type="button" className={`chip ${!bookOn ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setBookOn(false)}>🎙️ Short text</button>
                    <button type="button" className={`chip ${bookOn ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setBookOn(true)}>📚 Book → audio (chapters)</button>
                  </div>
                  {bookOn && (() => {
                    const ch = text.trim() ? splitChapters(text) : [];
                    const mins = (t) => Math.max(1, Math.round(readSeconds(t, "voice", brand.speed || 1) / 60));
                    return (
                      <div className="mt-3 text-sm">
                        <p className="mb-2 font-semibold text-muted">Paste your book below, or upload it: <b>Word (.docx)</b> or <b>text (.txt)</b>. For a PDF: open it, copy all the text and paste it. A line like “Chapter 3”, “ምዕራፍ 3” or “# Title” starts a new chapter. You get one MP3 per chapter + the whole book.</p>
                        <input type="file" accept=".docx,.txt,text/plain" className="mb-2 block text-sm" onChange={async (e) => {
                          const f = e.target.files?.[0];
                          if (!f) return;
                          setBookErr("");
                          try {
                            const t = f.name.toLowerCase().endsWith(".docx") ? await readDocx(f) : await f.text();
                            setText(t);
                            if (!title) setTitle(f.name.replace(/\.[^.]+$/, ""));
                          } catch (err) { setBookErr(err.message || "Could not read this file."); }
                        }} />
                        {bookErr && <p className="font-bold text-accent">{bookErr}</p>}
                        {ch.length > 0 && (
                          <div className="mt-2 max-h-56 overflow-auto rounded-xl bg-soft p-3">
                            <p className="mb-1 font-extrabold">{ch.length} chapter{ch.length > 1 ? "s" : ""} · about {Math.round(ch.reduce((n, c) => n + mins(c.text), 0) / 6) / 10} hours</p>
                            {ch.map((c, i) => <p key={i}>{i + 1}. {c.title} · about {mins(c.text)} min</p>)}
                          </div>
                        )}
                        <label className="mt-3 flex items-start gap-2 font-bold">
                          <input type="checkbox" className="mt-1" checked={bookRights} onChange={(e) => setBookRights(e.target.checked)} />
                          I own the rights to this book (I wrote it, or I have permission to make it into audio).
                        </label>
                      </div>
                    );
                  })()}
                </div>
              )}
              {!isVoice && ( // 💬 Dec 21 (Fik): the AI writer lives in the Easy chat now ("one stop shop")
                <button type="button" className="mb-5 w-full rounded-2xl border-2 border-brand bg-soft p-4 text-left font-extrabold hover:brightness-105" onClick={() => setUiMode("easy")}>
                  💬 Want our AI to write it for you? Open the <span className="text-brand">Easy chat</span> and say what it's about — it writes the story and draws every picture.
                </button>
              )}
              {false && !isVoice && ( // (the old writer box, kept in the code; Fik Dec 21: removed from the page)
                <div className="card mb-5 border-brand p-4">
                  <p className="mb-2 font-extrabold">✨ Let our AI write it for you <span className="text-sm font-semibold text-muted">— type your idea in any language, get the script in {LANGS.find((l) => l.id === lang)?.name.split(" · ").pop()}</span></p>
                  <div className="flex flex-wrap gap-2">
                    <input className="input min-w-[260px] flex-1" maxLength={600} value={idea} onChange={(e) => setIdea(e.target.value)}
                      placeholder={IDEA[kind]?.idea || "e.g. a clever goat outsmarts a hyena on the way to the market"} />
                    <select className="input w-auto" value={ideaMin} onChange={(e) => setIdeaMin(Number(e.target.value))} aria-label="How long">
                      {[0.5, 1, 2, 3].map((m) => <option key={m} value={m}>{m < 1 ? "30 seconds" : `${m} minute${m > 1 ? "s" : ""}`}</option>)}
                    </select>
                    <button className="btn-brand px-5" disabled={writing || idea.trim().length < 5} onClick={async () => {
                      setWriting(true); setWriteErr("");
                      try {
                        const r = await writeScript({ idea, kind: kind === "anim" && animType === "lesson" ? "anim" : kind, lang, minutes: ideaMin });
                        setText(r.scenes.map((x) => x.text).join("\n\n"));
                        setDraws(r.scenes.map((x) => x.draw || ""));
                        if (r.title) setTitle(r.title);
                      } catch (e) { setWriteErr(e.message); }
                      setWriting(false);
                    }}>{writing ? "✍️ Writing… (about 20 s)" : "✍️ Write it"}</button>
                  </div>
                  {(CHIPS[kind] || []).length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      <span className="text-sm font-bold text-muted">💡 Try:</span>
                      {CHIPS[kind].map((c) => (
                        <button key={c} type="button" onClick={() => setIdea(c)} className="rounded-full border-2 border-line px-3 py-1 text-sm font-semibold hover:border-brand">{c}</button>
                      ))}
                    </div>
                  )}
                  {writeErr && <p className="mt-2 text-sm font-bold text-accent">{writeErr}</p>}
                  <div className="mt-3 border-t border-line pt-3">
                    <button type="button" className="font-extrabold text-brand hover:underline" onClick={() => setChatOpen(!chatOpen)}>
                      💬 {chatOpen ? "Hide the chat" : "Or talk it through with the AI writer — it suggests, asks, then writes the final script"}
                    </button>
                    {chatOpen && (
                      <div className="mt-3">
                        {kind === "movie" && (
                          <label className="mb-2 flex items-center gap-2 text-sm font-bold">
                            <input type="checkbox" checked={chatSeries} onChange={(e) => setChatSeries(e.target.checked)} />
                            📺 It's a series — first a season plan, then one episode at a time
                          </label>
                        )}
                        <div className="max-h-[420px] space-y-3 overflow-y-auto rounded-2xl border-2 border-line bg-soft p-3">
                          {chat.length === 0 && (
                            <div className="text-sm text-muted">
                              <p className="mb-2 font-bold">Say hello and tell the AI your idea, in any language. For example:</p>
                              <div className="flex flex-wrap gap-2">
                                {[chatSeries ? "Help me plan a 6-episode family series about a coffee shop in Asmara" : "I want a funny story for kids but I'm not sure what about — give me 3 ideas",
                                  ...(CHIPS[kind] || []).slice(0, 2)].map((c) => (
                                  <button key={c} type="button" onClick={() => sendChat(c)} className="rounded-full border-2 border-line px-3 py-1 text-left font-semibold text-ink hover:border-brand">{c}</button>
                                ))}
                              </div>
                            </div>
                          )}
                          {chat.map((m, i) => (
                            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                              <div className={`max-w-[85%] rounded-2xl px-4 py-2.5 ${m.role === "user" ? "border-2 border-brand bg-panel" : m.failed ? "border-2 border-accent" : "border-2 border-line bg-panel"}`}>
                                <p className="whitespace-pre-wrap font-geez leading-relaxed">{m.content}</p>
                                {m.script && (
                                  <div className="mt-2 rounded-xl border-2 border-brand p-3">
                                    <p className="font-extrabold">📜 {m.script.title || "Your script"} <span className="text-sm font-semibold text-muted">· {m.script.scenes.length} scenes</span></p>
                                    <ol className="mt-1 list-decimal space-y-1 pl-5 font-geez text-sm">
                                      {m.script.scenes.map((x, k) => <li key={k}>{x.text}</li>)}
                                    </ol>
                                    <button type="button" className="btn-brand mt-2 py-1.5" onClick={() => useScript(m.script)}>✅ Use this script</button>
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                          {chatBusy && <p className="text-sm font-bold text-muted">✍️ The AI writer is thinking…</p>}
                          <div ref={chatEnd} />
                        </div>
                        <div className="mt-2 flex gap-2">
                          <textarea className="input min-h-[52px] flex-1" rows={2} maxLength={2000} value={chatInput} onChange={(e) => setChatInput(e.target.value)}
                            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); } }}
                            placeholder="Write to the AI writer… (Enter sends, Shift + Enter = new line)" />
                          <button type="button" className="btn-brand px-5" disabled={chatBusy || !chatInput.trim()} onClick={() => sendChat()}>Send</button>
                        </div>
                        {chat.length > 0 && <button type="button" className="mt-1 text-xs font-bold text-muted hover:underline" onClick={() => setChat([])}>Start the chat again</button>}
                      </div>
                    )}
                  </div>
                  <p className="mt-2 text-xs text-muted">The AI also describes a picture for every scene; if you don't add your own pictures, our AI draws them. Please read the script before you make the video — the AI can make mistakes, most of all in Tigrinya and Somali.</p>
                </div>
              )}
              <input className="input mb-3" placeholder={IDEA[kind]?.title || "Title (for you and for YouTube)"} value={title} onChange={(e) => setTitle(e.target.value)} />
              {kind === "news" ? ( // 📰 Dec 21 (Fik): "How many news today?" + one box per news
                <div className="grid gap-3">
                  <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-soft p-4">
                    <span className="text-lg font-extrabold">📰 How many news today?</span>
                    <button type="button" className="btn-line px-4 py-1.5 text-xl" onClick={() => setNewsCount(newsBoxes.length - 1)}>−</button>
                    <span className="w-10 text-center text-2xl font-extrabold">{newsBoxes.length}</span>
                    <button type="button" className="btn-line px-4 py-1.5 text-xl" onClick={() => setNewsCount(newsBoxes.length + 1)}>+</button>
                    <span className="text-sm text-muted">Each news gets its own pictures and headline.</span>
                  </div>
                  {newsBoxes.map((b, i) => (
                    <div key={i}>
                      <p className="mb-1 font-extrabold">📰 News {i + 1}</p>
                      <textarea className="input min-h-[140px] font-geez text-lg leading-relaxed" value={b} placeholder={i === 0 ? "Today in Asmara…" : "The next news…"}
                        onChange={(e) => setNewsBox(i, e.target.value)} />
                      {newsPhotoRow(i)}
                    </div>
                  ))}
                  <div className="rounded-2xl bg-soft p-4">
                    <p className="font-extrabold">🖼️ A news without a photo?</p>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {[[true, "🖼️ Only my photos"], [false, "🎨 Our AI draws the missing ones"]].map(([v, name]) => (
                        <button key={name} type="button" className={`chip ${newsMine === v ? "border-brand bg-soft text-brand" : ""}`} onClick={() => { setNewsMine(v); setNewsWarn(false); }}>{newsMine === v ? "✅ " : ""}{name}</button>
                      ))}
                    </div>
                    {!newsMine && <p className="mt-2 text-sm text-muted">AI pictures in news carry a small “AI illustration” mark (you can switch it off under 🎨 Your look). Never use an AI picture to show something as if it was a real photo of the event.</p>}
                  </div>
                  {newsWarn && newsGaps().length > 0 && (
                    <div role="alert" className="rounded-2xl border-2 border-accent bg-accent/15 p-4">
                      <p className="font-extrabold text-accent">⚠️ News {newsGaps().join(", ")} {newsGaps().length > 1 ? "have" : "has"} no photo yet.</p>
                      <p className="mt-1 text-sm">Add a photo under {newsGaps().length > 1 ? "them" : "it"}, or:</p>
                      <button type="button" className="btn-brand mt-2 py-2" onClick={() => { setNewsMine(false); goPlan(); }}>🎨 Let our AI draw {newsGaps().length > 1 ? "them" : "it"} · {newsDrawPay()}</button>
                    </div>
                  )}
                  {pvErr && <p className="text-sm font-bold text-accent">{pvErr}</p>}
                </div>
              ) : (
              <textarea className="input min-h-[300px] font-geez text-lg leading-relaxed" placeholder={IDEA[kind]?.ph || "Write here…"} value={text} onChange={(e) => setText(e.target.value)} />
              )}
              <div className="mt-3 flex flex-wrap gap-3">
                <button className="btn-line py-2" onClick={() => {
                  setDraws([]);
                  const lesson = kind === "anim" && animType === "lesson"; // 🌍 Dec 26 (Fik): English is the default; the Tigrinya example only when Tigrinya is picked
                  const ex = lang === "ti" ? (lesson ? IDEA.anim.lesson : IDEA[kind]?.ti || IDEA.docu.ti) : (lesson ? IDEA.anim.lesson_en : IDEA[kind]?.ex || IDEA.docu.ex);
                  if (lang !== "ti") setLang("en"); // (we have no Amharic / Somali / Swahili example yet: never English words with their voice)
                  setText(ex[1]); setTitle(title || ex[0]);
                }}>{["ti", "en"].includes(lang) ? "Use our example" : "Use our English example"}</button>
                <button className="btn-line py-2 opacity-50" disabled title="Coming soon: speak your idea">🎤 Speak it (soon)</button>
              </div>
            </div>
            <aside className="card h-fit p-5">
              <p className="mb-3 font-extrabold">Language</p>
              {LANGS.map((l) => (
                <label key={l.id} className={`mb-2 flex items-center gap-2 ${l.ready ? "" : "opacity-50"}`}>
                  <input type="radio" name="lang" checked={lang === l.id} disabled={!l.ready} onChange={() => setLang(l.id)} />
                  <span className="font-geez">{l.name}</span>
                  {!l.ready && <span className="text-xs text-muted">soon</span>}
                  {l.beta && <span className="rounded-full bg-sun px-2 text-xs font-extrabold text-ink">new · beta</span>}
                </label>
              ))}
              <p className="mt-4 text-sm text-muted">Tip: numbers like 2026 are read as words automatically.</p>
              {!isVoice && (
                <details className="mt-5 border-t border-line pt-4" open={Boolean(drawText)}>
                  <summary className="cursor-pointer font-extrabold">🎨 Picture descriptions <span className="text-sm font-semibold text-muted">(optional)</span></summary>
                  <textarea className="input mt-2 min-h-[120px] text-sm" value={drawText}
                    onChange={(e) => { setDrawText(e.target.value); setDraws(splitScenes(e.target.value)); }}
                    placeholder={"Paste one picture description per scene (in English), with an empty line between them — the same order as your text. Our AI draws them."} />
                  {drawText && <p className="mt-1 text-xs text-muted">{splitScenes(drawText).length} descriptions · {splitScenes(text).length} scenes{splitScenes(drawText).length !== splitScenes(text).length ? " — the numbers must match" : " ✓"}</p>}
                </details>
              )}
              {!isVoice && kind !== "news" && (
                <div className="mt-5 border-t border-line pt-4">
                  <p className="mb-2 font-extrabold">🎨 Picture style</p>
                  <div className="flex flex-wrap gap-2">
                    {LOOKS.map(([id, name]) => (
                      <button key={id} type="button" className={`chip ${lookNow === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setPicLook(id)}>{name}</button>
                    ))}
                  </div>
                </div>
              )}
              {picAmount() && ( // 💰 Dec 25: before the storyboard, because the drawing starts there
                <div className="mt-5 border-t border-line pt-4">
                  <p className="font-extrabold">🖼️ How many pictures?</p>
                  {picAmount()}
                </div>
              )}
              {!isVoice && (
                <div className="mt-5 border-t border-line pt-4">
                  <p className="mb-2 font-extrabold">🔤 Subtitles</p>
                  {[["spoken", "In the spoken language"], ["en", "In English"], ["both", "Both (English under it)"], ["none", "No subtitles"]].map(([id, name]) => (
                    <label key={id} className="mb-1.5 flex items-center gap-2">
                      <input type="radio" name="subs" checked={subs === id} onChange={() => setSubs(id)} /> {name}
                    </label>
                  ))}
                  {(subs === "en" || subs === "both") && (
                    <>
                      <textarea className="input mt-2 min-h-[120px] text-sm" value={subText} onChange={(e) => setSubText(e.target.value)}
                        placeholder={"Paste the English lines: one per scene, with an empty line between them (the same order as your text)."} />
                      <p className="mt-1 text-xs text-muted">You can also type or fix each English line on the storyboard — or leave them empty: our AI writes them when you press Make.</p>
                      {scenes.length > 0 && <button type="button" className="btn-line mt-2 py-1.5 text-sm" onClick={() => fillEnglish().catch((e) => setError(e.message))}>🤖 Write the English lines for me</button>}
                    </>
                  )}
                </div>
              )}
            </aside>
          </section>
        )}

        {/* 5. Check the plan */}
        {!chatOn && screen === 1 && !isVoice && (
          <section>
            <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
              <div>
                {pvWorking && ( // ⏳ stays at the top of the window while the pictures are being drawn
                  <div className="fixed inset-x-0 top-0 z-40 border-b-2 border-brand bg-[#0b1a33] px-6 py-3 shadow-xl">
                    <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-4">
                      <span className="inline-block animate-spin text-xl">⏳</span>
                      <p className="font-extrabold text-white">{pv.stage === "describing" ? "🧠 Our AI is reading your story and planning the pictures…" + (pv.planned ? ` ${pv.planned} of ${pv.plan_total} scenes` : "")
                        : `🎨 Drawing your pictures… ${pvNowReady} of ${pvNowTotal} ready`}
                        <span className="ml-2 text-sm font-semibold text-white/70">Keep this page open · about {Math.max(1, Math.ceil(((pvNowTotal - pvNowReady) / 5) * 0.8))} min</span></p>
                      {pv.stage === "drawing" && <div className="h-2 min-w-[200px] flex-1 overflow-hidden rounded-full bg-white/20">
                        <div className="h-full rounded-full bg-sun transition-all" style={{ width: `${pvNowTotal ? Math.round((100 * pvNowReady) / pvNowTotal) : 5}%` }} /></div>}
                    </div>
                  </div>
                )}
                <h1 className="mb-2 text-4xl font-bold">Your storyboard</h1>
                <p className="text-lg text-muted">Your video, scene by scene. Change anything — with the buttons or with words. Nothing is paid yet.</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <div className="flex rounded-full border-2 border-line p-1" title="Easy shows only what most people need. Editor shows every button.">
                  {[["easy", "⚡ Easy"], ["editor", "🎛️ Editor"]].map(([id, name]) => (
                    <button key={id} type="button" onClick={() => setUiMode(id)}
                      className={`rounded-full px-4 py-1.5 text-sm font-extrabold ${uiMode === id ? "bg-brand text-white" : "text-muted"}`}>{name}</button>
                  ))}
                </div>
                {!easyEdit && <button className="btn-line py-2" onClick={buildPlan}>↺ Start the plan again</button>}
              </div>
            </div>
            <div className="grid gap-4">
              {wordsBox()}
              {easyEdit && !isVoice && scenes.length > 0 && ( // ✏️ Dec 29: Easy edit
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-soft p-4">
                  <p className="text-lg font-extrabold">👇 Tap a scene to change it <span className="block text-sm font-semibold text-muted">{editedSet.size ? `${editedSet.size} of ${scenes.length} scenes changed` : "Nothing is changed yet"}</span></p>
                  <button type="button" className="btn-line py-2 text-sm" onClick={() => setEasyMore((v) => !v)}>{easyMore ? "▴ Fewer choices" : "⚙️ More: moving scenes, graphics, opening and closing, check pictures"}</button>
                </div>
              )}
              {editBase && !isVoice && scenes.length > 0 && <EditChat ask={(m, st) => askHehu(m, st, chatLang)} act={(a) => actRef.current(a)} state={() => ({ editing: true, kind, language: lang, title, voice: brand.voice, subtitles: subs,
                  scene_words: scenes.map((x, i) => `${i + 1}${x.footage?.shot ? " [3D]" : x.footage ? " [real clip]" : x.motion ? " [AI video]" : ""}${clockOf(x) ? ` [clock ${clockOf(x).time}]` : ""}: ${(x.text || "").slice(0, scenes.length > 90 ? 60 : 110)}`) })}
                note={editWork.again ? `${editWorkWords}.` : "Nothing is changed yet."} price={editWork.again ? (owner ? `👑 our cost ${money(q.cost)}, you pay $0.` : `${money(toPay)} when you tap Make it.`) : ""} onLook={(k) => { if (easyEdit) setEasyOpen(k - 1); }} />}
              {lostBox()}
              {talkPanel()}
              {clipsPanel()}
              {ai3dPanel()}
              {!signedIn() && !isVoice && scenes.length > 0 && ( // 🆓 Dec 21: a guest sees the storyboard; drawing asks for a free account
                <div className="card border-2 border-sun p-5">
                  <p className="text-xl font-extrabold">🎨 Your storyboard is ready</p>
                  <p className="mt-1 text-muted">Our AI can now draw a picture for every scene. Make a free account first{SIGNUP_OPEN ? ": 3 free pictures, no card." : " (no card). We approve new accounts by hand, usually within 1 day."}</p>
                  <button className="btn-brand mt-3 py-2" onClick={() => openGate("draw")}>🎨 Draw my pictures</button>
                </div>
              )}
              {account?.free_left !== null && account?.free_left !== undefined && !pv?.free_limit && ( // 🆓 a free account
                <p className="rounded-2xl bg-soft px-4 py-2 text-sm font-bold">🆓 Free account: {pv?.free_left ?? account.free_left} of 3 free pictures left.</p>
              )}
              {pv?.free_limit && (
                <div className="rounded-2xl border-2 border-sun bg-soft p-4">
                  <p className="font-extrabold">🆓 You used your 3 free pictures.</p>
                  <p className="text-sm text-muted">To draw the rest, make this video (the pictures are part of its price) or choose a plan.</p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <Link href="/account/?plan=studio" className="btn-brand py-1.5">⭐ See the plans</Link>
                  </div>
                </div>
              )}
              {pvPanel}
              {!editor && !editBase && ( // ⚡ Easy mode: the AI prepares everything; the customer only checks
                <div className="rounded-2xl bg-soft p-4 text-sm">
                  <p className="font-extrabold">✨ We're making your video for you</p>
                  <p className="mt-1">{pv && !(pv.stage === "drawing" && pvDone(pv)) ? "⏳ Drawing your pictures…" : "✅ Pictures"}
                    {POINT_KINDS.includes(kind) ? (gfxRun?.busy ? " · ⏳ adding screen graphics…" : scenes.some((x) => x.gfx) ? " · ✅ Screen graphics" : "") : ""}
                    {" · "}Look at the pictures, fix anything with ✏️ / 🔄, then press <b>Make it →</b>.</p>
                </div>
              )}
              {(() => { // ⚠️ Dec 19 (Fik): one "Needs attention" list instead of checking every card
                const list = [];
                scenes.forEach((x, i) => {
                  if (!(x.text || "").trim()) list.push([i, "has no words for the voice"]);
                  if (x.pic === null && !x.pv?.key && !(x.draw || "").trim() && !pvBusyFor(i)) list.push([i, "has no picture yet"]);
                  if (x.motion && x.pic === null && !(x.prompt || "").trim() && !(x.draw || "").trim() && !x.pv?.key) list.push([i, "AI motion needs a picture or a description"]);
                  if (x.gfx && x.gfxAsk) list.push([i, `screen graphic: ${x.gfxAsk}`]);
                  if (x.pfErr) list.push([i, `picture fix: ${x.pfErr}`]);
                });
                (chk?.problems || []).forEach((p) => { if (!chk.skip?.[p.n] && chk.fixed?.[p.n] !== "ok") list.push([p.n - 1, `picture may not fit: ${p.why || "check it"}`]); });
                if (pvFailed > 0) list.push([-1, `${pvFailed} picture(s) could not be drawn — press 🔁 Try them again (free) above`]);
                if (!list.length) return null;
                return (
                  <div className="card border-2 border-sun p-4">
                    <p className="mb-2 font-extrabold">⚠️ Needs attention ({list.length})</p>
                    <ul className="grid max-h-56 gap-1 overflow-y-auto text-sm">
                      {list.slice(0, 60).map(([i, why], k) => (
                        <li key={k}>{i >= 0 ? <a href={`#scene-${i + 1}`} className="font-extrabold text-brand">Scene {i + 1}</a> : "•"} <span className="font-geez">{why}</span></li>
                      ))}
                    </ul>
                  </div>
                );
              })()}
              {pvErr && ( // ⚠️ Dec 19: errors are always visible (edit mode hid them)
                <div className="flex items-start justify-between gap-3 rounded-2xl border-2 border-accent p-3 text-sm font-bold text-accent">
                  <span>⚠️ {pvErr}</span><button className="text-muted" onClick={() => setPvErr("")}>✕</button>
                </div>
              )}
              {!isVoice && scenes.length > 1 && editor && ( // 🎨 Dec 18: one look for the whole video
                <div className="card p-5">
                  <h2 className="text-xl font-bold">🎨 One look for the whole video</h2>
                  {!lookPic ? (
                    <p className="text-sm text-muted">Pick your best picture: press <b>⭐ Use as the look for all</b> under it. Every picture then copies its colors, light and richness.</p>
                  ) : (
                    <div className="mt-2 flex flex-wrap items-start gap-4">
                      {lookPic.url && <img src={lookPic.url} alt="look" className="h-24 rounded-xl object-cover" />}
                      <div className="grid gap-1 text-sm">
                        <p className="font-bold">⭐ Scene {lookPic.scene} is the look. <button className="ml-2 text-xs font-bold text-muted" onClick={() => setLookPic(null)}>✕ remove</button></p>
                        <label className="flex items-center gap-2"><input type="checkbox" checked={lookSync.color} onChange={(e) => setLookSync({ ...lookSync, color: e.target.checked })} />
                          🎨 Color sync — every picture gets its colors and contrast (free; day stays day)</label>
                        <label className="flex items-center gap-2"><input type="checkbox" checked={lookSync.refine} onChange={(e) => setLookSync({ ...lookSync, refine: e.target.checked })} />
                          ✨ Quality sync — our GPU repaints every picture lightly, richer light and detail (same people; about {Math.round(scenes.length * 0.15 + 6)} min more{owner ? ` · 👑 our cost about $${(((scenes.length * 0.15 + 6) / 60) * 1.9).toFixed(2)}` : ", free"})</label>
                        <p className="text-xs text-muted">New pictures and 🔄 fixes also copy this look. Check a few scenes after the video is made.</p>
                      </div>
                    </div>
                  )}
                </div>
              )}
              {!isVoice && scenes.length > 1 && !(easyEdit && !easyMore) && ( // 🎬 Dec 18 (Fik): 4 motion plans with their prices — or all AI video, or your own %
                <div className="card p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="text-2xl font-bold">🎬 Bring your story to life <span className="text-base font-semibold text-muted">· pick a motion plan</span></h2>
                      <p className="text-sm text-muted">Now: {scenes.filter((x) => x.motion).length} of {scenes.length} scenes with AI video · the others get a free camera move (🔍 🔭 ⬅️ ➡️ 🦅). Our AI picks the scenes with the most action.</p>
                      {kind !== "anim" && <MotionHelp kind={kind || "docu"} />}
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {rec && <button className="btn-brand py-2 text-sm" title="Our AI's camera move for every scene + the recommended plan" onClick={useAllPicks}>✨ Use all our picks</button>}
                      <button className="btn-line py-2 text-sm" onClick={() => setTierAsk((v) => !v)}>{tierAsk ? "Close" : "🎬 Show the 4 plans"}</button>
                    </div>
                  </div>
                  {rec && <p className="mt-2 rounded-xl bg-soft px-3 py-2 text-sm font-bold">🤖 Our AI recommends <b>{rec.icon} {rec.label}</b>: {rec.why}.</p>}
                  {tierAsk && (
                    <>
                      <div className="mt-4 grid gap-3 md:grid-cols-4">
                        {MOTION_TIERS.map((t) => {
                          const f = tierFlags(scenes, t.pct);
                          const tq = tierQuote(f);
                          const on = f.every((x, k) => x === Boolean(scenes[k].motion));
                          return (
                            <button key={t.id} className={`relative rounded-2xl p-4 pt-5 text-left ${t.id === (rec?.id || "extra") ? "border-4 border-accent shadow-xl md:-translate-y-1" : "border-2"} ${on ? "border-brand bg-soft" : t.id === (rec?.id || "extra") ? "" : "border-line hover:border-brand"}`} onClick={() => applyTier(t.pct)}>
                              {t.id === (rec?.id || "extra") && <span className="absolute -top-3 left-4 rounded-full bg-accent px-3 py-0.5 text-xs font-extrabold uppercase tracking-wide text-white">⭐ Recommended</span>}
                              {on && <span className="absolute -top-3 right-4 rounded-full bg-brand px-3 py-0.5 text-xs font-extrabold text-white">✓ Chosen</span>}
                              <p className="text-lg font-extrabold">{t.icon} {t.label}</p>
                              <p className="text-sm text-muted">{t.note}</p>
                              <p className="mt-2 text-sm font-bold">{f.filter(Boolean).length} AI video · {f.length - f.filter(Boolean).length} camera moves</p>
                              <p className="font-display text-2xl font-bold">{owner ? `👑 ${money(tq.cost)}` : money(tq.price)}</p>
                              {owner && <p className="text-xs font-bold text-muted">our cost · customers pay {money(tq.price)} · card fee {money(cardFee(tq.price))} · your profit {signed(profitOf(tq.price, tq.cost))}</p>}
                              <p className="text-xs text-muted">about {tq.readyMinutes} min to make</p>
                            </button>
                          );
                        })}
                      </div>
                      <div className="mt-4 flex flex-wrap items-center gap-3">
                        <span className="text-sm font-bold">Your own:</span>
                        <input type="range" min={0} max={100} step={5} className="w-60"
                          value={Math.round((100 * scenes.filter((x) => x.motion).length) / scenes.length)}
                          onChange={(e) => applyTier(Number(e.target.value))} />
                        <span className="text-sm font-bold">{Math.round((100 * scenes.filter((x) => x.motion).length) / scenes.length)}% AI video · {owner ? `👑 ${money(q.cost)}` : money(q.price)}</span>
                        <button className="btn-line py-1.5 text-sm" onClick={() => applyTier(100)}>🎥 All AI video</button>
                        <button className="btn-line py-1.5 text-sm" onClick={() => applyTier(0)}>🖼️ No AI video</button>
                      </div>
                    </>
                  )}
                </div>
              )}
              {!isVoice && kind !== "anim" && scenes.length > 0 && !(easyEdit && !easyMore) && ( // 📊 Dec 19 (Fik): ready-made screen graphics (Dec 22: not for 🎨 animation)
                <div className="card p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <button type="button" className="text-left" onClick={() => setGfxOpen((v) => !v)}>
                        <h2 className="text-lg font-bold">{gfxOpen ? "▾" : "▸"} 📊 Screen graphics <span className="text-sm font-semibold text-muted">(optional){gfxList.length ? ` · ✅ on ${gfxList.length} scenes` : ""}</span></h2>
                      </button>
                      {gfxOpen && <p className="text-sm text-muted">Numbers that count up, growing graphs, circles, charts, points, a timeline, a place pin or a big quote — written by our AI from your story, in the story&apos;s language, appearing when the voice says it.</p>}
                    </div>
                    {gfxOpen && <button type="button" className="btn-brand" disabled={gfxRun?.busy} onClick={() => runGfx()}>
                      {gfxRun?.busy ? "⏳ Reading your story…" : scenes.some((x) => x.gfx) ? "✨ Suggest again" : "✨ Let the AI add graphics"}</button>}
                    {gfxOpen && !gfxRun?.busy && ( // 📅 Dec 23 (Fik, RSF): only the dates and places (no name strips, no charts)
                      <button type="button" className="btn-line" onClick={() => runGfx(["place", "timeline"])}>📅 Only dates & places</button>
                    )}
                  </div>
                  {gfxOpen && !editor && <p className="mt-3 text-xs font-bold text-muted">Colors: {GFX_THEMES.find((t) => t.id === gfxLook.theme)?.name} · {gfxLook.side === "auto" ? "away from faces" : `${gfxLook.side} side`} · {gfxLook.glass || "medium"} box · {gfxLook.sound !== false ? "soft whoosh" : "no sound"} · <button type="button" className="text-brand" onClick={() => setUiMode("editor")}>change in 🎛️ Editor mode</button></p>}
                  {gfxOpen && editor && (<>
                  <p className="mb-2 mt-4 text-sm font-extrabold">1 · Which kinds do you like?</p>
                  <div className="grid grid-cols-2 gap-2 md:grid-cols-3">
                    {GFX_KINDS.map((g) => {
                      const on = !(gfxRun?.off || []).includes(g.id);
                      return (
                        <button key={g.id} type="button" onClick={() => setGfxRun((r) => ({ ...(r || {}), off: on ? [...((r || {}).off || []), g.id] : ((r || {}).off || []).filter((x) => x !== g.id) }))}
                          className={`rounded-2xl border-2 p-3 text-left ${on ? "border-brand bg-soft" : "border-line opacity-60"}`}>
                          <img src={`/images/gfx/${g.id}.jpg`} alt="" className="mb-2 aspect-video w-full rounded-lg object-cover" />
                          <span className="text-xl">{g.icon}</span> <b>{g.name}</b> {on ? "✅" : ""}<br /><span className="text-xs text-muted">{g.note}</span>
                        </button>
                      );
                    })}
                  </div>
                  <p className="mb-2 mt-4 text-sm font-extrabold">2 · Colors and side</p>
                  <div className="flex flex-wrap items-center gap-2">
                    {GFX_THEMES.map((t) => (
                      <button key={t.id} type="button" onClick={() => setGfxLook((v) => ({ ...v, theme: t.id, colors: t.id === "custom" ? (v.colors.length ? v.colors : ["#FFC93C", "#102542"]) : v.colors }))}
                        className={`chip ${gfxLook.theme === t.id ? "border-brand bg-soft text-brand" : ""}`}>
                        {t.main && <span className="mr-1 inline-block h-3 w-3 rounded-full align-middle" style={{ background: t.main, boxShadow: `0 0 0 3px ${t.box}` }} />}{t.name}
                      </button>
                    ))}
                    {gfxLook.theme === "custom" && [0, 1].map((k) => (
                      <label key={k} className="flex items-center gap-1 text-xs font-bold text-muted">{k ? "box" : "main"}
                        <input type="color" value={gfxLook.colors[k] || (k ? "#102542" : "#FFC93C")} onChange={(e) => setGfxLook((v) => { const c = [...(v.colors.length ? v.colors : ["#FFC93C", "#102542"])]; c[k] = e.target.value; return { ...v, colors: c }; })} />
                      </label>
                    ))}
                    <span className="mx-2 text-muted">·</span>
                    {[["auto", "🙂 Auto (away from faces)"], ["left", "⬅️ Left side"], ["right", "Right side ➡️"]].map(([id, name]) => (
                      <button key={id} type="button" className={`chip ${gfxLook.side === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setGfxLook((v) => ({ ...v, side: id }))}>{name}</button>
                    ))}
                  </div>
                  <div className="mt-3 flex flex-wrap items-center gap-2">{/* 📺 Dec 23: frosted box strength + soft whoosh */}
                    <span className="text-sm font-bold">Box:</span>
                    {[["light", "🫧 Light (see more behind)"], ["medium", "🧊 Medium"], ["solid", "⬛ Solid"]].map(([id, name]) => (
                      <button key={id} type="button" className={`chip ${(gfxLook.glass || "medium") === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setGfxLook((v) => ({ ...v, glass: id }))}>{name}</button>
                    ))}
                    <span className="mx-2 text-muted">·</span>
                    <button type="button" className={`chip ${gfxLook.sound !== false ? "border-brand bg-soft text-brand" : ""}`} onClick={() => setGfxLook((v) => ({ ...v, sound: v.sound === false }))}>
                      {gfxLook.sound !== false ? "🔊 Soft whoosh on" : "🔇 No graphic sounds"}</button>
                  </div>
                  </>)}
                  {gfxRun?.error && <p className="mt-3 rounded-xl border-2 border-accent p-3 text-sm font-bold">{gfxRun.error}</p>}
                  {gfxOpen && gfxAddBox()}
                  {gfxList.length > 0 && (
                    <div className="mt-4">
                      <p className="mb-2 text-sm font-extrabold">3 · {gfxList.length} graphic{gfxList.length > 1 ? "s" : ""} in your video — keep them or ✕ remove. Check every number.</p>
                      <ul className="grid gap-2">
                        {gfxList.map((x) => ({ gfx: x.gfx, gfxAsk: x.ask, i: x.i })).map((x) => ({ x, i: x.i })).map(({ x, i }) => (
                          <li key={i} className="rounded-xl border border-line p-3 text-sm">
                            <div className="flex items-start gap-2">
                              <a href={`#scene-${i + 1}`} className="font-extrabold text-brand">Scene {i + 1}</a>
                              <span>{GFX_KINDS.find((g) => g.id === x.gfx.type)?.icon} <b>{GFX_KINDS.find((g) => g.id === x.gfx.type)?.name}</b> · <span className="font-geez">{gfxSummary(x.gfx)}</span></span>
                              <button type="button" className="ml-auto font-bold text-muted hover:text-accent" onClick={() => gfxRemove(i)}>✕ remove</button>
                            </div>
                            {x.gfx.type === "count" && !x.gfx.from && !x.gfx.to && ( // 🔤 Dec 26: no exact number → the word, big
                              <label className="mt-2 flex flex-wrap items-center gap-2 text-xs font-bold">🔤 Word instead of a number:
                                <input className="input w-44 py-1 font-geez text-sm" maxLength={30} placeholder="ኣማኢት" value={x.gfx.word || ""} onChange={(e) => setScene(i, { gfx: { ...x.gfx, word: e.target.value }, gfxAsk: e.target.value.trim() ? "" : x.gfxAsk })} />
                              </label>
                            )}
                            {x.gfx.type === "count" && (
                              <label className="mt-2 flex flex-wrap items-center gap-2 text-xs font-bold">{x.gfxAsk ? `❓ ${x.gfxAsk}` : "Numbers:"}
                                <input className="input w-32 py-1 text-sm" type="number" value={x.gfx.from} onChange={(e) => setScene(i, { gfx: { ...x.gfx, from: Number(e.target.value) || 0 } })} /> →
                                <input className="input w-36 py-1 text-sm" type="number" value={x.gfx.to} onChange={(e) => setScene(i, { gfx: { ...x.gfx, to: Number(e.target.value) || 0 }, gfxAsk: "" })} />
                              </label>
                            )}
                            {["line", "ring", "count", "bar"].includes(x.gfx.type) && ( // 📍 Dec 25 (Fik: "which one comes in the center, which one in the corner?")
                              <span className="mt-2 flex flex-wrap items-center gap-1.5 text-xs font-bold">Where:
                                {[["auto", "🤖 Auto"], ["middle", "⏺️ Middle"], ["corner", "↗️ Corner"]].map(([id, nm]) => (
                                  <button key={id} type="button" className={`chip px-2 py-0.5 text-xs ${(x.gfx.spot || "auto") === id ? "border-brand bg-soft text-brand" : ""}`} onClick={() => gfxSpot(i, id)}>{nm}</button>))}
                                <span className="font-semibold text-muted">{(x.gfx.spot || "auto") === "auto" ? "nobody in the picture → middle, people → corner" : ""}</span></span>
                            )}
                            {["steps", "map"].includes(x.gfx.type) && <MapSteps g={x.gfx} lang={lang} easy={!editor} color={gfxLook.colors?.[0]} onChange={(v) => setScene(i, { gfx: { ...x.gfx, ...v } })} />}
                            {x.gfx.type === "ring" && (
                              <label className="mt-2 flex flex-wrap items-center gap-2 text-xs font-bold">{x.gfxAsk ? `❓ ${x.gfxAsk}` : "Percent:"}
                                <input className="input w-24 py-1 text-sm" type="number" min="0" max="100" value={x.gfx.percent} onChange={(e) => setScene(i, { gfx: { ...x.gfx, percent: Math.max(0, Math.min(100, Number(e.target.value) || 0)) }, gfxAsk: "" })} /> %
                              </label>
                            )}
                            {x.gfx.type === "line" && (
                              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs font-bold">{x.gfxAsk ? `❓ ${x.gfxAsk}` : "Numbers:"}
                                {x.gfx.points.map((b, k) => (
                                  <label key={k} className="flex items-center gap-1 font-geez">{b.x}
                                    <input className="input w-32 py-1 text-sm" type="number" min="0" value={b.y} onChange={(e) => setScene(i, { gfx: { ...x.gfx, points: x.gfx.points.map((y, z) => (z === k ? { ...y, y: Math.max(0, Number(e.target.value) || 0) } : y)) }, gfxAsk: "" })} />
                                  </label>
                                ))}
                              </div>
                            )}
                            {x.gfx.type === "bar" && (
                              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs font-bold">{x.gfxAsk ? `❓ ${x.gfxAsk}` : "Numbers:"}
                                {x.gfx.bars.map((b, k) => (
                                  <label key={k} className="flex items-center gap-1 font-geez">{b.label}
                                    <input className="input w-24 py-1 text-sm" type="number" value={b.value} onChange={(e) => setScene(i, { gfx: { ...x.gfx, bars: x.gfx.bars.map((y, z) => (z === k ? { ...y, value: Number(e.target.value) || 0 } : y)) }, gfxAsk: "" })} />
                                  </label>
                                ))}
                              </div>
                            )}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {gfxOpen && removedBox()}
                  {gfxRun?.unread > 0 && !gfxRun.busy && <p className="mt-3 rounded-xl border-2 border-accent p-3 text-sm font-bold">⚠️ {gfxRun.unread} scenes could not be read — press ✨ again.</p>}
                  {gfxRun?.found === 0 && <p className="mt-3 text-sm font-bold text-muted">The AI found no good places for graphics in this story.</p>}
                </div>
              )}
              {!isVoice && scenes.length > 1 && !(easyEdit && !easyMore && !chk && !chkBusy) && ( // 🔍 Dec 19: check all pictures against their scenes
                <div className="card p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <h2 className="text-xl font-bold">🔍 Check all pictures</h2>
                      <p className="text-sm text-muted">Our AI looks at every picture and compares it with its scene: the right people, the right place (still in the pit?), day or night, cut-off heads. Free.</p>
                    </div>
                    <button className="btn-line py-2 text-sm" disabled={Boolean(chkBusy) || (chk && !chk.done)} onClick={() => checkAll()}>
                      {chkBusy ? `⏳ ${chkBusy}` : chk && !chk.done ? `⏳ Checked ${chk.checked} of ${chk.total}…` : chk ? "🔍 Check again" : "🔍 Check all pictures"}</button>
                  </div>
                  {chk && (
                    <div className="mt-3">
                      <p className="font-bold">{chk.done ? (chk.problems.length ? `⚠️ ${chk.problems.length} picture(s) don't fit their scene:` : "✅ Every picture fits its scene.") : `Found so far: ${chk.problems.length}`}{owner ? <span className="ml-2 text-xs text-muted">👑 our cost about ${(chk.total * 0.01).toFixed(2)}</span> : null}</p>
                      {chk.problems.length > 0 && (
                        <>
                          <div className="mt-2 max-h-72 overflow-y-auto rounded-2xl border-2 border-line">
                            {chk.problems.map((p) => (
                              <div key={p.n} className={`flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-line px-3 py-2 text-sm ${chk.skip?.[p.n] ? "opacity-50" : ""}`}>
                                <input type="checkbox" className="h-4 w-4 shrink-0" title="Untick if the AI is wrong about this one" checked={!chk.skip?.[p.n]}
                                  disabled={Boolean(chk.fixed?.[p.n])} onChange={(e) => setChk((o) => ({ ...o, skip: { ...(o.skip || {}), [p.n]: !e.target.checked } }))} />
                                <button className="w-20 shrink-0 text-left font-extrabold text-brand" onClick={() => document.getElementById(`scene-${p.n}`)?.scrollIntoView({ behavior: "smooth", block: "center" })}>Scene {p.n}</button>
                                <span className="min-w-[8rem] flex-1">{p.why}</span>
                                <span className="shrink-0 font-bold">{{ fixing: "⏳ fixing…", ok: "✅ fixed", failed: "❌ try again" }[chk.fixed?.[p.n]] || (
                                  <span className="flex flex-wrap justify-end gap-x-3"><button className="font-extrabold text-brand" onClick={() => fixProblems([p])}>🔄 Fix</button>
                                    {canBorrow(p.n - 2) && <button className="font-extrabold text-brand" title={`Use the picture of scene ${p.n - 1}`} onClick={() => borrow(p.n - 1, p.n - 2)}>⬅ Picture of {p.n - 1}</button>}
                                    {canBorrow(p.n) && <button className="font-extrabold text-brand" title={`Use the picture of scene ${p.n + 1}`} onClick={() => borrow(p.n - 1, p.n)}>Picture of {p.n + 1} ➡</button>}</span>)}</span>
                              </div>
                            ))}
                          </div>
                          {chk.done && chk.problems.some((p) => !chk.fixed?.[p.n] && !chk.skip?.[p.n]) && (
                            <button className="btn-brand mt-3 py-2" onClick={() => fixProblems(chk.problems.filter((p) => !chk.fixed?.[p.n] && !chk.skip?.[p.n]))}>
                              🔄 Fix all ticked ({chk.problems.filter((p) => !chk.fixed?.[p.n] && !chk.skip?.[p.n]).length}) · free · in your look picture's style</button>
                          )}
                          <p className="mt-1 text-xs text-muted">The AI can be wrong: untick a row to leave that picture as it is.</p>
                          <p className="mt-2 text-xs text-muted">Check the fixed pictures yourself too — the AI can be wrong. Then press 🔍 Check again if you want.</p>
                        </>
                      )}
                    </div>
                  )}
                </div>
              )}
              {!isVoice && scenes.length > 1 && !editor && lookPic && ( // ⚡ Easy mode: the look in one line (the motion plans are shown above, Dec 20)
                <div className="flex flex-wrap items-center gap-3 rounded-2xl bg-soft px-4 py-3 text-sm">
                  <span>🎨 look from scene {lookPic.scene}</span>
                  <button type="button" className="ml-auto font-extrabold text-brand" onClick={() => setUiMode("editor")}>🎛️ Change in Editor mode</button>
                </div>
              )}
              {hasBookends && !(easyEdit && !easyMore) && <BookendCard part="opening" value={opening} set={setOpening} title={title} kind={kind} lang={lang} channel={brand.name} noDraw={Boolean(editBase)} seconds={cardSecs("opening")}
                scenePics={scenes.map((x, i) => ({ n: i + 1, key: x.pic !== null && x.pic !== undefined ? libKeys[pics[x.pic]] || null : x.pv?.key || null, url: x.pic !== null && x.pic !== undefined ? pics[x.pic] : x.pv?.url || null })).filter((x) => x.url)}
                onRedraw={pv?.id && opening.fromPv ? () => redrawItem("open") : null} />}
              {scenes.map((s, i) => ((easyEdit ? easyOpen !== i : s.shut) && !s.fixOpen && !s.pfBusy && simFix?.i !== i ? ( // ✏️ Easy edit: one short line per scene
                <button key={i} type="button" id={`scene-${i + 1}`} onClick={() => { if (easyEdit) setEasyOpen(i); else setScene(i, { shut: false }); setTimeout(() => document.getElementById(`scene-${i + 1}`)?.scrollIntoView({ behavior: "smooth", block: "nearest" }), 60); }}
                  className={`card flex w-full items-center gap-3 p-3 text-left hover:border-brand ${editedSet.has(s) || (!easyEdit && s.shut) ? "border-2 border-good" : ""}`}>
                  <span className="relative block aspect-video w-28 shrink-0 overflow-hidden rounded-xl bg-soft md:w-36">
                    {(s.pic !== null && s.pic !== undefined ? pics[s.pic] : s.pv?.url) ? <img src={s.pic !== null && s.pic !== undefined ? pics[s.pic] : s.pv?.url} alt="" loading="lazy" className="h-full w-full object-cover" /> : <span className="flex h-full items-center justify-center text-xs text-muted">No picture</span>}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="flex flex-wrap items-center gap-x-2 text-sm font-extrabold">Scene {i + 1}
                      {editedSet.has(s) ? <span className="text-good">✅ changed, saved</span> : !easyEdit && s.shut ? <span className="text-good">✅ done</span> : null}
                      <span className="text-xs font-bold text-muted">{[s.footage?.shot ? "🛠️ 3D" : s.footage ? "🎞️ real clip" : s.motion ? "🎥 moving" : "", s.gfx ? "📊 graphic" : "", clockOf(s) ? `🕔 ${clockOf(s).time}` : ""].filter(Boolean).join(" · ")}</span></span>
                    <span className="mt-0.5 line-clamp-2 font-geez text-base">{s.text || "(no words yet)"}</span>
                  </span>
                  <span className="shrink-0 text-sm font-extrabold text-brand">✏️ <span className="hidden sm:inline">Change</span></span>
                </button>
              ) : (
                <div key={i} id={`scene-${i + 1}`} className={`grid gap-4 rounded-3xl ${lookPic?.scene === i + 1 ? "ring-4 ring-accent" : ""}`}>
                {easyEdit && easyOpen === i && <button type="button" className="btn-line justify-self-end py-1.5 text-sm" onClick={() => setEasyOpen(null)}>✓ Done with scene {i + 1}</button>}
                {simFix?.i === i && simPanel()}
                {i > 0 && kind === "news" && brand.use_sting !== false && !(s.newsNo && s.newsNo === scenes[i - 1].newsNo) && (
                  <p className="text-center text-sm font-bold text-muted">📺 short logo break · {STING_SECONDS} s</p>
                )}
                <div className="card grid gap-4 p-4 md:grid-cols-[220px_1fr_200px]">
                  <div>
                    <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-2xl bg-soft">
                      {s.pic === null && s.pv?.url && pvBusyFor(i) && !(pv?.approved === false && !(pv.samples || []).includes((pv.texts || []).indexOf(s.text))) && (
                        <span className="absolute inset-x-0 bottom-0 z-10 bg-black/70 py-1 text-center text-xs font-extrabold text-sun"><span className="inline-block animate-spin">⏳</span> New picture coming…</span>
                      )}
                      {(s.pfBusy || (s.pic === null && !s.pv?.url && s.wasPv?.url && pvBusyFor(i))) && <PictureLoading />}
                      {s.pic !== null ? <img src={pics[s.pic]} alt={`Scene ${i + 1}`} className="h-full w-full object-cover" />
                        : !s.pv?.url && s.wasPv?.url && pvBusyFor(i) ? <img src={s.wasPv?.url} alt="" className="h-full w-full object-cover" />
                        : s.pv?.url ? <img src={s.pv.url} alt={`Scene ${i + 1}`} className="h-full w-full object-cover" />
                        : pvBusyFor(i) ? (pv?.approved === false && !(pv.samples || []).includes((pv.texts || []).indexOf(s.text)) // ⏸️ Dec 21: not a sample = waits for the OK
                          ? <span className="p-2 text-center text-sm font-bold text-sun">⏳ Waiting for you — say ✅ Yes to the sample pictures above</span>
                          : <span className="p-2 text-center text-sm font-bold text-brand"><span className="inline-block animate-spin">⏳</span> Drawing…</span>)
                        : s.draw ? <span className="p-2 text-center text-sm font-bold text-brand">🎨 Our AI draws this picture</span>
                        : <span className="text-sm text-muted">No picture</span>}
                    </div>
                    {s.pv?.reused && s.pic === null && <p className="mt-2 text-xs font-bold text-good">💰 Same picture as scene {s.pv.reused}, the camera moves another way (no extra drawing)</p>}
                    {s.pic === null && s.pv?.key && pv?.id && !s.fixOpen && !realPic(s) && ( // 🔄 not right? say what's wrong, the AI draws just this one again
                      <button className="mt-2 text-sm font-extrabold text-brand disabled:opacity-40" disabled={pvBusyFor(i)}
                        onClick={() => setScene(i, { fixOpen: true })}>🔄 Fix the picture{s.pv.left !== undefined ? ` (${Math.max(0, s.pv.left)} left)` : ""}</button>
                    )}
                    {s.pic === null && s.pv?.key && pv?.id && s.fixOpen && (
                      <div className="mt-2 grid gap-2">
                        <input className="input py-2 text-sm font-geez" autoFocus maxLength={300} value={s.fixAsk || ""} onChange={(e) => setScene(i, { fixAsk: e.target.value })}
                          onKeyDown={(e) => e.key === "Enter" && (s.fixAsk || "").trim() && redrawScene(i, s.fixAsk.trim())}
                          placeholder="What's wrong? (any language) e.g. it should be dark" />
                        <div className="flex gap-2">
                          <button className="btn-line flex-1 px-2 py-1.5 text-sm" disabled={!(s.fixAsk || "").trim()} onClick={() => redrawScene(i, s.fixAsk.trim())}>🔄 Draw again</button>
                          <button className="px-2 text-sm font-bold text-muted" onClick={() => setScene(i, { fixOpen: false })}>✕</button>
                        </div>
                      </div>
                    )}
                    {pics.length > 0 && (
                      <button className="mt-2 text-sm font-extrabold text-brand" onClick={() => setScene(i, { pic: s.pic === null ? 0 : s.pic + 1 < pics.length ? s.pic + 1 : null })}>
                        🖼️ Change picture
                      </button>
                    )}
                    {plainReal(s) && <p className="mt-2 text-xs font-bold text-good">🙋 A real photo: our AI never changes it</p>}
                    {s.pic !== null && !s.fixOpen && !s.pfBusy && !isVoice && !realPic(s) && ( // 🔄 Dec 18: fix an uploaded / finished-video picture
                      <button className="mt-2 block text-sm font-extrabold text-brand" onClick={() => setScene(i, { fixOpen: true })}>🔄 Fix the picture</button>
                    )}
                    {s.pfBusy && <p className="mt-2 text-sm font-bold text-brand"><span className="inline-block animate-spin">⏳</span> Fixing it… (about 1 minute)</p>}
                    {s.pfErr && !s.pfBusy && <p className="mt-1 text-xs font-bold text-accent">⚠️ {s.pfErr}</p>}
                    {s.pic !== null && s.fixOpen && (
                      <div className="mt-2 grid gap-2">
                        <input className="input py-2 text-sm font-geez" autoFocus maxLength={300} value={s.fixAsk || ""} onChange={(e) => setScene(i, { fixAsk: e.target.value })}
                          onKeyDown={(e) => e.key === "Enter" && (s.fixAsk || "").trim() && fixOwnPicture(i, s.fixAsk.trim())}
                          placeholder="What's wrong? (any language) e.g. he must be deep in the pit" />
                        <div className="flex flex-wrap gap-2">
                          <button className="btn-line flex-1 px-2 py-1.5 text-sm" disabled={!(s.fixAsk || "").trim()} title="Small change: keeps the people and the picture, changes what you say"
                            onClick={() => fixOwnPicture(i, s.fixAsk.trim())}>🔄 Change this picture</button>
                          <button className="btn-line flex-1 px-2 py-1.5 text-sm" disabled={!(s.fixAsk || "").trim()} title="The picture is completely wrong: draw a new one from the story and your words"
                            onClick={() => fixOwnPicture(i, s.fixAsk.trim(), true)}>🆕 Draw new</button>
                          <button className="px-2 text-sm font-bold text-muted" onClick={() => setScene(i, { fixOpen: false })}>✕</button>
                        </div>
                        <p className="text-xs text-muted">{owner ? "👑 our cost about $0.05 each (free for customers)" : "Free"} · 🔄 small changes · 🆕 when the picture is completely wrong</p>
                      </div>
                    )}
                    {(s.pic !== null || s.pv?.key) && !isVoice && (
                      <>
                        <button className={`mt-2 block rounded-full px-2 py-0.5 text-sm font-extrabold ${lookPic?.scene === i + 1 ? "bg-accent text-white" : "text-brand hover:underline"}`}
                          title="Every picture copies this one's colors, light and richness" disabled={s.lookBusy}
                          onClick={() => (lookPic?.scene === i + 1 ? setLookPic(null) : useAsLook(i))}>{s.lookBusy ? "⏳ saving…" : lookPic?.scene === i + 1 ? "⭐ The look for all ✓ — click to remove" : "⭐ Use as the look for all"}</button>
                        {s.lookErr && <p className="text-xs font-bold text-accent">{s.lookErr}</p>}
                      </>
                    )}
                    {(s.pic !== null && s.pic !== undefined ? pics[s.pic] : s.pv?.url) && ( // ✏️ Dec 25: Google, paste, upload or draw again
                      <button type="button" className="mt-2 block text-left text-sm font-extrabold text-brand" onClick={() => { setFixAt(true); setLookAt(i + 1); }}>✏️ Change: Google · paste · upload</button>
                    )}
                    <label className="mt-2 block cursor-pointer text-sm font-extrabold text-muted hover:text-brand"
                      onClick={(e) => { if (!signedIn()) { e.preventDefault(); openGate("upload"); } }}
                      title="Not right after the redraws? Use your own picture for this scene">📷 Upload my own picture
                      <input type="file" accept="image/*" className="hidden" onChange={(e) => { // 📷 Dec 18 (Fik)
                        const f = e.target.files[0]; e.target.value = "";
                        ownPicture(i, f);
                      }} /></label>
                  </div>
                  <div>
                    <p className="mb-1 text-sm font-extrabold text-muted">Scene {i + 1} · {s.text ? `about ${Math.round(Math.max(readSeconds(s.text, kind || "news", brand.speed || 1), 3))} s` : `${s.seconds} s`}</p>
                    {kind === "news" && !(i > 0 && s.newsNo && s.newsNo === scenes[i - 1].newsNo) && (
                      <label className="mb-1 block text-xs font-extrabold text-muted">📰 Headline on screen (top left, first 5 s) — change it or empty it</label>
                    )}
                    {kind === "news" && !(i > 0 && s.newsNo && s.newsNo === scenes[i - 1].newsNo) && (
                      <input className="input mb-2 py-2 text-sm font-bold" maxLength={70} value={s.headline || ""} onChange={(e) => setScene(i, { headline: e.target.value })}
                        placeholder="Headline on screen (optional), e.g. Weather" />
                    )}
                    <textarea className="input min-h-[90px] font-geez" value={s.text} onChange={(e) => setScene(i, { text: e.target.value })} placeholder="What the voice says (also the subtitles)" />
                    {!isVoice && kind !== "anim" && clipBox(s, i)}
                    {!isVoice && clockBox(s, i)}
                    <SceneAsk scene={s} lang={lang} kind={kind} subsOn={subs === "en" || subs === "both"} onChange={(patch) => setScene(i, patch)} />
                    {s.gfx && ( // 📊 Dec 19: this scene's screen graphic (made in the 📊 Screen graphics card)
                      <p className="mt-2 flex items-center gap-2 rounded-xl bg-soft px-3 py-2 text-sm">
                        <span>{GFX_KINDS.find((g) => g.id === s.gfx.type)?.icon} <b>{GFX_KINDS.find((g) => g.id === s.gfx.type)?.name}</b> · <span className="font-geez">{gfxSummary(s.gfx)}</span></span>
                        <button type="button" className="ml-auto font-bold text-muted hover:text-accent" onClick={() => setScene(i, { gfx: null, gfxAsk: "" })}>✕</button>
                      </p>
                    )}
                    {(DATE_KINDS.includes(kind) || POINT_KINDS.includes(kind)) && (editor || s.moreOpen) && !s.pointsOpen && !(s.points || []).length && !s.date && ( // 📝 Dec 18 (Fik): words that pop up on the screen
                      <button type="button" className="mr-4 mt-2 text-sm font-extrabold text-muted hover:text-brand" onClick={() => setScene(i, { pointsOpen: true })}>
                        {POINT_KINDS.includes(kind) && DATE_KINDS.includes(kind) ? "📝 Points & date on screen" : POINT_KINDS.includes(kind) ? "📝 Points on screen" : "📅 Date & place on screen"}</button>
                    )}
                    {(DATE_KINDS.includes(kind) || POINT_KINDS.includes(kind)) && (s.pointsOpen || (s.points || []).length > 0 || s.date) && (
                      <div className="mt-2 grid gap-2 rounded-2xl border-2 border-line p-3">
                        <p className="text-xs font-extrabold text-muted">{DATE_KINDS.includes(kind) ? "📅 Date & place at the top left" : ""}{DATE_KINDS.includes(kind) && POINT_KINDS.includes(kind) ? " · " : ""}{POINT_KINDS.includes(kind) ? "📝 up to 5 points that pop up one at a time at the side" : ""}</p>
                        {DATE_KINDS.includes(kind) && <input className="input py-2 text-sm font-geez" maxLength={40} value={s.date || ""} onChange={(e) => setScene(i, { date: e.target.value })} placeholder="📅 e.g. Jerusalem · about 587 BC (optional)" />}
                        {POINT_KINDS.includes(kind) && <textarea className="input min-h-[70px] text-sm font-geez" value={(s.points || []).join("\n")}
                          onChange={(e) => setScene(i, { points: e.target.value.split("\n").slice(0, 5) })} placeholder={"📝 One point per line (up to 5), e.g.\nBorn in Asmara\nStarted school at 7"} />}
                        <button type="button" className="w-fit text-xs font-bold text-muted" onClick={() => setScene(i, { pointsOpen: false, points: [], date: "" })}>✕ Remove from this scene</button>
                      </div>
                    )}
                    {(subs === "en" || subs === "both") && !s.subOpen && ( // 🧁 Dec 18: made from the story automatically — a small link to fix it
                      <button type="button" className="mt-2 text-sm font-extrabold text-muted hover:text-brand" onClick={() => setScene(i, { subOpen: true })}>🔤 Fix subtitle</button>
                    )}
                    {(subs === "en" || subs === "both") && s.subOpen && (
                      <input className="input mt-2 text-sm" autoFocus maxLength={600} value={s.sub || ""} onChange={(e) => setScene(i, { sub: e.target.value })}
                        placeholder="🔤 English subtitle — viewers read this on the video" />
                    )}
                    {s.pv?.key && s.pic === null && !s.showWords ? ( // 🎨 Dec 17: a picture is drawn — its English words stay tucked away (👑 owner only, Dec 18)
                      owner ? <button className="mt-2 text-sm font-extrabold text-muted hover:text-brand" onClick={() => setScene(i, { showWords: true })}>
                        👑 Picture words (advanced)
                      </button> : null
                    ) : (<>
                    {s.pic === null && s.pv?.key && <p className="mt-2 text-xs font-bold text-muted">🎨 Picture words — only for the AI drawing (viewers never see them). Change them, then 🔄 Draw again.</p>}
                    {s.pic === null && (
                      <input className="input mt-2 text-sm" maxLength={400} value={s.draw || ""} onChange={(e) => setScene(i, { draw: e.target.value })}
                        placeholder="🎨 No picture? Describe one in English and our AI draws it (e.g. a grandmother roasting coffee at home)" />
                    )}
                    {s.motion && (
                      <input className="input mt-2 text-sm" value={s.prompt} onChange={(e) => setScene(i, { prompt: e.target.value })}
                        placeholder={s.pic !== null || s.pv?.key ? "Optional: how it should move, in English (e.g. steam rises slowly)" : "Describe the scene in English (e.g. a camel walking at sunset)"} />
                    )}
                    </>)}
                    {s.motion && s.pic === null && !s.prompt.trim() && !(s.draw || "").trim() && <p className="mt-1 text-sm text-accent">AI motion needs a picture or a short description.</p>}
                  {!isVoice && (s.pickWhy || s.aiMove) && (() => { // 🤖 Dec 21 (Fik): our AI's pick for this scene, with its reason
                    const ai = recFlags?.[i] ? "🎥 AI video" : MOVE_LABELS[s.aiMove || "zoom_in"];
                    const mine = s.motion ? "🎥 AI video" : MOVE_LABELS[s.move || "zoom_in"];
                    return (
                      <p className="mt-2 rounded-xl bg-soft px-3 py-1.5 text-sm">🤖 <b>Our pick: {ai}</b>{s.pickWhy ? ` — ${s.pickWhy}` : ""}
                        {ai !== mine && <span className="text-muted"> · you chose {mine} <button type="button" className="font-extrabold text-brand underline"
                          onClick={() => setScene(i, { move: s.aiMove || s.move, motion: Boolean(recFlags?.[i]) })}>use ours</button></span>}</p>
                    );
                  })()}
                  </div>
                  {!editor && !s.moreOpen && ( // ⚡ Easy mode: one small summary instead of every button
                    <div className="flex flex-col gap-2 text-sm">
                      <p className="rounded-xl bg-soft px-3 py-2 font-bold">{s.footage?.shot ? "🛠️ 3D scene" : s.motion ? "🎥 AI video" : MOVE_LABELS[s.move || "zoom_in"] || "🎥 Camera move"}{s.moment ? " · ⚡ moment" : ""}</p>
                      <button type="button" className="btn-line py-2" onClick={() => setScene(i, { moreOpen: true })}>⚙️ More for this scene</button>
                    </div>
                  )}
                  <div className={`flex flex-col gap-2 ${!editor && !s.moreOpen ? "hidden" : ""}`}>
                    {!editor && <button type="button" className="text-right text-xs font-bold text-muted" onClick={() => setScene(i, { moreOpen: false })}>✕ less</button>}
                    <button className={`btn py-2 ${s.motion ? "bg-brand text-white" : "border-2 border-line"} ${realPic(s) ? "hidden" : ""}`} onClick={() => setScene(i, { motion: !s.motion })}>
                      🎥 AI motion {s.motion ? "on" : "off"}
                    </button>
                    {!s.motion && !isVoice && !s.footage?.shot && ( // 🎥 Dec 18: the camera move on the still picture (free)
                      <button className="btn border-2 border-line py-2 text-sm" title="How the camera moves over this picture (free, no AI video). Click to change."
                        onClick={() => setScene(i, { move: MOVE_ORDER[(MOVE_ORDER.indexOf(s.move || "zoom_in") + 1) % MOVE_ORDER.length] })}>
                        {MOVE_LABELS[s.move || "zoom_in"]}
                      </button>
                    )}
                    {s.motion && ( // 🌿 Dec 17: small, slow movement so the characters can't change while moving
                      <button className={`btn py-2 text-sm ${s.gentle ? "bg-good text-white" : "border-2 border-line"}`}
                        title="Small, slow movement (camera push-in, a little natural movement). Characters stay exactly as drawn."
                        onClick={() => setScene(i, { gentle: !s.gentle })}>🌿 Gentle {s.gentle ? "on" : "off"}</button>
                    )}
                    {hasBookends && brand.music && ( // ⚡ Dec 17: this scene gets its own "special moment" music
                      <button className={`btn py-2 ${s.moment ? "bg-sun text-ink" : "border-2 border-line"}`} title="Its own music for just this scene (from your ⚡ Special moments folder), then the mood music comes back"
                        onClick={() => setScene(i, { moment: !s.moment })}>
                        ⚡ Moment {s.moment ? "on" : "off"}
                      </button>
                    )}
                    <div className="flex gap-2">
                      <button className="btn-line flex-1 py-1.5 text-sm" onClick={() => moveScene(i, -1)} aria-label="Move up">↑</button>
                      <button className="btn-line flex-1 py-1.5 text-sm" onClick={() => moveScene(i, 1)} aria-label="Move down">↓</button>
                      <button className="btn-line flex-1 py-1.5 text-sm" onClick={() => { setEasyOpen(null); setScenes(scenes.filter((_, k) => k !== i)); }} aria-label="Delete scene">🗑</button>
                    </div>
                  </div>
                </div>
                <button type="button" className={`${easyEdit ? "btn-brand" : "btn-line"} justify-self-end py-2`} data-done={i + 1} onClick={() => { if (easyEdit) setEasyOpen(null); else setScene(i, { shut: true }); setTimeout(() => document.getElementById(`scene-${i + 1}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 60); }}>
                  ✓ Done with scene {i + 1}{editedSet.has(s) ? " · your change is saved" : ""}</button>
                </div>
              )))}
              {hasBookends && !(easyEdit && !easyMore) && <BookendCard part="closing" value={closing} set={setClosing} title={title} kind={kind} lang={lang} channel={brand.name} noDraw={Boolean(editBase)} seconds={cardSecs("closing")}
                scenePics={scenes.map((x, i) => ({ n: i + 1, key: x.pic !== null && x.pic !== undefined ? libKeys[pics[x.pic]] || null : x.pv?.key || null, url: x.pic !== null && x.pic !== undefined ? pics[x.pic] : x.pv?.url || null })).filter((x) => x.url)}
                onRedraw={pv?.id && closing.fromPv ? () => redrawItem("close") : null} />}
            </div>
            <button className="btn-line mt-4" onClick={() => { setEasyOpen(scenes.length); setScenes([...scenes, { text: "", pic: null, motion: false, prompt: "", seconds: 5 }]); }}>+ Add a scene</button>
            {brand.music === "auto" && tracks.length > 0 && (
              <div className="card mt-6 p-5">
                <p className="mb-1 text-lg font-extrabold">🎵 Music</p>
                <p className="mb-3 text-sm text-muted">
                  {kind === "movie" || kind === "docu" || kind === "anim"
                    ? "We read the story: the music changes when the mood changes (only for parts of 20 seconds or more). Press ▶ to listen, change any song."
                    : "We picked a song that fits. Press ▶ to listen, or change it."}
                </p>
                {mplan && mplan.n === scenes.length
                  ? <>
                      <div className="mb-3 flex flex-wrap items-center gap-2">
                        <span className="text-sm font-bold">🎵 How often may the music change?</span>
                        {[[3, "Calm · up to 3 songs"], [5, "More · up to 5 songs"], [0, "Follow every mood · + short action music"]].map(([n, label]) => (
                          <button key={n} type="button" className={`rounded-full border-2 px-3 py-1 text-sm font-bold ${(mplan.songs ?? 3) === n ? "border-brand bg-brand text-white" : "border-line"}`}
                            onClick={() => { setBrandState({ ...brand, music_songs: n }); setTimeout(() => loadMusicPlan(String(Date.now())), 0); }}>{label}</button>
                        ))}
                      </div>
                      <MusicParts tracks={tracks} plan={mplan} hasEnds={hasEnds} onChange={(p) => setMplan({ ...p, n: mplan.n })}
                        onAgain={() => loadMusicPlan(String(Date.now()))} />
                      {mbusy && <p className="mt-2 text-sm font-bold text-brand"><span className="inline-block animate-spin">⏳</span> Picking the songs…</p>}
                    </>
                  : <p className="text-sm text-muted">Choosing the music…</p>}
              </div>
            )}
            <p className="mt-4 text-sm text-muted">
              🎥 = real AI video (it costs more). Other scenes show the picture with a slow zoom. The voice length decides how long each scene lasts.
            </p>
          </section>
        )}

        {/* 4. Pictures */}
        {!chatOn && screen === 1 && !isVoice && (
          <Fold title="🖼️ Add your own pictures (optional)" note={pics.length ? `${pics.length} added` : "no photos? our AI draws them"}>
          <section>
            <h1 className="mb-2 text-4xl font-bold">Your pictures</h1>
            <p className="mb-6 text-lg text-muted">
              Add your own photos — every scene starts from a picture, then our AI makes it move. About {splitScenes(text).length} fit your text.
            </p>
            <label
              className="card flex cursor-pointer flex-col items-center justify-center border-dashed p-10 text-center hover:border-brand"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => { e.preventDefault(); addPics(e.dataTransfer.files); }}
            >
              <span className="mb-2 text-4xl">🖼️</span>
              <span className="text-lg font-extrabold">Drop photos here, or click to choose</span>
              <span className="text-sm text-muted">JPG or PNG · up to 40</span>
              <input type="file" accept="image/*" multiple className="hidden" onChange={(e) => { addPics([...e.target.files]); e.target.value = ""; }} />
            </label>
            <button className="btn-line mt-4" onClick={openLib}>📚 Pick from the HehuLab picture library</button>
            {lib && (
              <div className="card mt-4 p-5">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-xl font-bold">📚 HehuLab picture library</h2>
                  <button className="text-muted" onClick={() => setLib(null)} aria-label="Close">✕</button>
                </div>
                {lib.error ? <p className="font-bold text-accent">⚠️ {lib.error}</p> : !lib.items ? <p className="text-muted">Loading…</p> : (
                  <>
                    <div className="mb-3 flex flex-wrap gap-2">
                      <button className={`chip ${!lib.group ? "border-brand text-brand" : ""}`} onClick={() => setLib({ ...lib, group: "" })}>All</button>
                      {LIBRARY_GROUPS.filter((g) => lib.items.some((it) => it.group === g.id)).map((g) => (
                        <button key={g.id} className={`chip ${lib.group === g.id ? "border-brand text-brand" : ""}`} onClick={() => setLib({ ...lib, group: g.id })}>{g.icon} {g.name}</button>
                      ))}
                    </div>
                    {lib.items.length === 0 && <p className="text-muted">The library is empty for now.</p>}
                    <div className="grid max-h-96 grid-cols-3 gap-3 overflow-y-auto md:grid-cols-5">
                      {lib.items.filter((it) => !lib.group || it.group === lib.group).map((it) => {
                        const on = pics.includes(it.url);
                        return (
                          <button key={it.id} title={it.caption || ""} onClick={() => pickLib(it)}
                            className={`relative overflow-hidden rounded-2xl border-4 text-left ${on ? "border-brand" : "border-transparent"}`}>
                            <img src={it.url} alt={it.caption || ""} className="aspect-video w-full object-cover" />
                            {on && <span className="absolute right-1 top-1 rounded-full bg-brand px-2 text-white">✓</span>}
                            {it.caption && <span className="block truncate px-1 text-xs text-muted">{it.caption}</span>}
                          </button>
                        );
                      })}
                    </div>
                  </>
                )}
              </div>
            )}
            {pics.length > 0 && (
              <div className="mt-6 grid grid-cols-3 gap-3 md:grid-cols-6">
                {pics.map((p, i) => (
                  <div key={i} className="group relative overflow-hidden rounded-2xl border-2 border-line">
                    <img src={p} alt={`Picture ${i + 1}`} className="aspect-video w-full object-cover" />
                    <button className="absolute right-1 top-1 rounded-full bg-black/60 px-2 text-white" onClick={() => setPics(pics.filter((_, k) => k !== i))} aria-label="Remove">✕</button>
                  </div>
                ))}
              </div>
            )}
            <p className="mt-6 text-sm text-muted">
              No photos? You can still go on: scenes without a picture show the words on a calm background, or you describe a scene in the next step and our AI makes it.
              AI-made pictures that know our culture are coming soon.
            </p>
          </section>
            {pics.length > 0 && <button className="btn-brand mt-4" onClick={() => buildPlan()}>🔁 Use my pictures in the scenes</button>}
          </Fold>
        )}

        {/* 3. Your look */}
        {!chatOn && screen === 1 && (
          <Fold open={isVoice} title={isVoice ? "🎙️ Pick a voice" : (kind === "news" ? "🎨 Your look — voice, speed, music, logo, presenter" : "🎨 Your look — voice, speed, music, logo")} note={isVoice ? "" : savedBrand ? "we kept your look from last time" : "good defaults are already chosen — change anything"}>
          <section>
            <h1 className="mb-2 text-4xl font-bold">{isVoice ? "Pick a voice" : "Your look"}</h1>
            <p className="mb-6 text-lg text-muted">
              {isVoice ? "AI voices made for HehuLab — the style follows your video. Tap ▶ to listen." : savedBrand ? "We kept your look from last time. Change anything, or press Next." : "Set this once — next time we remember it."}
            </p>
            {!isVoice && !editBase && usualOf(kind, lang) && ( // ⚡ Dec 24
              <button type="button" className="btn-line mb-4 py-2 text-left text-sm" onClick={() => applyUsual(usualOf(kind, lang))}>⚡ Use my usual settings <span className="font-semibold text-muted">({usualWords(usualOf(kind, lang))})</span></button>
            )}
            <div className={`grid gap-6 ${isVoice ? "" : "lg:grid-cols-2"}`}>
              {!isVoice && (
                <div className="card p-6">
                  <p className="mb-3 font-extrabold">Logo and name</p>
                  <div className="flex items-center gap-4">
                    <div className="flex h-24 w-40 items-center justify-center overflow-hidden rounded-2xl border-2 border-dashed border-line bg-soft">
                      {brand.logo ? <img src={brand.logo} alt="Your logo" className="max-h-full max-w-full object-contain" onError={logoBroke} /> : <span className="text-sm text-muted">No logo yet</span>}
                    </div>
                    <label className="btn-line cursor-pointer py-2">
                      ⬆️ {brand.logo ? "Change logo" : "Upload logo"}
                      <input type="file" accept="image/*" className="hidden"
                        onChange={async (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) { const url = await fileToDataUrl(f); setBrandState((b) => ({ ...b, logo: url })); keepLogo(url); } }} />
                    </label>
                  </div>
                  {brand.logo && (
                    <label className="mt-3 flex items-center gap-2 text-sm font-bold">
                      <input type="checkbox" checked={noLogo} onChange={(e) => setNoLogo(e.target.checked)} />
                      🚫 No logo on this video <span className="font-semibold text-muted">(your logo stays saved for next time)</span>
                    </label>
                  )}
                  <input className="input mt-4" placeholder="Channel or shop name" value={brand.name} onChange={(e) => setBrandState({ ...brand, name: e.target.value })} />
                  <div className="mt-5 grid gap-3 border-t-2 border-line pt-4">
                    <p className="font-extrabold">🎬 Intro and outro <span className="text-sm font-semibold text-muted">(your logo big + these words, every video)</span></p>
                    <label className="flex items-center gap-2 text-sm font-bold">
                      <input type="checkbox" checked={brand.use_intro} onChange={(e) => setBrandState({ ...brand, use_intro: e.target.checked })} />
                      Start every video with my intro
                    </label>
                    {brand.use_intro && (
                      <textarea className="input" rows={2} maxLength={400} placeholder={kind === "news" ? "e.g. Hello! Welcome to Fikre News." : kind === "movie" || kind === "anim" ? "e.g. A cartoon from Fikre Films." : kind === "ad" ? "e.g. Mesob Store — groceries delivered." : "e.g. Hello! Welcome."}
                        value={brand.intro} onChange={(e) => setBrandState({ ...brand, intro: e.target.value })} />
                    )}
                    <label className="flex items-center gap-2 text-sm font-bold">
                      <input type="checkbox" checked={brand.use_outro} onChange={(e) => setBrandState({ ...brand, use_outro: e.target.checked })} />
                      End every video with my outro
                    </label>
                    {brand.use_outro && (
                      <textarea className="input" rows={2} maxLength={400} placeholder={kind === "news" ? "e.g. Subscribe for tomorrow's news." : kind === "movie" ? "e.g. Subscribe for more stories." : "e.g. Thank you for watching."}
                        value={brand.outro} onChange={(e) => setBrandState({ ...brand, outro: e.target.value })} />
                    )}
                  </div>
                  <EndClips intro={ownIntro} outro={ownOutro} saved={{ intro: savedClip("intro"), outro: savedClip("outro") }} setIntro={(v) => { if (v) keptClips.current.intro = v; else keptClips.current.intro = savedClip("intro"); setOwnIntro(v); if (v) saveLookNow({ own_intro: v }); }} setOutro={(v) => { if (v) keptClips.current.outro = v; else keptClips.current.outro = savedClip("outro"); setOwnOutroOn(v); if (v) saveLookNow({ own_outro: v }); }} bell={ytSub} setBell={setYtSub} channel={brand.name.trim()} />
                  {presenters.length > 0 && kind === "news" && (
                    <div className="mt-5 grid gap-3 border-t-2 border-line pt-4">
                      <p className="font-extrabold">🎤 AI presenter <span className="text-sm font-semibold text-muted">(she says your intro and outro, her lips move with the voice)</span></p>
                      <div className="grid grid-cols-3 gap-2 md:grid-cols-6">
                        <button onClick={() => setBrandState({ ...brand, presenter: "" })}
                          className={`flex aspect-[4/5] flex-col items-center justify-center rounded-2xl border-4 text-sm font-bold ${!brand.presenter ? "border-brand" : "border-line"}`}>
                          <span className="text-2xl">🚫</span>No presenter
                        </button>
                        {presenters.map((pr) => (
                          <button key={pr.id} onClick={() => setBrandState({ ...brand, presenter: pr.id, use_intro: true })}
                            className={`overflow-hidden rounded-2xl border-4 text-left ${brand.presenter === pr.id ? "border-brand" : "border-transparent"}`}>
                            <img src={pr.url} alt={pr.name} className="aspect-[4/5] w-full object-cover" />
                            <span className="block truncate px-2 py-1 text-sm font-extrabold">{pr.name}</span>
                          </button>
                        ))}
                      </div>
                      {brand.presenter && (
                        <div className="grid gap-1 text-sm font-bold">
                          <label className="flex items-center gap-2">
                            <input type="radio" name="pmode" checked={brand.presenter_mode !== "corner"} onChange={() => setBrandState({ ...brand, presenter_mode: "ends" })} />
                            Intro and outro <span className="font-semibold text-muted">(included)</span>
                          </label>
                          <label className="flex items-center gap-2">
                            <input type="radio" name="pmode" checked={brand.presenter_mode === "corner"} onChange={() => setBrandState({ ...brand, presenter_mode: "corner" })} />
                            Intro, outro + a small box in the corner while the stories play <span className="font-semibold text-muted">(+{money(cornerPrice(kind))} a minute)</span>
                          </label>
                          {!brand.intro.trim() && <p className="text-xs font-bold text-accent">✍️ Type your intro words above, so she has something to say.</p>}
                          <p className="text-xs font-semibold text-muted">Our presenters are made by AI — they are not real people. Every video is marked “Made with AI”.</p>
                        </div>
                      )}
                    </div>
                  )}
                  {tracks.length > 0 && (
                    <div className="mt-5 grid gap-3 border-t-2 border-line pt-4">
                      <p className="font-extrabold">🎵 Background music <span className="text-sm font-semibold text-muted">(quiet under the voice · free to use)</span></p>
                      <div className="grid gap-2 md:grid-cols-3">
                        {[["auto", "🤖 Automatic", kind === "movie" || kind === "docu" || kind === "anim" ? "changes with the mood of the story" : "we pick a song that fits"],
                          ["", "🚫 No music", "only the voice"], ["one", "🎵 One song", "the same song all the way"],
                          ["ai", "🎼 New music with AI", "pick a style, describe it — made just for your video"]].map(([id, name, note]) => {
                          const on = id === "one" ? brand.music && brand.music !== "auto" && brand.music !== "ai" : brand.music === id;
                          return (
                            <button key={id} onClick={() => setBrandState({ ...brand, music: id === "one" ? (on ? brand.music : tracks[0].id) : id })}
                              className={`rounded-xl border-4 px-3 py-2 text-left ${on ? "border-brand" : "border-line"}`}>
                              <span className="block font-bold">{name}</span><span className="text-xs text-muted">{note}</span>
                            </button>
                          );
                        })}
                      </div>
                      {brand.music === "ai" && (
                        <div className="rounded-xl border-2 border-line p-3">
                          <p className="mb-2 text-sm font-bold">🎼 Music style</p>
                          <div className="mb-3 flex flex-wrap gap-2">
                            {AI_GENRES.map(([id, name]) => (
                              <button key={id} type="button" onClick={() => setBrandState({ ...brand, ai_genre: id })}
                                className={`rounded-full border-2 px-3 py-1 text-sm font-bold ${(brand.ai_genre || "calm") === id ? "border-brand bg-soft" : "border-line"}`}>{name}</button>
                            ))}
                          </div>
                          <input className="input" maxLength={200} value={brand.ai_idea || ""} onChange={(e) => setBrandState({ ...brand, ai_idea: e.target.value })}
                            placeholder="Optional — leave empty and our AI reads your story and picks the feeling" />
                          <label className="mt-3 flex items-center gap-2 text-sm font-bold">
                            <input type="checkbox" checked={Boolean(brand.ai_season_on)} onChange={(e) => setBrandState({ ...brand, ai_season_on: e.target.checked })} />
                            📺 One theme song for the whole season (every episode uses the same song)
                          </label>
                          {brand.ai_season_on && (
                            <input className="input mt-2" maxLength={60} value={brand.ai_season || ""} onChange={(e) => setBrandState({ ...brand, ai_season: e.target.value })}
                              placeholder="Season name, e.g. The Prophets · season 1 (same name = same song)" />
                          )}
                          <p className="mt-2 text-xs text-muted">Made by our own AI on our computer, only for your video — no copyright problems. It also plays under your intro and outro. Instrumental (no singing).</p>
                        </div>
                      )}
                      {brand.music && brand.music !== "auto" && brand.music !== "ai" && (
                        <div className="flex items-center gap-2">
                          <PlayButton url={tracks.find((t) => t.id === brand.music)?.url} />
                          <TrackSelect tracks={tracks} value={brand.music} onChange={(t) => t && setBrandState({ ...brand, music: t.id })} />
                        </div>
                      )}
                      {brand.music && brand.music !== "ai" && hasEnds && ( // 🎬🏁 Dec 23 (Fik): pick the opening and ending songs yourself
                        <div className="grid gap-2 md:grid-cols-2">
                          {[["pick_intro", "🎬 Opening song"], ["pick_outro", "🏁 Ending song"]].map(([k, name]) => (
                            <div key={k} className="rounded-xl border-2 border-line p-2">
                              <p className="mb-1 text-sm font-bold">{name}</p>
                              <div className="flex items-center gap-2">
                                {brand[k] && <PlayButton url={tracks.find((t) => t.id === brand[k])?.url} />}
                                <select className="input py-1.5" value={brand[k] || ""} onChange={(e) => setBrandState({ ...brand, [k]: e.target.value })}>
                                  <option value="">🤖 Our AI picks it</option>
                                  {tracks.filter((t) => kind === "news" || !String(t.folders?.[0] || "").startsWith("news")).map((t) => <option key={t.id} value={t.id}>{t.title}</option>)}
                                </select>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                      {brand.music && ["docu", "movie", "series", "anim"].includes(kind) && ( // 🎵 Dec 24 (Fik: "like movies and documentaries do")
                        <label className="flex items-center gap-2 text-sm font-bold">
                          <input type="checkbox" checked={musicBreaths} onChange={(e) => setMusicBreaths(e.target.checked)} />
                          🎵 Music pauses — the voice stops and the music comes up: 4 s after the title, 2–3 s between parts
                        </label>
                      )}
                      {brand.music && (
                        <div className="flex gap-4 text-sm font-bold">
                          <label className="flex items-center gap-2"><input type="radio" name="mvol" checked={brand.music_volume !== "medium"} onChange={() => setBrandState({ ...brand, music_volume: "low" })} /> Soft</label>
                          <label className="flex items-center gap-2"><input type="radio" name="mvol" checked={brand.music_volume === "medium"} onChange={() => setBrandState({ ...brand, music_volume: "medium" })} /> A bit louder</label>
                        </div>
                      )}
                    </div>
                  )}
                  {kind === "news" && (
                    <label className="mt-4 flex items-start gap-2 text-sm font-bold">
                      <input type="checkbox" className="mt-1" checked={brand.use_sting !== false} onChange={(e) => setBrandState({ ...brand, use_sting: e.target.checked })} />
                      <span>📺 Short break between news stories <span className="font-semibold text-muted">(1.5 s: your logo, a swoosh, no voice — like TV news)</span></span>
                    </label>
                  )}
                  {kind === "news" && ( // 🤖 Dec 25
                    <label className="mt-4 flex items-start gap-2 text-sm font-bold">
                      <input type="checkbox" className="mt-1" checked={aiMark} onChange={(e) => setAiMark(e.target.checked)} />
                      <span>🤖 “AI illustration” on AI pictures <span className="font-semibold text-muted">(small, bottom right; your own photos never get it)</span></span>
                    </label>
                  )}
                  <label className="mt-4 flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={brand.save} onChange={(e) => setBrandState({ ...brand, save: e.target.checked })} />
                    Remember my look (logo, name, intro, outro, voice) for next time
                  </label>
                </div>
              )}
              <div className="card p-6">
                <p className="mb-3 font-extrabold">Voice</p>
                <div className="grid gap-3">
                  {[...voicesNow.filter((v) => !isOldVoice(v.id) || (owner && !v.public && !v.retired)), ...editVoice].map((v) => (
                    <label key={v.id} className={`flex cursor-pointer items-center gap-3 rounded-2xl border-2 p-4 ${brand.voice === v.id ? "border-brand bg-soft" : "border-line"}`}>
                      <input type="radio" name="voice" checked={brand.voice === v.id} onChange={() => setBrandState({ ...brand, voice: v.id })} />
                      <VoicePlay voice={v} lang={lang} kind={kind} refresh={loadVoices} big />
                      <span><b>{v.sex === "m" ? "👨" : v.sex === "f" ? "👩" : "🎙️"} {v.name}</b>{v.public === false && <span className="ml-2 rounded-full bg-sun px-2 py-0.5 text-xs font-extrabold text-ink">🧪 only you see this</span>}<br /><span className="text-sm text-muted">{v.note}</span></span>
                    </label>
                  ))}
                </div>
                <p className="mt-3 text-xs text-muted">AI voices blended from many speakers — they don't sound like any real person.</p>
                <p className="mb-2 mt-5 font-extrabold">🎚️ Voice speed</p>
                <div className="grid grid-cols-4 gap-2">
                  {SPEEDS.map((o) => (
                    <button key={o.v} type="button" onClick={() => setBrandState({ ...brand, speed: o.v })}
                      className={`rounded-2xl border-2 px-2 py-3 text-center ${(brand.speed || 1) === o.v ? "border-brand bg-soft" : "border-line"}`}>
                      <b className="block">{o.label}</b><span className="text-xs text-muted">{o.note}</span>
                    </button>
                  ))}
                </div>
                <p className="mt-2 text-xs text-muted">Faster makes the video a little shorter (and cheaper). Every voice pauses after each sentence and takes a short breath at commas.</p>
              </div>
            </div>
          </section>
          </Fold>
        )}

        {/* 6. Make it */}
        {screen === 2 && step === 5 && (
          <section className="grid gap-8 lg:grid-cols-[1fr_340px]">
            <div>
              <h1 className="mb-2 text-4xl font-bold">Make it</h1>
              <p className="mb-6 text-lg text-muted">Check the price, pick when you need it, and press Make.</p>
              {!job && !isVoice && ( // 🎞️ Dec 23 (Fik, RSF: it was made as a Story by mistake): the kind, language and voice in big letters
                <div className="mb-4 flex flex-wrap items-center gap-3 rounded-2xl border-2 border-brand bg-soft p-4">
                  <p className="font-geez text-2xl font-extrabold">{PRICES[kind]?.label || "Video"} · {LANGS.find((x) => x.id === lang)?.name} · 🎙️ {voiceName(brand.voice)}</p>
                  {!editBase && (
                    <select value={kind || "movie"} onChange={(e) => setKind(e.target.value)} className="ml-auto rounded-full border border-line bg-transparent px-3 py-1 text-sm font-bold">
                      {["movie", "docu", "news", "ad", "anim"].map((k) => <option key={k} value={k}>Change kind: {PRICES[k]?.label}</option>)}
                    </select>
                  )}
                  {(noPicture > 0 || pvWorking) && <p className="w-full text-sm font-extrabold text-accent">{pvWorking ? "⏳ Your pictures are still being drawn — Make works when every picture is ready." : `🖼️ ${noPicture} scene(s) have no picture yet — go back and draw them first.`}</p>}
                </div>
              )}
              {!job && (
                <div className="card p-6">
                  <p className="mb-3 font-extrabold">When do you need it?</p>
                  {[["standard", "📦 Standard", `Ready in about ${quote({ ...jobForQuote, delivery: "standard" }).readyMinutes} minutes — we email you`],
                    // 🚀 Dec 17 (Fik): Fast is switched OFF until AWS allows more GPUs (it promised 4× sooner on the same one GPU).
                    // FAST_READY = true turns it back on once Fast really uses 2 GPUs and Fastest 4.
                    ["fast", `🚀 Fast (+${Math.round(FAST_EXTRA * 100)}%)`, FAST_READY ? `Ready in about ${quote({ ...jobForQuote, delivery: "fast" }).readyMinutes} minutes · first in line, its own studio machine` : "Coming soon — we're adding more GPUs so it's really faster"],
                    ...(slowSaves > 0 ? [["nohurry", `🐢 No hurry (saves ${money(slowSaves)})`, `Best price for long movies and seasons · about ${Math.max(1, Math.round(quote({ ...jobForQuote, delivery: "nohurry" }).readyMinutes / 30) / 2)} hour(s) of work, after the videos before it · we email you`]] : [])].map(([id, name, note]) => (
                    <label key={id} className={`mb-2 flex items-center gap-3 rounded-2xl border-2 p-4 ${delivery === id ? "border-brand bg-soft" : "border-line"} ${isVoice && id === "fast" ? "hidden" : ""} ${id === "fast" && !FAST_READY ? "cursor-not-allowed opacity-50" : "cursor-pointer"}`}>
                      <input type="radio" name="delivery" checked={delivery === id} disabled={id === "fast" && !FAST_READY} onChange={() => setDelivery(id)} />
                      <span><b>{name}</b><br /><span className="text-sm text-muted">{note}</span></span>
                    </label>
                  ))}
                  {!isVoice && (
                    <>
                      <p className="mb-3 mt-5 font-extrabold">Picture quality</p>
                      {[["hd", "HD", "Sharp on phones and laptops · smaller file"],
                        ["4k", `📺 4K (+${money(uhdPrice(kind, q.seconds / 60, delivery === "fast"))})`, "Sharpened by AI (never more than 40 minutes of waiting) · YouTube shows it in its best quality · about 4× bigger file"]].map(([id, name, note]) => (
                        <label key={id} className={`mb-2 flex cursor-pointer items-center gap-3 rounded-2xl border-2 p-4 ${quality === id ? "border-brand bg-soft" : "border-line"}`}>
                          <input type="radio" name="quality" checked={quality === id} onChange={() => setQuality(id)} />
                          <span><b>{name}</b><br /><span className="text-sm text-muted">{note}</span></span>
                        </label>
                      ))}
                      {!editBase && <p className="mb-2 text-sm font-semibold text-muted">💡 Tip: make it in <b>HD first</b> (a quick draft, ready much sooner). Watch it, fix any scene — then press <b>📺 Make the final 4K</b> on the video page. Only the 4K part is paid then.</p>}
                      <label className={`mt-3 flex cursor-pointer items-start gap-3 rounded-2xl border-2 p-4 ${uprightCopy ? "border-brand bg-soft" : "border-line"}`}>
                        <input type="checkbox" className="mt-1" checked={uprightCopy} onChange={(e) => setUprightCopy(e.target.checked)} />
                        <span><b>📱 Also give me a TikTok / Facebook copy</b> <span className="text-good">free</span><br /><span className="text-sm text-muted">The whole video in an upright frame — nothing is cut off. (The 30-second Short always comes too.)</span></span>
                      </label>
                      <label className={`mt-3 flex cursor-pointer items-start gap-3 rounded-2xl border-2 p-4 ${ytCopy ? "border-brand bg-soft" : "border-line"}`}>
                        <input type="checkbox" className="mt-1" checked={ytCopy} onChange={(e) => setYtCopy(e.target.checked)} />
                        <span><b>📺 Also give me a YouTube copy</b> <span className="text-sm font-semibold text-muted">(optional{quality === "4k" ? ` · +${money(ytUhdPrice(kind))} in 4K` : " · free in HD"})</span><br />
                          <span className="text-sm text-muted">The same video without subtitles in the picture, plus subtitle files (.srt) to upload on YouTube — so viewers don't see them twice and can switch them on or off.</span></span>
                      </label>
                    </>
                  )}
                  {!isVoice && ( // ⭐ Dec 19: save these choices for next time (Quick start on the idea screen)
                    <button type="button" className="mt-3 text-sm font-extrabold text-brand" onClick={() => {
                      const name = `⭐ My ${PRICES[kind]?.label || "video"} ${myPresets.filter((x) => x.kind === kind).length + 1}`;
                      const list = [...myPresets, { name, kind, look: lookNow, subs, quality, gfx: gfxLook }].slice(-12);
                      setMyPresets(list); setPresetOn(name);
                      try { localStorage.setItem("hehu-my-presets", JSON.stringify(list)); } catch (e) { /* fine */ }
                    }}>⭐ Save these choices as my quick start</button>
                  )}
                  {!isVoice && tooLong(q) && <p className="mt-4 rounded-2xl border-2 border-accent bg-accent/10 p-4 text-sm font-bold text-accent">⏳ {tooLong(q)}</p>}
                  <button className="btn-brand mt-4 w-full text-lg" disabled={!isVoice && Boolean(tooLong(q))} onClick={make}>
                    ✨ Make my {isVoice ? "voice" : "video"} · {owner ? "👑 free for you" : creditUsed ? (toPay ? `pay ${money(toPay)}` : "paid with your credit") : money(q.price)}
                  </button>
                  {owner && <p className="mt-3 rounded-2xl bg-soft p-3 text-sm font-bold">👑 You pay $0. The numbers are in “Your order”, and the video page shows the real cost when it is done.</p>}
                  {!owner && q.discountPct > 0 && q.discountPct !== account?.plan_off && <p className="mt-3 text-sm font-bold text-good">🎁 Your discount: {q.discountPct}% off ({money(q.listPrice)} → {money(q.price)})</p>}
                  {!owner && account?.promo && (
                    <p className="mt-3 text-sm font-bold text-good">🎁 Promo {account.promo.code}: {account.promo.text}{account.promo.until ? ` · until ${new Date(account.promo.until).toLocaleDateString()}` : ""} ({money(q.listPrice)} → {money(q.price)})</p>
                  )}
                  {!owner && hasUser && !account?.promo && (
                    <details className="mt-3 text-sm">
                      <summary className="cursor-pointer font-bold text-brand">🎁 Have a promo code?</summary>
                      <div className="mt-2 flex gap-2">
                        <input className="input py-2 uppercase" placeholder="CODE" value={promoCode} onChange={(e) => setPromoCode(e.target.value.toUpperCase())} />
                        <button className="btn-line py-2" onClick={usePromo} disabled={promoCode.trim().length < 3}>Use it</button>
                      </div>
                      {promoMsg && <p className="mt-2 font-bold">{promoMsg}</p>}
                    </details>
                  )}
                  {server.checked && !server.api && (
                    <p className="mt-3 text-sm text-muted">The Studio server is not connected on this site yet. Meanwhile, try the <Link href="/studio/try/" className="font-extrabold text-brand">free preview</Link> made in your browser.</p>
                  )}
                  {server.checked && server.api && !loggedIn && (
                    <p className="mt-3 rounded-2xl bg-soft p-3 text-sm font-bold">
                      👤 <Link href="/studio/login/" className="text-brand">Log in</Link> or <Link href="/studio/signup/" className="text-brand">make a free account</Link> to make it. Your text stays here.
                    </p>
                  )}
                  {account && !account.can_order && (
                    <p className="mt-3 rounded-2xl bg-soft p-3 text-sm font-bold">⏳ You are on the waiting list. We will email you when your account can make videos.</p>
                  )}
                  <p className="mt-3 text-xs text-muted">
                    {account?.payments === "test" ? "💳 Test payments: use the card 4242 4242 4242 4242 (no real money)."
                      : account?.payments === "live" ? `💳 Secure payment with Stripe. Sales tax may be added at checkout. Your card statement will say ${CARD_STATEMENT}. If a video fails, your money is not used.`
                      : "Beta: free for approved testers while payments are not switched on."}
                    {" "}<Link href="/studio/my/" className="font-bold text-brand">My videos →</Link>
                  </p>
                </div>
              )}
              {job && <MakingCard job={job} onRetry={() => setJob(null)} />}
              {error && <p className="mt-4 rounded-2xl bg-accent/10 p-4 font-bold text-accent">{error}</p>}
            </div>
            <aside className="card h-fit p-5">
              <p className="mb-3 font-extrabold">Your order</p>
              {!isVoice && ( // 📝 Dec 25: every video gets its title (Editor + edits too) — it is on the thumbnails and the Short
                <label className="mb-4 block text-sm font-bold">📝 Title <span className="font-semibold text-muted">— the big text on your thumbnails and your Short</span>
                  <input className={`input mt-1 font-geez ${title.trim() ? "" : "border-sun"}`} maxLength={110} placeholder="Write the title here" value={title} onChange={(e) => setTitle(e.target.value)} />
                  {(title.trim().length > 30 || thumbText) && <span className="mt-2 block">🖼️ Words on the thumbnail <span className="font-semibold text-muted">— 2 to 5 words are easy to read on a phone</span>
                    <input className="input mt-1 font-geez" maxLength={60} placeholder="Leave empty: our AI makes it short" value={thumbText} onChange={(e) => setThumbText(e.target.value)} /></span>}
                </label>
              )}
              <ul className="space-y-1 text-sm">
                <li>{PRICES[kind].icon} {PRICES[kind].label}{kind === "anim" ? (animType === "lesson" ? " · kids lesson" : " · cartoon story") : ""}{title ? ` · ${title}` : ""}</li>
                {!isVoice && <li>🎬 {scenes.length} scenes · {q.clips} with AI motion</li>}
                <li>⏱️ the film: about {minutesText(editBase ? q.seconds : filmSeconds(q, kind))} · ready in about {q.readyMinutes < 90 ? `${q.readyMinutes} minutes` : `${Math.round(q.readyMinutes / 6) / 10} hours`}</li>
                {editWork && <li>✏️ {editWorkWords}</li>}
                <li>🎙️ {voiceName(brand.voice)} · 🎚️ {SPEEDS.find((o) => o.v === (brand.speed || 1))?.label || "Normal"}
                  <span className="mt-1 flex flex-wrap gap-1">{/* 👩 Dec 21: change the voice right here — every kind, Easy and Editor, new or edit */}
                    {[...voicesNow.filter((v) => !isOldVoice(v.id)), ...editVoice].map((v) => (
                      <span key={v.id} className="mr-1 inline-flex items-center gap-1"><button type="button" onClick={() => setBrandState({ ...brand, voice: v.id })}
                        className={`rounded-full border-2 px-2 py-0.5 text-xs font-bold ${brand.voice === v.id ? "border-brand bg-brand text-white" : "border-line"}`}>{v.sex === "m" ? "👨 " : v.sex === "f" ? "👩 " : ""}{v.name}</button><VoicePlay voice={v} lang={lang} kind={kind} refresh={loadVoices} /></span>
                    ))}
                  </span>
                </li>
                {!isVoice && <li>{subs === "none" ? "🚫 No subtitles" : subs === "en" ? "🔤 English subtitles" : subs === "both" ? "🔤 Subtitles in both languages" : "🔤 Subtitles"}{brand.logo && !noLogo ? " · 🏷️ your logo" : " · 🚫 no logo"}</li>}
                {!isVoice && (ytSub || ownIntro || ownOutro) && <li>{[ytSub && "🔔 Subscribe graphic", ownIntro && "📼 your own intro", ownOutro && "📼 your own outro"].filter(Boolean).join(" · ")}</li>}
                {!isVoice && q.pictures > 0 && <li>🎨 {q.pictures} AI picture{q.pictures > 1 ? "s" : ""} × {money(picturePrice(kind))} = {money(q.picturesUsd)}</li>}
                {!isVoice && q.aiVideoScenes > 0 && <li>🎥 {q.aiVideoScenes} AI-video scene{q.aiVideoScenes > 1 ? "s" : ""} × {money(q.aiVideoUsd / q.aiVideoScenes)} = {money(q.aiVideoUsd)}</li>}
                {!isVoice && q.shots3d > 0 && <li>🛠️ 3D motion, {q.shots3d} scene{q.shots3d > 1 ? "s" : ""}{q.films3d < q.shots3d ? ` (${q.films3d} different 3D films, each paid once)` : ""}, about {Math.max(1, Math.round(shotsWork(q.shotsMin || 0) ? q.shotsMin / 4 : q.shotsMin || 0))} minutes to draw = {money(q.shots3dUsd)}</li>}
                {q.making > 0 && (isVoice || q.pictures > 0 || q.aiVideoScenes > 0 || q.shots3d > 0) && !q.minimumApplied && <li>🎙️ {isVoice ? "Reading the voice" : <>Voice, music and making the film{quality === "4k" ? " in 4K" : ""}{delivery === "fast" ? " (with 🚀 Fast)" : ""}</>} = {money(q.making)}</li>}
                {q.minimumApplied && <li>📦 The smallest order is {money(q.edit ? 1 : MINIMUM)}</li>}
              </ul>
              <p className="mt-4 border-t-2 border-line pt-3 font-display text-3xl font-bold">{owner ? <><span className="block font-body text-sm font-extrabold">👑 You pay</span>$0</> : <><span className="block font-body text-sm font-extrabold">Total</span>{money(q.price)}</>}</p>
              {!owner && creditUsed > 0 && <p className="mt-1 rounded-xl bg-good-soft p-2 text-sm font-bold text-good">⭐ Your credit − {money(creditUsed)}<br />You pay {money(toPay)}{toPay ? " by card" : ""}</p>}
              {!owner && account?.plan_off > 0 && q.discountPct === account.plan_off && <p className="mt-1 text-xs font-bold text-good">⭐ {account.plan_off}% off with your plan ({money(q.listPrice)} → {money(q.price)})</p>}
              {!owner && account && !account.plan_off && q.price >= 10 && <p className="mt-1 text-xs text-muted">⭐ With Studio Creator you get {PLAN_OFF}% off every video + {money(PLANS.creator.credit)} credit a month. <Link href="/account/" className="font-bold text-brand">See plans</Link></p>}
              {owner && ( // 👑 Dec 26 (Fik: "the price confusing", the same numbers stood here three times): once, one number a line
                <dl className="mt-2 grid grid-cols-[1fr_auto] gap-x-4 gap-y-1 rounded-xl bg-soft p-3 text-sm">
                  <dt>A customer pays</dt><dd className="text-right font-bold">{money(q.price)}</dd>
                  <dt className="text-muted">− our cost{q.oregon ? " (🏔️ Oregon)" : ""}</dt><dd className="text-right">{money(q.cost)}</dd>
                  <dt className="text-muted">− Stripe&apos;s card fee</dt><dd className="text-right">{money(cardFee(q.price))}</dd>
                  <dt className="font-extrabold">= your profit</dt><dd className="text-right font-extrabold">{signed(profitOf(q.price, q.cost))}</dd>
                </dl>)}
              {owner && <p className="mt-1 text-xs text-muted">Price = {PRICES[kind].times} × all our costs (GPU, pictures, text AI, Stripe's fee){q.minimumApplied ? ` · minimum ${money(q.edit ? 1 : MINIMUM)}` : ""}</p>}
              <p className="text-xs text-muted">{delivery === "fast" ? `🚀 with Fast (+${Math.round(FAST_EXTRA * 100)}%) · ` : delivery === "nohurry" ? "🐢 No hurry price · " : ""}Sales tax for your place, if any, is added at checkout.</p>
            </aside>
          </section>
        )}

        {/* 7. Publish */}
        {splitCount > 0 && !editBase && step === 4 && !pv && ( // ✂️ Dec 22: long scenes were cut (shown before any picture is drawn)
          <div className="mb-5 rounded-2xl border-2 border-line bg-soft px-5 py-3 text-sm">
            ✂️ <b>{splitCount} long scene{splitCount > 1 ? "s were" : " was"} cut in 2–3</b>, so every picture stays on screen a good time (each new scene gets its own picture, about {money(picturePrice(kind))} each).{" "}
            <button className="font-extrabold text-brand underline" onClick={() => { setNoSplit(true); buildPlan(true); }}>↺ Keep my long scenes</button>
          </div>
        )}
        {nextPart && !editBase && step >= 4 && ( // 📏 Dec 22 (Fik): longer than 40 minutes → Part 2 automatically
          <div className="mb-5 rounded-2xl border-2 border-sun bg-soft px-5 py-3">
            <p className="font-bold">📖 Your story is longer than 40 minutes, so it becomes parts.</p>
            <p className="text-sm">This video = <b>Part {partOf(title)}</b> (scenes 1–{nextPart.from - 1}, about 40 minutes). The rest (scenes {nextPart.from}–{nextPart.total}) is kept for <b>Part {partOf(title) + 1}</b>.
              {(job || step === 6) ? "" : " Make this part first — then press the button below."}</p>
            {(job || step === 6) && <button className="btn-brand mt-2" onClick={startNextPart}>▶ Start Part {partOf(title) + 1} now</button>}
          </div>
        )}
        {screen === 2 && step === 6 && (
          <section>
            <h1 className="mb-2 text-4xl font-bold">🎉 It's ready</h1>
            <p className="mb-6 text-lg text-muted">Watch it, then download it or send it to YouTube.</p>
            {result && (isVoice ? <audio controls src={result.url} className="w-full max-w-xl" /> : <video controls src={result.url} className="w-full max-w-3xl rounded-2xl" />)}
            <div className="mt-6 flex flex-wrap gap-3">
              {job?.downloads?.map((d) => (
                <a key={d.name} href={d.url} className="btn-brand" download>⬇️ Download {d.name}</a>
              ))}
              <button className="btn-line opacity-60" disabled title="Coming soon: connect your channel once with Google">▶️ Send to YouTube (soon)</button>
              <button className="btn-line" onClick={() => { setStep(4); setJob(null); }}>✏️ Change a scene</button>
              <button className="btn-line" onClick={() => { setJob(null); startNew(); }}>+ Make another</button>
            </div>
            {job?.message && job.message !== "Ready" && <p className="mt-4 text-sm text-muted">ℹ️ {job.message}</p>}
            <p className="mt-6 text-sm text-muted">Download links work for 2 hours. Every video is marked “Made with AI”.</p>
          </section>
        )}
      </main>

      {step !== 6 && !(step === 5 && job) && !chatOn && ( // 💬 the chat has its own Make button (the bar hid the message box)
        <PriceBar creditUsed={creditUsed}
          owner={owner}
          q={q}
          kind={kind}
          step={pos}
          onNext={!kind || screen === 2 || chatOn ? null : next}
          nextDisabled={!canNext}
          nextLabel={screen === 0 ? (isVoice ? "Pick the voice →" : editor ? "See the storyboard →" : "✨ Make my video for me →") : "Make it →"}
          onBack={(kind || step > 0) && step < 6 ? back : null}
        />
      )}
    </MyMusicContext.Provider>
  );
}
