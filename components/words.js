"use client";

// 🌍 Dec 31 (Fik: "I don't want only Tigrinya… when you tap, it changes"): the words of the home page and of the Easy screens in five languages.
// English first; the first guess is the browser's language; the choice is remembered in this browser. The Editor and the Owner page stay English.
// ⚠️ so / sw / am / ti were written by our AI: a person who speaks each language must read them (Fik's friends, January).
import { useEffect, useState } from "react";

export const UI_LANGS = [["en", "English"], ["ti", "ትግርኛ"], ["so", "Soomaali"], ["sw", "Kiswahili"], ["am", "አማርኛ"]];
const KEY = "hehu-lang", ORDER = UI_LANGS.map(([id]) => id), seen = new Set();
let now = null;
export function uiLang() {
  if (now) return now;
  try {
    const kept = localStorage.getItem(KEY), first = (navigator.languages || [navigator.language || ""]).map((x) => String(x).slice(0, 2)).find((x) => ORDER.includes(x));
    now = ORDER.includes(kept) ? kept : first || "en";
  } catch (e) { now = "en"; }
  return now;
}
export function setUiLang(id) {
  now = ORDER.includes(id) ? id : "en";
  try { localStorage.setItem(KEY, now); } catch (e) { /* fine */ }
  seen.forEach((f) => f(now));
}
export function useWords() { // -> [t, lang, setLang]; t("key", {n: 3})
  const [l, setL] = useState("en"); // (the page is built in English; the visitor's language comes right after)
  useEffect(() => { setL(uiLang()); seen.add(setL); return () => { seen.delete(setL); }; }, []);
  return [(k, v) => say(k, l, v), l, setUiLang];
}
export function say(k, l, v = {}) {
  const w = W[k], s = w ? w[ORDER.indexOf(l)] || w[0] : k;
  return s.replace(/\{(\w+)\}/g, (_, x) => (v[x] ?? ""));
}
export function LangPick({ className = "" }) {
  const [, l, set] = useWords();
  return (
    <label className={`inline-flex items-center gap-1.5 text-sm font-bold ${className}`}><span aria-hidden="true">🌍</span><span className="sr-only">Language</span>
      <select data-ui-lang className="cursor-pointer rounded-lg border border-line bg-panel px-2 py-1.5 font-geez text-sm font-bold text-ink" value={l} onChange={(e) => set(e.target.value)}>
        {UI_LANGS.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
  );
}

const W = { // [en, ti, so, sw, am]
  // ---------- home ----------
  h_tag: ["HehuLab Studio · in our languages", "ሀሁላብ ስቱድዮ · ብቋንቋታትና", "HehuLab Studio · afafkeenna", "HehuLab Studio · kwa lugha zetu", "ሀሁላብ ስቱዲዮ · በቋንቋዎቻችን"],
  h_title: ["What video do you want to make?", "እንታይ ቪድዮ ክትሰርሕ ትደሊ?", "Muuqaal noocee ah ayaad rabtaa inaad samayso?", "Unataka kutengeneza video gani?", "ምን ዓይነት ቪዲዮ መሥራት ይፈልጋሉ?"],
  h_lead: ["Tell your story in your own language.", "ታሪኽካ ብቋንቋኻ ንገር።", "Sheekadaada ku sheeg afkaaga.", "Simulia hadithi yako kwa lugha yako.", "ታሪክዎን በራስዎ ቋንቋ ይንገሩ።"],
  h_text: ["News, ads, documentaries, movies and cartoons. You bring the words, we make the film.", "ዜና፡ ምልክታ፡ ዶክመንታሪ፡ ፊልምን ካርቱንን። ንስኻ ቃላት ሃብ፡ ንሕና ፊልም ንሰርሕ።", "War, xayaysiis, dokumentari, filim iyo kartoon. Adigu erayada keen, annaguna filimka ayaannu samaynaynaa.", "Habari, matangazo, makala, filamu na katuni. Wewe leta maneno, sisi tunatengeneza filamu.", "ዜና፣ ማስታወቂያ፣ ዘጋቢ ፊልም፣ ፊልምና ካርቱን። እርስዎ ቃላቱን ይስጡ፣ እኛ ፊልሙን እንሠራለን።"],
  h_box: ["Paste your story, or type your idea…", "ታሪኽካ ኣብዚ ለጥፍ፡ ወይ ሓሳብካ ጸሓፍ…", "Halkan ku dheji sheekadaada, ama qor fikraddaada…", "Bandika hadithi yako, au andika wazo lako…", "ታሪክዎን እዚህ ይለጥፉ፣ ወይም ሐሳብዎን ይጻፉ…"],
  h_go: ["Make a video", "ቪድዮ ስራሕ", "Samee muuqaal", "Tengeneza video", "ቪዲዮ ይሥሩ"],
  h_free: ["3 free pictures of your own story, no card", "3 ናጻ ስእልታት ናይ ታሪኽካ፡ ብዘይ ካርድ", "3 sawir oo bilaash ah oo sheekadaada ah, kaar la'aan", "Picha 3 za bure za hadithi yako, bila kadi", "3 ነፃ ሥዕሎች ከራስዎ ታሪክ፣ ያለ ካርድ"],
  h_price: ["See the price first", "ቅድሚ ኩሉ ዋጋ ትርኢ", "Marka hore qiimaha arag", "Ona bei kwanza", "መጀመሪያ ዋጋውን ይመልከቱ"],
  h_logo: ["Your logo on every video", "ሎጎኻ ኣብ ነፍሲ ወከፍ ቪድዮ", "Astaantaada muuqaal kasta", "Nembo yako kwenye kila video", "አርማዎ በእያንዳንዱ ቪዲዮ ላይ"],
  h_real: ["Real examples", "ናይ ሓቂ ኣብነታት", "Tusaalooyin dhab ah", "Mifano halisi", "እውነተኛ ምሳሌዎች"],
  h_real_text: ["Tap one to watch it with sound.", "ምስ ድምጺ ንምርኣይ ጠውቕ።", "Taabo mid si aad codka ula daawato.", "Gusa mmoja uutazame na sauti.", "ከድምፅ ጋር ለማየት አንዱን ይንኩ።"],
  h_in: ["This example is in {lang}. An example in your language is coming.", "እዚ ኣብነት ብ{lang} እዩ። ብቋንቋኻ ዝኾነ ኣብነት ይመጽእ ኣሎ።", "Tusaalahani waa {lang}. Mid afkaaga ah ayaa imanaya.", "Mfano huu ni kwa {lang}. Mfano kwa lugha yako unakuja.", "ይህ ምሳሌ በ{lang} ነው። በቋንቋዎ የሆነ ምሳሌ እየመጣ ነው።"],
  h_make: ["What would you like to make?", "እንታይ ክትሰርሕ ትደሊ?", "Maxaad jeclaan lahayd inaad samayso?", "Ungependa kutengeneza nini?", "ምን መሥራት ይፈልጋሉ?"],
  h_langs: ["Our languages", "ቋንቋታትና", "Afafkeenna", "Lugha zetu", "ቋንቋዎቻችን"],
  h_min: ["about a min", "ንደቒቕ ኣቢሉ", "daqiiqaddii qiyaastii", "kwa dakika hivi", "በደቂቃ ገደማ"], h_soon: ["example coming soon", "ኣብነት ይመጽእ ኣሎ", "tusaale ayaa imanaya", "mfano unakuja", "ምሳሌ እየመጣ ነው"], h_how: ["How it works & prices", "ከመይ ይሰርሕን ዋጋን", "Sida uu u shaqeeyo iyo qiimaha", "Jinsi inavyofanya kazi na bei", "እንዴት እንደሚሠራና ዋጋ"],
  h_unsure: ["Not sure?", "ርግጸኛ ዲኻ ዘይኮንካ?", "Ma hubtaa?", "Huna uhakika?", "እርግጠኛ አይደሉም?"], h_unsure2: ["Write your idea in one box. We choose the rest.", "ሓሳብካ ኣብ ሓደ ሳጹን ጸሓፍ። እቲ ዝተረፈ ንሕና ንመርጽ።", "Fikraddaada hal sanduuq ku qor. Inta kale annaga ayaa dooranayna.", "Andika wazo lako kwenye kisanduku kimoja. Mengine tunachagua sisi.", "ሐሳብዎን በአንድ ሳጥን ይጻፉ። የቀረውን እኛ እንመርጣለን።"], h_help: ["Help me choose", "ክመርጽ ሓግዙኒ", "Iga caawi doorashada", "Nisaidie kuchagua", "እንድመርጥ እርዱኝ"],
  // ---------- the cards ----------
  c_news: ["Daily news", "ናይ መዓልቲ ዜና", "Wararka maalinta", "Habari za kila siku", "ዕለታዊ ዜና"], g_news: ["A video ready for YouTube", "ንYouTube ድሉው ቪድዮ", "Muuqaal YouTube u diyaar ah", "Video tayari kwa YouTube", "ለYouTube የተዘጋጀ ቪዲዮ"],
  c_ad: ["Ads", "ምልክታ", "Xayaysiis", "Matangazo", "ማስታወቂያ"], g_ad: ["A 6 to 60 second ad, wide and upright", "ካብ 6 ክሳብ 60 ሰከንድ ምልክታ፡ ርሒብን ቀጥታን", "Xayaysiis 6 ilaa 60 ilbiriqsi, ballaaran iyo taagan", "Tangazo la sekunde 6 hadi 60, pana na wima", "ከ6 እስከ 60 ሰከንድ ማስታወቂያ፣ አግድምና ቁም"],
  c_docu: ["Documentaries", "ዶክመንታሪ", "Dokumentari", "Makala", "ዘጋቢ ፊልም"], g_docu: ["A film in chapters", "ብምዕራፋት ዝተኸፋፈለ ፊልም", "Filim cutubyo leh", "Filamu yenye sura", "በምዕራፍ የተከፈለ ፊልም"],
  c_3d: ["3D films", "ናይ 3D ፊልም", "Filimmo 3D ah", "Filamu za 3D", "የ3D ፊልሞች"], g_3d: ["A film with 3D maps and scenes", "ናይ 3D ካርታን ትዕይንታትን ዘለዎ ፊልም", "Filim leh khariidado iyo muuqaallo 3D ah", "Filamu yenye ramani na matukio ya 3D", "የ3D ካርታና ትዕይንት ያለው ፊልም"],
  c_movie: ["Short movies", "ሓጺር ፊልም", "Filimmo gaagaaban", "Filamu fupi", "አጭር ፊልም"], g_movie: ["A short film", "ሓጺር ፊልም", "Filim gaaban", "Filamu fupi", "አጭር ፊልም"],
  c_anim: ["Animation", "ካርቱን", "Kartoon", "Katuni", "ካርቱን"], g_anim: ["A cartoon story or a kids' lesson", "ናይ ካርቱን ታሪኽ ወይ ትምህርቲ ህጻናት", "Sheeko kartoon ama cashar carruureed", "Hadithi ya katuni au somo la watoto", "የካርቱን ታሪክ ወይም የልጆች ትምህርት"],
  c_series: ["Series & seasons", "ተኸታታሊ ፊልም", "Taxane", "Mfululizo", "ተከታታይ ፊልም"], g_series: ["Episodes for a season", "ክፋላት ናይ ሓደ ወቕቲ", "Qaybaha hal xilli", "Vipindi vya msimu", "የአንድ ምዕራፍ ክፍሎች"],
  c_voice: ["Voice only", "ድምጺ ጥራይ", "Cod keliya", "Sauti tu", "ድምፅ ብቻ"], g_voice: ["An MP3 voice file", "ናይ MP3 ድምጺ", "Fayl cod MP3 ah", "Faili ya sauti ya MP3", "የMP3 ድምፅ ፋይል"],
  c_book: ["Book to audio", "መጽሓፍ ናብ ድምጺ", "Buug cod ah", "Kitabu kuwa sauti", "መጽሐፍ ወደ ድምፅ"], g_book: ["An audiobook", "ብድምጺ ዝንበብ መጽሓፍ", "Buug la dhegaysto", "Kitabu cha kusikiliza", "የሚደመጥ መጽሐፍ"],
  // ---------- ready-made pictures ----------
  i_title: ["Tap an idea and see a picture", "ሓሳብ ጠውቕ እሞ ስእሊ ርአ", "Taabo fikrad oo arag sawir", "Gusa wazo uone picha", "ሐሳብ ይንኩና ሥዕል ይመልከቱ"],
  i_free: ["Free, as often as you like", "ናጻ፡ ክንደይ ግዜ እንተ ደሊኻ", "Bilaash, inta jeer ee aad rabto", "Bure, mara nyingi utakavyo", "ነፃ፣ የፈለጉትን ያህል ጊዜ"],
  i_made: ["Example · made earlier with HehuLab", "ኣብነት · ቅድሚ ሕጂ ብሀሁላብ ዝተሰርሐ", "Tusaale · hore loogu sameeyay HehuLab", "Mfano · ilitengenezwa awali na HehuLab", "ምሳሌ · ቀደም ሲል በሀሁላብ የተሠራ"],
  i_next: ["Show another one", "ካልእ ኣርእየኒ", "Mid kale i tus", "Nionyeshe nyingine", "ሌላ አሳየኝ"],
  i_own: ["Now with my own story", "ሕጂ ብናተይ ታሪኽ", "Hadda sheekadayda", "Sasa kwa hadithi yangu", "አሁን በራሴ ታሪክ"],
  i_all: ["You saw all {n} pictures of this idea.", "ናይዚ ሓሳብ ኩለን {n} ስእልታት ርኢኻየን ኣለኻ።", "Waad aragtay dhammaan {n} sawir ee fikraddan.", "Umeona picha zote {n} za wazo hili.", "የዚህን ሐሳብ {n} ሥዕሎች በሙሉ አይተዋል።"],
  // ---------- Easy: 1 the story ----------
  s_title: ["What is your film about?", "ፊልምካ ብዛዕባ እንታይ እዩ?", "Filimkaagu muxuu ku saabsan yahay?", "Filamu yako inahusu nini?", "ፊልምዎ ስለ ምንድን ነው?"],
  s_text: ["Paste your whole story, or write your idea in a few words. Any language.", "ምሉእ ታሪኽካ ለጥፍ፡ ወይ ሓሳብካ ብሒደት ቃላት ጸሓፍ። ብዝኾነ ቋንቋ።", "Dheji sheekadaada oo dhan, ama fikraddaada ku qor erayo kooban. Af kasta.", "Bandika hadithi yako yote, au andika wazo lako kwa maneno machache. Lugha yoyote.", "ታሪክዎን በሙሉ ይለጥፉ፣ ወይም ሐሳብዎን በጥቂት ቃላት ይጻፉ። በማንኛውም ቋንቋ።"],
  s_go_free: ["Show me 3 pictures, free", "3 ስእልታት ኣርእየኒ፡ ናጻ", "I tus 3 sawir, bilaash", "Nionyeshe picha 3, bure", "3 ሥዕሎች አሳየኝ፣ ነፃ"],
  s_go: ["Show me my film", "ፊልመይ ኣርእየኒ", "I tus filimkayga", "Nionyeshe filamu yangu", "ፊልሜን አሳየኝ"],
  s_we: ["We do the rest: narrator, pictures, 3D, music and subtitles.", "እቲ ዝተረፈ ንሕና ንገብሮ፦ ተራኺ፡ ስእልታት፡ 3D፡ ሙዚቃን ጽሑፍን።", "Inta kale annaga ayaa qabanayna: codka, sawirrada, 3D, muusigga iyo qoraalka.", "Mengine tunafanya sisi: msimulizi, picha, 3D, muziki na maandishi.", "የቀረውን እኛ እንሠራለን፦ ተራኪ፣ ሥዕሎች፣ 3D፣ ሙዚቃና የግርጌ ጽሑፍ።"],
  s_kind: ["Kind of film", "ዓይነት ፊልም", "Nooca filimka", "Aina ya filamu", "የፊልሙ ዓይነት"],
  s_auto: ["You choose for me", "ንስኻትኩም ምረጹለይ", "Adigu ii dooro", "Nichagulie wewe", "እናንተ ምረጡልኝ"],
  s_more: ["I want to choose everything myself", "ኩሉ ባዕለይ ክመርጽ ደልየ", "Wax walba aniga ayaa dooranaya", "Nataka kuchagua kila kitu mwenyewe", "ሁሉንም ራሴ መምረጥ እፈልጋለሁ"],
  s_chat: ["Answer questions in a chat", "ብዕላል ሕቶታት ምምላስ", "Su'aalaha kaga jawaab wada hadal", "Jibu maswali kwenye mazungumzo", "በውይይት ጥያቄዎችን መመለስ"],
  s_editor: ["Editor with every button", "ኤዲተር ምስ ኩሉ መልጎማት", "Tifaftire leh badhan kasta", "Kihariri chenye vitufe vyote", "ሁሉም አዝራሮች ያሉት አርታዒ"],
  k_news: ["News", "ዜና", "War", "Habari", "ዜና"], k_docu: ["Documentary", "ዶክመንታሪ", "Dokumentari", "Makala", "ዘጋቢ ፊልም"], k_movie: ["Story", "ታሪኽ", "Sheeko", "Hadithi", "ታሪክ"], k_anim: ["Cartoon", "ካርቱን", "Kartoon", "Katuni", "ካርቱን"], k_ad: ["Ad", "ምልክታ", "Xayaysiis", "Tangazo", "ማስታወቂያ"], k_voice: ["Voice only", "ድምጺ ጥራይ", "Cod keliya", "Sauti tu", "ድምፅ ብቻ"],
  k_series: ["Series", "ተኸታታሊ ፊልም", "Taxane", "Mfululizo", "ተከታታይ ፊልም"],
  // ---------- 2 only when we are not sure ----------
  q_title: ["One question: what should it be?", "ሓንቲ ሕቶ፦ እንታይ ይኹን?", "Hal su'aal: maxay noqotaa?", "Swali moja: iwe nini?", "አንድ ጥያቄ፦ ምን ይሁን?"],
  // ---------- reading ----------
  r_title: ["We are reading your story", "ታሪኽካ ነንብብ ኣለና", "Waxaannu akhrinaynaa sheekadaada", "Tunasoma hadithi yako", "ታሪክዎን እያነበብን ነው"],
  r_time: ["About 1 to 2 minutes. You can leave this page open and do something else.", "ኣስታት 1 ክሳብ 2 ደቓይቕ። እዚ ገጽ ከይዓጸኻ ካልእ ነገር ክትገብር ትኽእል ኢኻ።", "Qiyaastii 1 ilaa 2 daqiiqo. Boggan waad furnaan kartaa oo wax kale qaban kartaa.", "Takriban dakika 1 hadi 2. Unaweza kuacha ukurasa huu wazi ukafanya kitu kingine.", "ከ1 እስከ 2 ደቂቃ ገደማ። ይህን ገጽ ክፍት አድርገው ሌላ ነገር መሥራት ይችላሉ።"],
  r_write: ["Writing your story", "ታሪኽካ ንጽሕፍ ኣለና", "Qorista sheekadaada", "Tunaandika hadithi yako", "ታሪክዎን እየጻፍን"],
  r_scenes: ["Planning the scenes", "ትዕይንታት ነውጽእ", "Qorshaynta muuqaallada", "Tunapanga matukio", "ትዕይንቶችን እያቀድን"],
  r_3d: ["Finding the places on the map", "ቦታታት ኣብ ካርታ ንደሊ", "Raadinta meelaha khariidadda", "Tunatafuta maeneo kwenye ramani", "ቦታዎችን በካርታ እየፈለግን"],
  r_gfx: ["Looking for dates and numbers", "ዕለታትን ቁጽርታትን ንደሊ", "Raadinta taariikhaha iyo tirooyinka", "Tunatafuta tarehe na namba", "ቀኖችንና ቁጥሮችን እየፈለግን"],
  r_draw: ["Drawing the first 3 pictures", "ናይ መጀመርታ 3 ስእልታት ንስእል", "Sawiridda 3-da sawir ee hore", "Tunachora picha 3 za kwanza", "የመጀመሪያዎቹን 3 ሥዕሎች እየሣልን"],
  r_fail: ["This did not work. Your story is still here.", "እዚ ኣይሰርሐን። ታሪኽካ ግና ኣብዚ ኣሎ።", "Tani ma shaqayn. Sheekadaadu weli way joogtaa.", "Hili halikufanikiwa. Hadithi yako bado ipo.", "ይህ አልሠራም። ታሪክዎ ግን እዚሁ አለ።"],
  r_again: ["Try again", "ደጊምካ ፈትን", "Isku day mar kale", "Jaribu tena", "እንደገና ይሞክሩ"],
  // ---------- 3 look + pay ----------
  l_title: ["This is your film", "ፊልምካ እዚ እዩ", "Kani waa filimkaaga", "Hii ndiyo filamu yako", "ፊልምዎ ይህ ነው"],
  l_three: ["The first 3 of about {n} pictures. The others are drawn after you pay, and you can change them all before we make the film.", "ናይ መጀመርታ 3 ካብ ኣስታት {n} ስእልታት። እተን ዝተረፋ ድሕሪ ምኽፋልካ ይስኣላ፡ ቅድሚ ፊልም ምስርሕና ንኹለን ክትቅይረን ትኽእል ኢኻ።", "3-da hore ee qiyaastii {n} sawir. Inta kale waxaa la sawiraa markaad bixiso, oo dhammaantood waad beddeli kartaa ka hor inta aannaan filimka samayn.", "Picha 3 za kwanza kati ya {n} hivi. Nyingine zinachorwa ukishalipa, na unaweza kuzibadilisha zote kabla hatujatengeneza filamu.", "ከ{n} ገደማ ሥዕሎች የመጀመሪያዎቹ 3። ሌሎቹ ከከፈሉ በኋላ ይሣላሉ፤ ፊልሙን ከመሥራታችን በፊት ሁሉንም መቀየር ይችላሉ።"],
  l_nofree: ["You already used your 3 free pictures. Here are your scenes and the price.", "እተን 3 ናጻ ስእልታትካ ድሮ ተጠቒምካለን ኢኻ። ትዕይንታትካን ዋጋን እነዉ።", "3-daadii sawir ee bilaashka ahayd waad isticmaashay. Waa kuwan muuqaalladaada iyo qiimaha.", "Tayari umetumia picha zako 3 za bure. Haya hapa matukio yako na bei.", "3ቱን ነፃ ሥዕሎች ተጠቅመዋል። ትዕይንቶችዎና ዋጋው እነሆ።"],
  l_today: ["All free pictures of today are given out. Come back tomorrow for yours, or go on now.", "ናይ ሎሚ ናጻ ስእልታት ተወዲአን። ንናትካ ጽባሕ ተመለስ፡ ወይ ሕጂ ቀጽል።", "Sawirradii bilaashka ahaa ee maanta way dhammaadeen. Berri u soo noqo, ama hadda sii wad.", "Picha zote za bure za leo zimeisha. Rudi kesho kwa zako, au endelea sasa.", "የዛሬዎቹ ነፃ ሥዕሎች አልቀዋል። ለእርስዎ ነገ ይመለሱ፣ ወይም አሁን ይቀጥሉ።"],
  l_name: ["Title", "ኣርእስቲ", "Cinwaan", "Kichwa", "ርዕስ"], l_voice: ["Narrator", "ተራኺ", "Codka", "Msimulizi", "ተራኪ"], l_logo: ["Your logo", "ሎጎኻ", "Astaantaada", "Nembo yako", "አርማዎ"], l_change: ["Change", "ቀይር", "Beddel", "Badilisha", "ቀይር"], l_add: ["Add", "ወስኽ", "Ku dar", "Ongeza", "ጨምር"], l_none: ["none", "የለን", "ma jiro", "hakuna", "የለም"],
  l_we: ["We chose for you", "ንሕና ዝመረጽናልካ", "Waxaannu kuu dooranay", "Tumekuchagulia", "እኛ የመረጥንልዎ"], l_see: ["See or change it", "ርአ ወይ ቀይር", "Arag ama beddel", "Ona au badilisha", "ይመልከቱ ወይም ይቀይሩ"], l_close: ["Close", "ዕጾ", "Xir", "Funga", "ዝጋ"],
  n_min: ["about {n}", "ኣስታት {n}", "qiyaastii {n}", "takriban {n}", "{n} ገደማ"],
  n_scenes: ["{n} scenes", "{n} ትዕይንታት", "{n} muuqaal", "matukio {n}", "{n} ትዕይንቶች"], n_3d: ["{n} in 3D", "{n} ብ3D", "{n} oo 3D ah", "{n} za 3D", "{n} በ3D"], n_move: ["{n} moving scenes", "{n} ዝንቀሳቐሳ ትዕይንታት", "{n} muuqaal oo dhaqaaqaya", "matukio {n} yanayosonga", "{n} የሚንቀሳቀሱ ትዕይንቶች"], n_gfx: ["{n} graphics", "{n} ግራፊክስ", "{n} garaafyo", "michoro {n}", "{n} ግራፊክሶች"], n_music: ["music", "ሙዚቃ", "muusig", "muziki", "ሙዚቃ"], n_subs: ["subtitles", "ጽሑፍ", "qoraal hoose", "maandishi", "የግርጌ ጽሑፍ"],
  p_price: ["Price", "ዋጋ", "Qiimaha", "Bei", "ዋጋ"], p_wait: ["Working out the price…", "ዋጋ ንሕስብ ኣለና…", "Xisaabinta qiimaha…", "Tunakokotoa bei…", "ዋጋውን እያሰላን…"],
  p_pay: ["Pay {usd} and draw all my pictures", "{usd} ክፈል እሞ ኩለን ስእልታተይ ይስኣላ", "Bixi {usd} oo dhammaan sawirradayda sawir", "Lipa {usd} na uchore picha zangu zote", "{usd} ከፍለው ሁሉንም ሥዕሎች ያሥሉ"], p_go: ["Draw all my pictures", "ኩለን ስእልታተይ ይስኣላ", "Dhammaan sawirradayda sawir", "Chora picha zangu zote", "ሁሉንም ሥዕሎች ሣልልኝ"],
  p_credit: ["{usd} comes from your credit", "{usd} ካብ ክረዲትካ ይውሰድ", "{usd} waxaa laga jarayaa keydkaaga", "{usd} inatoka kwenye salio lako", "{usd} ከክሬዲትዎ ይቀነሳል"],
  p_safe1: ["{n} picture changes are in the price", "{n} ምቕያር ስእሊ ኣብ ዋጋ ኣሎ", "{n} beddelid sawir ayaa ku jirta qiimaha", "Mabadiliko {n} ya picha yamo kwenye bei", "{n} የሥዕል ለውጦች በዋጋው ውስጥ አሉ"], p_safe2: ["Changed your mind before the film is made? You pay only the drawn pictures, the rest stays as credit.", "ቅድሚ ፊልም ምስርሑ ሓሳብካ ቀይርካ? ዝተሳእላ ስእልታት ጥራይ ትኸፍል፡ እቲ ዝተረፈ ክረዲት ኮይኑ ይጸንሓካ።", "Ma beddeshay fikirkaaga ka hor inta aan filimka la samayn? Waxaad bixinaysaa sawirrada la sawiray oo keliya, inta kale waxay ahaanaysaa keyd.", "Umebadilisha mawazo kabla filamu haijatengenezwa? Unalipia picha zilizochorwa tu, zilizobaki zinabaki kama salio.", "ፊልሙ ከመሠራቱ በፊት ሐሳብዎን ቀየሩ? የተሣሉትን ሥዕሎች ብቻ ይከፍላሉ፣ የቀረው ክሬዲት ሆኖ ይቆያል።"],
  p_safe3: ["The payment page is Stripe. We never see your card.", "ገጽ ክፍሊት ናይ Stripe እዩ። ካርድኻ ፈጺምና ኣይንርእዮን።", "Bogga lacag bixintu waa Stripe. Kaarkaaga marna ma aragno.", "Ukurasa wa malipo ni Stripe. Hatuoni kadi yako kamwe.", "የክፍያው ገጽ Stripe ነው። ካርድዎን በፍጹም አናየውም።"],
  p_waiting: ["Your payment arrived? One moment, we are checking it…", "ክፍሊትካ በጺሑ? ሓንሳብ ጽናሕ፡ ንምርምር ኣለና…", "Lacagtaadu ma timid? Hal daqiiqo, waan hubinaynaa…", "Malipo yako yamefika? Subiri kidogo, tunakagua…", "ክፍያዎ ደርሷል? አንድ አፍታ፣ እያረጋገጥን ነው…"], p_not: ["The payment was not finished. Nothing was taken. Your film is still here.", "ክፍሊት ኣይተወድአን። ዝተወስደ ገንዘብ የለን። ፊልምካ ኣብዚ ኣሎ።", "Lacag bixinta lama dhammayn. Waxba lama qaadin. Filimkaagu weli waa halkan.", "Malipo hayakukamilika. Hakuna kilichochukuliwa. Filamu yako bado ipo.", "ክፍያው አልተጠናቀቀም። ምንም አልተወሰደም። ፊልምዎ እዚሁ አለ።"],
  l_back: ["Change my story", "ታሪኸይ ክቕይር", "Beddel sheekadayda", "Badilisha hadithi yangu", "ታሪኬን ልቀይር"],
  // ---------- 4 all pictures ----------
  a_title: ["Look at your pictures", "ስእልታትካ ርአ", "Eeg sawirradaada", "Tazama picha zako", "ሥዕሎችዎን ይመልከቱ"], a_paid: ["Paid", "ተኸፊሉ", "La bixiyay", "Imelipwa", "ተከፍሏል"],
  a_text: ["Tap a picture that is wrong and say what should change.", "ዘይቅኑዕ ስእሊ ጠውቕ እሞ እንታይ ክቕየር ከም ዘለዎ ንገር።", "Taabo sawirka qaldan oo sheeg waxa la beddelayo.", "Gusa picha yenye kosa useme nini kibadilike.", "የተሳሳተውን ሥዕል ይንኩና ምን መቀየር እንዳለበት ይንገሩ።"],
  a_draw: ["Drawing your pictures: {a} of {b}", "ስእልታትካ ይስኣላ ኣለዋ፦ {a} ካብ {b}", "Sawirradaada waa la sawirayaa: {a} ka mid ah {b}", "Tunachora picha zako: {a} kati ya {b}", "ሥዕሎችዎ እየተሣሉ ነው፦ {a} ከ{b}"], a_left: ["about {n} min left", "ኣስታት {n} ደቒቕ ተሪፉ", "qiyaastii {n} daqiiqo ayaa hadhay", "takriban dakika {n} zimebaki", "{n} ደቂቃ ገደማ ቀርቷል"],
  a_changes: ["{a} of {b} changes used", "{a} ካብ {b} ምቕያራት ተጠቒምካ", "{a} ka mid ah {b} beddelid la isticmaalay", "Mabadiliko {a} kati ya {b} yametumika", "ከ{b} ለውጦች {a} ተጠቅመዋል"], a_go: ["Yes, make my film", "እወ፡ ፊልመይ ስርሑ", "Haa, filimkayga samee", "Ndiyo, tengeneza filamu yangu", "አዎ፣ ፊልሜን ሥሩ"], a_wait: ["Wait until every picture is ready", "ኩለን ስእልታት ክሳብ ዝዳለዋ ተጸበ", "Sug ilaa sawir kasta diyaar noqdo", "Subiri hadi picha zote ziwe tayari", "ሁሉም ሥዕሎች እስኪዘጋጁ ይጠብቁ"],
  a_more: ["{usd} more for your changes", "ን ለውጥታትካ {usd} ተወሳኺ", "{usd} dheeraad ah oo beddelkaaga ah", "{usd} zaidi kwa mabadiliko yako", "ለለውጦችዎ {usd} ተጨማሪ"], a_time: ["Ready about {n} after you tap. We email you. You can close the page.", "ድሕሪ ምጥዋቕካ ኣብ ውሽጢ ኣስታት {n} ይዳሎ። ኢመይል ክንሰደልካ ኢና። ገጽ ክትዓጽዎ ትኽእል ኢኻ።", "Waxay diyaar noqonaysaa qiyaastii {n} kadib. Iimayl ayaannu kuu soo diraynaa. Bogga waad xidhi kartaa.", "Itakuwa tayari takriban {n} baada ya kugusa. Tutakutumia barua pepe. Unaweza kufunga ukurasa.", "ከነኩ በኋላ በ{n} ገደማ ይዘጋጃል። ኢሜይል እንልካለን። ገጹን መዝጋት ይችላሉ።"],
  a_wrong: ["Something wrong? Tell us", "ጌጋ ነገር ኣሎ? ንገረና", "Wax ma khaldan yihiin? Noo sheeg", "Kuna kosa? Tuambie", "የተሳሳተ ነገር አለ? ይንገሩን"], a_stop: ["I don't want this film. Give the rest back", "እዚ ፊልም ኣይደልዮን። ዝተረፈ ገንዘብ መልሱለይ", "Filimkan ma rabo. Inta hadhay ii soo celi", "Sitaki filamu hii. Nirudishieni kilichobaki", "ይህን ፊልም አልፈልግም። የቀረውን መልሱልኝ"], a_stop_ask: ["Stop this film? You pay only the pictures that are drawn already. The rest comes back as credit for another film.", "እዚ ፊልም ደው ይበል? ድሮ ዝተሳእላ ስእልታት ጥራይ ትኸፍል። እቲ ዝተረፈ ንኻልእ ፊልም ክረዲት ኮይኑ ይምለሰካ።", "Ma joojinaa filimkan? Waxaad bixinaysaa sawirrada hore loo sawiray oo keliya. Inta kale waxay kuugu soo noqonaysaa keyd filim kale.", "Tusimamishe filamu hii? Unalipia picha zilizochorwa tayari tu. Zilizobaki zinarudi kama salio la filamu nyingine.", "ይህን ፊልም እናቁም? የተሣሉትን ሥዕሎች ብቻ ይከፍላሉ። የቀረው ለሌላ ፊልም ክሬዲት ሆኖ ይመለሳል።"], a_stopped: ["Stopped. {usd} is back as credit.", "ደው ኢሉ። {usd} ክረዲት ኮይኑ ተመሊሱ።", "Waa la joojiyay. {usd} ayaa keyd ahaan u soo noqday.", "Imesimamishwa. {usd} imerudi kama salio.", "ቆሟል። {usd} ክሬዲት ሆኖ ተመልሷል።"],
  // ---------- places ----------
  m_title: ["We could not find {n} on the map", "ን {n} ኣብ ካርታ ክንረኽቦ ኣይከኣልናን", "Khariidadda kagama helin {n}", "Hatukuweza kupata {n} kwenye ramani", "{n} በካርታው ላይ ልናገኝ አልቻልንም"], m_text: ["Tap the map to show us where it is.", "ኣበይ ከም ዘሎ ንምርኣይ ኣብ ካርታ ጠውቕ።", "Taabo khariidadda si aad noo tusto halka ay ku taal.", "Gusa ramani utuonyeshe ilipo.", "የት እንዳለ ለማሳየት ካርታውን ይንኩ።"], m_found: ["{a} places found, {b} missing", "{a} ቦታታት ተረኺቦም፡ {b} ጎዲሎም", "{a} meel ayaa la helay, {b} waa maqan yihiin", "Maeneo {a} yamepatikana, {b} hayapo", "{a} ቦታዎች ተገኝተዋል፣ {b} ጎድለዋል"], m_ok: ["It is here", "ኣብዚ እዩ", "Waa halkan", "Ipo hapa", "እዚህ ነው"], m_skip: ["Leave it out", "ግደፎ", "Ka tag", "Iache", "ይቅር"], m_type: ["Or write it another way, with the country", "ወይ ብኻልእ ኣገባብ ምስ ሃገሩ ጸሓፎ", "Ama si kale u qor, dalka ku dar", "Au iandike kwa njia nyingine, pamoja na nchi", "ወይም በሌላ መንገድ ከአገሩ ጋር ይጻፉት"], m_find: ["Find", "ድለ", "Raadi", "Tafuta", "ፈልግ"], m_no: ["We still cannot find it. Tap the map.", "ገና ክንረኽቦ ኣይከኣልናን። ካርታ ጠውቕ።", "Weli ma helin. Taabo khariidadda.", "Bado hatuipati. Gusa ramani.", "አሁንም አላገኘነውም። ካርታውን ይንኩ።"],
  // ---------- 5 while it is made ----------
  w_close: ["You can close this page. We email you when your film is ready.", "እዚ ገጽ ክትዓጽዎ ትኽእል ኢኻ። ፊልምካ ምስ ተዳለወ ኢመይል ክንሰደልካ ኢና።", "Boggan waad xidhi kartaa. Markuu filimku diyaar noqdo iimayl ayaannu kuu soo diraynaa.", "Unaweza kufunga ukurasa huu. Tutakutumia barua pepe filamu ikiwa tayari.", "ይህን ገጽ መዝጋት ይችላሉ። ፊልምዎ ሲዘጋጅ ኢሜይል እንልካለን።"],
};
