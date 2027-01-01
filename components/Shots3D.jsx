"use client";

// 🛠️ Dec 28 (Fik: "3D motion… and a small tab to explain where to use 3D motion and where to use the short AI videos").
// SHOTS = our library of 3D scenes · ShotPicker = the choices of one scene (Easy chat + Editor) · ShotBox = a 3D scene that stands on a scene ·
// MotionHelp = the guide "AI video or 3D?". The film itself is made by Blender on our machine (worker/scene3d_scene.py), never by AI guessing.
import { LostPlaces } from "./PlaceMap";
import { CityLook, CityPick, cityPicture, CITY_CAMS } from "./CityModel";
import { useEffect, useRef, useState } from "react";
import { clipPrice, findPlace, teachPlace, MAP_LANGS, nameFits, placeNames, shotKey, shotsOnce, shotsWork, placesSide, placesWay, getGraphics, getShots, money, startGraphics, startShots, shotCostUsd, shotMin, shotPrice, uploadPicture } from "./studioApi";

export const SHOTS = [
  { id: "convoy", icon: "🚙", name: "Military column", note: "Pickups and motorcycles come to a border gate" },
  { id: "border", icon: "🚧", name: "Border gate and road", note: "An empty road, a gate and a flag" },
  { id: "map", icon: "🗺️", name: "3D map", note: "Real mountains, countries in colors, a road, attacks and moving vehicles" },
  { id: "cars", icon: "🚗", name: "Cars and streets", note: "A busy city street or a highway" },
  { id: "plane", icon: "✈️", name: "Plane", note: "A passenger plane, a fighter jet or a drone" },
  { id: "ship", icon: "🚢", name: "Ship", note: "A container ship or a warship at sea" },
  { id: "battle", icon: "🔥", name: "Battle", note: "Gunfire, burning vehicles, a drone strike or a retreat" },
  { id: "bridge", icon: "🌉", name: "The bridge", note: "It stands, it is blown up, or it is broken" },
  { id: "train", icon: "🚂", name: "Train", note: "A passenger train or a freight train" }, // 🚂 Dec 31 (Fik: "every 3D drawing should be included now")
  { id: "village", icon: "🛖", name: "Village", note: "Round houses, people and goats" },
  { id: "heli", icon: "🚁", name: "Helicopter", note: "Army green, or white and red for rescue" },
  { id: "tank", icon: "🪖", name: "Tanks", note: "A column of tanks on a dusty road" },
  { id: "march", icon: "🚶", name: "Soldiers on foot", note: "Two long lines of soldiers walk" },
  { id: "model", icon: "🏙️", name: "City model", note: "A real town as a white model: its streets, houses, parks and water" }, // 🏙️ Jan 1 (Fik's picture)
];
// 🚗✈️🚢 Dec 29: the choices of the new scenes, the same as WORLD_OPTS on the server; the first one is the usual one
const WORLD_OPTS = {
  cars: { place: ["Where?", [["city", "🏙️ City street"], ["highway", "🛣️ Highway"]]], cam: ["Where is the camera?", [["follow", "🚗 Behind the car"], ["side", "🎥 Beside the car"], ["drone", "🚁 Drone from above"]]] },
  plane: { kind: ["Which plane?", [["airliner", "✈️ Passenger plane"], ["fighter", "🛩️ Fighter jets"], ["drone", "🛰️ Drone"]]], act: ["What does it do?", [["fly", "☁️ Flies over the clouds"], ["takeoff", "🛫 Takes off"]]] },
  ship: { kind: ["Which ship?", [["cargo", "🚢 Container ship"], ["warship", "⚓ Warship"]]], cam: ["Where is the camera?", [["side", "🌊 From the side"], ["bow", "🚤 In front"], ["drone", "🚁 Drone from above"]]] },
  // 🔥🌉 Dec 30 (Fik: "night, gunfire, smoke and fire, drone, the bridge"): worker/scene3d_battle.py. No blood, no bodies, nobody is hit
  battle: { act: ["What happens?", [["fire", "🔥 Gunfire"], ["burn", "💨 Burning vehicles"], ["strike", "🛩️ Drone strike"], ["retreat", "↩️ They pull back"]]], cam: ["Where is the camera?", [["ground", "🎥 On the ground"], ["drone", "🚁 From above"]]], force: ["What do they wear?", [["wrap", "Head cloth, sand color"], ["army", "Helmets, green"]]] },
  bridge: { act: ["What happens to the bridge?", [["whole", "🌉 It stands"], ["falls", "💥 It is blown up"], ["broken", "🧱 It is broken"]]], cam: ["Where is the camera?", [["ground", "🎥 From the river bed"], ["drone", "🚁 From above"]]] },
  train: { kind: ["Which train?", [["passenger", "🚆 Passenger train"], ["freight", "🚛 Freight train"]]], cam: ["Where is the camera?", [["side", "🎥 Beside the train"], ["front", "🛤️ Beside the rails"], ["drone", "🚁 From above"]]] },
  village: { cam: ["Where is the camera?", [["drone", "🚁 From above"], ["street", "🚶 Between the houses"]]] },
  heli: { kind: ["Which helicopter?", [["transport", "🟢 Army green"], ["rescue", "⚪ Rescue, white and red"]]], cam: ["Where is the camera?", [["side", "🎥 Beside it"], ["front", "🔭 From the ground"], ["drone", "🚁 Behind and above"]]] },
  tank: { cam: ["Where is the camera?", [["side", "🎥 Beside the tank"], ["front", "🛣️ At the road"], ["drone", "🚁 From above"]]] },
  march: { cam: ["Where is the camera?", [["side", "🎥 Beside the soldiers"], ["front", "🛣️ In front of them"], ["drone", "🚁 From above"]]], force: ["What do they wear?", [["wrap", "Head cloth, sand color"], ["army", "Helmets, green"]]] },
};
export const SOUND_ACTS = ["fire", "burn", "strike", "retreat", "falls", "broken"]; // 🔊 scenes with a sound of their own (worker/battle_sound.py)
const EMPTY_ACTS = ["burn", "strike"]; // (nobody is in these pictures, so no question about clothes)
const worldShot = (x) => { // only choices that fit together
  const s = { id: x.id }; Object.entries(WORLD_OPTS[x.id]).forEach(([k, [, l]]) => { s[k] = l.some(([v]) => v === x[k]) ? x[k] : l[0][0]; });
  if (s.kind === "drone") s.act = "fly";
  if (EMPTY_ACTS.includes(s.act)) s.force = "wrap";
  s.light = ["morning", "noon", "evening", ...(s.place === "city" || ["battle", "bridge"].includes(s.id) ? ["night"] : [])].includes(x.light) ? x.light : "morning";
  return s;
};
const CAMS = [["gate", "🚧 Down to the gate"], ["drone", "🚁 Drone from above"], ["side", "🏍️ Beside the wheels"], ["gunner", "🔭 Close on the gunner"], ["shoulder", "👤 Over the shoulder"], ["clouds", "☁️ From the clouds down · 14 s"]]; // 🎥 Dec 28
const SIZES = [["few", "A few", "about 13 vehicles"], ["many", "Many", "about 37 vehicles"], ["army", "An army", "over 110 vehicles"], ["war", "The whole force", "300 pickups, 500 bikes"]];
const LIGHTS = [["morning", "🌅 Morning"], ["noon", "☀️ Noon"], ["evening", "🌇 Evening"]], NIGHT = ["night", "🌙 Night"];
const CARS = [["wrap", "🛻 Head cloth, sand color"], ["army", "🛻 Helmets, green"], ["none", "No vehicles"]];
const FORCES = [["wrap", "Head cloth, sand color"], ["army", "Helmets, green"]];
export const FLAGS = [["sd", "Sudan"], ["ss", "South Sudan"], ["er", "Eritrea"], ["et", "Ethiopia"], ["so", "Somalia"], ["dj", "Djibouti"], ["eg", "Egypt"], ["ke", "Kenya"], ["ug", "Uganda"], ["td", "Chad"], ["ly", "Libya"], ["sa", "Saudi Arabia"], ["ae", "United Arab Emirates"], ["ye", "Yemen"], ["none", "No flag"]];
export const FIRST_SHOT = { id: "convoy", size: "many", flag: "none", light: "morning", force: "wrap" };
// 🛻 the vehicles on a map with an attack: "none" | "wrap" | "army"; nothing chosen yet = head cloth in Sudan, none elsewhere
const carsOf = (x) => x.cars || (x.id === "map" && x.places && ["wrap", "army", "none"].includes(x.force) && !x.fresh ? x.force : (x.places || []).some((p) => p.role === "attack" && p.lat > 8 && p.lat < 23 && p.lon > 21.5 && p.lon < 38.5) ? "wrap" : "none");
const whoOf = (x) => String(x.who || "").replace(/\s+/g, " ").trim().slice(0, 24);
const RSF = /ኣር\W{0,2}ኤስ\W{0,2}ኤፍ|አር\W{0,2}ኤስ\W{0,2}ኤፍ|ፈጣን ደራሽ|ቅልጡፍ|ጃንጃዊድ|\bRSF\b|rapid support/i; // 🏷️ the scene talks about the RSF → their name is already in the box
const rsfName = (lang) => (lang === "ti" ? "ኣር ኤስ ኤፍ" : lang === "am" ? "አር ኤስ ኤፍ" : "RSF");
export const cleanShot = (x) => (WORLD_OPTS[x.id] ? worldShot(x) : x.id === "model" ? { id: "model", lang: x.lang || "en", name: (x.name || "").trim(), lat: x.lat, lon: x.lon, size: x.size || "m", cam: x.cam in { turn: 1, down: 1, top: 1 } ? x.cam : "turn", light: ["noon", "evening"].includes(x.light) ? x.light : "morning", ...(x.cc ? { cc: x.cc } : {}) } : x.id === "map" ? { id: "map", lang: x.lang || "en", places: (x.places || []).map((p) => ({ name: p.name, lat: p.lat, lon: p.lon, ...(p.cc ? { cc: p.cc } : {}), ...(p.at ? { at: p.at } : {}), role: p.role || "name" })), ...(["north", "east", "west"].includes(x.view) ? { view: x.view } : {}), ...((x.places || []).some((p) => p.role === "attack") ? { force: carsOf(x), ...(carsOf(x) !== "none" && whoOf(x) ? { who: whoOf(x) } : {}) } : {}) } : { id: x.id, size: x.id === "border" ? "few" : x.size, flag: x.flag, light: x.light, force: x.id === "border" ? "wrap" : x.force === "army" ? "army" : "wrap", ...(x.id === "convoy" && x.cam && x.cam !== "gate" ? { cam: x.cam } : {}) });
// 🗺️ Dec 29 (Fik: "put it clearly: it has a map, military, and soon others"): the 3D card's own film (the picker starts on the map)
export const firstMap = (lang, texts = []) => ({ id: "map", lang, places: [], fresh: true, who: texts.some((t) => RSF.test(t || "")) ? rsfName(lang) : "" });
export const THREE_NOW = ["🗺️ 3D map of any place", "🚙 Military column", "🚗 Cars", "🏙️ City streets", "✈️ Planes", "🚢 Ships", "🚧 Border gate", "🔥 Gunfire", "💨 Burning vehicles", "🛩️ Drone strike", "🌉 Bridge", "🌙 Night", "🚂 Trains", "🛖 Villages", "🚁 Helicopters", "🪖 Tanks", "🚶 Soldiers on foot", "🏙️ City model of a real town"];
export function ThreeList({ small = false }) {
  const chip = `rounded-full border-2 px-3 py-1 font-bold ${small ? "text-xs" : "text-sm"}`;
  return (
    <div className="grid gap-2">
      <p className="flex flex-wrap items-center gap-2"><b className="text-sm text-good">✅ Ready now</b>{THREE_NOW.map((x) => <span key={x} className={`${chip} border-good`}>{x}</span>)}</p>
    </div>
  );
}
export function ThreeIntro() { // at the top of Create when it was opened from the 3D card
  return (
    <div className="mb-4 grid gap-4 rounded-2xl border-2 border-brand p-4 sm:grid-cols-[220px_1fr]">
      <video src="/images/3d/preview.mp4" poster="/images/3d/map.jpg" muted loop autoPlay playsInline className="aspect-video w-full rounded-xl bg-black object-cover" />
      <div className="min-w-0"><p className="mb-1 text-lg font-extrabold">🛠️ Your film with 3D scenes</p>
        <p className="mb-3 text-sm text-muted">First give us your story and pick a voice. Then our AI reads it and picks the scenes for 3D: a map that flies to your places, an attack, vehicles, a city street, a plane or a ship. You choose: every scene in 3D, or only the best ones and AI pictures for the others. You look at them and say yes.</p><ThreeList small /></div>
    </div>
  );
}
const worldPoster = (x) => { const s = worldShot(x); if (["battle", "bridge"].includes(s.id)) return `/images/3d/${s.id}-${s.act}-${["falls", "broken"].includes(s.act) ? "ground" : s.cam}${s.light === "night" && s.act === "fire" && s.cam === "ground" ? "-night" : ""}.jpg`; return `/images/3d/${[s.id, s.place, s.kind, s.act, s.cam, s.id === "march" ? s.force : ""].filter(Boolean).join("-")}${s.light === "night" && s.cam === "follow" ? "-night" : ""}.jpg`; };
export const shotPoster = (x) => x.id === "model" ? "/images/3d/model.jpg" : WORLD_OPTS[x.id] ? worldPoster(x) : x.light === "night" ? shotPoster({ ...x, light: "evening" }) : x.id === "convoy" && x.size === "war" && x.cam !== "clouds" ? "/images/3d/war.jpg" : x.id === "map" ? "/images/3d/map.jpg" : x.id === "convoy" && x.cam && x.cam !== "gate" ? `/images/3d/cam-${x.cam}.jpg` : `/images/3d/${x.id === "border" ? `border-${x.light}` : x.force === "army" ? `convoy-${x.size}-morning-army` : `convoy-${x.size}-${x.light}-wrap`}.jpg`;
export const shotName = (x) => SHOTS.find((s) => s.id === x.id)?.name || "3D scene";
export const shotWords = (x) => x.id === "model" ? `City model · ${x.name || "no town yet"} · ${(CITY_CAMS.find((c) => c[0] === (x.cam || "turn")) || CITY_CAMS[0])[1].replace(/^\S+ /, "").toLowerCase()} · ${x.light || "morning"}` : WORLD_OPTS[x.id] ? [shotName(x), ...Object.entries(WORLD_OPTS[x.id]).map(([k, [, l]]) => l.find(([v]) => v === x[k])?.[1].replace(/^\S+ /, "").toLowerCase()), x.light].filter(Boolean).join(" · ") : x.id === "map" ? `3D map · ${(x.places || []).map((p) => p.name).join(", ")}` : [shotName(x), x.id === "convoy" && SIZES.find((s) => s[0] === x.size)?.[1].toLowerCase(), x.id === "convoy" && x.cam && x.cam !== "gate" && CAMS.find((c) => c[0] === x.cam)?.[1].replace(/^\S+ /, "").toLowerCase(), x.flag !== "none" && `flag of ${FLAGS.find((f) => f[0] === x.flag)?.[1]}`, x.light].filter(Boolean).join(" · ");

// the scene where it probably fits: the first one that talks about soldiers, vehicles or a border (ti, am, so, sw, en)
const FITS = /ነፋሪት|ኣውሮፕላን|አውሮፕላን|ድሮን|መርከብ|ባቡር ባሕሪ|ጎደና|ጽርግያ|መንገድ|ከተማ|plane|airport|flight|\bjet|drone|\bship|port\b|street|traffic|highway|\bcar\b|\bcars\b|diyaarad|markab|ndege|meli|gari|ሰራዊት|ወታደ|ወተሃደር|ውግእ|ውጊያ|ጦር|መጥቃዕ|ተሽከርከር|መኪና|መካይን|ሞተር|ዶብ|ድንበር|convoy|army|soldier|troop|border|attack|vehicle|pickup|ciidan|xuduud|xadka|jeshi|mpaka|askari/i;
export const bestScene = (texts) => Math.max(0, texts.findIndex((t) => FITS.test(t || "")));

export const shotSecs = (x) => (x.id === "map" || x.cam === "clouds" ? 14 : 8); // seconds of the whole 3D film
export const speakSecs = (t, lang) => (t || "").length / (lang === "ti" || lang === "am" ? 7.8 : 15); // seconds the narrator needs, about
export const wantsWhole = (shot, text, lang) => shotSecs(shot) === 14 && speakSecs(text, lang) < 14; // 🗺️ Dec 30: a map on a short scene showed only its end → the scene gets as long as the film
// 🔤 Dec 31 (Fik: "the narration is Tigrinya, so the map should be Tigrinya only"): every name on the map in this language
export const langName = (id) => MAP_LANGS.find(([k]) => k === id)?.[1] || "this language";
export const mapFits = (x, lang) => (x.lang || "en") === lang && (x.places || []).every((p) => !p.name.trim() || nameFits(p.name, lang)) && (!whoOf(x) || nameFits(whoOf(x), lang));
export async function mapInLang(x, lang, text = "") {
  if (x.id !== "map" || !(x.places || []).length) return { ...x, lang };
  if (mapFits(x, lang)) return x;
  const r = await placeNames([...x.places.map((p) => p.name), whoOf(x)], lang, text, (x.lang || "en") !== lang);
  return { ...x, lang, places: x.places.map((p, i) => ({ ...p, name: r.names[i] || p.name })), who: r.names[x.places.length] || "" };
}
export async function makeShot(x0, whole = false, more = {}) { // -> {footage, image, url}: the same shape as a free clip, so everything that works with clips works here. more = {lang (the film's), text, part, cache}
  let x = x0;
  if (x.id === "map" && more.lang) {
    const to = x.own ? x.lang : more.lang;
    if (!mapFits(x, to)) x = await mapInLang(x, to, more.text);
    const left = (x.places || []).find((p) => p.name.trim() && !nameFits(p.name, to));
    if (left) throw new Error(`Write “${left.name}” in ${langName(to)} on the map, then press this again.`);
  }
  if (x.id === "map" && (x.places || []).length && x.places.every((p) => p.name.trim())) x = { ...x, places: await placesSide(x.places) }; // 🗺️ a town in the wrong country never gets into a film
  if (x.id === "model") { // 🏙️
    if (!Number.isFinite(x.lat)) throw new Error("Your city model has no town yet. Write its name and press Find.");
    if (!(x.name || "").trim()) throw new Error("Write the name of the town first.");
    const to = more.lang || x.lang || "en", name = nameFits(x.name, to) ? x.name : (await placeNames([x.name], to, more.text || "", true)).names[0] || x.name;
    if (!nameFits(name, to)) throw new Error(`Write “${x.name}” in ${langName(to)}, then press this again.`);
    x = { ...x, name, lang: to };
  }
  const shot = cleanShot(x);
  if (shot.id === "map") {
    if (!shot.places.length) throw new Error("Your map has no place yet. Add the first place, then press this again.");
    if (shot.places.some((p) => !p.name.trim())) throw new Error("One place has no name. Write its name first.");
    if (shot.places.some((p) => p.role === "attack") && shot.places.every((p) => p.role === "attack")) throw new Error("The red arrow needs a start. Add the place the attack came from and choose “On the road”.");
  }
  const had = more.cache?.get(shotKey(shot)); // (the same 3D film on several scenes: one picture)
  const url = had?.url || (shot.id === "map" ? await mapPicture(shot) : shot.id === "model" ? await cityPicture(shot) : shotPoster(shot));
  const image = had?.image || await uploadPicture(url, "scene3d"), show = url instanceof Blob ? URL.createObjectURL(url) : url;
  more.cache?.set(shotKey(shot), { url: show, image });
  return { image, url: show, footage: { ...(more.part && !whole ? { part: more.part } : {}), ...(shot.id === "map" && x.own && x.lang !== more.lang ? { own_lang: true } : {}), key: shot.id === "map" ? `3d/map-${shot.places.map((p) => `${p.role[0]}${p.name}${p.lat},${p.lon}`).join("_")}${shot.force || ""}${shot.who || ""}${shot.view || ""}` : `3d/${Object.values(shot).join("-")}`, from: 0, seconds: shotSecs(shot), ...(whole ? { whole: true } : {}), ...(SOUND_ACTS.includes(shot.act) && ["battle", "bridge"].includes(shot.id) && x.sound !== false ? { sound: true } : {}), credit: `3D reconstruction · made with AI${shot.id === "model" ? " · © OpenStreetMap contributors" : ""}`, title: shotName(shot), page: "", library: "3d", shot } };
}

// 🗺️ the 3D map: a flat picture of it here (same places, same borders), so a wrong place is seen BEFORE it is paid
let WORLD = null;
export const world = () => (WORLD = WORLD || Promise.all([fetch("/ad/world.json").then((r) => r.json()), fetch("/ad/countries.json").then((r) => r.json())]).then(([w, say]) => { // Natural Earth borders, the same as in the film
  const arcs = w.arcs.map((a) => { let x = 0, y = 0; return a.map(([dx, dy]) => [(x += dx) * w.s[0] + w.o[0], (y += dy) * w.s[1] + w.o[1]]); });
  const ring = (r) => r.flatMap((i, k) => { const a = i < 0 ? [...arcs[~i]].reverse() : arcs[i]; return k ? a.slice(1) : a; });
  const dis = new Set(w.x || []), used = new Set(w.geo.flatMap((g) => g.a.flat(3)).map((i) => (i < 0 ? ~i : i)));
  return Object.assign(w.geo.map((g) => Object.assign((g.t === "P" ? [g.a] : g.a).map((p) => ring(p[0])), { code: g.i })), { say, lines: [...used].map((i) => ({ p: arcs[i], dis: dis.has(i) })) });
}).catch(() => { WORLD = null; return Object.assign([], { lines: [], say: { names: {}, disputed: {} } }); }));
export function drawBorders(c, land, at, W, H, lang) { // 🗺️ Dec 31: on top of the land; a border that two countries argue about is dashed, with a small word
  let word = null;
  land.lines.forEach(({ p, dis }) => { const q = p.map(([x, y]) => at(x, y)); if (q.every((o) => o[0] < 0) || q.every((o) => o[0] > W) || q.every((o) => o[1] < 0) || q.every((o) => o[1] > H)) return;
    c.setLineDash(dis ? [W / 90, W / 110] : []); c.beginPath(); q.forEach((o, i) => (i ? c.lineTo(...o) : c.moveTo(...o))); c.stroke();
    if (dis) q.forEach((o) => { if (o[0] > W * 0.15 && o[0] < W * 0.7 && o[1] > H * 0.1 && o[1] < H * 0.9 && (!word || Math.abs(o[1] - H / 2) > Math.abs(word[1] - H / 2))) word = o; }); });
  c.setLineDash([]);
  if (word) { c.save(); c.font = `italic 700 ${W / 52}px "Noto Sans Ethiopic", system-ui, sans-serif`; c.textAlign = "left"; c.fillStyle = "#fff"; c.strokeStyle = "#101820"; c.lineWidth = W / 300; const t = land.say.disputed[lang] || land.say.disputed.en || ""; c.strokeText(t, word[0] + W / 110, word[1]); c.fillText(t, word[0] + W / 110, word[1]); c.restore(); }
}
const ROLES = [["road", "🛣️ On the road"], ["attack", "🎯 Attacked"], ["name", "📍 Only the name"]];
async function drawMap(cv, places, big = 1, lang = "en") { // big = larger letters for a small picture
  const land = await world(), c = cv.getContext("2d"), W = cv.width, H = cv.height;
  c.fillStyle = "#12304a"; c.fillRect(0, 0, W, H);
  const la = places.map((p) => p.lat), lo = places.map((p) => p.lon), y0 = places.length ? (Math.max(...la) + Math.min(...la)) / 2 : 14, x0 = places.length ? (Math.max(...lo) + Math.min(...lo)) / 2 : 37, k = Math.cos((y0 * Math.PI) / 180);
  const z = places.length === 1 ? H / 7 : places.length ? Math.min((W * 0.6) / Math.max(0.5, (Math.max(...lo) - Math.min(...lo)) * k), (H * 0.52) / Math.max(0.4, Math.max(...la) - Math.min(...la))) : W / 24;
  const at = (x, y) => [W / 2 + (x - x0) * k * z, H / 2 - (y - y0) * z];
  c.lineJoin = "round"; c.lineWidth = W / 420; c.strokeStyle = "#f3ead2"; c.fillStyle = "#a98650";
  land.forEach((polys) => polys.forEach((r) => { const q = r.map(([x, y]) => at(x, y)); if (q.every((p) => p[0] < 0) || q.every((p) => p[0] > W) || q.every((p) => p[1] < 0) || q.every((p) => p[1] > H)) return; c.beginPath(); q.forEach((p, i) => (i ? c.lineTo(...p) : c.moveTo(...p))); c.closePath(); c.fill(); }));
  drawBorders(c, land, at, W, H, lang);
  const road = places.filter((p) => p.role === "road").map((p) => at(p.lon, p.lat)), from = road[road.length - 1] || places.filter((p) => p.role !== "attack").map((p) => at(p.lon, p.lat))[0];
  c.strokeStyle = "#ff8a00"; c.lineWidth = W / 150; c.beginPath(); road.forEach((p, i) => (i ? c.lineTo(...p) : c.moveTo(...p))); c.stroke();
  places.filter((p) => p.role === "attack").forEach((p) => { if (!from) return; const t = at(p.lon, p.lat), d = Math.hypot(t[0] - from[0], t[1] - from[1]) || 1, u = [(t[0] - from[0]) / d, (t[1] - from[1]) / d], h = Math.min(W / 45, d * 0.6);
    c.strokeStyle = c.fillStyle = "#e0231c"; c.lineWidth = W / 160; c.beginPath(); c.moveTo(...from); c.lineTo(t[0] - u[0] * h, t[1] - u[1] * h); c.stroke();
    c.beginPath(); c.moveTo(...t); c.lineTo(t[0] - u[0] * h - u[1] * h * 0.55, t[1] - u[1] * h + u[0] * h * 0.55); c.lineTo(t[0] - u[0] * h + u[1] * h * 0.55, t[1] - u[1] * h - u[0] * h * 0.55); c.fill(); });
  const f = (W / 30) * big, put = [], bold = `800 ${f}px "Noto Sans Ethiopic", system-ui, sans-serif`, small = `700 ${f * 0.62}px "Noto Sans Ethiopic", system-ui, sans-serif`; c.textAlign = "center"; c.textBaseline = "middle";
  places.forEach((p) => { const [x, y] = at(p.lon, p.lat), under = (land.say.names[lang] || {})[p.cc] || ""; c.font = small; const w2 = c.measureText(under).width; c.font = bold; const w = Math.max(w2, c.measureText(p.name).width), hh = under ? f * 1.62 : f; c.fillStyle = "#fff"; c.strokeStyle = "#101820"; c.lineWidth = f / 8; c.beginPath(); c.arc(x, y, f / 4, 0, 7); c.fill(); c.stroke();
    const spot = (under ? [[0, -1.7], [0, 1.1], [w / 2 / f + 0.6, -0.3], [-w / 2 / f - 0.6, -0.3], [0, -3.4], [0, 2.9]] : [[0, -1], [0, 1.1], [w / 2 / f + 0.6, 0], [-w / 2 / f - 0.6, 0], [0, -2.1], [0, 2.2], [0, -3.2]]).map(([a, b]) => [Math.min(W - w / 2 - 8, Math.max(w / 2 + 8, x + a * f)), y + b * f]).find(([a, b]) => put.every((q) => Math.abs(q[0] - a) > (q[2] + w) / 2 || Math.abs(q[1] - b) > Math.max(hh, q[3]))) || [x, y - hh];
    put.push([...spot, w, hh]); c.lineWidth = f / 5; c.strokeText(p.name, ...spot); c.fillText(p.name, ...spot);
    if (under) { c.font = small; c.fillStyle = "#ffe2a0"; c.strokeText(under, spot[0], spot[1] + f * 0.82); c.fillText(under, spot[0], spot[1] + f * 0.82); c.font = bold; } });
}
async function mapPicture(shot) { // the still picture of the scene (on the storyboard, and in the film if the 3D machine ever fails)
  const cv = document.createElement("canvas"); cv.width = 1920; cv.height = 1080;
  await document.fonts?.ready; await drawMap(cv, shot.places, 1, shot.lang);
  return new Promise((ok, no) => cv.toBlob((b) => (b ? ok(b) : no(new Error("The map picture could not be made. Please try again."))), "image/jpeg", 0.9));
}
function MapLook({ value, big = 1 }) {
  const ref = useRef(null), now = JSON.stringify(value.places || []);
  useEffect(() => { if (ref.current) drawMap(ref.current, JSON.parse(now), big, value.lang); }, [now, big, value.lang]);
  if (!(value.places || []).length) return <img src="/images/3d/map.jpg" alt="A 3D map with mountains, a road and red arrows" className="aspect-video w-full max-w-md rounded-xl bg-black object-cover" />;
  return <canvas ref={ref} width={960} height={540} role="img" aria-label={shotWords(value)} className="aspect-video w-full max-w-md rounded-xl" />;
}
const ATTACK = /መጥቃዕ|ኣጥቂ|ኣጥቅ|ጥቃት|ውግእ|ውጊያ|weerar|duulaan|shambul|attack|assault|invad|offensive/i;
function MapPlaces({ value, onChange, lang, text }) {
  const [q, setQ] = useState(""), [say, setSay] = useState(""), [wait, setWait] = useState("");
  const [ask, setAsk] = useState({ from: "", via: "", to: "", attack: "" }), [askOpen, setAskOpen] = useState(false);
  const L = value.lang || lang, odd = (value.places || []).filter((p) => p.name.trim() && !nameFits(p.name, L));
  const places = value.places || [], put = (l) => onChange({ places: l, lang: L });
  const sides = async (l) => { if (l.some((p) => !p.name.trim())) return l; return placesSide(l); }; // 🗺️ Dec 31: each place in its own country
  const [lost, setLost] = useState([]); // 🗺️ Dec 31: places we could not find: tap the map
  const add = async () => {
    const t = q.trim(), m = t.match(/^(-?\d{1,2}(?:\.\d+)?)\s*[, ]\s*(-?\d{1,3}(?:\.\d+)?)$/); // 12.97, 36.15 = a spot copied from Google Maps
    if (!t || wait) return;
    setSay("");
    if (m) { if (Math.abs(+m[1]) > 80 || Math.abs(+m[2]) > 180) return setSay("These numbers are not a place on the map. Copy them again from Google Maps."); put([...places, { name: "", lat: +m[1], lon: +m[2], role: "name" }]); setQ(""); return undefined; }
    setWait("add");
    try {
      const r = await findPlace(t, L);
      if (r.found) { put(await sides([...places, { name: r.name || t.split(",")[0].trim(), lat: r.lat, lon: r.lon, cc: r.cc, role: places.length ? "name" : "road" }])); setQ(""); }
      else { setLost([{ n: 0, name: t.split(",")[0].trim().slice(0, 30), role: places.length ? "name" : "road" }]); setQ(""); }
    } catch (e) { setSay(e.message); }
    setWait("");
    return undefined;
  };
  const read = async () => { // 🤖 the places in the words of this scene
    setWait("read"); setSay("");
    try {
      const r = await startGraphics(L, "docu", [{ text }], ["map"]);
      let st = r;
      for (let k = 0; k < 40 && st.status === "working"; k++) { await new Promise((z) => setTimeout(z, 2000)); st = await getGraphics(r.id); }
      const l = (st.graphics || []).find((g) => g.gfx?.type === "map")?.gfx.places || [];
      if (!l.length) setSay("Hehu found no place in the words of this scene. Add the places yourself below.");
      else { const hit = ATTACK.test(text) && l.length > 1; put(await sides([...places, ...l.filter((p) => !places.some((x) => x.lat === p.lat && x.lon === p.lon)).map((p, i) => ({ name: p.name, lat: p.lat, lon: p.lon, cc: p.cc, at: p.at, role: hit && i === l.length - 1 ? "attack" : "road" }))].slice(0, 8))); setSay(""); }
    } catch (e) { setSay(e.message); }
    setWait("");
  };
  const way = async () => { // 🍰 Dec 30: "From where to where? Who attacks what?" → roles, order and names by themselves
    setWait("way"); setSay("");
    try {
      const r = await placesWay(ask, L);
      const gone = r.lost.map((name) => ({ n: 0, name, role: ask.attack.includes(name) ? "attack" : "road" }));
      setLost(gone);
      if (!r.places.length) setSay(gone.length ? "" : "We could not find these places. Add the country, for example “Metema, Ethiopia”.");
      else { put(r.places); setAskOpen(false); setSay(gone.length ? "" : r.no_start ? "The red arrow needs a start: write where the attack came from in “Starts at”." : ""); }
    } catch (e) { setSay(e.message); }
    setWait("");
  };
  const noWay = places.length > 0 && !places.some((p) => p.role === "attack") && places.filter((p) => p.role === "road").length < 2;
  return (
    <div className="grid gap-2 text-sm">
      {askOpen || !places.length ? (
        <div className="grid gap-2 rounded-2xl border-2 border-brand p-3">
          <p className="text-base font-extrabold">🗺️ From where to where? <span className="text-sm font-semibold text-muted">Write in any language.</span></p>
          {[["from", "🚩 Starts at", "Gondar"], ["via", "🛣️ Goes through (you can leave it empty)", "Azezo, Metema"], ["to", "🏁 Goes to", "Gallabat"], ["attack", "🎯 Attacked places (you can leave it empty)", "Gallabat, Doka"]].map(([k, label, eg]) => (
            <label key={k} className="font-bold">{label}<input className="input mt-1 py-1.5 font-geez text-base" maxLength={120} placeholder={`for example ${eg}`} value={ask[k]} onChange={(e) => setAsk((o) => ({ ...o, [k]: e.target.value }))} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); if (!wait) way(); } }} /></label>))}
          <button type="button" className="btn-brand justify-self-start py-2" disabled={Boolean(wait) || !Object.values(ask).some((x) => x.trim())} onClick={way}>{wait === "way" ? "⏳ Finding the places…" : "✅ Make my map"}</button>
        </div>
      ) : <button type="button" className="chip justify-self-start font-bold" onClick={() => setAskOpen(true)}>🗺️ From where to where? Make the map again</button>}
      {noWay && <p role="alert" className="rounded-xl border-2 border-sun p-2 font-bold">This map has no road and no red arrow yet: it only shows the {places.length > 1 ? "names" : "name"}. For a road, set two places to “🛣️ On the road”.</p>}
      {text.trim() && <button type="button" className="chip justify-self-start font-bold" disabled={Boolean(wait)} onClick={read}>{wait === "read" ? "⏳ Reading your scene…" : "🤖 Find the places in this scene"}</button>}
      {places.map((p, k) => (
        <div key={k} className="grid gap-1 rounded-xl border-2 border-line p-2 sm:flex sm:items-center sm:gap-2">
          <input className="input min-w-0 flex-1 py-1 font-geez" aria-label={`Name of place ${k + 1}`} placeholder="Write its name" maxLength={30} value={p.name} onChange={(e) => put(places.map((x, z) => (z === k ? { ...x, name: e.target.value } : x)))} />
          <select className="input !w-auto py-1 text-sm" aria-label={`What is place ${k + 1}?`} value={p.role} onChange={(e) => put(places.map((x, z) => (z === k ? { ...x, role: e.target.value } : x)))}>{ROLES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select>
          <span className="flex gap-1">{k > 0 && <button type="button" className="chip px-2 py-0.5" aria-label={`Move place ${k + 1} up`} onClick={() => { const l = [...places]; [l[k - 1], l[k]] = [l[k], l[k - 1]]; put(l); }}>↑</button>}
            <button type="button" className="chip px-2 py-0.5" aria-label={`Remove place ${k + 1}`} onClick={() => put(places.filter((_, z) => z !== k))}>✕</button></span>
        </div>))}
      {odd.length > 0 && <button type="button" className="chip justify-self-start border-sun font-bold" disabled={Boolean(wait)} onClick={async () => { setWait("lang"); setSay(""); try { const m = await mapInLang(value, L, text); onChange({ places: m.places, who: m.who, lang: L }); if (m.places.some((p) => p.name.trim() && !nameFits(p.name, L))) setSay(`We could not write every name in ${langName(L)}. Please write it yourself in the box above.`); } catch (e) { setSay(e.message); } setWait(""); }}>{wait === "lang" ? "⏳ One moment…" : `🔤 Write ${odd.length > 1 ? "these names" : `“${odd[0].name}”`} in ${langName(L)}`}</button>}
      {places.length < 8 && <div className="flex gap-2"><input className="input min-w-0 flex-1 py-1" placeholder="Add a place, any language: ጌሳን, Sudan" aria-label="Add a place" maxLength={80} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} /><button type="button" className="btn-line px-3 py-1" disabled={Boolean(wait)} onClick={add}>{wait === "add" ? "…" : "＋ Add"}</button></div>}
      <LostPlaces lost={lost} near={places.filter((p) => p.name)} found={places.length} lang={L} onSkip={(x) => setLost((l) => l.filter((y) => y !== x))}
        onFix={async (x, p) => { put(await sides([...places, { ...p, role: x.role || "name" }].slice(0, 8))); setLost((l) => l.filter((y) => y !== x)); teachPlace(p); }} />
      {say && <p role="alert" className="font-bold text-accent">⚠️ {say}</p>}
      {places.length > 0 && <p className="text-muted">The road goes through its places in this order; the red arrows start at the end of the road. <b>Look at the map above: is every place in the right country?</b></p>}
    </div>);
}

const Pick = ({ label, list, value, onPick }) => (
  <div role="group" aria-label={label}><p className="mb-1 text-sm font-bold text-muted">{label}</p>
    <div className="flex flex-wrap gap-2">{list.map(([id, name, note]) => (
      <button key={id} type="button" aria-pressed={value === id} onClick={() => onPick(id)} className={`rounded-xl border-2 px-3 py-1.5 text-left text-sm font-bold ${value === id ? "border-brand bg-soft text-brand" : "border-line"}`}>{name}{note && <span className="block text-xs font-semibold text-muted">{note}</span>}</button>))}</div></div>
);

const worldNight = (x) => ["convoy", "border", "battle", "bridge"].includes(x.id) || (Boolean(WORLD_OPTS[x.id]) && worldShot(x).place === "city"); // 🌙 Dec 30: night for all but planes and ships
export function ShotPicker({ value, onChange, texts = null, at = 0, onAt = null, kind = "docu", owner = false, lang = "en", sceneText = "", easy = false, children = null }) {
  const [langWait, setLangWait] = useState(false), [langErr, setLangErr] = useState("");
  const mapLang = async (id) => { // 🔤 the Editor may choose another language for one map
    setLangWait(true); setLangErr("");
    try { const m = await mapInLang(value, id, texts ? texts[at] || "" : sceneText); set({ lang: id, places: m.places || value.places, who: m.who ?? value.who, own: id !== lang }); } catch (e) { setLangErr(e.message); }
    setLangWait(false);
  };
  const isMap = value.id === "map", isCity = value.id === "model";
  const set = (p) => onChange({ ...value, ...p });
  return (
    <div id={texts ? "shot-picker" : undefined} className="grid min-w-0 grid-cols-1 gap-3">
      {isMap ? <MapLook value={value} /> : isCity ? <CityLook value={{ ...value, lang }} /> : <img src={shotPoster(value)} alt={shotWords(value)} className="aspect-video w-full max-w-md rounded-xl bg-black object-cover" />}
      <Pick label="Which 3D scene?" list={SHOTS.map((s) => [s.id, `${s.icon} ${s.name}`, s.note])} value={value.id} onPick={(id) => set({ id, ...(id === "map" ? { lang: value.own ? value.lang : lang, places: value.places || [], fresh: value.id !== "map" || value.fresh, who: value.who ?? (RSF.test(texts ? texts[at] || "" : sceneText) ? rsfName(lang) : "") } : { flag: value.flag || "none", light: value.light === "night" && (WORLD_OPTS[id] && !["cars", "battle", "bridge"].includes(id)) ? "evening" : value.light || "morning", size: value.size || "many", force: value.force || "wrap", ...(WORLD_OPTS[id] || WORLD_OPTS[value.id] || id === "model" || value.id === "model" ? { place: undefined, kind: undefined, act: undefined, cam: undefined } : {}) }) })} />
      {isMap && !easy && <label className="text-sm font-bold text-muted">🔤 Language of the names on the map<select className="input mt-1 block !w-auto py-2 text-base text-ink" disabled={langWait} value={value.lang || lang} onChange={(e) => mapLang(e.target.value)}>{MAP_LANGS.map(([id, name]) => <option key={id} value={id}>{name}{id === lang ? " (like the film)" : ""}</option>)}</select>{langWait && <span className="ml-2">⏳ Writing the names…</span>}</label>}
      {isCity && <CityPick value={value} onChange={set} lang={lang} />}
      {langErr && <p role="alert" className="text-sm font-bold text-accent">⚠️ {langErr}</p>}
      {isMap && <MapPlaces value={value} onChange={set} lang={lang} text={texts ? texts[at] || "" : sceneText} />}
      {isMap && (value.places || []).some((p) => p.role === "attack") && <Pick label="Who drives along the road and the red arrows?" list={CARS} value={carsOf(value)} onPick={(cars) => set({ cars })} />}
      {isMap && (value.places || []).some((p) => p.role === "attack") && carsOf(value) !== "none" && <label className="text-sm font-bold text-muted">Whose name goes with the vehicles? (you can leave it empty)<input className="input mt-1 block max-w-xs py-1 font-geez text-base text-ink" maxLength={24} placeholder="RSF" value={value.who || ""} onChange={(e) => set({ who: e.target.value })} /></label>}
      {isMap && (value.places || []).length > 0 && <Pick label="From which side does the camera look?" list={[["south", "⬆️ From the south"], ["north", "⬇️ From the north"], ["west", "➡️ From the west"], ["east", "⬅️ From the east"]]} value={value.view || "south"} onPick={(view) => set({ view })} />}
      {value.id === "convoy" && <Pick label="Where is the camera?" list={CAMS} value={value.cam || "gate"} onPick={(cam) => set({ cam })} />}
      {value.id === "convoy" && <Pick label="How many?" list={SIZES} value={value.size} onPick={(size) => set({ size })} />}
      {value.id === "convoy" && <Pick label="What do they wear?" list={FORCES} value={value.force} onPick={(force) => set({ force })} />}
      {WORLD_OPTS[value.id] && Object.entries(WORLD_OPTS[value.id]).filter(([k]) => !(k === "act" && value.kind === "drone") && !(k === "force" && EMPTY_ACTS.includes(worldShot(value).act))).map(([k, [label, l]]) => <Pick key={value.id + k} label={label} list={l} value={worldShot(value)[k]} onPick={(v) => set({ [k]: v })} />)}
      {!isMap && <Pick label="Light" list={worldNight(value) ? [...LIGHTS, NIGHT] : LIGHTS} value={cleanShot(value).light} onPick={(light) => set({ light })} />}
      <div className="flex flex-wrap gap-4">
        {!isMap && !isCity && !WORLD_OPTS[value.id] && <label className="text-sm font-bold text-muted">The flag at the gate<select className="input mt-1 block !w-auto py-2 text-base text-ink" value={value.flag} onChange={(e) => set({ flag: e.target.value })}>{FLAGS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>}
        {texts && texts.length > 1 && <label className="w-full min-w-0 text-sm font-bold text-muted sm:w-auto">On which scene?<select className="input mt-1 block !w-auto max-w-full py-2 text-base text-ink" value={at} onChange={(e) => onAt(Number(e.target.value))}>{texts.map((t, i) => <option key={i} value={i}>{i + 1}. {(t || "").slice(0, 38)}</option>)}</select></label>}
      </div>
      <p className="text-sm"><b>{owner ? `👑 our cost about ${money(shotCostUsd(cleanShot(value)))}` : `+ ${money(shotPrice(cleanShot(value), kind))}`}</b> <span className="text-muted">· {shotSecs(value)} seconds{isMap ? ": through the clouds, low along the road, then the attacks from above" : isCity ? ": the houses grow out of the ground, then the camera moves around the town. This picture is a drawing of it; the film is real 3D" : WORLD_OPTS[value.id] ? ". The picture here is a sample; your film gets the light you chose" : value.id === "convoy" && value.cam && value.cam !== "gate" ? ". The picture here is a sample; your film gets the number, clothes, light and flag you chose" : ", the camera comes down to the gate at the end"}. Your film shows “3D reconstruction · made with AI” on this scene.{value.force === "army" && value.id === "convoy" && value.light !== "morning" ? " The picture here shows the morning; your film gets the light you chose." : value.light === "night" && !WORLD_OPTS[value.id] ? " The picture here shows the evening; your film gets the night, with headlights." : ""}</span></p>
      {children}
    </div>
  );
}

function SoundTick({ on, set }) { // 🔊 Dec 30
  return <label className="mt-2 flex items-start gap-2 text-sm font-bold"><input type="checkbox" className="mt-1 h-4 w-4 shrink-0" checked={on} onChange={(e) => set(e.target.checked)} /><span>🔊 With its sounds<span className="block text-xs text-muted">Guns, the explosion or the fire, softly under the narrator.</span></span></label>;
}

// 🕔 Dec 30 (Fik: "clock"): the hour on the screen, top left, on any scene. The page only offers an hour that stands in the scene's own words; the customer can write any.
export const clockIn = (t) => ((t || "").match(/(?:^|[^\d:.])((?:[01]\d|2[0-4]):[0-5]\d(?:\s?[ap]\.?m\b\.?)?|\d:[0-5]\d\s?[ap]\.?m\b\.?)(?![\d:])/i) || [])[1] || "";
export function ClockBox({ scene, onClock }) {
  const now = scene.clock || null, said = clockIn(scene.text);
  if (!now) return (
    <p className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
      {said && <button type="button" className="chip font-bold" onClick={() => onClock({ time: said, label: "" })}>🕔 This scene says {said}: show it as a clock</button>}
      <button type="button" className="text-left font-extrabold text-brand" onClick={() => onClock({ time: "", label: "" })}>🕔 {said ? "Another hour" : "Show a clock on the screen"}</button></p>);
  const bad = Boolean(now.time) && !/\d/.test(now.time);
  return (
    <div className="mt-3 rounded-2xl border-2 border-line p-3" data-clock>
      <p className="mb-2 text-sm font-extrabold">🕔 A clock at the top left</p>
      <div className="flex flex-wrap items-center gap-3">
        {now.time && !bad && <div aria-hidden="true" className="rounded border-l-4 border-accent bg-[#102542] px-4 py-2 text-white"><b className="block font-geez text-2xl">{now.time}</b>{now.label && <span className="font-geez text-sm">{now.label}</span>}</div>}
        <label className="text-sm font-bold text-muted">The hour<input className="input mt-1 block !w-32 py-2 font-geez text-base text-ink" maxLength={12} placeholder="05:00" value={now.time} onChange={(e) => onClock({ ...now, time: e.target.value })} /></label>
        <label className="min-w-0 flex-1 text-sm font-bold text-muted">A small line under it (you can leave it empty)<input className="input mt-1 block w-full py-2 font-geez text-base text-ink" maxLength={32} placeholder="Friday, December 25" value={now.label || ""} onChange={(e) => onClock({ ...now, label: e.target.value })} /></label>
      </div>
      {bad && <p role="alert" className="mt-2 text-sm font-bold text-accent">⚠️ Write the hour with numbers, for example 05:00.</p>}
      {!now.time && <p className="mt-2 text-sm font-bold text-muted">Write the hour, for example 05:00 or 2:00 AM. An empty clock is not shown.</p>}
      <button type="button" className="btn-line mt-2 py-1.5 text-sm" onClick={() => onClock(null)}>✕ Remove the clock</button>
    </div>);
}

export function ShotBox({ scene, onChange, onWhole, onSound, onMaybe = null, onRemove, kind, owner, gate, lang, easy = false, twins = [] }) { // one scene in the Editor (new + edit) and in "Your video" of the Easy chat
  const now = scene.footage?.shot || null;
  const [draft, setDraft] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const use = async () => {
    if (gate?.()) return;
    setBusy(true); setErr("");
    try { onChange(await makeShot(now && scene.footage.sound !== true && draft.act === now.act ? { ...draft, sound: false } : draft, wantsWhole(cleanShot(draft), scene.text, lang), { lang, text: scene.text || "" })); setDraft(null); } catch (e) { setErr(e.message); }
    setBusy(false);
  };
  if (draft) return (
    <div className="mt-3 rounded-2xl border-2 border-brand p-3">
      <p className="mb-2 text-sm font-extrabold">🛠️ A 3D scene <button type="button" aria-label="Close" className="float-right px-2 text-muted" onClick={() => setDraft(null)}>✕</button></p>
      <ShotPicker value={draft} onChange={(v) => { setDraft(v); setErr(""); }} kind={kind} owner={owner} lang={lang} easy={easy} sceneText={scene.text || ""}>
        <div className="flex flex-wrap items-center gap-3"><button type="button" className="btn-brand py-2" disabled={busy} onClick={use}>{busy ? "⏳ One moment…" : now ? "✅ Change it" : "✅ Use this 3D scene"}</button><MotionHelp kind={kind} /></div>
        {err && <p role="alert" className="text-sm font-bold text-accent">⚠️ {err}</p>}
      </ShotPicker>
    </div>
  );
  if (now) return (
    <div className="mt-3 rounded-2xl border-2 border-good p-3">
      <p className="text-sm font-extrabold">🛠️ 3D scene · {shotWords(now)}</p>
      {now.id === "map" ? <div className="mt-2 max-w-sm"><MapLook value={now} /></div> : now.id === "model" ? <div className="mt-2 max-w-sm"><CityLook value={now} /></div> : <img src={shotPoster(now)} alt="" className="mt-2 aspect-video w-full max-w-sm rounded-lg bg-black object-cover" />}
      {speakSecs(scene.text, lang) < shotSecs(now) && <WholeTick on={Boolean(scene.footage.whole)} set={onWhole} says={Math.max(3, Math.round(speakSecs(scene.text, lang)))} full={shotSecs(now)} />}
      {SOUND_ACTS.includes(now.act) && onSound && <SoundTick on={Boolean(scene.footage.sound)} set={onSound} />}
      {onMaybe && <label className="mt-2 flex items-start gap-2 text-sm font-bold"><input type="checkbox" className="mt-1 h-4 w-4 shrink-0" checked={Boolean(scene.footage.maybe)} onChange={(e) => onMaybe(e.target.checked)} /><span>This did not happen (a plan, a fear or a question)<span className="block text-xs text-muted">The film then says “Scenario”, not “3D reconstruction”.</span></span></label>}
      <p className="mt-1 text-xs font-bold text-muted">It moves in your finished film. This is a still picture of it.{twins.length > 0 ? ` The same 3D film shows another moment on scene ${twins.slice(0, 4).join(", ")}: paid once.` : ""}</p>
      <div className="mt-2 flex flex-wrap gap-2"><button type="button" className="btn-line py-1.5 text-sm" onClick={() => setDraft({ ...now, ...(scene.footage.own_lang ? { own: true } : {}) })}>✏️ Change</button><button type="button" className="btn-line py-1.5 text-sm" onClick={onRemove}>✕ Remove the 3D scene</button></div>
    </div>
  );
  return <button type="button" className="mt-2 block text-left text-sm font-extrabold text-brand" onClick={() => setDraft({ ...FIRST_SHOT })}>🛠️ Use a 3D scene</button>;
}

// 🤖🛠️ Dec 30 (Fik: "the chat box should select which one is attack, which one is places… automated"): our AI read the story and picked these scenes.
// The customer sees each one, can remove or change it, and says yes once. The same card in the Easy chat, the Editor and an edit.
// every = the whole film in 3D: one offer for every scene, {part, first} say which moment of a 3D film it shows
export async function findShots(lang, kind, scenes, more = false, alive = () => true, every = false) { // -> [{n, tag, why, best, shot}] (10 to 60 seconds)
  let r = await startShots(lang, kind, scenes, more, every), lost = 0;
  const id = r.id;
  for (let k = 0; k < (every ? 110 : 75) && r.status === "working" && alive(); k++) {
    await new Promise((z) => setTimeout(z, 2000));
    try { r = await getShots(id); lost = 0; } catch (e) { if ((lost += 1) > 4) throw e; } // (a short lost connection is no failure)
  }
  if (r.status !== "done") throw new Error(r.error || "Our AI could not pick 3D scenes right now. Please try again.");
  const missing = r.lost || []; // 🗺️ Dec 31: places we could not find: never silent
  let map = false; // (a whole film in 3D: only its first map plays from beginning to end, or the film gets long breaks)
  return Object.assign((r.shots || []).map((x) => { if (!every) return x; const go = x.shot.id === "map" && !map; map = map || go; return { ...x, every, whole: go && wantsWhole(x.shot, scenes[x.n - 1]?.text, lang) }; }), { lost: missing });
}
export const shotFilms = (list) => shotsOnce(list.map((x) => cleanShot(x.shot))); // the different 3D films: only these are drawn and paid
export const shotsPay = (list, kind, owner) => { const usd = shotFilms(list).reduce((n, x) => n + (owner ? shotCostUsd(x) : shotPrice(x, kind)), 0); return `${owner ? "👑 " : "+ "}${money(usd)}`; };
export const shotsWait = (list) => { const m = shotFilms(list).reduce((n, x) => n + shotMin(x), 0), t = shotsWork(m) ? m / 4 + 8 : m; return t < 90 ? `~${Math.round(t)} min more` : `~${Math.round(t / 6) / 10} hours more`; }; // (much 3D: up to 4 machines draw together)
function WholeTick({ on, set, says, full }) { // 🗺️ the scene is shorter than its 3D film
  return (
    <label className="mt-2 flex items-start gap-2 text-sm font-bold"><input type="checkbox" className="mt-1 h-4 w-4 shrink-0" checked={on} onChange={(e) => set(e.target.checked)} />
      <span>Show the whole 3D film ({full} s)<span className="block text-xs text-muted">{on ? `The narrator speaks about ${says} s, then the music plays until the film ends.` : `The narrator speaks about ${says} s, so only the last ${says} s of the film are shown.`}</span></span></label>
  );
}
const PART_SAYS = { start: "its beginning", mid: "its middle", close: "closer" };
export function ShotOffers({ offers, off, setOff, onShot, onWhole, texts, kind, owner, lang, easy = false }) {
  const [open, setOpen] = useState(null), [all, setAll] = useState(false);
  const show = all || offers.length <= 8 ? offers : offers.slice(0, 6), twin = (x) => offers.find((y) => y.n < x.n && !off[y.n] && shotKey(cleanShot(y.shot)) === shotKey(cleanShot(x.shot)));
  return (
    <div className="mt-3 grid min-w-0 grid-cols-1 gap-3">
      {show.map((x) => { const gone = Boolean(off[x.n]), full = shotSecs(x.shot), says = Math.round(speakSecs(texts[x.n - 1], lang)), again = twin(x), whole = x.whole ?? wantsWhole(x.shot, texts[x.n - 1], lang); return (
        <div key={x.n} className={`min-w-0 rounded-2xl border-2 p-3 ${gone ? "border-line opacity-60" : "border-good"}`}>
          <p className="text-base font-extrabold">{gone ? "✕ Not in 3D" : "✅"} Scene {x.n} · {x.tag}{x.maybe ? " · Scenario (it did not happen)" : ""}</p>
          {open === x.n ? (
            <div className="mt-2"><ShotPicker value={x.shot} onChange={(v) => onShot(x.n, v)} kind={kind} owner={owner} lang={lang} easy={easy} sceneText={texts[x.n - 1] || ""}><button type="button" className="btn-brand justify-self-start py-1.5" onClick={() => setOpen(null)}>✓ Done</button></ShotPicker></div>
          ) : (
            <div className="mt-2 grid min-w-0 gap-3 sm:grid-cols-[250px_1fr]">
              {x.shot.id === "map" ? <MapLook value={x.shot} big={2} /> : x.shot.id === "model" ? <CityLook value={x.shot} /> : <img src={shotPoster(x.shot)} alt={shotWords(x.shot)} className="aspect-video w-full rounded-xl bg-black object-cover" />}
              <div className="min-w-0"><p className="font-geez text-sm font-bold">{shotWords(cleanShot(x.shot))}</p>
                <p className="mt-1 line-clamp-2 font-geez text-sm text-muted">“{texts[x.n - 1] || ""}”</p>
                {!gone && says > 0 && says < full && <WholeTick on={whole} set={(v) => onWhole(x.n, v)} says={says} full={full} />}
                <p className="mt-1 text-sm font-bold">{again ? `Free: the same 3D film as scene ${again.n}${x.part ? `, ${PART_SAYS[x.part]}` : ""}` : shotsPay([x], kind, owner)}</p>
                <p className="mt-1 flex flex-wrap gap-4"><button type="button" className="text-sm font-extrabold text-brand underline" onClick={() => setOff((o) => ({ ...o, [x.n]: !o[x.n] }))}>{gone ? "↩ Bring it back" : "✕ Remove"}</button>
                  {!gone && <button type="button" className="text-sm font-extrabold text-brand underline" onClick={() => setOpen(x.n)}>✏️ Change</button>}</p></div>
            </div>)}
        </div>); })}
      {show.length < offers.length && <button type="button" className="btn-line justify-self-start py-2" onClick={() => setAll(true)}>👁️ Show all {offers.length} scenes</button>}
      {all && offers.length > 8 && <button type="button" className="btn-line justify-self-start py-2" onClick={() => setAll(false)}>Show fewer</button>}
    </div>
  );
}

// ❓ the guide: three tabs, one picture each, plain words
const GUIDE = [
  { id: "ai", tab: "🎥 AI video", how: "Our AI looks at your picture and guesses how it moves.", yes: ["People, faces and feelings", "Animals, water, streets, daily life", "Any story: it needs only your words"], no: ["An exact number of cars or soldiers", "The same truck in every scene", "Showing how a machine works"] },
  { id: "3d", tab: "🛠️ 3D motion", how: "Real models that we built, filmed with a camera. Nothing is guessed.", yes: ["How something happened: an attack, a drone strike, a bridge that falls, by day or at night", "Where it happened: a 3D map with roads and arrows", "Many vehicles at the same time", "The right flag, and the same vehicles every time"], no: ["Close faces and feelings", "Things we have not built yet, like trains, animals or a real building of your town"] },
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
        {tab === "3d" && <p className="mt-1 text-xs text-muted">Map data: land heights from Terrain Tiles (Mapzen / Tilezen; SRTM, GMTED2010, ETOPO1 and other public data), borders and water from Natural Earth, positions of places from GeoNames (CC BY 4.0), © OpenStreetMap contributors and Wikipedia.</p>}
      </div>
    </div>
  );
}
export function MotionHelp({ kind, className = "text-sm font-extrabold text-brand underline", label = "❓ AI video or 3D? Which one for what" }) {
  const [open, setOpen] = useState(false);
  return (<>
    <button type="button" className={className} onClick={() => setOpen(true)}>{label}</button>
    {open && <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/75 p-4 sm:items-center" onClick={() => setOpen(false)}>
      <div role="dialog" aria-label="AI video or 3D?" className="card w-full max-w-xl p-5 text-left" onClick={(e) => e.stopPropagation()}>
        <div className="mb-3 flex items-center justify-between gap-3"><h3 className="text-xl font-bold">AI video or 3D?</h3><button type="button" className="rounded-xl border-2 border-line px-3 py-1 font-extrabold" onClick={() => setOpen(false)}>✕ Close</button></div>
        <MotionGuide kind={kind} />
      </div></div>}
  </>);
}
