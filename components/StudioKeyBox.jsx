"use client";

import { useEffect, useState } from "react";
import { getKey, setKey } from "./studioApi";

// 🔑 The Studio beta key: typed once, kept in this browser. Every Studio page that talks to the server shows it.
export default function StudioKeyBox({ onChange }) {
  const [open, setOpen] = useState(false);
  const [val, setVal] = useState("");
  const [has, setHas] = useState(false);
  useEffect(() => setHas(Boolean(getKey())), [open]);
  const save = (k) => {
    setKey(k);
    setVal("");
    setOpen(false);
    onChange?.(Boolean(k));
  };
  return (
    <div className="relative">
      <button className="chip" onClick={() => setOpen(!open)}>🔑 Beta key {has ? "✓" : ""}</button>
      {open && (
        <div className="card absolute right-0 top-11 z-40 w-80 p-4 shadow-xl">
          <p className="mb-2 text-sm text-muted">During the beta, the Studio server needs the private key (from the deploy script).</p>
          <input className="input mb-2" type="password" placeholder="hehu-…" value={val} onChange={(e) => setVal(e.target.value)} />
          <div className="flex gap-2">
            <button className="btn-brand py-2" onClick={() => save(val)}>Save</button>
            {has && <button className="btn-line py-2" onClick={() => save(null)}>Remove</button>}
          </div>
        </div>
      )}
    </div>
  );
}
