"use client";

// 🛠️ Dec 28 (Fik: "3D motion… and a small tab to explain where to use 3D motion and where to use the short AI videos").
// SHOTS = our library of 3D scenes · ShotPicker = the choices of one scene (Easy chat + Editor) · ShotBox = a 3D scene that stands on a scene ·
// MotionHelp = the guide "AI video or 3D?". The film itself is made by Blender on our machine (worker/scene3d_scene.py), never by AI guessing.
import { useState } from "react";
import { clipPrice, money, shotCostUsd, shotPrice, uploadPicture } from "./studioApi";

export const SHOTS = [
  { id: "convoy", icon: "🚙", name: "Military column", note: "Pickups and motorcycles come to a border gate" },
  { id: "border", icon: "🚧", name: "Border gate and road", note: "An empty road, a gate and a flag" },
];
const SIZES = [["few", "A few", "about 13 vehicles"], ["many", "Many", "about 37 vehicles"], ["army", "An army", "over 110 vehicles"]];
const LIGHTS = [["morning", "🌅 Morning"], ["noon", "☀️ Noon"], ["evening", "🌇 Evening"]];
const FORCES = [["wrap", "Head cloth, sand color"], ["army", "Helmets, green"]];
export const FLAGS = [["sd", "Sudan"], ["ss", "South Sudan"], ["er", "Eritrea"], ["et", "Ethiopia"], ["so", "Somalia"], ["dj", "Djibouti"], ["eg", "Egypt"], ["ke", "Kenya"], ["ug", "Uganda"], ["td", "Chad"], ["ly", "Libya"], ["sa", "Saudi Arabia"], ["ae", "United Arab Emirates"], ["ye", "Yemen"], ["none", "No flag"]];
export const FIRST_SHOT = { id: "convoy", size: "many", flag: "none", light: "morning", force: "wrap" };
export const cleanShot = (x) => ({ id: x.id, size: x.id === "border" ? "few" : x.size, flag: x.flag, light: x.light, force: x.id === "border" ? "wrap" : x.force });
export const shotPoster = (x) => `/images/3d/${x.id === "border" ? `border-${x.light}` : x.force === "army" ? `convoy-${x.size}-morning-army` : `convoy-${x.size}-${x.light}-wrap`}.jpg`;
export const shotName = (x) => SHOTS.find((s) => s.id === x.id)?.name || "3D scene";
export const shotWords = (x) => [shotName(x), x.id === "convoy" && SIZES.find((s) => s[0] === x.size)?.[1].toLowerCase(), x.flag !== "none" && `flag of ${FLAGS.find((f) => f[0] === x.flag)?.[1]}`, x.light].filter(Boolean).join(" · ");

// the scene where it probably fits: the first one that talks about soldiers, vehicles or a border (ti, am, so, sw, en)
const FITS = /ሰራዊት|ወታደ|ወተሃደር|ውግእ|ውጊያ|ጦር|መጥቃዕ|ተሽከርከር|መኪና|መካይን|ሞተር|ዶብ|ድንበር|convoy|army|soldier|troop|border|attack|vehicle|pickup|ciidan|xuduud|xadka|jeshi|mpaka|askari/i;
export const bestScene = (texts) => Math.max(0, texts.findIndex((t) => FITS.test(t || "")));

export async function makeShot(x) { // -> {footage, image, url}: the same shape as a free clip, so everything that works with clips works here
  const shot = cleanShot(x), url = shotPoster(shot);
  const image = await uploadPicture(url, "scene3d");
  return { image, url, footage: { key: `3d/${Object.values(shot).join("-")}`, from: 0, seconds: 8, credit: "3D reconstruction · made with AI", title: shotName(shot), page: "", library: "3d", shot } };
}

const Pick = ({ label, list, value, onPick }) => (
  <div role="group" aria-label={label}><p className="mb-1 text-sm font-bold text-muted">{label}</p>
    <div className="flex flex-wrap gap-2">{list.map(([id, name, note]) => (
      <button key={id} type="button" aria-pressed={value === id} onClick={() => onPick(id)} className={`rounded-xl border-2 px-3 py-1.5 text-left text-sm font-bold ${value === id ? "border-brand bg-soft text-brand" : "border-line"}`}>{name}{note && <span className="block text-xs font-semibold text-muted">{note}</span>}</button>))}</div></div>
);

export function ShotPicker({ value, onChange, texts = null, at = 0, onAt = null, kind = "docu", owner = false, children = null }) {
  const set = (p) => onChange({ ...value, ...p });
  return (
    <div id={texts ? "shot-picker" : undefined} className="grid min-w-0 grid-cols-1 gap-3">
      <img src={shotPoster(value)} alt={shotWords(value)} className="aspect-video w-full max-w-md rounded-xl bg-black object-cover" />
      <Pick label="Which 3D scene?" list={SHOTS.map((s) => [s.id, `${s.icon} ${s.name}`, s.note])} value={value.id} onPick={(id) => set({ id })} />
      {value.id === "convoy" && <Pick label="How many?" list={SIZES} value={value.size} onPick={(size) => set({ size })} />}
      {value.id === "convoy" && <Pick label="What do they wear?" list={FORCES} value={value.force} onPick={(force) => set({ force })} />}
      <Pick label="Light" list={LIGHTS} value={value.light} onPick={(light) => set({ light })} />
      <div className="flex flex-wrap gap-4">
        <label className="text-sm font-bold text-muted">The flag at the gate<select className="input mt-1 block !w-auto py-2 text-base text-ink" value={value.flag} onChange={(e) => set({ flag: e.target.value })}>{FLAGS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
        {texts && texts.length > 1 && <label className="w-full min-w-0 text-sm font-bold text-muted sm:w-auto">On which scene?<select className="input mt-1 block !w-auto max-w-full py-2 text-base text-ink" value={at} onChange={(e) => onAt(Number(e.target.value))}>{texts.map((t, i) => <option key={i} value={i}>{i + 1}. {(t || "").slice(0, 38)}</option>)}</select></label>}
      </div>
      <p className="text-sm"><b>{owner ? `👑 our cost about ${money(shotCostUsd(cleanShot(value)))}` : `+ ${money(shotPrice(cleanShot(value), kind))}`}</b> <span className="text-muted">· 8 seconds, the camera comes down to the gate at the end. Your film shows “3D reconstruction · made with AI” on this scene.{value.force === "army" && value.id === "convoy" && value.light !== "morning" ? " The picture here shows the morning; your film gets the light you chose." : ""}</span></p>
      {children}
    </div>
  );
}

export function ShotBox({ scene, onChange, onRemove, kind, owner, gate }) { // one scene in the Editor (new + edit) and in "Your video" of the Easy chat
  const now = scene.footage?.shot || null;
  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const use = async () => {
    if (gate?.()) return;
    setBusy(true); setErr("");
    try { onChange(await makeShot(draft)); setDraft(null); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  if (draft) return (
    <div className="mt-3 rounded-2xl border-2 border-brand p-3">
      <p className="mb-2 text-sm font-extrabold">🛠️ A 3D scene <button type="button" aria-label="Close" className="float-right px-2 text-muted" onClick={() => setDraft(null)}>✕</button></p>
      <ShotPicker value={draft} onChange={setDraft} kind={kind} owner={owner}>
        <div className="flex flex-wrap items-center gap-3"><button type="button" className="btn-brand py-2" disabled={busy} onClick={use}>{busy ? "⏳ One moment…" : now ? "✅ Change it" : "✅ Use this 3D scene"}</button><MotionHelp kind={kind} /></div>
        {err && <p role="alert" className="text-sm font-bold text-accent">⚠️ {err}</p>}
      </ShotPicker>
    </div>
  );
  if (now) return (
    <div className="mt-3 rounded-2xl border-2 border-good p-3">
      <p className="text-sm font-extrabold">🛠️ 3D scene · {shotWords(now)}</p>
      <img src={shotPoster(now)} alt="" className="mt-2 aspect-video w-full max-w-sm rounded-lg bg-black object-cover" />
      <p className="mt-1 text-xs font-bold text-muted">It moves in your finished film. This is a still picture of it.</p>
      <div className="mt-2 flex flex-wrap gap-2"><button type="button" className="btn-line py-1.5 text-sm" onClick={() => setDraft(now)}>✏️ Change</button><button type="button" className="btn-line py-1.5 text-sm" onClick={onRemove}>✕ Remove the 3D scene</button></div>
    </div>
  );
  return <button type="button" className="mt-2 block text-left text-sm font-extrabold text-brand" onClick={() => setDraft({ ...FIRST_SHOT })}>🛠️ Use a 3D scene</button>;
}

// ❓ the guide: three tabs, one picture each, plain words
const GUIDE = [
  { id: "ai", tab: "🎥 AI video", how: "Our AI looks at your picture and guesses how it moves.", yes: ["People, faces and feelings", "Animals, water, streets, daily life", "Any story: it needs only your words"], no: ["An exact number of cars or soldiers", "The same truck in every scene", "Showing how a machine works"] },
  { id: "3d", tab: "🛠️ 3D motion", how: "Real models that we built, filmed with a camera. Nothing is guessed.", yes: ["How something happened: an attack, a border crossing", "Many vehicles at the same time", "The right flag, and the same vehicles every time"], no: ["Close faces and feelings", "Things we have not built yet: today a military column and a border gate"] },
  { id: "still", tab: "🔍 Camera move", how: "Your picture stays still and the camera moves slowly over it.", yes: ["Most scenes of a long film", "Real photos of real people", "Saving money: it is free"], no: ["Big action, like a race or a battle"] },
];
export function MotionGuide({ kind = "docu" }) {
  const [tab, setTab] = useState("ai");
  const g = GUIDE.find((x) => x.id === tab);
  const price = tab === "ai" ? `about ${money(clipPrice(kind))} a scene` : tab === "3d" ? `${money(shotPrice({ id: "convoy", size: "few" }, kind))} to ${money(shotPrice({ id: "convoy", size: "army" }, kind))} a scene` : "free";
  return (
    <div>
      <div role="tablist" aria-label="Kinds of movement" className="flex flex-wrap gap-2">{GUIDE.map((x) => <button key={x.id} type="button" role="tab" aria-selected={tab === x.id} onClick={() => setTab(x.id)} className={`rounded-xl border-2 px-3 py-1.5 text-sm font-extrabold ${tab === x.id ? "border-brand bg-brand text-white" : "border-line"}`}>{x.tab}</button>)}</div>
      <div role="tabpanel" className="mt-3">
        {tab === "3d" && <img src={shotPoster({ ...FIRST_SHOT, size: "army" })} alt="A 3D military column of pickups and motorcycles" className="mb-3 aspect-video w-full rounded-xl object-cover" />}
        <p className="font-bold">{g.how}</p>
        <div className="mt-2 grid gap-3 sm:grid-cols-2">
          <div><p className="text-sm font-extrabold text-good">✅ Use it for</p><ul className="ml-5 list-disc text-sm">{g.yes.map((x) => <li key={x}>{x}</li>)}</ul></div>
          <div><p className="text-sm font-extrabold text-accent">✕ Not for</p><ul className="ml-5 list-disc text-sm">{g.no.map((x) => <li key={x}>{x}</li>)}</ul></div>
        </div>
        <p className="mt-2 text-sm font-bold">💲 {price}</p>
      </div>
    </div>
  );
}
export function MotionHelp({ kind, className = "text-sm font-extrabold text-brand underline" }) {
  const [open, setOpen] = useState(false);
  return (<>
    <button type="button" className={className} onClick={() => setOpen(true)}>❓ AI video or 3D? Which one for what</button>
    {open && <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/75 p-4 sm:items-center" onClick={() => setOpen(false)}>
      <div role="dialog" aria-label="AI video or 3D?" className="card w-full max-w-xl p-5 text-left" onClick={(e) => e.stopPropagation()}>
        <div className="mb-3 flex items-center justify-between gap-3"><h3 className="text-xl font-bold">AI video or 3D?</h3><button type="button" className="rounded-xl border-2 border-line px-3 py-1 font-extrabold" onClick={() => setOpen(false)}>✕ Close</button></div>
        <MotionGuide kind={kind} />
      </div></div>}
  </>);
}
