# HehuLab — notes for Claude

> Full history of decisions and the voices app: read `docs/HANDOFF.md` too.

HehuLab (hehulab.org) is an AI learning website for Eritrean diaspora kids: Tigrinya (plus Tigre, Bilen, and
Amharic "from Ethiopia") and math taught **in the chosen language** (Tigrinya → math in Tigrinya, Bilen → math in Bilen).
The owner is Fik (GitHub: Fikretekie). He is learning, so explain simply.

## Fik's rules (follow every time)
1. State these rules at the start of each session/task, then begin.
2. **Short replies: about 6 sentences max.** No long pages.
3. **Web (desktop) view first**, not mobile.
4. **Live view while building:** run the site with Preview (`npm run dev`, port 3000) and keep it open so he can
   correct the design before anything is deployed.
5. Small steps, one at a time. Explain every step and every command piece by piece (spell out look-alikes:
   letter O vs zero, lowercase L vs 1). Every command in a copy box.
6. Give full file code when changing code, and exact deploy steps.
7. Use his own wording and ideas.
8. Commit and push to GitHub (`main`) when a screen looks right.
9. **Never redo or rebuild past work from scratch.** Edit the existing page in place; keep every feature, option and
   section that's there unless Fik asks to remove it (Dec 12: rewriting the Movies & series page dropped the video
   slider and the single-movie choice, and he had to ask for them back). Check `git log -p` for what a page had before.
10. Owner (👑) sees **our cost + his profit** next to customer prices on every Studio page that shows a price.
11. **One place per thing (Dec 13).** Every video kind is MADE in exactly one place: Create (`/studio/create/?kind=…`).
    Menu "Daily news" → Create news; `/studio/news/` only redirects there. Movies & series page = plan + price, its
    "Make it" goes to Create. The in-browser StoryBuilder is only for the free Free try. Never build a second maker.
12. A fix for one video kind is applied to every kind it affects (news, story, ad, documentary, series) at once.
13. **Mistake guard (Dec 18, after the "look" name clash broke Ebed-Melech's Continue):** before adding ANY new state,
    draft field, job key or API field, `grep -n "\bNAME\b"` the whole repo first; never reuse a name that exists. Every
    new saved draft field gets a save → Continue (restore) check. Anything that spends money (drawings, GPU, voices)
    must never start by itself on an old draft; the server must refuse to redo paid work unless the customer asks.
    Prefer small batches; after each deploy, test Continue on an old draft BEFORE starting a paid video.

## This repo (the kids' website)
- Next.js 14 (App Router), React 18, Tailwind 3. Static export (`output: "export"`, `trailingSlash: true`) so it can
  be hosted on **S3 + CloudFront** (not set up yet; CI/CD with GitHub Actions later).
- `next.config.mjs`: `PREVIEW=1` only changes the asset folder for Claude's cloud preview. Ignore it locally.
- **Ocean Blue, dark** theme (2026-11-24): the color values are CSS variables in `app/globals.css` (`:root`), read by
  `tailwind.config.js`; printing uses the old light values (brand #1760CF, accent #B8441C, soft #EEF5FF, ink #102542,
  muted #4D5E78, line #DCE7F7, sun #FFC93C, good #1F8A4C). Fonts: Quicksand (headings), Nunito, Noto Sans Ethiopic.
- Curriculum: `components/courses.js` (learners kid/adult, tracks native/english, levels → units → lessons).
- Shared pieces in `components/`: `KidState.jsx` (language, teacher, math, name, gender kept in localStorage),
  `KidTopBar.jsx` (kids' menu), `Avatars.jsx` (Rodas photo + Goat, Sheep, Camel, Kokob drawings, `TEACHERS`),
  `Icons.jsx`, `curriculum.js` (letters per language, number words, math units, cheers), `GradePicker.jsx`.

### Teachers
- **Rodas** = AI-generated Eritrean woman (23, in a zuria), photo `public/images/rodas.jpg`. Always labeled
  **"AI teacher"**. Greets "Selam! I'm Rodas." / "ሰላም! ኣነ ሮዳስ እየ።"
- Animal friends + Kokob (ኮኾብ, "star", a young girl with headphones, voice = Aki, own recordings in `public/voices/kokob/`; hosts Memory match) are AI teachers too. Grandma was removed. Rodas tells the bedtime stories. Footer says every voice is a real family voice.

## Screens (web first)
| # | Screen | Route | Status |
|---|--------|-------|--------|
| 1 | Landing page (hero, features, grade picker Pre-K/K/Grade 1…, Meet Rodas, bedtime stories, parents report, pricing $13.99/mo per child) | `/` | ✅ done |
| 2 | Pick language (Eritrean / From Ethiopia), math on/off, teacher | `/app/` | ✅ done |
| 3 | Learning path: letter units + "Math in {language}", done/current/locked stops, Rodas cheering | `/app/path/` | ✅ done |
| 4 | Lesson: hands-free conversation. Rodas says ሀ (or a word), asks the child to say it, listens, replays the child's voice | `/app/lesson/` | ✅ built (branch overnight-curriculum) |
| 5 | Games (Feed the goat, Coffee cups, Find the picture) | `/app/games/` | ✅ built |
| 6 | Bedtime stories, line-by-line player (draft stories) | `/app/stories/` | ✅ built |
| 7 | Homework / practice sheets | `/app/homework/` | todo |
| 8 | Settings (grown-ups) | `/app/settings/` | todo |
| 9 | Friday parent report email — family picks the language (English, Tigrinya, Tigre, Bilen, Saho, Amharic) | `/app/report/` | ✅ page built (sending needs the server) |
| 10 | 🎬 Studio (demo): movies, daily news, documentaries, ads in our languages; credits | `/studio/` | ✅ demo (branch overnight-studio) |

Design reference (all 9 screens, 3 themes; Fik chose Ocean Blue): https://claude.ai/artifact/2qTtaBW5jJgG8yJHbNSnEi

## The other project: HehuLab Voices (voices.hehulab.org)
Separate app (not in this repo) where families record Tigrinya/Tigre/Bilen/Amharic sentences to train the AI.
Deployed from AWS CloudShell with `~/hehulab-voices/update-api.sh` and `deploy-site.sh` (Lambda + API Gateway +
DynamoDB + S3 + Cognito). Latest deployed update: **65 or later** (seen 2026-12-11: recorder folders, repeat check that drops lines already in any folder or already recorded; earlier: one sentence = one person, side-by-side
Tigrinya + English paragraphs, "Mark all ready", up to 3-minute recordings). That work happens in the claude.ai
session, not here.

## Done Dec 14–15, 2026 (branch studio-v1) — never redo, only edit in place
- Voices: 4-language model; Somali + Swahili live (Studio + Education); faster/livelier voice, comma/period pauses, 🎚️ speed.
- Studio kinds: news, story, ad, docu, 🎨 animation (cartoon/kids lesson), voice, series. 🖼️ thumbnails, 🎼 AI music, 📺 4K (+30%) on every kind.
  Languages ti, am, so, sw, en. Presenters Rodas, Lula, Amna, Nyra, Hodan — **News only** (never story/ad/docu/anim/series).
- Front door `/` → `/education/` and `/studio/`. "Made with AI" labels.
- Create = 3 screens (Idea · Storyboard · Make), idea chips, scene "change with words", ✍️ AI writer (SSM `/hehulab/anthropic_key`),
  🎨 AI-drawn pictures. Header = one "✨ Make a video" button (no drop-down). An old draft is OFFERED (Continue it / Start a new one),
  never auto-opened — auto-opening once forced every kind to news (Dec 15).
- Plans: Education $13.99, Studio Creator $15 (→ $18 credit), both $24.99; sign-up asks Learning/Videos/Both; access per plan;
  Education demo = first 3 lessons (`components/Access.jsx`).
- Education teachers per language (`LANG_TEACHER` in Avatars.jsx): Rodas ti/am, Hodan so, Neema sw. Amharic complete.
- `studio-server/deploy/system_test.sh` (studio-v1 only, checks S3 since staging has a password). NEVER run deploy_staging.sh /
  studio_deploy.sh without BRANCH=studio-v1 (they default to main).
- Open: translate bedtime stories (am/so/sw, waiting on Fik's word table), 18+ checkbox + Terms, Anthropic billing, publish am kids' voices.
- ✍️ AI writer: 1st **Claude Platform on AWS** (SigV4 + workspace in SSM `/hehulab/claude_workspace`, claude_aws.sh), 2nd **Claude via Amazon Bedrock** (`global.anthropic.claude-sonnet-5-5`, ~10% cheaper than us., Lambda IAM role, AWS bill). The Anthropic key
  in SSM is only a back-up (the Claude app subscription does NOT give API credit). Owner sees the real error under "busy".
- ✏️ **Edit my video** (Dec 15): the worker keeps each scene as a piece (`jobs/<id>/segs/` + `index.json` fingerprints); Create
  `?edit=<id>` reopens a finished video; an edit job has `base`, reuses unchanged scenes, pays only changed ones ($1 min).
  Up to 200 scenes / 30,000 letters (20-minute videos). Note: 4K sharpening still re-runs on the whole video per edit.
- 💬 Chat with the AI writer (`/studio/write` mode "chat"), series checkbox = season plan then one episode at a time.
- 🎨 **Drawings (Dec 17):** OpenAI image API first (SSM `/hehulab/openai_key`, optional `/hehulab/openai_image_model`; ~$0.05/picture in owner cost), free FLUX.1-schnell on the GPU as back-up (HF access granted Dec 17). A failed drawing or voice STOPS the video with a clear customer message (+ 👑 owner_error); motion prompt = scene description; cartoon characters don't talk; quotes not spoken. 🚀 Fast is OFF (FAST_READY) until AWS raises the GPU quota (asked 32 vCPUs).
- 👥 **Picture previews + locked characters (Dec 17):** on the storyboard, `POST /studio/preview` → OpenAI (gpt-5.5 + HehuLab GLOSSARY, config/glossary.json) describes scenes + 1–4 characters → character cards drawn first → every scene drawn FROM the cards (images/edits), each picture its own async Lambda run (hehu_preview), polled by `GET /studio/preview/<id>`; 🔄 redraw 3× per picture; 10 sets/day per customer; pictures saved in uploads/prev-* and used as the video's scene images; AI also sets the ⚡ moment and the Closing lesson; English picture words tucked under "✏️ Picture words (advanced)". Lambda timeout 240 s.
- ⭐ **Examples tab (Dec 17):** Owner page tab "Examples" (area orders): every Studio card (news, ad, docu, movie, anim, series, voice) — upload MP4/MP3 from the computer (presigned PUT to studio/samples/<kind>.mp4), change, remove; "⭐ Use as sample" in Orders still works.
- 🎵 **Music follows the story (Dec 17):** mood parts scale with the video (min 8–20 s, was always 20 s → short videos got ONE song); cartoons use kids music only for calm/happy, movie_action/sad/suspense otherwise; a short action/suspense/sad scene inside another mood gets an automatic 🎵 cue (music_cues, worker supports `to`); the preview AI gives each scene a mood (scene.mood wins over MOOD_WORDS). Check: deploy/music_check.sh [order-id].
- 🧰 **Batch Dec 17 night:** 🎵 music "hearing" (worker/music_feel.py: GPU measures feel soft/medium/energetic + drums at start, labels relative to the library; `_choose` prefers WANT_FEEL per folder; owner corrects 🌸/🙂/🔥 + 🥁 on the Music tab, feel_by=owner never overwritten) · 🚫 No logo on this video · 💲 $0.10 per AI picture (AI_PICTURE_PRICE; preview pics count) · 👑 cost + profit on Create and the video page · 🔞 18+ checkbox at Studio sign-up + Terms line · 🌿 Gentle motion per scene · 🎨 Picture style (photo/cartoon/bible/book → previews, FLUX, motion; job `look`) · ⚡ GPU warm-up waits until the previews are drawn · 🛡️ the 4-hour machine switch-off moves to 12 h while a video is being made (safety_off), back to 1 h after.
- 🎬 **Opening / Closing** (Dec 17): story, docu, anim, series (never news/ads) get a title card + end card (picture uploaded or AI-drawn, big + small words, no voice) with the 🎬 Intro / 🏁 Outro folder songs; separate Opening and Ending music rows. ⚡ Moment button per scene (story/docu/anim/series; not news or ads): its own song from the ⚡ moments folder over just that scene, then the mood music returns; each moment has its own row in 🎵 Music.
- 🧁 **Simple scene card (Dec 18):** one box per scene (the story in the chosen language). 🗣️ Change what the voice says (AI rewrite; also updates the English subtitle), 🔤 Fix subtitle (only for English/Both subtitles) and 🔄 Fix the picture ("what's wrong?" in any language → `fix_words` rewrites the hidden picture words → redraw) open only on click. Picture words = 👑 owner only. Subtitles option "No subtitles" (job subtitles:false). Bible style no longer forces golden light.
- 🔄 **Draw all again (Dec 18):** button under the characters (after all pictures are done) with a price confirm; makes a NEW picture set, old pictures stay until each new one is ready. Every drawn picture is paid: job `pv_ids` → server counts claims per set (`preview_drawn`), price uses max(pictures used, pictures drawn); draft field `pvSets` [{id, drawn}]. Bible style = natural daylight colors (API + worker + img_job). Stories never get songs that are also in a news folder; intro no longer borrows news.
- 🔁 **Failed pictures (Dec 18, OpenAI credit ran out mid-set):** `POST /studio/preview/<id>/retry` draws every failed picture again, free (no redraw used, claims under retries/), up to 5 retries each; failed pictures are not counted in `preview_drawn`. Create shows "⚠️ N pictures could not be drawn · 🔁 Try them again (free)". Pictures only keep drawing while the page is open (each poll starts the next 5).
- 🎬 **Big batch Dec 18 night (Ebed-Melech review):** 📺 videos are Full HD 1920x1080 (worker W,H; S = H/720 scales old pixel sizes; scene fingerprint v2, so old 720 pieces are not reused) · 👤 pictures cut to the screen keep their TOP + every drawing asks for space above heads · 🎥 camera moves per scene (`move`: zoom_in/zoom_out/pan_left/pan_right/birdseye/still, chip on the scene card, the preview AI suggests one) · 🎬 Motion plan panel on the storyboard: 4 plans (💚 Cheapest 0% AI video · 🙂 More 10% · ⭐ Extra 25% · 🏆 Best 50%) picked by the AI's `value` 1–5 per scene, with prices (👑 cost + profit), a % slider, All / No AI video · 📝 documentaries: per scene `date` (top left) + up to 5 `points` popping up at the side (worker add_points) · 🔗 picture continuity rule in the planner + fixes see the scenes around · 📷 Upload my own picture on every scene card · 🎵 music quieter (0.08/0.15) + stronger ducking, soft parts avoid drums, stories never get news songs even from old saved lists (`no_news_songs`, MUSIC_RULES 3) · 🔤 subtitles 6 words per piece · 📖 opening/closing cards last long enough to read their words · ✏️ Edit my video box on the video page (edits keep move/points/date/gentle/mood). Beta key changed once (KEY_ROUND=2 in studio_deploy.sh, Dec 19; bump it to change again).
- 🎞️ **Scene list on the video page (Dec 18):** `get_job` returns `scene_list` [{n, at, text, card}] (rebuilt from segs/index.json durations + the worker's card order); the page shows "▶️ Now: Scene N of M" while playing, a list with times (click = jump) and ✏️ Fix → Create `?edit=<id>&scene=N` scrolls to that scene (cards have id scene-N).
- 🧩 **Update 2 (Dec 18 late):** 📍 place + 🧺 thing cards (planner `places`/`things` → extra entries in `plan.characters` with `kind`, every scene drawn from up to 6 cards) · 📅 date & place caption for movie/series/anim/docu (AI `caption` → scene `date`), 📝 points for docu/news/ad (DATE_KINDS / POINT_KINDS in Create) · 🎵 How many songs 3 / 5 / Any (`songs`, limit_songs; 3/5 = no auto cues), ✕ remove a song part (song before plays on) or a cue (`no_cue`, never comes back) · 🎵 a part longer than its song fades into a 2nd song from the same folder (`alt`, worker fill_song, 4 s crossfade) · 🎼 AI music idea read from the story (`story_music_idea`), new styles biblical/ethiopian/waltz/piano, 📺 season theme song (`season` → studio/themes/<owner>/<hash>.json, later episodes reuse it).
- 🎨 **Picture-quality push (Dec 19):** 🔄 Fix the picture on ANY scene, edit mode too (`POST /studio/picture/fix` → async Lambda `hehu_fix`, drawn from the picture itself, free for customers, 40/day; poll `GET /studio/picture/fix/<id>`) · ⭐ look picture (`lookPic`): previews + fixes use it as numbered reference "Image 1 = the LOOK only" (draw_one `jobs`), job `look_sync` {key,color,refine}: worker 🎨 color_sync (YCbCr transfer, keeps each picture's brightness) + ✨ refine_pictures (FLUX img2img strength 0.28) · rich 50–90-word scene descriptions · ✅ samples first: characters + 6 scenes until `POST /studio/preview/<id>/approve` · 🔍 AI self-check of each scene picture (check_picture, one auto redraw) · worker now uses the ORIGINAL full-size picture for still scenes (was 1344x768 center-cut) · 🎞️ My videos in the Studio menu + ✏️ Edit on the list.
- 👤📏 **Final push (Dec 19):** 👤 face-aware framing (worker face_focus, OpenCV 4 Haar front + side faces; the crop and every camera move keep all faces inside; a head at the very top turns zoom-in into zoom-out; boot.sh installs opencv-python-headless<5) · 📏 auto-fit text (text_width / wrap_lines / fit_text): opening title ≤2 lines + verse ≤5 lines (title moves up when there is a verse), date 1 line, points ≤2 lines each inside the right side, headlines ≤2 lines, subtitles ≤6 words and ≤2 lines per piece with safe left/right margins · 🔑 beta key changed on this deploy.
- 🔍 **Check all pictures (Dec 19):** storyboard card; `POST /studio/picture/check` {items:[{n,key,text,near}]} → async Lambda `hehu_check` per picture (8 at a time, kicked by `GET /studio/picture/check/<id>` polls) → list of scenes that don't fit (check_picture with the scenes around it) → 🔄 Fix / 🔄 Fix all (3 at a time, picfix in the look picture's style). Look button: lead scene red (button + frame), click again to remove.
- 💾 **Edit push (Dec 19):** edit mode uses the music chosen on the page (was always the old video's) · `is_news_song` = news folder OR "news" in the title (News Room sat in Intro/Docu) · 🔄 fix box has 🔄 Change this picture + 🆕 Draw new (picfix `fresh`: from the story, no old picture) + 👑 our cost line · edits autosave in the browser (`hehu-edit-<jobid>`: scenes with `picKey`, look, sync, check list; uploads in edit go to S3 at once; `POST /studio/uploads/links` gives fresh links; restored on reopen, cleared after Make; "↺ Start again from the video").
- 🔁 **Dec 19 afternoon:** Ebed-Melech failed on `uv sync` of LTX ("No solution found") → setup_ltx tries `uv sync --frozen` first, `uv run --no-sync`, and if AI video can't install the video is STILL made (camera moves, LTX_ERROR) · 🔁 Try again on a failed video (`POST /studio/jobs/<id>/again`, same order, no new payment, 3 tries; buttons on My videos + video page; the failure message no longer claims "credits are not used") · the saved edit is kept after Make · No logo works in edits.
- 📌 LTX (AI video) is pinned to the last GitHub commit before 2026-12-16 (newer LTX requires `natten`, which can't install on our GPU machine); last resort installs without natten.

## ⏭️ NEXT PUSH — Fik's saved list (Dec 19; do all of it in ONE push, then clear this list)
- ⏱️ **Live progress while a video is made:** the progress card shows what the GPU machine is doing RIGHT NOW (the worker's
  log lines: install steps, "scene 40 of 132", 4K frames done + minutes left), and warnings at once (e.g. "AI video could not
  be installed — those scenes use camera moves"), not only the 5 fixed steps. Fik: "we need current update added to the
  process realtime".
- 💲 DECIDED (Dec 19): customer price for AI video scenes +30% (Extra/Best profit was only ~$0.95 on an edit).
- 🚫 Nano Banana: NOT in this push (Fik, Dec 19) — keep OpenAI only; research stays below for later.
- 💰 Spot machines: ONLY for 4K pieces (Fik, Dec 19).
- 🎨 Graphics colors: DYNAMIC per customer (a few color themes + the customer's own brand colors), not one fixed default.
- Deploy 821296f (LTX pinned) is still waiting for Fik's next deploy.
- 🖼️ **Cheaper pictures test (Dec 19 research):** Nano Banana 2.1 (Google Gemini API) ≈ $0.0336 per 1K picture vs our
  OpenAI GPT Image 2.6 high ≈ $0.04–0.05 → 140-picture movie ≈ $4.70 vs ≈ $7.00 (~33% less). Quality Elo 1176 vs
  ChatGPT Max 1261 (Max = $0.21/picture, too expensive). Up to 14 reference pictures (good for character cards).
  CATCH: 1K is smaller than our 1536 px; 2K price unknown. Plan: test 3 Ebed-Melech scenes at 1K + 2K side by side with
  OpenAI, add as an option (needs a Google AI Studio key in SSM), switch only if it looks as good. Also: Seedream 5.5
  ≈ $0.02 (Elo 1134); free back-up on our GPU = Qwen-Image-2512 (Apache 2.0, better than FLUX schnell).
- 🚀 **Turn on Fast mode:** AWS APPROVED the GPU quota (L-DB2E81BA = 32 vCPUs, CASE_CLOSED, seen Dec 19) → set
  FAST_READY on, so Fast can run up to 4 GPU machines at once; test it on a short video first.
- 🐢 **4K step too slow / maybe stuck:** on 1219-171517-2e2db2 the 4K step ran 1 h 40 min+ (started 18:56 UTC) for a
  4.5-minute video (expected ~30 min) with no log lines. Add 4K progress lines to the log (fits the live-progress item)
  and a time limit: if 4K stalls, send the Full HD video instead of hanging. CAUSE found: since videos became 1080p, Real-ESRGAN
  x2 makes 3840x2160 frames (4x the work of 720p), one frame at a time + libx264 'medium' at 4K → ~1–2 s/frame. Fix: batch
  frames, faster encoder preset (or NVENC), and price/ETA by the new size.

- 🏗️ **SCALE-UP (TOP PRIORITY, Dec 19, Fik approved — before opening Studio to real customers):** today only ONE GPU
  machine runs (`ensure_worker` starts 1) → customers wait in line (20 customers ≈ 3–4 days). Plan, in order:
  1. 📀 **Ready-made machine (AMI):** set up one GPU machine with every program (LTX, FLUX, 4K/cutout, music tools), save a
     snapshot (~80 GB ≈ $4/month, pay as you go), store its ID in SSM `/hehulab/worker_ami` (NO database table) + a small
     history note in S3 (date + versions, to roll back). `latest_ami()` uses it; boot.sh still copies our *.py from S3.
     New snapshot only when a program changes (one script). First boot reads big files slowly (a few extra minutes).
  2. ⚡ **Faster 4K** (frames in batches + NVENC) — see the 4K item above.
  3. 👥 **One machine per customer, up to the limit (4 now = 32 vCPUs):** start N = waiting videos; a lock so two machines
     never take the same video; customer sees "your video starts in about X minutes". Test on a SHORT video first.
  4. 💰 **Spot machines** (~60–70% cheaper) only for steps that can restart (4K pieces); ask AWS for a bigger limit as
     customers grow. Fast (4 machines on one video) ≈ 3× quicker but ≈ 2× cost → paid extra.
- 📝 **Screen points, finished (docu/news/ad, Dec 19):** today only hand-typed points + date, even timing, plain white,
  right side. ADD: AI writes the points from the narration IN THE NARRATION'S LANGUAGE · each point appears when the
  narrator says it · 🔢 counting number (1M → 2M) · colorful style + left/right side.
- 📊 **6 ready-made screen graphics (all kinds that fit):** 📝 5 points · 🔢 counting number · 📊 bar chart · 📅 timeline ·
  📍 place pin · 💬 big quote. AI reads the narration → "I found N places for graphics"; customer picks ONE look from 6
  previews for the whole video, then only ✅ keep / ✕ remove per graphic; chart numbers from the narration, AI asks ONE
  question if a number is missing; customer sees every number before Make (wrong numbers look bad, esp. news).
- 🎨 **Cartoon motion for every kind:** cartoon picture style → cartoon AI-video motion (today only Animation gets
  ANIM_LOOK; cartoon ads/docu/stories get "realistic cinematic" motion = bug) + a "🎨 Animated ad" choice on the ad card.
- ⚡ **Easy mode + 🎛️ Editor mode:** default Easy = write/paste story, pick kind + style, "✨ Make my video for me" → AI does
  pictures, voice, music, moves, graphics → quick draft, fix by words. Editor mode switch = today's full storyboard
  (nothing removed, only moved behind the switch). Also: 🗣️ one sentence fixes all scenes ("make all pictures
  daylight"), ⛪ presets/rules (e.g. "Church Bible movie" = style+music+subtitles+4K), ⚠️ one "Needs attention" list,
  simple scene card (picture + text + ✏️ Fix; rest under "More").
- 🎞️ **Quick draft first:** Full HD draft in ~10–15 min → customer checks/fixes → "Make final 4K".
- 💰 **Cheaper pictures ideas:** one picture for several scenes in the same place (different camera moves; ~45% fewer
  pictures) · "Save money" mode = Gemini Batch (Nano Banana) 50% off, ready later · free Qwen-Image on our GPU for
  backgrounds. 📺 4K FROM THE PICTURES (sharpen each still once, then the camera move at 4K) instead of 8,000 frames;
  only AI-video scenes get frame sharpening (compact Real-ESRGAN video model + full GPU pipeline NVDEC/NVENC).
- 🧪 **Test list after this push (each ~1 minute, cheap):** 📰 news with presenter (never tested end-to-end) ·
  📝 documentary (date, points, counting number) · 📺 series = 2 short episodes (same characters? theme song back?) ·
  🎙️ voice only · 📢 ad again (points + cartoon) · 🎨 animation re-test · 🚀 Fast mode.
