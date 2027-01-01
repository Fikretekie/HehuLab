// 🤖 Robot customer for the Easy chat (Dec 29, Fik: "if you keep forgetting, build a script"). It opens EVERY kind of video like a real customer and
// fails when the chat asks for something it knows already. Run before every push:  npx next build && node tests/easy_chat.mjs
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

const places = []; // 🔤 what the page asked about names of places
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
    else if (u === "/studio/hehu") { hehu.push(q.postData()); a = { say: "What kind of video do you want?", chips: ["📰 News", "🎞️ A documentary"], actions: [] }; } // (an AI that forgets: the page must not)
    else if (u === "/studio/write") { wrote.push(JSON.parse(q.postData())); a = { title: "Keren", scenes: [{ text: "ከረን ጽብቕቲ ከተማ እያ።", draw: "x" }, { text: "ዕዳጋኣ ዓቢ እዩ።", draw: "x" }] }; }
    else if (u === "/studio/titles") a = { titles: ["A", "B"] };
    else if (u === "/studio/footage") a = { id: "abcdefabcdef", status: "done", offers: [] };
    else if (u === "/studio/music") a = { tracks: [] };
    else if (u === "/studio/shots") { shots.asked.push(JSON.parse(q.postData())); a = { id: "aaaaaaaaaaaa", status: "working" }; }
    else if (u.startsWith("/studio/shots/")) a = shots.fail ? { status: "failed", error: "x" } : { id: "aaaaaaaaaaaa", status: "done", shots: shots.list };
    else if (u === "/studio/places") { const d = JSON.parse(q.postData()); places.push(d); a = d.side ? { places: d.side.map((x) => ({ ...x, cc: x.cc || "SD" })) } : d.city ? (d.city.q ? { found: true, name: "ኣስመራ", lat: 15.3353, lon: 38.9411, cc: "ER" } : JSON.parse(fs.readFileSync(new URL("./city_sample.json", import.meta.url)))) : d.q ? { found: true, lat: 12.96, lon: 36.16, name: d.lang === "ti" ? "መተማ" : "Metema" } : { names: (d.names || []).map((n) => (d.lang === "ti" ? (/[A-Z]/i.test(n) ? "መተማ" : n) : d.lang === "so" ? "Metemma" : n)), left: [] }; }
    else if (u === "/studio/graphics") a = { id: "bbbbbbbbbbbb", status: "working" };
    else if (u.startsWith("/studio/graphics/")) a = { status: "done", graphics: [] };
    else if (u === "/studio/uploads") a = { key: "studio/uploads/scene3d-1.jpg", url: "https://api.test/put", upload: "https://api.test/put" };
    return r.fulfill({ status: 200, headers: { ...cors, "content-type": "application/json" }, body: JSON.stringify(a) });
  });
  const p = await ctx.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 160)}`));
  await ctx.addInitScript((k) => { localStorage.setItem(k, "beta"); localStorage.setItem("hehu-ui-mode", "easy"); localStorage.setItem("hehu-easy-chat", "1"); }, KEY);
  await p.goto(`http://localhost:4100${url}`); await p.waitForTimeout(1800);
  return { p, ctx, hehu, wrote };
}
const box = (p) => p.locator("textarea").first();
const say = async (p, t) => { await box(p).fill(t); await box(p).press("Enter"); await p.waitForTimeout(900); };
const last = async (p) => (await p.locator("main").innerText());
const wantsKind = (t) => /What do you want to make\?|What kind of video/.test(t.slice(t.lastIndexOf("👉") - 700)); 
const narr = (t) => /Who should narrate|Which voice should narrate/.test(t);

const CHAT = [["news", "Daily news", /photos for your news/], ["docu", "Documentaries", /logo/i], ["docu3d", "3D films", /How much of your film should be in 3D/], ["movie", "Short movies", /logo/i], ["cartoon", "Animation · cartoon story", /logo/i], ["lesson", "Animation · kids lesson", /logo/i]];
if (!process.env.QUICK) for (const [w, h, size] of [[1280, 900, "computer"], [390, 844, "phone"]]) {
  for (const [id, name, after] of CHAT) {
    console.log(`\n${size} · ${name}`);
    const { p, ctx, hehu } = await open(w, h, "/studio/create/");
    if (id === "news") {
      const n = await p.locator("main button:has(span.text-xl)").count(); ok(n === 10, `all 10 kinds are in the chat (${n})`);
      if (size === "computer") ok(await p.locator("main button:has(span.text-xl)").evaluateAll((l) => l.every((x) => { const r = x.getBoundingClientRect(); return r.top > 0 && r.bottom < innerHeight; })), "all of them fit on one screen");
      ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing is wider than the screen");
      if (SHOTS) await p.screenshot({ path: `${SHOTS}/kinds_${size}.png` });
    }
    await p.getByRole("button", { name: new RegExp(name.replace("·", ".")) }).first().click(); await p.waitForTimeout(700);
    let t = await last(p); ok(/Now paste your (script|news) here/.test(t) && !wantsKind(t), "tap the kind → it asks for the script");
    if (SHOTS && id === "docu") await p.screenshot({ path: `${SHOTS}/script_${size}.png` });
    await say(p, TI); t = await last(p);
    ok(narr(t) && !wantsKind(t), "paste the script → it asks who narrates"); ok(/Voice language: Tigrinya/.test(t), "it hears Tigrinya from the script"); ok(hehu.length === 0, "no AI question in between");
    if (SHOTS && id === "docu") await p.screenshot({ path: `${SHOTS}/voice_${size}.png` });
    await p.getByRole("button", { name: /Senait/ }).first().click(); await p.waitForTimeout(id === "docu3d" ? 5000 : 900); // (the AI reads the story for 3D first)
    t = await last(p); ok(after.test(t.slice(-900)) && !wantsKind(t), "narrator → the next question");
    await ctx.close();
  }
}
console.log("\nkinds with their own page");
for (const [name, sees] of [["Ads", /What do you sell/i], ["Voice only", /MP3|voice/i], ["Book → audio", /chapter/i], ["Series & seasons", /Episodes per season/i]]) {
  const { p, ctx } = await open(1280, 900, "/studio/create/");
  await p.getByRole("button", { name: new RegExp(name) }).first().click(); await p.waitForTimeout(1500);
  const t = await last(p); if (SHOTS) await p.screenshot({ path: `${SHOTS}/own_${name.slice(0, 3)}.png` }); ok(sees.test(t), `${name} opens`); await ctx.close();
}
console.log("\na card on the Studio home page");
for (const [url, name] of [["?kind=docu", "Documentaries"], ["?kind=news", "Daily news"], ["?kind=movie", "Short movies"], ["?kind=anim", "Animation"], ["?kind=docu&three=1", "3D films"]]) {
  const { p, ctx } = await open(1280, 900, `/studio/create/${url}`); let t = await last(p);
  ok(t.includes(`${name}`) && /Now paste your/.test(t) && !wantsKind(t), `${url} → the script at once`); await say(p, TI); t = await last(p); ok(narr(t) && !wantsKind(t), `${url} → narrator`); await ctx.close();
}
console.log("\ntyped, not tapped");
{
  let x = await open(1280, 900, "/studio/create/"); await say(x.p, "documentary"); let t = await last(x.p); ok(/Now paste your script/.test(t), "typed “documentary” → the script"); 
  await say(x.p, EN); t = await last(x.p); ok(narr(t) && /Voice language: English/.test(t), "a SHORT typed script is the script, in English"); ok(!x.hehu.length, "no AI"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/"); await say(x.p, AM.repeat(4)); t = await last(x.p); ok(/What should I make from it/.test(t) && /Amharic/.test(t), "script first, no kind → it asks the kind ONCE");
  await x.p.getByRole("button", { name: /Documentaries/ }).click(); await x.p.waitForTimeout(700); t = await last(x.p); ok(narr(t), "… then the narrator, never the script again"); 
  await x.p.getByRole("button", { name: /Change the language/ }).click(); await x.p.waitForTimeout(500); await x.p.getByRole("button", { name: /Tigrinya/ }).last().click(); await x.p.waitForTimeout(700); t = await last(x.p); ok(narr(t) && /Not Tigrinya/.test(t), "change the language → narrator again"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/?kind=docu"); await say(x.p, "write about Keren market"); t = await last(x.p); ok(/finished script, or an idea/.test(t), "an idea instead of a script → it asks which");
  await x.p.getByRole("button", { name: /It is an idea/ }).click(); await x.p.waitForTimeout(500); await x.p.getByRole("button", { name: /Tigrinya/ }).last().click(); await x.p.waitForTimeout(1200); t = await last(x.p);
  ok(x.wrote.length === 1 && x.wrote[0].lang === "ti" && x.wrote[0].kind === "docu", `our AI writes it once, right kind + language ${JSON.stringify(x.wrote[0] || {}).slice(0, 90)}`); ok(narr(t), "… then the narrator"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/"); await say(x.p, "Make a documentary about the coffee ceremony in Tigrinya"); t = await last(x.p); ok(/Shall I write it in Tigrinya/.test(t), "kind + idea + language in one sentence → one tap"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/"); await say(x.p, "How does this work?"); t = await last(x.p); ok(/Ads/.test(t) && x.hehu.length === 1, "a question → the AI answers, the cards stay"); await x.ctx.close();
  x = await open(1280, 900, "/studio/create/?kind=movie"); await say(x.p, "How long can it be?"); t = await last(x.p); ok(/paste your script here/i.test(t.slice(-900)), "a question at the script → answered, the script question stays"); await x.ctx.close();
}
console.log("\n3D scenes picked by the AI");
const PICKED = [{ n: 1, tag: "📍 Place", why: "where", best: 3, shot: { id: "map", lang: "ti", places: [{ name: "ጋላባት", lat: 12.97, lon: 36.15, role: "name" }] } },
  { n: 3, tag: "🎯 Attack", why: "attack", best: 5, shot: { id: "convoy", size: "many", flag: "sd", light: "morning", force: "wrap" } }];
for (const [w, h, size] of [[1280, 900, "computer"], [390, 844, "phone"]]) {
  for (const [url, what, list, fail] of [["?kind=docu", "documentary", PICKED, false], ["?kind=docu&three=1", "3D card", PICKED, false], ["?kind=docu&three=1", "3D card, nothing fits", [], false], ["?kind=movie", "short movie, the AI is down", [], true]]) {
    console.log(`\n${size} · ${what}`); shots.asked = []; shots.list = list; shots.fail = fail;
    const { p, ctx } = await open(w, h, `/studio/create/${url}`);
    await say(p, TI); await p.getByRole("button", { name: /Senait/ }).first().click(); await p.waitForTimeout(1200);
    const tap = async (re) => { const x = p.getByRole("button", { name: re }).last(); if (await x.count() && await x.isVisible()) { await x.click(); await p.waitForTimeout(900); return true; } return false; };
    let t = "";
    for (let k = 0; k < 14; k++) {
      t = await last(p);
      if (/How much of your film should be in 3D/.test(t.slice(-900)) && await tap(/Only the best scenes/)) continue;
      if (/picked \d+ scene|Pick your 3D scene|Now your 3D scene|really MOVE/.test(t.slice(-3500))) break;
      if (/Reading your story|reading your story/i.test(t.slice(-900))) { await p.waitForTimeout(1500); continue; }
      if (!(await tap(/No logo/) || await tap(/No big graphic/) || await tap(/^A$|Keep/) || await tap(/No, thanks|Skip/))) await p.waitForTimeout(900);
    }
    if (list.length) {
      ok(/picked 2 scenes for real 3D/.test(t), "it shows what it picked"); ok(/Scene 1 · 📍 Place/.test(t) && /Scene 3 · 🎯 Attack/.test(t), "place and attack have their names"); ok(/2 scenes in 3D: 👑/.test(t), "the price stands there");
      ok(shots.asked.length === 1, `one reading (${shots.asked.length})`); ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing is wider than the screen");
      if (SHOTS) { await p.getByText(/Scene 1 · 📍 Place/).last().scrollIntoViewIfNeeded(); await p.screenshot({ path: `${SHOTS}/ai3d_${size}_${url.includes("three") ? "card" : "docu"}.png` }); }
      await p.getByRole("button", { name: "✕ Remove" }).first().click(); await p.waitForTimeout(300); ok(/1 scene in 3D/.test(await last(p)), "✕ Remove takes one out");
      await p.getByRole("button", { name: /Bring it back/ }).first().click(); await p.getByRole("button", { name: "✏️ Change" }).last().click(); await p.waitForTimeout(400);
      await p.getByRole("button", { name: /An army/ }).last().click(); await p.getByRole("button", { name: "✓ Done" }).last().click(); await p.waitForTimeout(300); ok(/an army/.test(await last(p)), "✏️ Change works");
      await p.getByRole("button", { name: /Yes, add them/ }).last().click(); await p.waitForTimeout(3500); t = await last(p);
      ok(/3D on scene 1, 3/.test(t), "✅ Yes adds both"); ok(url.includes("three") ? /logo/i.test(t.slice(-900)) : /should (really )?MOVE/.test(t), "… then the next question, never the 3D again");
      if (SHOTS) await p.screenshot({ path: `${SHOTS}/ai3d_${size}_after.png` });
    } else ok(fail ? /really MOVE/.test(t) && /could not read your story for 3D/.test(t) : /no scene clearly fits/.test(t), fail ? "it says so and goes on" : "nothing found: it says so and shows the picker");
    await ctx.close();
  }
}
console.log("\nthe whole film in 3D");
const MAP = (view, name = "ጋላባት") => ({ id: "map", lang: "ti", places: [{ name, lat: 12.97, lon: 36.15, role: "name" }], ...(view ? { view } : {}) });
for (const [w, h, size] of [[1280, 900, "computer"], [390, 844, "phone"]]) {
  shots.asked = []; shots.fail = false; places.length = 0;
  shots.list = [{ n: 1, tag: "📍 Place", why: "", best: 3, first: true, shot: MAP("", "Gallabat") }, { n: 2, tag: "📍 Place", why: "", best: 3, first: true, shot: MAP("north") }, { n: 3, tag: "📍 Place", why: "", best: 3, first: false, part: "start", shot: MAP("", "Gallabat") }];
  const { p, ctx } = await open(w, h, "/studio/create/?kind=docu&three=1");
  await say(p, TI); await p.getByRole("button", { name: /Senait/ }).first().click(); await p.waitForTimeout(1200);
  let t = await last(p); ok(/How much of your film should be in 3D/.test(t.slice(-900)), `${size}: it asks how much 3D`);
  if (SHOTS) await p.screenshot({ path: `${SHOTS}/all3d_${size}_ask.png` });
  await p.getByRole("button", { name: /^🛠️ Every scene in 3D/ }).last().click(); await p.waitForTimeout(5000); t = await last(p);
  ok(shots.asked[0]?.every === true, "the AI is asked for every scene"); ok(/3 scenes, made from 2 different 3D films/.test(t), "3 scenes from 2 films"); ok(/Free: the same 3D film as scene 1/.test(t), "the second moment costs nothing");
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing is wider than the screen");
  if (SHOTS) { await p.getByText(/Scene 1 · 📍/).last().scrollIntoViewIfNeeded(); await p.screenshot({ path: `${SHOTS}/all3d_${size}_offer.png` }); }
  await p.getByRole("button", { name: "✏️ Change" }).last().click(); await p.waitForTimeout(400); ok(!/Language of the names/.test(await last(p)), "Easy asks nothing about the map's language");
  await p.getByPlaceholder(/Add a place, any language/).last().fill("Metema"); await p.getByRole("button", { name: "＋ Add" }).last().click(); await p.waitForTimeout(500);
  ok(places.some((x) => x.q === "Metema" && x.lang === "ti") && places.at(-1)?.side?.length === 2 && (await p.getByLabel("Name of place 2").last().inputValue()) === "መተማ", "Metema typed in English → መተማ on the map");
  await p.getByRole("button", { name: "Remove place 2" }).last().click(); await p.getByRole("button", { name: "✓ Done" }).last().click(); await p.waitForTimeout(200);
  await p.getByRole("button", { name: /Yes, the whole film in 3D/ }).last().click(); await p.waitForTimeout(4000); t = await last(p);
  ok(places.some((x) => x.names?.includes("Gallabat") && x.lang === "ti"), "an English name on a map is written in Tigrinya before it is added"); ok(/3D on scene 1, 2, 3/.test(t) && /logo/i.test(t.slice(-900)), "added → the next question");
  const seen = []; let end = false;
  for (let k = 0; k < 40 && !end; k++) {
    t = await last(p); const tail = t.slice(-1500); seen.push(tail); end = /Every scene is in 3D, so there are no pictures to draw/.test(tail); if (end) break;
    let hit = false;
    for (const re of [/No logo/, /No big graphic/, /none/i, /^A$|Keep/, /AI makes new music/, /No music/, /No subtitles/, /🚫 No$/, /No opening, no ending/, /No thanks|Skip/]) { const x = p.getByRole("button", { name: re }).last(); if (await x.count() && await x.isVisible() && await x.isEnabled()) { await x.click(); hit = true; break; } }
    await p.waitForTimeout(hit ? 800 : 1200);
  }
  ok(end, "at the end: nothing to draw"); ok(!seen.some((x) => /really MOVE \(AI video\)/.test(x)), "it never asks about AI video");
  if (!end) console.log(t.slice(-700));
  if (end) { await p.getByRole("button", { name: /Show me my video/ }).last().click(); await p.waitForTimeout(1500); t = await last(p); ok(/Make it/.test(t) && !/ha(s|ve) no picture/i.test(t), "ready to make, without a drawn picture"); if (SHOTS) await p.screenshot({ path: `${SHOTS}/all3d_${size}_end.png` }); }
  await ctx.close();
}
await b.close(); srv.close();
console.log(bad ? `\n❌ ${bad} problem(s): do NOT push` : "\n✅ The Easy chat remembers everything it was told"); process.exit(bad ? 1 : 0);
