// HehuLab Studio (DEMO, 2026-11-24): the plan in Fik's doc "HehuLab Studio — Movie, News, Documentary & Ads Plan".
// Everything here is example data. Nothing is generated or charged yet: the real pictures, video and voices come
// later from Amazon Bedrock (Claude for scripts, picture and video models) and our own trained voices.

// 1 credit = $0.10. Prices (fal.ai, checked 2026-11-27):
//  • Every scene starts as a PICTURE with the right characters in it (made from their character cards).
//  • Video shots with ONE character: Hailuo 2.3 Standard animates that picture (768p, $0.28 per 6 s ≈ $2.80/min).
//  • Video shots with TWO or more characters: Kling 3.0 Standard with the character cards as "elements"
//    (720p, $0.084/s ≈ $5.04/min). Plan: about 80% Hailuo + 20% Kling.
//  "Our cost" includes the scene pictures and ~30% for clips made again.
export const CREDIT_USD = 0.1;
export const PRICE = {
  picture: { perMin: 16, cost: 0.7, name: "Picture shots", note: "AI picture with a slow camera move" },
  video: { perMin: 90, cost: 4.6, name: "Video shots", note: "Real AI video (Hailuo 2.3 + Kling 3.0)" },
  news: { perMin: 10, cost: 0.4, name: "News style", note: "Presenter, headlines, maps" },
  voice: { perMin: 5, cost: 0.02, name: "Voice only", note: "Text to speech, MP3" },
};
export const MIXES = [0, 10, 20, 30, 50, 80, 100]; // % of the film that is real video
export const RECOMMENDED_MIX = 20;
// Credits per minute for a mix: the picture part + the video part.
export const perMinFor = (mix) => (PRICE.picture.perMin * (100 - mix) + PRICE.video.perMin * mix) / 100;
export const costPerMinFor = (mix) => (PRICE.picture.cost * (100 - mix) + PRICE.video.cost * mix) / 100;

// The shots Claude recommends. Calm shots are pictures (cheap); action needs video.
export const SHOTS = {
  bird: { icon: "🦅", name: "Bird's-eye view", kind: "picture" },
  zoom: { icon: "🔍", name: "Slow zoom", kind: "picture" },
  pan: { icon: "↔️", name: "Slow pan", kind: "picture" },
  still: { icon: "🖼️", name: "Still with text", kind: "picture" },
  slowmo: { icon: "🐢", name: "Slow motion", kind: "video" },
  action: { icon: "🎥", name: "Action", kind: "video" },
};
export const SCENE_SECONDS = 8; // each demo scene is one 8-second shot

// Which video tool makes a video shot: one character → Hailuo (cheap), two or more → Kling (keeps every face).
export const ENGINES = {
  picture: { name: "AI picture", note: "Picture of the scene + slow camera move" },
  hailuo: { name: "Hailuo 2.3", note: "Animates the scene picture (1 character)" },
  kling: { name: "Kling 3.0", note: "Keeps every face the same (2+ characters)" },
};
export const engineFor = (kind, people) => (kind !== "video" ? "picture" : people >= 2 ? "kling" : "hailuo");
export const MAX_FACES = 4; // most video tools keep about 2-4 faces the same in one shot

// 🎭 Characters (series): after the script, the Studio lists every character and asks for a picture of each:
// upload a photo, or let the AI design one. The card (name, picture, look) is used in every scene of the season.
// `looks` are the demo's "AI design" choices. Crowds (villagers) need no picture.
export const DEMO_CHARACTERS = [
  { id: "haile", name: "Haile", short: "Haile", role: "Main character · shepherd boy, 10", about: "Short curly hair, white shirt, brave eyes", looks: ["👦🏾", "🧒🏾", "👦🏽", "🧑🏾"], lines: 2 },
  { id: "father", name: "Father Tesfamariam", short: "Father", role: "Haile's father", about: "Gray beard, white gabi, kind face", looks: ["👨🏾‍🦳", "🧔🏾", "👴🏾", "🧔🏾‍♂️"], lines: 1 },
  { id: "mother", name: "Haile's mother", short: "Mother", role: "Mother", about: "Netsela shawl, braided hair", looks: ["👩🏾", "🧕🏾", "👩🏾‍🦱", "👵🏾"], lines: 1 },
  { id: "doctor", name: "The doctor", short: "Doctor", role: "Clinic doctor", about: "White coat, glasses", looks: ["👩🏾‍⚕️", "👨🏾‍⚕️", "🧑🏾‍⚕️", "👨🏽‍⚕️"], lines: 1 },
  { id: "village", name: "Neighbours", short: "Neighbours", role: "Crowd", about: "Villagers with lanterns", crowd: true, looks: ["👥"], lines: 1 },
];

export const AD_CREDITS = { 15: 150, 30: 300, 60: 600 }; // one ad, one language, sharp full video
export const AD_COST = { 15: 3, 30: 6, 60: 12 };
export const AD_EXTRA_LANG = 50; // each extra language of the same ad ($5)

export const PACKS = [
  { name: "Starter", price: 10, credits: 100, note: "Try it: 10 minutes of news, or 20 minutes of voice" },
  { name: "Creator", price: 50, credits: 550, note: "+10% bonus · one 20-minute episode at 20% video" },
  { name: "Studio", price: 200, credits: 2400, note: "+20% bonus · one full-video episode, or 8 ads, or 4 picture episodes" },
];

export const STUDIO_LANGS = [
  { id: "ti", name: "Tigrinya", native: "ትግርኛ", voice: "Rodas (Adiam): test voice" },
  { id: "am", name: "Amharic", native: "አማርኛ", voice: "mikal: test recordings" },
  { id: "tig", name: "Tigre", native: "ትግሬ", voice: "Needs more recordings" },
  { id: "byn", name: "Bilen", native: "ብሊን", voice: "Needs more recordings" },
  { id: "so", name: "Somali", native: "Soomaali", voice: "Needs more recordings" },
  { id: "kun", name: "Kunama", native: "Kunama", voice: "Needs more recordings" },
];

export const MODES = [
  { id: "series", icon: "🎬", name: "Series & movies", short: "Seasons and episodes with the same characters", sample: "Haile and the match" },
  { id: "news", icon: "📰", name: "Daily news", short: "A news bulletin every morning, read by a presenter", sample: "Morning bulletin" },
  { id: "docu", icon: "🎞️", name: "Documentaries", short: "A narrated film in chapters, from photos and archive", sample: "Kuno Salsti: Eritrean braids" },
  { id: "ad", icon: "📣", name: "Ads", short: "15, 30 or 60-second ads in every language", sample: "Mesob Store weekend offer" },
  { id: "voice", icon: "🎙️", name: "Voice", short: "Text to speech: your text read aloud in our voices", sample: "voice-over" },
];

// The six steps every project goes through (shown while the demo "makes" it).
export const STEPS = [
  "Writing the script",
  "Fixing the characters (story bible)",
  "Drawing the pictures",
  "Making the video clips",
  "Adding the voices and subtitles",
  "Joining the episode",
];
// Voice only is quicker: no pictures or video.
export const VOICE_STEPS = ["Reading your text", "Choosing the voice", "Making the audio"];

// Example storyboards. Each scene: a picture idea (shown as a placeholder), then the line in Tigrinya, Amharic
// and English. Other languages show the English line until their scripts and voices are ready.
export const DEMOS = {
  series: [
    { shotType: "slowmo", pic: "🔥", sky: "from-[#16305a] to-[#3a1f3d]", chars: ["haile"], shot: "Night. Haile lights a fire with the match.", ti: "ሃይለ ዕንጨይቲ ኣከበ፡ ብክርቢት ድማ ሓዊ ኣጒደ።", am: "ሃይለ እንጨት ሰበሰበ፣ በክብሪትም እሳት አነደደ።", en: "Haile gathered wood and lit a fire with the match." },
    { shotType: "pan", pic: "🐺", sky: "from-[#10223f] to-[#1b2e2a]", chars: [], shot: "Wild animals far away, afraid of the fire.", ti: "ኣብ ርሑቕ ኣራዊት ተሰምዑ፡ ግን ነቲ ሓዊ ርእዮም ኣይቀረቡን።", am: "ከሩቅ የአውሬዎች ድምፅ ተሰማ፣ ነገር ግን እሳቱን አይተው አልቀረቡም።", en: "Wild animals were heard far away, but when they saw the fire, they did not come near." },
    { shotType: "action", pic: "🗣️", sky: "from-[#16305a] to-[#2a2142]", chars: ["haile", "father"], shot: "Haile calls for help beside his father.", ti: "ሃይለ ኣብ ጥቓ ኣቦኡ ኮፍ ኢሉ ብሓይሊ ጸወዐ፡ \"ሓግዙና! ሓግዙና!\"", am: "ሃይለ ከአባቱ አጠገብ ተቀምጦ በኃይል ጮኸ፣ \"እርዱን! እርዱን!\"", en: "Haile sat near his father and called loudly, \"Help us! Help us!\"" },
    { shotType: "action", pic: "🏮", sky: "from-[#1d2b4f] to-[#3b2a17]", chars: ["mother", "village"], shot: "The mother and neighbours run with lanterns.", ti: "ኣደ ሃይለን ጎረባብትን ፋኑስ ሒዞም ጐየዩ መጹ።", am: "የሃይለ እናትና ጎረቤቶች ፋኖስ ይዘው እየሮጡ መጡ።", en: "Haile's mother and the neighbors came running with lanterns." },
    { shotType: "zoom", pic: "🩺", sky: "from-[#14304a] to-[#123a33]", chars: ["doctor", "father"], shot: "At the clinic: the doctor gives medicine.", ti: "ሓኪም ፈውሲ ሃቦም፡ \"ብግዜኹም ስለ ዝመጻእኩም ኣብ ሓደጋ የለን\" በለ።", am: "ሐኪሙ መድኃኒት ሰጣቸውና፣ \"በጊዜ ስለመጣችሁ ከአደጋ ወጥተዋል\" አለ።", en: "The doctor gave him medicine and said, \"Because you came in time, he is out of danger.\"" },
    { shotType: "zoom", pic: "🤗", sky: "from-[#2b3f6b] to-[#4a3a1a]", chars: ["father", "haile"], shot: "Morning. The father hugs Haile.", ti: "ንሃይለ ሓቚፎም፡ \"ወደይ፡ ጀግና ኢኻ\" በልዎ።", am: "ሃይለን አቅፈው፣ \"ልጄ፣ ጀግና ነህ\" አሉት።", en: "He hugged Haile and said, \"My son, you are a hero.\"" },
  ],
  news: [
    { shotType: "still", pic: "🎙️", sky: "from-[#16305a] to-[#10223f]", shot: "Presenter in the studio, logo behind her.", ti: "እንቋዕ ብደሓን መጻእኩም። እዚ ናይ ሎሚ ዜና እዩ።", am: "እንኳን ደህና መጣችሁ። ይህ የዛሬ ዜና ነው።", en: "Welcome. This is today's news." },
    { shotType: "still", pic: "📚", sky: "from-[#14304a] to-[#1b2e2a]", shot: "Headline card + photo: a new community library.", ti: "ኣብ ከተማና ሓድሽ ቤተ-መጻሕፍቲ ንቆልዑ ተኸፊቱ።", am: "በከተማችን ለልጆች አዲስ ቤተ መጻሕፍት ተከፈተ።", en: "A new children's library has opened in our city." },
    { shotType: "bird", pic: "🌦️", sky: "from-[#1d2b4f] to-[#16305a]", shot: "Weather map with icons.", ti: "ጽባሕ ብርሃን ኮይኑ፡ ምሸት ግን ዝናብ ክህሉ ይኽእል።", am: "ነገ ፀሐያማ ይሆናል፣ ምሽት ግን ዝናብ ሊኖር ይችላል።", en: "Tomorrow will be sunny, but there may be rain in the evening." },
    { shotType: "still", pic: "👋", sky: "from-[#16305a] to-[#2a2142]", shot: "Presenter says goodbye.", ti: "ስለ ዝተኸታተልኩምና የቐንየልና። ጽባሕ ክንራኸብ ኢና።", am: "ስለተከታተላችሁን እናመሰግናለን። ነገ እንገናኛለን።", en: "Thank you for watching. See you tomorrow." },
  ],
  docu: [
    { shotType: "pan", pic: "🌾", sky: "from-[#3b3020] to-[#16305a]", shot: "Chapter 1. Women working in the fields at harvest.", ti: "ኣብ ወቕቲ ስራሕ ሕርሻ፡ ኣንስቲ ግዜ ስለ ዘይነበረን ብሃወኽ ይቝነና ነበራ።", am: "በእርሻ ወቅት ሴቶች ጊዜ ስላልነበራቸው ሹሩባቸውን በፍጥነት ይሠሩ ነበር።", en: "During the farming season, women had no time, so they braided their hair quickly." },
    { shotType: "still", pic: "🐂", sky: "from-[#1b2e2a] to-[#3b3020]", shot: "Chapter 2. Sharing: an ox lent to a neighbour.", ti: "ኣብ ባህልና ሳልስቲ ማለት ምክፋልን ምትሕግጋዝን እዩ።", am: "በባህላችን ሳልስቲ ማለት መካፈልና መረዳዳት ነው።", en: "In our culture, salsti (three days) means sharing and helping each other." },
    { shotType: "zoom", pic: "💇🏾‍♀️", sky: "from-[#3a1f3d] to-[#16305a]", shot: "Chapter 3. January: beautiful braids for the season.", ti: "ኣብ ወርሒ ጥሪ፡ ጽቡቕ ቍኖታት ከም ኣልባሶ፡ ጋመ፡ ስገምን ሳዱላን ይቝነና።", am: "በጥር ወር እንደ አልባሶ፣ ጋመ፣ ስገምና ሳዱላ ያሉ ውብ ሹሩባዎችን ይሠሩ ነበር።", en: "In January, they braided beautiful styles like Albaso, Game, Sigem and Sadula." },
    { shotType: "zoom", pic: "✨", sky: "from-[#2b3f6b] to-[#3a1f3d]", shot: "Ending. Old photos fade into a modern girl's braids.", ti: "ቍኖ ናይ ኤርትራ ጽባቐን ክብሪን ባህልና እዩ።", am: "የኤርትራ ሹሩባ የባህላችን ውበትና ኩራት ነው።", en: "Eritrean braids are the beauty and pride of our culture." },
  ],
  ad: [
    { shotType: "zoom", pic: "🛍️", sky: "from-[#3a2f14] to-[#16305a]", shot: "Logo appears over a warm kitchen.", ti: "መሶብ ስቶር፡ ጣዕሚ ዓድኹም ኣብ ገዛኹም።", am: "መሶብ ስቶር፣ የሀገራችሁ ጣዕም በቤታችሁ።", en: "Mesob Store: the taste of home, at your home." },
    { shotType: "slowmo", pic: "☕", sky: "from-[#3b3020] to-[#3a1f3d]", shot: "Close-up: coffee pouring, fresh injera.", ti: "ቡንን እንጀራን፡ ሓድሽን ጥዑምን።", am: "ቡናና እንጀራ፣ ትኩስና ጣፋጭ።", en: "Coffee and injera, fresh and delicious." },
    { shotType: "still", pic: "🏷️", sky: "from-[#3d241e] to-[#16305a]", shot: "Big price card: 10% off this weekend.", ti: "ኣብዚ ቀዳመ ሰንበት 10% ቅናሽ!", am: "በዚህ ቅዳሜና እሁድ 10% ቅናሽ!", en: "10% off this weekend!" },
    { shotType: "still", pic: "📲", sky: "from-[#16305a] to-[#14304a]", shot: "Website and phone number, logo.", ti: "ሎሚ ኣብ mesobstore.com ዕደጉ።", am: "ዛሬ በ mesobstore.com ይግዙ።", en: "Shop today at mesobstore.com." },
  ],
  voice: [
    { pic: "🎙️", sky: "from-[#16305a] to-[#2a2142]", shot: "Line 1 · audio", ti: "እንቋዕ ብደሓን መጻእኩም። እዚ ናይ ሎሚ ዜና እዩ።", am: "እንኳን ደህና መጣችሁ። ይህ የዛሬ ዜና ነው።", en: "Welcome. This is today's news." },
    { pic: "🎙️", sky: "from-[#14304a] to-[#1b2e2a]", shot: "Line 2 · audio", ti: "ሃይለ ዕንጨይቲ ኣከበ፡ ብክርቢት ድማ ሓዊ ኣጒደ።", am: "ሃይለ እንጨት ሰበሰበ፣ በክብሪትም እሳት አነደደ።", en: "Haile gathered wood and lit a fire with the match." },
    { pic: "🎙️", sky: "from-[#3a2f14] to-[#16305a]", shot: "Line 3 · audio", ti: "ስለ ዝተኸታተልኩምና የቐንየልና።", am: "ስለተከታተላችሁን እናመሰግናለን።", en: "Thank you for watching." },
  ],
};

export const credits = (n) => Math.round(n).toLocaleString();
export const dollars = (c) => "$" + (c * CREDIT_USD).toLocaleString(undefined, { maximumFractionDigits: 0 });
