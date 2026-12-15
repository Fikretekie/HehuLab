"use client";

// 🌐 Education demo: the buttons and headings follow the language the child picked (Fik, Dec 13:
// "if Swahili is selected, everything changes to it"). A 🌐 button in the top bar switches back to English.
// Tigrinya/Amharic/Somali/Swahili texts are first drafts — a native speaker checks them before going live.
import { useKid } from "./KidState";

const T = {
  "menu.start": { en: "Start", ti: "ጀምር", am: "ጀምር", so: "Bilow", sw: "Anza" },
  "menu.learn": { en: "Learn", ti: "ተማሃር", am: "ተማር", so: "Baro", sw: "Jifunze" },
  "menu.games": { en: "Games", ti: "ጸወታታት", am: "ጨዋታዎች", so: "Ciyaaro", sw: "Michezo" },
  "menu.stories": { en: "Stories", ti: "ዛንታታት", am: "ታሪኮች", so: "Sheekooyin", sw: "Hadithi" },
  "menu.read": { en: "Read & Write", ti: "ንበብን ጽሓፍን", am: "አንብብና ጻፍ", so: "Akhri & Qor", sw: "Soma na Andika" },
  "menu.homework": { en: "Homework", ti: "ዕዮ ገዛ", am: "የቤት ስራ", so: "Shaqo guri", sw: "Kazi ya nyumbani" },
  "menu.settings": { en: "Settings", ti: "ምርጫታት", am: "ቅንብሮች", so: "Dejinta", sw: "Mipangilio" },
  // Dec 15: Somali + Swahili are read by our AI voice (made from real family voices), so the footer says so honestly
  footer: {
    en: "Rodas and the animal friends are AI teachers. Their voices are made from real family voices.",
    ti: "ሮዳስን ኣዕሩኽቲ እንስሳታትን AI መምህራን እዮም። ድምጾም ካብ ድምጺ ሓቀኛ ስድራ እዩ ተሰሪሑ።",
    am: "ሮዳስ እና የእንስሳት ጓደኞቿ የAI አስተማሪዎች ናቸው። ድምፃቸው ከእውነተኛ ቤተሰብ ድምፅ የተሰራ ነው።",
    so: "Rodas iyo saaxiibbada xayawaanku waa macallimiin AI ah. Codadkooda waxaa laga sameeyay codad qoys dhab ah.",
    sw: "Rodas na marafiki wanyama ni walimu wa AI. Sauti zao zimetengenezwa kutoka kwa sauti za familia halisi.",
  },
  "path.your_path": { en: "Your learning path", ti: "መንገዲ ትምህርትኻ", am: "የትምህርት መንገድህ", so: "Waddadaada waxbarasho", sw: "Njia yako ya kujifunza" },
  "path.your_course": { en: "Your course", ti: "ኮርስካ", am: "ኮርስህ", so: "Koorsadaada", sw: "Kozi yako" },
  "path.next": { en: "Next up", ti: "ዝቕጽል", am: "ቀጣዩ", so: "Kan xiga", sw: "Inayofuata" },
  "path.start_here": { en: "Start here", ti: "ካብዚ ጀምር", am: "ከዚህ ጀምር", so: "Halkan ka bilow", sw: "Anza hapa" },
  "path.not_sure": { en: "Not sure where to start?", ti: "ካበይ ከም እትጅምር ኣይፈለጥካን?", am: "ከየት እንደምትጀምር እርግጠኛ አይደለህም?",
    so: "Ma hubtid meesha aad ka bilaabayso?", sw: "Huna uhakika uanzie wapi?" },
  "path.placement": { en: "Take the 2-minute placement test and we'll pick the right level.",
    ti: "ናይ 2 ደቒቕ ፈተና ውሰድ፡ ንሕና ድማ ቅኑዕ ደረጃ ክንመርጸልካ ኢና።", am: "የ2 ደቂቃ ምደባ ፈተና ውሰድ፣ ትክክለኛውን ደረጃ እንመርጥልሃለን።",
    so: "Qaado imtixaanka 2-daqiiqo ah, waxaanan kuu dooranaynaa heerka saxda ah.", sw: "Fanya jaribio la dakika 2 nasi tutakuchagulia kiwango sahihi." },
  "path.take_test": { en: "Take the test", ti: "ፈተና ውሰድ", am: "ፈተናውን ውሰድ", so: "Qaado imtixaanka", sw: "Fanya jaribio" },
  "path.plan": { en: "See the whole plan, level by level →", ti: "ምሉእ መደብ ብደረጃ ርአ →", am: "ሙሉውን እቅድ በደረጃ ተመልከት →",
    so: "Arag qorshaha oo dhan, heer heer →", sw: "Ona mpango mzima, kiwango kwa kiwango →" },
  start: { en: "Start", ti: "ጀምር", am: "ጀምር", so: "Bilow", sw: "Anza" },
  ai_teacher: { en: "AI teacher", ti: "AI መምህር", am: "AI አስተማሪ", so: "Macallin AI", sw: "Mwalimu wa AI" },
  progress: { en: "Progress", ti: "ምዕባለ", am: "እድገት", so: "Horumar", sw: "Maendeleo" },
  lessons_done: { en: "Lessons done", ti: "ዝተወድኡ ትምህርትታት", am: "የተጠናቀቁ ትምህርቶች", so: "Casharro la dhammeeyay", sw: "Masomo yaliyokamilika" },
  stars: { en: "Stars", ti: "ኮኾባት", am: "ኮከቦች", so: "Xiddigo", sw: "Nyota" },
  "app.lets": { en: "Let's get started", ti: "ንጀምር", am: "እንጀምር", so: "Aan bilowno", sw: "Tuanze" },
  "app.who_what": { en: "Who is learning, and what?", ti: "መን እዩ ዝመሃር፡ እንታይከ?", am: "ማን ነው የሚማረው፣ ምንስ?",
    so: "Yaa wax baranaya, maxaase?", sw: "Nani anajifunza, na nini?" },
  "app.who": { en: "1. Who is learning?", ti: "1. መን እዩ ዝመሃር?", am: "1. ማን ነው የሚማረው?", so: "1. Yaa wax baranaya?", sw: "1. Nani anajifunza?" },
  "app.what": { en: "2. What do you want to learn?", ti: "2. እንታይ ክትመሃር ትደሊ?", am: "2. ምን መማር ትፈልጋለህ?",
    so: "2. Maxaad rabtaa inaad barato?", sw: "2. Unataka kujifunza nini?" },
  "app.math": { en: "4. Learn math too?", ti: "4. ሒሳብ እውን ክትመሃር?", am: "4. ሂሳብም ትማራለህ?", so: "4. Xisaab ma baranaysaa?", sw: "4. Ujifunze hesabu pia?" },
  "app.teacher_q": { en: "Who will teach you?", ti: "መን ክምህረካ?", am: "ማን ያስተምርሃል?", so: "Yaa ku bari doona?", sw: "Nani atakufundisha?" },
  "app.your_teacher": { en: "Your teacher", ti: "መምህርካ", am: "አስተማሪህ", so: "Macallinkaaga", sw: "Mwalimu wako" },
  "stories.eyebrow": { en: "Bedtime stories", ti: "ናይ ድቃስ ዛንታታት", am: "የመኝታ ጊዜ ታሪኮች", so: "Sheekooyinka hurdada", sw: "Hadithi za kulala" },
  "stories.title": { en: "Stories with Rodas", ti: "ዛንታታት ምስ ሮዳስ", am: "ታሪኮች ከሮዳስ ጋር", so: "Sheekooyin la socda Rodas", sw: "Hadithi na Rodas" },
  "read.eyebrow": { en: "Reading and writing", ti: "ንባብን ጽሕፈትን", am: "ንባብ እና ጽሕፈት", so: "Akhris iyo qoris", sw: "Kusoma na kuandika" },
  "read.title": { en: "📖 Read a story, ✍️ then write it", ti: "📖 ዛንታ ኣንብብ፡ ✍️ ድሕሪኡ ጽሓፎ", am: "📖 ታሪክ አንብብ፣ ✍️ ከዚያ ጻፈው",
    so: "📖 Akhri sheeko, ✍️ kadibna qor", sw: "📖 Soma hadithi, ✍️ kisha iandike" },
  back: { en: "◀ Back", ti: "◀ ንድሕሪት", am: "◀ ተመለስ", so: "◀ Dib u noqo", sw: "◀ Rudi" },
  next: { en: "Next ▶", ti: "ቀጽል ▶", am: "ቀጣይ ▶", so: "Xiga ▶", sw: "Mbele ▶" },
  "hw.title": { en: "This week's sheets", ti: "ናይዚ ሰሙን ወረቐታት", am: "የዚህ ሳምንት ወረቀቶች", so: "Waraaqaha toddobaadkan", sw: "Karatasi za wiki hii" },
  "settings.grownups": { en: "For grown-ups", ti: "ንዓበይቲ", am: "ለአዋቂዎች", so: "Dadka waaweyn", sw: "Kwa watu wazima" },
  "settings.title": { en: "{name}'s settings", ti: "ምርጫታት {name}", am: "የ{name} ቅንብሮች", so: "Dejinta {name}", sw: "Mipangilio ya {name}" },
  "settings.child": { en: "Your child", ti: "ቆልዓኹም", am: "ልጅዎ", so: "Ilmahaaga", sw: "Mtoto wako" },
  "settings.teacher": { en: "Teacher", ti: "መምህር", am: "አስተማሪ", so: "Macallin", sw: "Mwalimu" },
  "settings.parents": { en: "For parents", ti: "ንወለዲ", am: "ለወላጆች", so: "Waalidiinta", sw: "Kwa wazazi" },
  "lesson.did_it": { en: "You did it, {name}!", ti: "ገይርካዮ {name}!", am: "ጎበዝ {name}!", so: "Waad samaysay, {name}!", sw: "Umeweza, {name}!" },
  "ui.english": { en: "English", ti: "English", am: "English", so: "English", sw: "English" },
};

const HAS = ["en", "ti", "am", "so", "sw"]; // tig/byn/kun come when those languages open
const NAMES = { ti: "ትግርኛ", am: "አማርኛ", so: "Soomaali", sw: "Kiswahili" };

// the language the screen speaks: the child's language, unless the grown-up pressed 🌐 English
export function uiLang(kid) {
  if (!kid || kid.ui === "en") return "en";
  return HAS.includes(kid.lang) ? kid.lang : "en";
}

export function useT() {
  const ctx = useKid();
  const kid = ctx?.kid;
  const lang = uiLang(kid);
  const t = (key, vars = {}) => {
    const row = T[key];
    let s = row ? row[lang] || row.en : key;
    for (const [k, v] of Object.entries(vars)) s = s.replace(`{${k}}`, v);
    return s;
  };
  // 🌐 the switch in the top bar: child's language ⇄ English
  const other = lang === "en" ? (HAS.includes(kid?.lang) && kid.lang !== "en" ? NAMES[kid.lang] : null) : "English";
  const toggle = () => ctx?.update({ ui: lang === "en" ? "auto" : "en" });
  return { t, lang, other, toggle, geez: lang === "ti" || lang === "am" };
}
