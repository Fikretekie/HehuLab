// Bedtime stories: each one is a list of lines [Tigrinya, English, picture].
// DRAFTS: Fik checks the Tigrinya, then the teller records each line in the voices site (send the story to her
// 📁 folder in one go, so one story = one voice). A line plays her recording when its text matches exactly;
// until then it shows on screen and the story moves on by itself.

import { Camel, Goat, Sheep } from "./Avatars";

// A big emoji in a soft circle, for stories that don't have a drawn animal (yet).
function emojiPic(e) {
  const Pic = ({ size = 64 }) => (
    <span
      aria-hidden="true"
      style={{ width: size, height: size, fontSize: size * 0.58, display: "inline-flex", alignItems: "center", justifyContent: "center", borderRadius: "9999px", background: "rgba(255,201,60,0.18)" }}
    >
      {e}
    </span>
  );
  Pic.displayName = `EmojiPic(${e})`;
  return Pic;
}

export const STORIES = [
  {
    id: "goat",
    title: "The little goat",
    minutes: 2,
    age: "Pre-K and up",
    Pic: Goat,
    place: "hills",
    lines: [
      ["ሓደ ግዜ ሓንቲ ንእሽቶ ጤል ነይራ።", "Once there was a little goat.", "🐐"],
      ["እታ ጤል ኣብ ጎቦ ትጻወት ነበረት።", "The goat was playing on the hill.", "⛰️"],
      ["ሓደ መዓልቲ ኣደኣ ሰኣነታ።", "One day she lost her mother.", "😟"],
      ["ጤል፡ \"ኣደይ ኣበይ ኣለኺ?\" በለት።", "The goat said, \"Mother, where are you?\"", "📣"],
      ["ኣደኣ ድማ ብቕልጡፍ መጸት።", "And her mother came quickly.", "🏃‍♀️"],
      ["ክልቲአን ብሓጎስ ናብ ገዛ ተመልሳ።", "Both went home happily.", "🏡"],
    ],
  },
  {
    id: "camel",
    title: "The camel who counted stars",
    minutes: 2,
    age: "Kindergarten and up",
    Pic: Camel,
    place: "desert",
    lines: [
      ["ሓደ ግዜ ኣብ በረኻ ሓደ ገመል ነይሩ።", "Once there was a camel in the desert.", "🐫"],
      ["ገመል ለይቲ ኣብ ሰማይ ኮኾባት ይቖጽር ነበረ።", "At night the camel counted the stars in the sky.", "✨"],
      ["ሓደ፡ ክልተ፡ ሰለስተ…", "One, two, three…", "🔢"],
      ["ብዙሓት ኮኾባት ስለ ዝነበሩ ደኸመ።", "There were so many stars that he got tired.", "🥱"],
      ["ሽዑ ገመል ደቀሰ።", "Then the camel fell asleep.", "😴"],
      ["ብሩኽ ለይቲ", "Good night!", "🌙"],
    ],
  },
  {
    id: "sheep",
    title: "Bebe finds her way home",
    minutes: 2,
    age: "Pre-K and up",
    Pic: Sheep,
    place: "meadow",
    lines: [
      ["በበ ንእሽቶ በጊዕ እያ።", "Bebe is a little sheep.", "🐑"],
      ["ሓደ መዓልቲ ካብ ኣደኣ ርሒቓ ከደት።", "One day she went far from her mother.", "🌾"],
      ["በበ ፈሪሃ፡ \"ኣደይ ኣበይ ኣለኺ?\" በለት።", "Bebe got scared and said, \"Mother, where are you?\"", "😢"],
      ["ሓንቲ ርግቢት ናብ ገዛ መገዲ ኣርኣየታ።", "A dove showed her the way home.", "🕊️"],
      ["በበ ምስ ኣደኣ ተራኸበት። ሕጉስ እያ!", "Bebe found her mother. She is happy!", "💛"],
    ],
  },

  // 📚 Overnight (Dec 5): 7 longer stories from lines Fik approved in the voices site (Adiam and sewit recorded them).
  {
    id: "sun-moon",
    title: "Why the Sun and the Moon live in the sky",
    minutes: 2,
    age: "Kindergarten and up",
    Pic: emojiPic("☀️"),
    place: "meadow",
    lines: [
      ["እዚ ካብ ናይጀርያ ዝመጸ ዛንታ እዩ።", "This is a story from Nigeria.", "🌞"],
      ["ቀደም ጸሓይን ወርሕን ኣብ ምድሪ ይነብሩ ነበሩ።", "Long ago, the Sun and the Moon lived on the earth.", "☀️"],
      ["ጸሓይ ምስ ማይ ዓርኪ ነበረ።", "The Sun was friends with the Water.", "☀️"],
      ["ጸሓይ ብዙሕ ግዜ ንማይ ይበጽሖ ነበረ።", "The Sun often visited the Water.", "☀️"],
      ["ማይ ግን ንጸሓይ ፈጺሙ ኣይበጽሖን ነበረ።", "But the Water never visited the Sun.", "☀️"],
      ["ጸሓይ፡ \"ስለምንታይ ናብ ገዛና ኣይትመጽእን፧\" ኢሉ ሓተቶ።", "The Sun asked, \"Why don't you come to our house?\"", "☀️"],
      ["ማይ፡ \"ገዛኹም ንእሽቶ እያ፡ ኣነን ስድራይን ኣይንኣቱን ኢና\" በለ።", "The Water said, \"Your house is small; my family and I will not fit.\"", "🌊"],
      ["ጸሓይን ወርሕን ኣዝዩ ዓቢ ገዛ ሰርሑ።", "The Sun and the Moon built a very big house.", "☀️"],
      ["ማይ መጺኡ፡ \"ክኣቱ ዶ፧\" በለ።", "The Water came and said, \"May I come in?\"", "🌊"],
      ["\"እወ፡ እቶ\" በልዎ።", "\"Yes, come in,\" they said.", "🌞"],
      ["ማይ ምስ ዓሳታቱን እንስሳታቱን ክኣቱ ጀመረ።", "The Water began to come in with its fish and animals.", "🌊"],
      ["ማይ ክሳብ ብርኪ በጽሐ፡ ድሕሪኡ ክሳብ ኣፍልቢ።", "The water rose to the knees, then to the chest.", "🌊"],
      ["ጸሓይን ወርሕን ናብ ናሕሲ ደየቡ።", "The Sun and the Moon climbed onto the roof.", "☀️"],
      ["ማይ ግን ምምላእ ቀጸለ።", "But the Water kept filling the house.", "🌊"],
      ["ጸሓይን ወርሕን ናብ ሰማይ ደየቡ፡ ኣብኡ ድማ ተረፉ።", "The Sun and the Moon climbed up into the sky, and they stayed there.", "☀️"],
      ["ካብታ መዓልቲ እቲኣ፡ ጸሓይን ወርሕን ካብ ሰማይ ይበርሁልና።", "Since that day, the Sun and the Moon shine for us from the sky.", "☀️"],
      ["ምኽሪ፡ ዓርኪ ምዕዳም ጽቡቕ እዩ፡ ግን ኣቐዲምካ ሕሰብ።", "Lesson: Inviting a friend is good, but think ahead.", "💡"],
    ],
  },
  {
    id: "khwarizmi",
    title: "Al-Khwarizmi, the father of algebra",
    minutes: 2,
    age: "Grade 2 and up",
    Pic: emojiPic("🔢"),
    place: "desert",
    lines: [
      ["እዚ ካብ ታሪኽ ፋርስ ዝመጸ ናይ ብሓቂ ዛንታ እዩ።", "This is a true story from Persian history.", "🧮"],
      ["ኣል-ኽዋሪዝሚ ቅድሚ ልዕሊ 1200 ዓመት ኣብ ፋርስ ዝተወልደ ሊቅ ቁጽሪ እዩ።", "Al-Khwarizmi was a mathematician born in Persia more than 1,200 years ago.", "🧮"],
      ["ኣብ ሓደ ዓቢ ቤት ጥበብ ምስ ብዙሓት ሊቃውንቲ ይሰርሕ ነበረ።", "He worked with many scholars in a great House of Wisdom.", "🏠"],
      ["ቁጽርታት ኣዝዩ ይፈቱ ነበረ፡ ጸገማት ብቑጽሪ ምፍታሕ ድማ ይፈቱ ነበረ።", "He loved numbers and loved solving problems with them.", "🔢"],
      ["ሓደ ዓቢ መጽሓፍ ጸሓፈ፡ ካብ ስም እቲ መጽሓፍ \"ኣልጀብራ\" ዝብል ቃል መጸ።", "He wrote a great book, and the word \"algebra\" came from its name.", "📖"],
      ["ሰባት ብኣልጀብራ መሬት ክመቕሉን ሕሳብ ዕዳጋ ክሰርሑን ተማሂሮም።", "With algebra, people learned to divide land and do market math.", "🛒"],
      ["ብዛዕባ ቁጽርታት ህንዲ'ውን ጸሓፈ፡ ዜሮ ድማ ኣብኡ ነበረ።", "He also wrote about the numbers of India, which included zero.", "🔢"],
      ["ብመጽሓፉ ኣቢሉ እዞም ቁጽርታት ናብ ብዙሕ ዓለም ተዘርግሑ።", "Through his book, these numbers spread across much of the world.", "📖"],
      ["ስሙ ብላቲን \"ኣልጎሪትሚ\" ተባህለ።", "His name was written in Latin as \"Algoritmi.\"", "🧮"],
      ["ካብዚ ስም ድማ \"ኣልጎሪዝም\" ዝብል ቃል መጸ።", "From this name came the word \"algorithm.\"", "🧮"],
      ["ሎሚ ኮምፒተራትን ተሌፎናትን ብኣልጎሪዝም እዮም ዝሰርሑ።", "Today, computers and phones work with algorithms.", "💻"],
      ["ምኽሪ፡ ቁጽሪ ቋንቋ ዓለም እዩ፡ ተመሃሮ፡ ሓደ መዓልቲ ዓለም ክትቕይር ትኽእል ኢኻ።", "Lesson: Numbers are the language of the world; learn them, and one day you can change the world.", "🔢"],
    ],
  },
  {
    id: "ibn-sina",
    title: "Ibn Sina, the young doctor",
    minutes: 2,
    age: "Grade 2 and up",
    Pic: emojiPic("📚"),
    place: "hills",
    lines: [
      ["ኢብን ሲና ቅድሚ ልዕሊ 1000 ዓመት ኣብ ፋርስ ተወልደ።", "Ibn Sina was born in Persia more than 1,000 years ago.", "🩺"],
      ["ብንእሽቶኡ መጻሕፍቲ ኣዝዩ ይፈቱ ነበረ።", "As a child, he loved books very much.", "📖"],
      ["ኣብ ዕድመ ዓሰርተ ዓመት ብዙሓት መጻሕፍቲ ብልቡ ይፈልጥ ነበረ።", "By age ten, he knew many books by heart.", "📖"],
      ["ኣብ ዕድመ ዓሰርተው ሽዱሽተ ሕክምና ክመሃር ጀመረ።", "At sixteen, he began to study medicine.", "🩺"],
      ["ንድኻታት ብዘይ ክፍሊት ይሕክሞም ነበረ።", "He treated poor people without payment.", "🩺"],
      ["ኣብ ዕድመ ዓሰርተው ሸሞንተ ንሓደ ሕሙም ንጉስ ኣሕወዮ።", "At eighteen, he healed a sick king.", "👑"],
      ["እቲ ንጉስ ከም ሽልማት ዓቢ ቤት መጻሕፍቲ ከንብብ ፈቐደሉ።", "As a reward, the king let him read in his great library.", "👑"],
      ["ኢብን ሲና ብዙሓት መጻሕፍቲ ጸሓፈ።", "Ibn Sina wrote many books.", "📖"],
      ["ሓደ ካብኡ \"ሕጊ ሕክምና\" ይበሃል።", "One of them is called \"The Canon of Medicine.\"", "🩺"],
      ["እዚ መጽሓፍ ኣብ ዩኒቨርሲቲታት ንልዕሊ 500 ዓመት ይምሃረሉ ነበረ።", "This book was taught in universities for more than 500 years.", "📖"],
      ["ሎሚ'ውን ብዙሓት ሓካይም ስሙ ብኽብሪ ይዝክሩ።", "Today, many doctors still remember his name with honor.", "🩺"],
      ["ምኽሪ፡ ንባብ ንኣእምሮ ብርሃን እዩ፡ ፍልጠትካ ድማ ንኻልኦት ንምሕጋዝ ተጠቐመሉ።", "Lesson: Reading is light for the mind; use your knowledge to help others.", "💡"],
    ],
  },
  {
    id: "khayyam",
    title: "Omar Khayyam and the calendar",
    minutes: 2,
    age: "Grade 2 and up",
    Pic: emojiPic("🌌"),
    place: "desert",
    lines: [
      ["ሊቅ ቁጽሪ፡ ኣብ ኮዋኽብቲ ዝመራመር ሰብን ገጣምን ነበረ።", "He was a mathematician, a star scientist and a poet.", "⭐"],
      ["ብለይቲ ንሰማይን ንኮኾብትን ብጥንቃቐ ይጥምት ነበረ።", "At night, he carefully watched the sky and the stars.", "✨"],
      ["ሓደ መዓልቲ፡ \"ዓውደ ኣዋርሕና ቅኑዕ ኣይኮነን\" በለ።", "One day he said, \"Our calendar is not correct.\"", "📅"],
      ["ኣብቲ ናይ ቀደም ዓውደ ኣዋርሕ፡ ወቕትታት ቀስ ብቐስ ይግዕዙ ነበሩ።", "In the old calendar, the seasons slowly moved out of place.", "📅"],
      ["ኻያም ምስ ካልኦት ሊቃውንቲ ብጸጥታ ብዙሕ ዓመታት ሰርሐ።", "Khayyam worked quietly with other scholars for many years.", "⭐"],
      ["ብዙሕ ቅኑዕ ሓድሽ ዓውደ ኣዋርሕ ሰርሑ።", "They made a new, very accurate calendar.", "📅"],
      ["እቲ ሓድሽ ዓመት ኣብ መጀመርታ ጽድያ፡ ኣብ ኖውሩዝ፡ ይጅምር ነበረ።", "The new year began on the first day of spring, at Nowruz.", "🌸"],
      ["ዓውደ ኣዋርሕ ኢራን ሎሚ'ውን ኣብ ስራሑ ዝተመስረተ እዩ።", "Iran's calendar today is still based on his work.", "📅"],
      ["ምኽሪ፡ ሰማይ ጠምት፡ ሕቶ ሕተት፡ ፍልጠት ንዓለም ይሕግዝ።", "Lesson: Look at the sky and ask questions; knowledge helps the world.", "✨"],
    ],
  },
  {
    id: "ice-house",
    title: "The ice house in the desert",
    minutes: 2,
    age: "Grade 1 and up",
    Pic: emojiPic("🧊"),
    place: "desert",
    lines: [
      ["ኢራን ብዙሕ ውዑይን ደረቕን ምድረ በዳ ኣለዋ።", "Iran has many hot, dry deserts.", "🏜️"],
      ["ልዕሊ 2000 ዓመት፡ ሰባት ፋርስ ኣብ ምድረ በዳ በረድ ክዕቅቡ ብልሓት ረኸቡ።", "More than 2,000 years ago, the people of Persia found a way to keep ice in the desert.", "🧊"],
      ["\"ያኽቻል\" ዝበሃል ዓቢ ገዛ በረድ ሰርሑ።", "They built a large ice house called a \"yakhchal.\"", "🏠"],
      ["ላዕሊ ዓቢ ጉልላት ነበሮ፡ ታሕቲ ድማ ዓሚቕ ጉድጓድ።", "It had a tall dome on top and a deep pit below.", "🏜️"],
      ["መናድቑ ብጭቃ፡ ሓመድ፡ ሓሰርን ጸጉሪ ጤልን ዝተሰርሐ ረጒድ ነበረ።", "Its walls were thick, made of clay, sand, straw and goat hair.", "🏜️"],
      ["ኣብ ክረምቲ ብለይቲ ማይ ኣብ ጥቓኡ ኣብ ዝተሓፈረ ቦታታት ይረግእ ነበረ።", "In winter, water froze at night in shallow pools beside it.", "🌊"],
      ["ሰባት ነቲ በረድ ቆሪጾም ኣብ ውሽጢ ያኽቻል የቐምጥዎ ነበሩ።", "People cut the ice and stored it inside the yakhchal.", "🧊"],
      ["ኣብ ሓጋይ'ውን እቲ በረድ ኣይመኸኸን ነበረ።", "Even in summer, the ice did not melt.", "🧊"],
      ["ማይ ብትሕቲ መሬት ብዝተሰርሐ ቃናት ዝበሃል መስመራት ካብ ጎቦታት ይመጾም ነበረ።", "Water came to them from the mountains through underground channels called qanats.", "🌊"],
      ["ገለ ካብዞም ቃናታት ልዕሊ 2000 ዓመት ዝዕድሚኦም እዮም፡ ሎሚ'ውን ይሰርሑ።", "Some of these qanats are more than 2,000 years old and still work today.", "🏜️"],
      ["ምኽሪ፡ ብጥበብን ብጻዕርን፡ ኣብ ዝኸበደ ቦታ'ውን መፍትሒ ይርከብ።", "Lesson: With wisdom and hard work, a solution can be found even in the hardest place.", "💡"],
    ],
  },
  {
    id: "saadi",
    title: "Saadi: one body",
    minutes: 2,
    age: "Grade 2 and up",
    Pic: emojiPic("🤝"),
    place: "hills",
    lines: [
      ["ሳዕዲ ቅድሚ ልዕሊ 750 ዓመት ኣብ ከተማ ሽራዝ ኣብ ፋርስ ዝነበረ ፍሉጥ ገጣሚ እዩ።", "Saadi was a famous poet who lived more than 750 years ago in the city of Shiraz in Persia.", "💛"],
      ["ብንእሽቶኡ ኣቦኡ ሞይቱ፡ ብዙሕ ጸገም ርእዩ ዓበየ።", "His father died when he was young, and he grew up facing many hardships.", "💛"],
      ["ንብዙሕ ዓመታት ናብ ብዙሓት ሃገራት ተጓዕዘ።", "For many years, he traveled to many countries.", "🧳"],
      ["ምስ ሃብታማትን ድኻታትን፡ ምስ ለባማትን ቆልዑን ተዛረበ።", "He talked with rich and poor, with wise people and children.", "🧒"],
      ["ናብ ሽራዝ ተመሊሱ፡ ዝተማህሮ ኣብ መጻሕፍቲ ጸሓፈ።", "He returned to Shiraz and wrote what he had learned in books.", "📖"],
      ["ሓደ ካብ ግጥምታቱ ኣብ ብዙሕ ዓለም ፍሉጥ እዩ።", "One of his poems is famous all over the world.", "📜"],
      ["ከምዚ ይብል፡ \"ደቂ ሰብ ከም ኣካላት ሓደ ስጋ እዮም።\"", "It says: \"Human beings are like parts of one body.\"", "💛"],
      ["\"ካብ ሓደ መሰረት ተፈጢሮም።\"", "\"They were created from one origin.\"", "💛"],
      ["\"ሓደ ኣካል እንተ ሓመመ፡ እቶም ካልኦት ኣካላት ሰላም ኣይረኽቡን።\"", "\"If one part is in pain, the other parts cannot rest.\"", "💔"],
      ["\"ንሕማም ካልኦት ዘይሓዝን ሰብ፡ ሰብ ክበሃል ኣይግባእን።\"", "\"If you feel nothing for the pain of others, you do not deserve to be called human.\"", "💔"],
      ["እዚ ግጥሚ ሎሚ'ውን ብዙሓት ሰባት ኣብ ዓለም ይጠቕስዎ።", "Many people around the world still quote this poem today.", "📜"],
      ["ምኽሪ፡ ኩልና ሓደ ስድራ ኢና፡ ንሓድሕድና ንሕለ፡ ንተሓጋገዝ።", "Lesson: We are all one family; let us care for and help one another.", "👨‍👩‍👧"],
    ],
  },
  {
    id: "mencius",
    title: "The mother of Mencius",
    minutes: 2,
    age: "Grade 1 and up",
    Pic: emojiPic("🧵"),
    place: "meadow",
    lines: [
      ["መንሽየስ ልዕሊ 2000 ዓመት ኣብ ቻይና ዝነበረ ዓቢ መምህር እዩ።", "Mencius was a great teacher in China more than 2,000 years ago.", "🧑‍🏫"],
      ["ኣቦኡ ብንእሽቶኡ ሞይቱ፡ ኣዲኡ በይና ኣዕበየቶ።", "His father died when he was small, and his mother raised him alone.", "👩"],
      ["ፈለማ ኣብ ጥቓ መቓብር ይነብሩ ነበሩ።", "At first, they lived near a graveyard.", "🏫"],
      ["መንሽየስ ንሰብ ቀብሪ እናኣምሰለ ብኽያትን ቀብርን ይጻወት ነበረ።", "Mencius played at crying and burying, copying the mourners.", "🏫"],
      ["ኣዲኡ፡ \"እዚ ቦታ ንወደይ ኣይኮነን\" ኢላ ገዛ ቀየረት።", "His mother said, \"This place is not for my son,\" and moved.", "👩"],
      ["ድሕሪኡ ኣብ ጥቓ ዕዳጋ ተቐመጡ።", "Next, they lived near a market.", "🛒"],
      ["ኣዲኡ ደጊማ ገዛ ቀየረት፡ ናብ ጥቓ ቤት ትምህርቲ።", "His mother moved again, this time near a school.", "👩"],
      ["ሽዑ መንሽየስ ንተማሃሮ እናኣምሰለ ምንባብን ሕያውነትን ክመሃር ጀመረ።", "Then Mencius copied the students, learning to read and to be kind.", "🏫"],
      ["ሓደ መዓልቲ ግን ትምህርቲ ገዲፉ ቀልጢፉ ናብ ገዛ ተመልሰ።", "But one day, he left school early and came home.", "🏫"],
      ["ኣዲኡ ዓለባ ትኣልም ነበረት፡ ብመቐስ ነቲ ዝኣለመቶ ዓለባ ቆረጸቶ።", "His mother was weaving; with scissors, she cut the cloth she had woven.", "👩"],
      ["\"ትምህርቲ ምግዳፍ ከምዚ ዝተቖርጸ ዓለባ እዩ፡ ዝኾነ ጥቕሚ የብሉን\" በለቶ።", "\"Quitting school is like this cut cloth; it is useless,\" she said.", "🏫"],
      ["መንሽየስ ኣዝዩ ሓፊሩ፡ ካብ ሽዑ ብትግሃት ተማሂሩ።", "Mencius was deeply ashamed, and from then on he studied hard.", "🏫"],
      ["ዓብዩ ንብዙሓት ሰባት ዝምህር ለባም መምህር ኮነ።", "He grew up to be a wise teacher of many people.", "🧑‍🏫"],
      ["ምኽሪ፡ ኣከባቢኻን ኣዕሩኽትኻን ንዝኾንካዮ ይቐርጹ፡ ዝጀመርካዮ ድማ ኣይትግደፍ።", "Lesson: Your surroundings and friends shape who you become, and don't quit what you started.", "⭐"],
    ],
  },
];
