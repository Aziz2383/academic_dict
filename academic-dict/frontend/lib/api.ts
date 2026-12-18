// Typed client for the Django API v1. All user input goes through URLSearchParams,
// so it is always encoded and never concatenated into the URL by hand.

export const LANGUAGES = [
  { code: "en", name: "English" },
  { code: "ru", name: "Русский" },
  { code: "uz", name: "Oʻzbekcha" },
  { code: "tr", name: "Türkçe" },
  { code: "zh", name: "中文" },
] as const;

export type LangCode = (typeof LANGUAGES)[number]["code"];

export function isLangCode(value: unknown): value is LangCode {
  return typeof value === "string" && LANGUAGES.some((l) => l.code === value);
}

export type Suggestion = { id: number; lemma: string; pos: string };
export type Translation = { text: string; text_alt_script: string };
export type Sense = { order: number; definition: string; translations: Translation[] };
export type Word = {
  id: number;
  lemma: string;
  pos: string;
  language: string;
  level: string;
  forms: { form: string; script: string }[];
  senses: Sense[];
  lists: { code: string; name: string; sublist: number | null }[];
};
export type SentenceDto = { text: string; text_alt_script: string; author: string; source: string };
export type Example = { source: SentenceDto; target: SentenceDto; highlights: { start: number; end: number }[] };
export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };

// In the browser use the public URL; during server-side rendering inside Docker use the internal one.
function baseUrl(): string {
  if (typeof window === "undefined") {
    return process.env.API_URL_INTERNAL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
  }
  return process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
}

async function get<T>(path: string, params: Record<string, string>, init?: RequestInit): Promise<T> {
  const url = `${baseUrl()}/api/v1/${path}?${new URLSearchParams(params)}`;
  const res = await fetch(url, { ...init, headers: { Accept: "application/json" } });
  if (!res.ok) throw new ApiError(res.status);
  return (await res.json()) as T;
}

export class ApiError extends Error {
  constructor(public status: number) {
    super(`API error ${status}`);
  }
}

export const api = {
  autocomplete: (q: string, lang: LangCode, signal?: AbortSignal) =>
    get<{ results: Suggestion[] }>("autocomplete", { q, lang }, { signal }),
  search: (q: string, from: LangCode, to: LangCode, signal?: AbortSignal) =>
    get<{ fuzzy: boolean; results: Word[] }>("search", { q, from, to }, { signal }),
  word: (id: number, to: LangCode) => get<Word>(`words/${id}`, { to }, { next: { revalidate: 300 } }),
  examples: (id: number, to: LangCode, page = 1) =>
    get<Page<Example>>(`words/${id}/examples`, { to, page: String(page) }, { next: { revalidate: 300 } }),
};
