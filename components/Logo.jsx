// 🔷 The HehuLab logo (Fik, Dec 31, from his Figma concept 02 "Facet", soft corners): ሀሁ cut out of a badge. The ONE place of the logo:
// letters = outlines of Noto Sans Ethiopic Bold (open licence), so it looks the same everywhere. mini = only ሀ, for very small sizes.
export function LogoMark({ className = "h-9 w-auto", mini = false }) {
  return (
    <svg viewBox="0 0 120 100" className={className} role="img" aria-label="HehuLab">
      <path fill="#4DA3FF" d="M52 7.6Q60 3 68 7.6L107 30Q114 34 114 42V58Q114 66 107 70L68 92.4Q60 97 52 92.4L13 70Q6 66 6 58V42Q6 34 13 30Z" />
      <path fill="#35E0E6" d="M68 7.6L107 30Q114 34 114 42V46L62 16Z" />
      <path fill="#07101D" d={mini ? "M59.8 80.2Q52.9 80.2 48.6 77.9Q44.2 75.6 42.1 71.1Q40 66.6 40 60.4V19.8H52.4V59.9Q52.4 64.8 54.1 67.4Q55.9 70 60.1 70Q63 70 64.7 68.7Q66.3 67.4 67 65.1Q67.6 62.8 67.6 59.9V19.8H80V60.5Q80 66.3 78 70.8Q76 75.2 71.5 77.7Q67.1 80.2 59.8 80.2Z" : "M36.4 70.4Q31.7 70.4 28.8 68.9Q25.8 67.3 24.4 64.3Q23 61.2 23 57V29.6H31.4V56.7Q31.4 60 32.5 61.7Q33.7 63.5 36.6 63.5Q38.6 63.5 39.7 62.6Q40.8 61.7 41.2 60.2Q41.7 58.6 41.7 56.7V29.6H50V57.1Q50 61 48.7 64Q47.3 67 44.3 68.7Q41.3 70.4 36.4 70.4ZM95.4 56.3Q93.8 56.3 92.3 55.4Q90.7 54.6 89.7 52.1H82.9V46.4H94.8L97 56.3ZM73 70.4Q68.4 70.4 65.4 68.9Q62.5 67.3 61 64.3Q59.6 61.2 59.6 57V29.6H68V56.7Q68 60 69.2 61.7Q70.4 63.5 73.2 63.5Q75.2 63.5 76.3 62.6Q77.4 61.7 77.9 60.2Q78.3 58.6 78.3 56.7V29.6H86.7V57.1Q86.7 61 85.3 64Q84 67 80.9 68.7Q77.9 70.4 73 70.4Z"} />
    </svg>
  );
}
export default function Logo({ word = "text-2xl" }) {
  return <><LogoMark className="h-9 w-auto shrink-0" /><span className={`font-display ${word} font-bold tracking-tight text-ink`}>HehuLab</span></>;
}
