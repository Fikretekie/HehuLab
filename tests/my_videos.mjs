// 🤖 Robot customer for 🎞️ My videos (Dec 29): look at every file before downloading, tabs, search, pages, failed / waiting / running videos.
// Run:  npx next build && node tests/my_videos.mjs      (SHOTS=folder saves pictures; pretend server, nothing leaves this computer)
import fs from "fs"; import http from "http"; import path from "path"; import { fileURLToPath } from "url";
const { chromium } = await import(process.env.PLAYWRIGHT || "playwright");
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, "../out"), SHOTS = process.env.SHOTS || "";
const KEY = fs.readFileSync(path.join(here, "../components/studioApi.js"), "utf8").match(/KEY_STORE\s*=\s*"([^"]+)"/)[1];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".jpg": "image/jpeg" };
http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split("?")[0]), f = path.join(root, u.endsWith("/") ? `${u}index.html` : u);
  if (u === "/studio-config.json") return r.end('{"api":"https://api.test"}');
  fs.readFile(f, (e, d) => { if (e) { r.statusCode = 404; return r.end(); } r.setHeader("content-type", TYPES[path.extname(f)] || "application/octet-stream"); r.end(d); });
}).listen(4101);
const exe = ["/opt/pw-browsers/chromium-1243/chrome-linux64/chrome", "/opt/pw-browsers/chromium-1243/chrome-linux/chrome", "/opt/pw-browsers/chromium/chrome-linux/chrome"].find((e) => fs.existsSync(e));
const b = await chromium.launch(exe ? { executablePath: exe } : {});
let polls = 0; let bad = 0; const ok = (y, what) => { if (!y) bad++; console.log(y ? "  ✅" : "  ❌", what); };
const pic = fs.readdirSync(path.join(root, "images/3d")).filter((f) => f.endsWith(".jpg"));
const files = (names) => names.map((n, i) => { const u = n.endsWith(".jpg") ? `/images/3d/${pic[i % pic.length]}` : n.endsWith(".mp4") ? "/images/3d/preview.mp4" : `/x/${n}`; return { name: n, url: `${u}?dl=1`, play: u }; });
const film = ["video.mp4", "short.mp4", "thumb_1_map.jpg", "thumb_2_question.jpg", "thumb_3_big.jpg", "thumb_4.jpg", "music.mp3"];
const J = (id, style, title, created, price, status = "done", extra = {}) => ({ id, kind: style === "voice" ? "voice" : "video", style, title, created, price_usd: price, status, progress: 0, message: "", downloads: status === "done" ? files(style === "voice" ? ["voice.mp3"] : film) : [], can_edit: status === "done", can_change_music: status === "done" && style !== "voice", ...extra });
const JOBS = [
  J("1229-162801-52b3d5", "movie", "ጋላባት መእተዊ ድያ ወይስ መጻወድያ", "2026-12-29T16:28:01Z", 13.72, "done", { cost_usd: 5, cost_real_usd: 4.1 }),
  J("1229-111242-c8d979", "voice", "", "2026-12-29T11:12:42Z", 5), J("1229-030930-0ad54b", "movie", "ጋላባት መእተዊ ድያ ወይስ መጻወድያ", "2026-12-29T03:09:30Z", 22.14),
  J("1228-045740-c36db8", "ad", "Meksova", "2026-12-28T04:57:40Z", 5.88), J("1226-205928-fdd9cb", "docu", "መጥቃዕቲ ቀልጢፍ ደገፍ ኣብ ገለባትን መልሲ ሰራዊት ሱዳንን", "2026-12-26T20:59:28Z", 14.43),
  J("1225-101010-aaaaaa", "news", "Running film", "2026-12-25T10:10:10Z", 9, "running", { progress: 42, message: "Drawing scene 12 of 30" }),
  J("1224-101010-bbbbbb", "anim", "Broken film", "2026-12-24T10:10:10Z", 9, "failed", { message: "The voice could not be made." }), J("1223-101010-cccccc", "docu", "Unpaid film", "2026-12-23T10:10:10Z", 9, "awaiting_payment"),
];
for (const [w, h, size] of [[1440, 1000, "computer"], [390, 844, "phone"]]) {
  console.log(`\n${size}`);
  const ctx = await b.newContext({ viewport: { width: w, height: h } });
  const cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };
  await ctx.route("https://api.test/**", (r) => {
    const u = r.request().url().replace("https://api.test", "");
    if (u.startsWith("/studio/jobs/1231-101010-dddddd")) { polls++; return r.fulfill({ status: 200, headers: { ...cors, "content-type": "application/json" }, body: JSON.stringify({ ...J("1231-101010-dddddd", "docu", "Early film", "2026-12-31T10:10:10Z", 9, "running", { progress: 40, message: "Making 5 AI video clip(s)", early_ready: true }), downloads: files(film.slice(1, 6)).map((d) => ({ ...d, play: `${d.play}?poll=${polls}` })) }) }); }
    const a = u.startsWith("/studio/my/jobs") ? { jobs: JOBS } : u === "/studio/me" ? { name: "Fikre", email: "f@x", admin: true, areas: ["overview"], status: "approved", can_order: true } : u.startsWith("/studio/music") ? { tracks: [{ id: "t1", title: "Calm", url: "/x.mp3", folders: ["calm"] }] } : {};
    return r.fulfill({ status: 200, headers: { ...cors, "content-type": "application/json" }, body: JSON.stringify(a) });
  });
  const p = await ctx.newPage(); p.on("pageerror", (e) => ok(false, `page error: ${e.message.slice(0, 160)}`));
  await ctx.addInitScript((k) => { localStorage.setItem(k, "beta"); localStorage.setItem("hehu.session", JSON.stringify({ idToken: `x.${btoa(JSON.stringify({ email: "f@example.com", name: "Fikre" }))}.x`, accessToken: "x", refreshToken: "r", expires: Date.now() + 9e6 })); }, KEY);
  const go = async (q = "") => { await p.goto(`http://localhost:4101/studio/my/${q}`); await p.waitForSelector("[data-job]"); await p.waitForTimeout(800); };
  const shot = (n, full = true) => SHOTS && p.screenshot({ path: `${SHOTS}/${n}_${size}.png`, fullPage: full });
  const rows = () => p.locator("[data-job]").count();
  // 📣 Dec 31: the Short and the thumbnails before the film
  await ctx.addInitScript(() => { window.__studioPollMs = 400; });
  await p.goto("http://localhost:4101/studio/video/?id=1231-101010-dddddd"); await p.waitForSelector("[data-early]"); const src0 = await p.locator("[data-early] video").getAttribute("src"); await p.waitForTimeout(1500);
  ok(await p.getByText("Start advertising now").count() === 1 && await p.locator("[data-early] img").count() === 4 && await p.getByText("Making your video").count() === 1, "the Short + 4 thumbnails stand above the progress");
  ok(polls > 2 && await p.locator("[data-early] video").getAttribute("src") === src0, "the Short keeps playing while the page asks for news");
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "early Short: nothing is wider than the screen"); await shot("early", false);
  await go(); await shot("list");
  ok(await rows() === 5 && await p.getByText("Showing 1–5 of 8").count() === 1, "5 projects on a page, newest first");
  ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "nothing is wider than the screen");
  ok(await p.locator("[data-job] button, [data-job] a").evaluateAll((l) => l.every((x) => x.getBoundingClientRect().right <= x.closest("[data-job]").getBoundingClientRect().right)), "every button is inside the table");
  await p.getByRole("button", { name: "Fikre" }).click(); await shot("name", false);
  ok(await p.getByRole("button", { name: "Log out" }).isVisible() && await p.getByRole("link", { name: /Owner page/ }).isVisible() && await p.getByRole("link", { name: size === "phone" ? "⭐ My plan" : "My plan", exact: true }).isVisible(), "name menu: Owner page, Log out; My plan beside it (phone: in the menu)"); await p.keyboard.press("Escape");
  ok(await p.getByRole("button", { name: /Look at thumb_/ }).count() === 4, "every thumbnail has its own 👁️");
  await p.getByRole("button", { name: "Look at thumb_2_question.jpg" }).click(); await p.waitForTimeout(400);
  ok(await p.getByText(/Thumbnail 2 · ❓ Question · 2 of 4/).count() === 1 && await p.getByText("Download this picture").isVisible(), "👁️ opens thumbnail 2 big, with download"); await shot("eye", false);
  await p.keyboard.press("ArrowRight"); await p.waitForTimeout(200); ok(await p.getByText(/Thumbnail 3 · 🎬 Big picture · 3 of 4/).count() === 1, "▶ goes to the next one");
  await p.keyboard.press("Escape"); await p.waitForTimeout(200); ok(await p.getByText("Download this picture").count() === 0, "Esc closes it");
  await p.getByRole("button", { name: "Look at short.mp4" }).click(); ok(await p.locator("[role=dialog] video").count() === 1, "short.mp4 plays before the download"); await p.keyboard.press("Escape");
  await p.getByRole("button", { name: "Listen" }).click(); ok(await p.locator("[role=dialog] audio").count() === 1, "a voice plays"); await p.keyboard.press("Escape");
  ok(await p.getByRole("link", { name: "Download thumb_1_map.jpg" }).getAttribute("href").then((x) => x.endsWith("dl=1")), "the arrow downloads the file");
  await p.getByRole("button", { name: "More" }).nth(1).click(); await p.waitForTimeout(200); await shot("menu", false);
  const menu = p.locator("[data-job] span.absolute"); ok(await menu.getByText("Edit").isVisible(), "⋯ has Edit");
  ok(await menu.evaluate((e) => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }), "the ⋯ menu is inside the screen");
  await menu.getByText("Change music").click(); ok(await p.getByText("New music for this video").isVisible(), "Change music opens"); await shot("music");
  await p.getByRole("button", { name: /Next/ }).click(); await p.waitForTimeout(300); await shot("page2");
  const t = await p.locator("main").innerText();
  ok(/42% · Drawing scene 12 of 30/.test(t) && /Try again/.test(t) && /Pay and make it/.test(t), "running, failed and unpaid videos show what to do");
  await p.getByRole("button", { name: "Audio", exact: true }).click(); ok(await rows() === 1, "Audio shows only the voice");
  await p.getByRole("button", { name: "All projects" }).click(); await p.getByLabel("Search projects").fill("መጥቃዕቲ"); ok(await rows() === 1, "search in Tigrinya works");
  await p.getByLabel("Search projects").fill("zzz"); ok(await p.getByText("Nothing found").count() === 1, "nothing found says so");
  await go("?music=1226-205928-fdd9cb"); ok(await p.getByText("New music for this video").isVisible(), "the Change music link from the video page still works");
  await ctx.close();
}
console.log(bad ? `\n❌ ${bad} problem(s)` : "\n✅ everything works"); process.exit(bad ? 1 : 0);
