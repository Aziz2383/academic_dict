"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, LANGUAGES, type LangCode, type Suggestion } from "@/lib/api";

const DEBOUNCE_MS = 250;
const MAX_LEN = 100;

export function SearchBox() {
  const [query, setQuery] = useState("");
  const [from, setFrom] = useState<LangCode>("en");
  const [to, setTo] = useState<LangCode>("ru");
  const [suggestions, setSuggestions] = useState<Suggestion[]>([]);
  const [error, setError] = useState(false);

  // Debounced autocomplete: one request after the user pauses typing,
  // and the previous request is cancelled so stale answers never show up.
  useEffect(() => {
    const q = query.trim();
    if (!q) {
      setSuggestions([]);
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => {
      api
        .autocomplete(q, from, controller.signal)
        .then((r) => {
          setSuggestions(r.results);
          setError(false);
        })
        .catch((e) => {
          if (e.name !== "AbortError") setError(true);
        });
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, from]);

  return (
    <div className="search">
      <div className="search-row">
        <select value={from} onChange={(e) => setFrom(e.target.value as LangCode)} aria-label="Исходный язык">
          {LANGUAGES.map((l) => (
            <option key={l.code} value={l.code}>{l.name}</option>
          ))}
        </select>
        <input
          type="search"
          value={query}
          maxLength={MAX_LEN}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Введите слово…"
          autoFocus
        />
        <select value={to} onChange={(e) => setTo(e.target.value as LangCode)} aria-label="Язык перевода">
          {LANGUAGES.filter((l) => l.code !== from).map((l) => (
            <option key={l.code} value={l.code}>{l.name}</option>
          ))}
        </select>
      </div>

      {error && <p className="muted">Не удалось получить подсказки. Попробуйте ещё раз.</p>}

      {suggestions.length > 0 && (
        <ul className="suggestions">
          {suggestions.map((s) => (
            <li key={s.id}>
              <Link href={`/word/${s.id}?to=${to}`}>
                {s.lemma} <span className="muted">{s.pos}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
