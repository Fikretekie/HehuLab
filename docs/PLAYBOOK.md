# 📒 PLAYBOOK: read this FIRST, every time (Claude)

Fik, Dec 29: "if you keep forgetting, build a script of what we did, hands-on, step by step, so you have it in your memory."
Short on purpose. Details: CLAUDE.md. When Fik has to say something twice, add it here and, if a robot can check it, in `tests/`.

## 1. What the Studio must remember (never ask twice)
- 🍰 **Easy (Dec 31) asks NOTHING** but the story; one picture question only when the AI is not sure. The rules below are for the Chat.
- **Kind → script → narrator.** The kind is chosen once: a card on the Studio page, a tap in the Easy chat, or typed. After that the chat never asks for it again.
- The Easy chat shows EVERY Studio card (list `PICKS` in components/StudioShowcase.jsx; a new card is in the chat by itself).
- The language is read from the script (components/findLang.js). Not sure → ask once.
- These questions belong to the PAGE (create/page.jsx: kindAsk, scriptAsk, langAsk, ideaAsk, voiceAsk), never to the AI.
- Logo, intro, outro, channel name: one question, "the same as last time?".

## 2. Before every push (Claude)
1. `npx next build`
2. `node tests/easy_chat.mjs` = the robot customer: every kind, computer + phone. One ❌ = no push.
   and `node tests/easy_flow.mjs` (the 3 Easy screens, paying, 5 languages) + `node tests/admin.mjs` + `node tests/home.mjs`
   and `node tests/edit.mjs` (editing a finished film) + `node tests/my_videos.mjs`.
3. `cd studio-server/api && python3 -m pytest -q`
4. A new feature is in ALL places: Easy + Editor, new + edit, every kind, computer + phone.
5. Look at the screenshots myself. Say honestly what was not tested (GPU, real AI, real payment).
6. New work goes to `studio-next`. It goes to `studio-v1` only when Fik can deploy (no film is being made).

## 3. Deploy (Fik)
1. No film, 3D test or training is running.
2. CloudShell: `bash ~/go.sh` → wait for "4/4 Emails done".
3. Reload the page with Ctrl + Shift + R.

## 4. Making or editing a film with Fik: Claude checks BEFORE he presses Make
- Every changed scene, one by one: whole text (nothing replaced by mistake), no name cut between two scenes, picture, graphic.
- **Length:** a 3D map film is 14 s, the other 3D films 8 s. A shorter scene shows only the END.
- 3D map: every place in the right country, roles set (road / attack), order start → end, names in the film's language.
- How many AI clips are made again, the price and the minutes. Say it before Make, never after.
- Give every text to paste in its own copy box, and say "replace everything in the box" or "add at the end".
- RSF is written ኣር ኤስ ኤፍ (spaces, no dots).

## 5. How Fik wants answers
Short, simple words, one step at a time, commands and texts in copy boxes, scripts in the chat, no files. 📸 SCREENSHOT in bold. Tell him problems first.
Best professional level from the start. Challenge his ideas honestly. Nothing spends money by itself.
