"use client";

import { createContext, useContext, useEffect, useState } from "react";

// Uzbek can be shown in Latin or Cyrillic script; the choice is remembered per browser.
export type UzScript = "latn" | "cyrl";

const ScriptContext = createContext<{ script: UzScript; setScript: (s: UzScript) => void }>({
  script: "latn",
  setScript: () => {},
});

const STORAGE_KEY = "uz-script";

export function ScriptProvider({ children }: { children: React.ReactNode }) {
  const [script, setScriptState] = useState<UzScript>("latn");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved === "latn" || saved === "cyrl") setScriptState(saved);
    } catch {
      // Storage may be unavailable (private mode, embedded views): keep the default.
    }
  }, []);

  const setScript = (s: UzScript) => {
    setScriptState(s);
    try {
      window.localStorage.setItem(STORAGE_KEY, s);
    } catch {
      /* ignore */
    }
  };

  return <ScriptContext.Provider value={{ script, setScript }}>{children}</ScriptContext.Provider>;
}

export function useUzScript() {
  return useContext(ScriptContext);
}

export function ScriptToggle() {
  const { script, setScript } = useUzScript();
  return (
    <div className="script-toggle" role="group" aria-label="Oʻzbek yozuvi / Ўзбек ёзуви">
      <button aria-pressed={script === "latn"} onClick={() => setScript("latn")}>Lotin</button>
      <button aria-pressed={script === "cyrl"} onClick={() => setScript("cyrl")}>Кирилл</button>
    </div>
  );
}

/** Pick the right script for an Uzbek text pair (main text is Latin, alt is Cyrillic). */
export function UzText({ text, alt }: { text: string; alt: string }) {
  const { script } = useUzScript();
  return <>{script === "cyrl" && alt ? alt : text}</>;
}
