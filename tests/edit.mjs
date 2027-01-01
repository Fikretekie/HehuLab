// 🤖 Robot customer for an EDIT of a finished video (Dec 30): the chatbot, what stays, prices, 3D map, free clips, picture check, Done.
// Run before every push:  npx next build && node tests/edit.mjs
// Pretend server: nothing is paid, nothing leaves this computer. Needs playwright (PLAYWRIGHT=/path/to/playwright/index.mjs).
import fs from "fs"; import http from "http"; import path from "path"; import { fileURLToPath } from "url";
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, "../out"), SHOTS = process.env.SHOTS || "";
const KEY = fs.readFileSync(path.join(here, "../components/studioApi.js"), "utf8").match(/KEY_STORE\s*=\s*"([^"]+)"/)[1];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json" };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]), f = path.join(root, u.endsWith("/") ? `${u}index.html` : u);
  if (u === "/studio-config.json") return r.end('{"api":"https://api.test"}');
  fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader("content-type", TYPES[path.extname(f)] || "application/octet-stream"); r.end(d); });
}).listen(4100);
const exe = ["/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", "/opt/pw-browsers/chromium-1243/chrome-linux/chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"].find((e) => fs.existsSync(e));
const b = await chromium.launch(exe ? { executablePath: exe } : {});
const TI = "ኩሉ ዓይኒ ናብ ጋላባት እዩ ዝጥምት ዘሎ።\n\nሰራዊት ሱዳን ናብ ዶካ ገጹ ይምለስ ኣሎ። እቲ ውግእ ኣብ ዶብ እዩ።\n\nናይ ሎሚ ዜና ከምዚ ይመስል።";
const AM = "ሰዎች በመንገድ ላይ ነበሩ። ከተማው ውስጥ ብዙ ሰው አለ። ይህ ታሪክ እውነት ነው።";
const EN = "The goat went to the market. It was happy and it ate all of the bread.";
let bad = 0;
const ok = (yes, what) => { if (!yes) bad++; console.log(yes ? "  ✅" : "  ❌", what); };

const shots = { asked: [], list: [], fail: false }; // 🤖🛠️ Dec 30: what the pretend AI picks for 3D
async function open(w, h, url, me = {}) {
  const ctx = await b.newContext({ viewport: { width: w, height: h } }), hehu = [], wrote = [];
  const cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
  await ctx.route("https://api.test/**", async (r) => {
    const q = r.request(), u = q.url().replace("https://api.test", ""), m = q.method(); let a = {};
    if (m === "OPTIONS") return r.fulfill({ status: 200, headers: cors });
    if (u === "/studio/me" || u === "/studio/admin/me") a = { email: "f@x", name: "Fik", admin: true, role: "owner", areas: ["overview"], can_order: true, status: "approved", plan: "", brand: {}, ...me };
    else if (u === "/studio/me/draft") a = m === "POST" ? { ok: true } : { draft: null, previous: null };
    else if (u === "/studio/voices") a = { voices: [{ id: "w5", name: "Senait", sex: "f", public: true }, { id: "m1", name: "Liban", sex: "m", public: true }] };
    else if (u === "/studio/hehu") { hehu.push(q.postData()); a = SAY.shift() || { say: "ok", actions: [] }; } // (an AI that forgets: the page must not)
    else if (u === "/studio/write") { wrote.push(JSON.parse(q.postData())); a = JSON.parse(q.postData()).mode === "scene" ? { text: "መራኽብ ናብ ወደብ ባጽዕ ኣትየን ኣለዋ።", draw: "ships" } : { title: "Keren", scenes: [{ text: "ከረን ጽብቕቲ ከተማ እያ።", draw: "x" }, { text: "ዕዳጋኣ ዓቢ እዩ።", draw: "x" }] }; }
    else if (u === "/studio/titles") a = { titles: ["A", "B"] };
    else if (u === "/studio/footage") a = { id: "abcdefabcdef", status: "done", offers: CLIPS, libs: ["Wikimedia"] };
    else if (/^\/studio\/jobs\/[^/]+\/edit$/.test(u)) a = EDIT;
    else if (u === "/studio/places") { const d = JSON.parse(q.postData()); a = d.side ? { places: d.side.map((x) => ({ ...x, cc: x.cc || "SD" })) } : d.city ? (d.city.q ? { found: true, name: "ኣስመራ", lat: 15.3353, lon: 38.9411, cc: "ER" } : JSON.parse(fs.readFileSync(new URL("./city_sample.json", import.meta.url)))) : d.names ? { names: d.names.map((n) => (n && d.lang === "so" ? `So ${d.names.indexOf(n) + 1}` : n)), left: [] } : PLACES; }
    else if (u === "/studio/picture/check") { checked.push(JSON.parse(q.postData()).items); a = { id: "cccccccccccc", total: 1, checked: 1, done: true, problems: [{ n: 2, why: "The narrator talks about ships" }] }; }
    else if (u === "/studio/music") a = { tracks: [] };
    else if (u === "/studio/shots") { shots.asked.push(JSON.parse(q.postData())); a = { id: "aaaaaaaaaaaa", status: "working" }; }
    else if (u.startsWith("/studio/shots/")) a = shots.fail ? { status: "failed", error: "x" } : { id: "aaaaaaaaaaaa", status: "done", shots: shots.list };
    else if (u === "/studio/graphics") a = { id: "bbbbbbbbbbbb", status: "working" };
    else if (u.startsWith("/studio/graphics/")) a = { status: "done", graphics: [] };
    else if (u === "/studio/uploads") a = { key: "studio/uploads/scene3d-1.jpg", url: "https://api.test/put", upload: "https://api.test/put" };
    return r.fulfill({ status: 200, headers: { ...cors, "content-type": "application/json" }, body: JSON.stringify(a) });
  });
  const p = await ctx.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 160)}`));
  await ctx.addInitScript((k) => { localStorage.setItem(k, "beta"); localStorage.setItem("hehu-ui-mode", "easy"); }, KEY);
  await p.goto(`http://localhost:4100${url}`); await p.waitForTimeout(1800);
  return { p, ctx, hehu, wrote };
}
const box = (p) => p.locator("textarea").first();
const say = async (p, t) => { await box(p).fill(t); await box(p).press("Enter"); await p.waitForTimeout(900); };
const last = async (p) => (await p.locator("main").innerText());
const wantsKind = (t) => /What do you want to make\?|What kind of video/.test(t.slice(t.lastIndexOf("👉") - 700)); 
const narr = (t) => /Who should narrate|Which voice should narrate/.test(t);


const checked = [], SAY = [], PLACES = { places: [{ name: "ጎንደር", lat: 12.6, lon: 37.47, role: "road" }, { name: "ጋላባት", lat: 12.97, lon: 36.15, role: "attack" }], lost: [], no_start: false };
const CLIPS = [{ n: 3, clip: { id: "x1", title: "Border road", credit: "A / Pixabay", seconds: 9, play: "", thumb: "/images/3d/map.jpg", shows: "a road" } }];
const PIC = ["map", "war", "cam-clouds", "border-noon"].map((x, i) => ({ key: `studio/uploads/prev-${i}.jpg`, url: `/images/3d/${x}.jpg` }));
const SC = ["ኩሉ ዓይኒ ናብ ጋላባት እዩ ዝጥምት ዘሎ።", "ሰራዊት ሱዳን ናብ ዶካ ገጹ ይምለስ ኣሎ።", "ናይ ሎሚ ዜና ከምዚ ይመስል።", "እቲ ውግእ ኣብ ዶብ እዩ።"].map((text, i) => ({ text, image: PIC[i].key, motion: i === 1, prompt: i === 1 ? "soldiers" : "", what_moves: i === 1 ? "they walk" : "", draw: "", seconds: 5, headline: "", sub: "", gentle: false, move: null, points: [], date: "", gfx: null }));
const EDIT = { id: "1229-030930-0ad54b", style: "docu", lang: "ti", title: "T", voice: "w5", speed: 1, subtitles: true, subs: "spoken", quality: "hd", scenes: SC, pics: PIC, clips_kept: [1] };
for (const [w, h, size] of [[1280, 900, "computer"], [390, 844, "phone"]]) {
  console.log(`\n${size} · Easy edit`); checked.length = 0; SAY.length = 0;
  const { p, ctx, hehu, wrote } = await open(w, h, "/studio/create/?edit=1229-030930-0ad54b");
  const shot = async (n) => { if (SHOTS) await p.screenshot({ path: `${SHOTS}/edit_${n}_${size}.png` }); };
  const tell = async (t) => { await p.getByLabel("What should change?").fill(t); await p.getByRole("button", { name: "Send" }).click(); await p.waitForTimeout(1500); };
  let t = await last(p);
  ok(/Tell Hehu what to change/.test(t) && /Tap a scene to change it/.test(t), "the chatbot and the scene list are there"); ok(/Nothing is changed yet/.test(t), "nothing changed, nothing to pay");
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing is wider than the screen"); await shot("start");
  SAY.push({ say: "I gave scene 2 new words.", actions: [{ do: "change_words", n: 2, how: "about ships" }] });
  await tell("scene 2 should talk about ships"); t = await last(p);
  const st = JSON.parse(hehu[0]).state; ok(st.editing && st.scene_words.length === 4 && /\[AI video\]/.test(st.scene_words[1]), "the AI hears that it is an edit, with every scene");
  ok(wrote.length === 1 && /New words for scene 2/.test(t), "it changes the words"); ok(/1 of 4 scenes are made again/.test(t) && /1 AI clip stays/.test(t) && !/made new/.test(t), "the AI clip stays: said before Make");
  ok(/Scene 2 has new words, but its old picture/.test(t), "it asks if the old picture still fits"); await shot("words");
  await p.getByRole("button", { name: /Check this picture/ }).click(); await p.waitForTimeout(1200); t = await last(p);
  ok(checked[0]?.length === 1 && checked[0][0].n === 2, "only that picture is checked"); ok(/talks about ships/.test(t) && /Picture of 1/.test(t) && /Picture of 3/.test(t), "Fix, or the picture of the scene before / after"); await shot("check");
  await p.getByRole("button", { name: /Picture of 3/ }).click(); await p.waitForTimeout(400);
  SAY.push({ say: "I look for real clips.", actions: [{ do: "find_clips" }] }); await tell("real footage please"); await p.waitForTimeout(1200); t = await last(p);
  ok(/I found 1 for your film/.test(t) && /Add this clip/.test(t), "free real clips: found, easy to see"); await shot("clips");
  await p.getByRole("button", { name: /No, thanks/ }).click();
  shots.list = [{ n: 4, tag: "🎯 Attack", best: 5, shot: { id: "map", lang: "ti", places: PLACES.places, force: "wrap", who: "ኣር ኤስ ኤፍ" } }];
  SAY.push({ say: "I read the scenes for 3D.", actions: [{ do: "pick_3d" }] }); await tell("put the attack in 3D"); await p.waitForTimeout(3500); t = await last(p);
  ok(/Scene 4 · 🎯 Attack/.test(t) && /Show the whole 3D film \(14 s\)/.test(t), "3D: it picks the attack, the whole map is offered"); await p.getByRole("button", { name: /Add this 3D scene/ }).click(); await p.waitForTimeout(2500); t = await last(p); ok(/1 in your film/.test(t), "3D is in"); await shot("3d");
  await p.locator("#scene-1").click(); await p.waitForTimeout(500); ok(await p.locator("[data-done='1']").count() === 1, "✓ Done at the bottom of the open scene");
  await p.getByRole("button", { name: /Use a 3D scene/ }).first().click(); await p.getByRole("button", { name: /3D map/ }).last().click(); await p.waitForTimeout(300); t = await last(p); ok(/From where to where/.test(t), "the map asks: from where to where?");
  await p.getByLabel(/Starts at/).fill("ጎንደር"); await p.getByLabel(/Attacked places/).fill("ጋላባት"); await p.getByRole("button", { name: /Make my map/ }).click(); await p.waitForTimeout(900);
  ok(await p.getByLabel("What is place 2?").inputValue() === "attack" && await p.getByLabel("What is place 1?").inputValue() === "road", "road and attack are set by themselves"); await shot("map");
  await p.getByRole("button", { name: /^🔥 Battle/ }).last().click(); await p.getByRole("button", { name: "🛩️ Drone strike" }).last().click(); await p.getByRole("button", { name: "🌙 Night" }).last().click(); await p.waitForTimeout(400); t = await last(p); // 🔥 Dec 30
  ok(/What happens\?/.test(t) && !/What do they wear\?/.test(t), "battle: gunfire, burning, drone strike, retreat; no clothes question when nobody is there"); await shot("battle");
  await p.getByRole("button", { name: /Use this 3D scene/ }).last().click(); await p.waitForTimeout(1500); t = await last(p); ok(/battle · drone strike/i.test(t) && /With its sounds/.test(t), "the drone strike is on the scene, with its sounds");
  await p.getByRole("button", { name: /Show a clock on the screen/ }).first().click(); await p.getByLabel("The hour").fill("05:00"); await p.waitForTimeout(300); await shot("clock"); ok(/A clock at the top left/.test(await last(p)), "a clock on the scene");
  SAY.push({ say: "The clock is on.", actions: [{ do: "set_clock", n: 3, time: "02:00", label: "ለይቲ" }] }); await tell("show 02:00 on scene 3"); ok(/A clock with 02:00 is on scene 3/.test(await last(p)), "the chatbot sets a clock");
  await p.locator("[data-done='3']").click(); await p.waitForTimeout(300); ok(await p.locator("[data-done]").count() === 0, "Done closes the scene"); await ctx.close();
}
{
  console.log("\nEditor edit"); const { p, ctx } = await open(1280, 900, "/studio/create/?edit=1229-030930-0ad54b"); await p.getByRole("button", { name: /Editor/ }).first().click(); await p.waitForTimeout(500);
  ok(await p.locator("[data-done]").count() === 4, "every scene has ✓ Done"); await p.locator("[data-done='3']").click(); await p.waitForTimeout(300); ok(await p.locator("[data-done]").count() === 3 && /✅ done/.test(await last(p)), "Done folds it"); await p.locator("#scene-3").click(); await p.waitForTimeout(300); ok(await p.locator("[data-done]").count() === 4, "a tap opens it again");
  await p.getByRole("button", { name: /Use a 3D scene/ }).first().click(); await p.getByRole("button", { name: /City model/ }).last().click(); await p.waitForTimeout(300); // 🏙️ Jan 1
  await p.getByPlaceholder(/Fiat Tagliero/).fill("ኣስመራ"); await p.keyboard.press("Enter"); await p.waitForTimeout(2500); const cityCv = p.locator("[data-city-look] canvas").last();
  ok(await cityCv.evaluate((c) => { const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data; const s = new Set(); for (let k = 0; k < d.length; k += 4000) s.add(`${d[k] >> 4},${d[k + 1] >> 4},${d[k + 2] >> 4}`); return s.size > 12; }), "City model: the town is drawn before paying"); if (SHOTS) { fs.writeFileSync(`${SHOTS}/city.jpg`, Buffer.from((await cityCv.evaluate((c) => c.toDataURL("image/jpeg", 0.9))).split(",")[1], "base64")); await cityCv.scrollIntoViewIfNeeded(); await p.screenshot({ path: `${SHOTS}/city_picker.png` }); }
  await p.getByRole("button", { name: /Town center/ }).last().click(); await p.getByRole("button", { name: /Glides down/ }).last().click(); await p.getByRole("button", { name: /Use this 3D scene/ }).last().click(); await p.waitForTimeout(3000); ok(/City model · ኣስመራ · glides down/.test(await last(p)), "the city model is on the scene");
  await p.getByRole("button", { name: /Use a 3D scene/ }).first().click(); await p.getByRole("button", { name: /3D map/ }).last().click(); await p.waitForTimeout(300); // 🔤 Dec 31: the Editor chooses the language of a map
  await p.getByLabel(/Starts at/).fill("ጎንደር"); await p.getByRole("button", { name: /Make my map/ }).click(); await p.waitForTimeout(600); const langs = p.getByLabel(/Language of the names on the map/); ok(await langs.inputValue() === "ti", "a map starts in the film's language");
  await langs.selectOption("so"); await p.waitForTimeout(600); ok(await p.getByLabel("Name of place 1").inputValue() === "So 1" && await p.getByLabel("Name of place 2").inputValue() === "So 2", "Somali picked → the names are Somali"); if (SHOTS) await p.screenshot({ path: `${SHOTS}/map_lang.png` });
  ok(await p.getByRole("button", { name: /Every scene in 3D/ }).count() === 1, "the Editor has “Every scene in 3D”");
  ok(await p.locator("[data-free-clips]").count() === 1 && await p.locator("[data-edit-chat]").count() === 1, "chat + free clips are in the Editor too"); if (SHOTS) await p.screenshot({ path: `${SHOTS}/edit_editor.png` }); await ctx.close();
}
await b.close(); srv.close();
console.log(bad ? `\n❌ ${bad} problem(s): do NOT push` : "\n✅ Editing a finished video works"); process.exit(bad ? 1 : 0);
