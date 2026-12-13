"use client";

import { createContext, useContext, useEffect, useState } from "react";

// What the child chose (language, teacher, math). Kept in the browser so it stays after a refresh.
// Later this moves to the child's profile on the server.
export const LANGS = [ // soon: true = 🚧 under construction, shown but can't be picked (Fik, Dec 13)
  { id: "ti", name: "Tigrinya", native: "ትግርኛ", group: "Eritrean" },
  { id: "tig", name: "Tigre", native: "ትግረ", group: "Eritrean", soon: true },
  { id: "byn", name: "Bilen", native: "", group: "Eritrean", soon: true },
  { id: "kun", name: "Kunama", native: "", group: "Eritrean", soon: true }, // Kunama replaced Saho (Fik, Nov 11)
  { id: "am", name: "Amharic", native: "አማርኛ", group: "From Ethiopia" },
  { id: "so", name: "Somali", native: "Soomaali", group: "East Africa" },
  { id: "sw", name: "Swahili", native: "Kiswahili", group: "East Africa" },
];

const KEY = "hehulab.kid";
// learner: kid | adult · track: native (learn my language) | english (learn English from my language)
// grade: k0 Pre-K · k1 Kindergarten · k2 Grade 1 · k3 Grade 2 · k4 Grade 3 · k5 Grade 4 · k6 Grade 5 (kids only; picks the games that fit)
// stars: lessonId -> stars earned (demo until accounts exist)
const START = { lang: "ti", teacher: "rodas", math: true, name: "Selam", gender: "girl", learner: "kid", grade: "k1", track: "native", stars: {} };

const Ctx = createContext(null);

export function KidProvider({ children }) {
  const [kid, setKid] = useState(START);

  useEffect(() => {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (saved) setKid({ ...START, ...saved });
    } catch {
      /* private window: keep the defaults */
    }
  }, []);

  function update(changes) {
    setKid((k) => {
      const next = { ...k, ...changes };
      try {
        localStorage.setItem(KEY, JSON.stringify(next));
      } catch {
        /* ignore */
      }
      return next;
    });
  }

  return <Ctx.Provider value={{ kid, update }}>{children}</Ctx.Provider>;
}

export function useKid() {
  return useContext(Ctx);
}

export function langOf(kid) {
  return LANGS.find((l) => l.id === kid.lang) || LANGS[0];
}
