import { notFound } from "next/navigation";
import { Highlight } from "@/components/Highlight";
import { UzText } from "@/components/ScriptToggle";
import { api, ApiError, isLangCode, type LangCode } from "@/lib/api";

type Props = {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ to?: string }>;
};

// Server-rendered word page: fast first paint and indexable by search engines.
export default async function WordPage({ params, searchParams }: Props) {
  const { id } = await params;
  const { to } = await searchParams;

  const wordId = Number(id);
  if (!Number.isInteger(wordId) || wordId <= 0) notFound();
  const target: LangCode = isLangCode(to) ? to : "ru";

  let word, examples;
  try {
    [word, examples] = await Promise.all([api.word(wordId, target), api.examples(wordId, target)]);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }

  const show = (text: string, alt: string) =>
    target === "uz" ? <UzText text={text} alt={alt} /> : text;

  return (
    <article>
      <h1>
        {word.lemma} <span className="muted">{word.pos}</span>
      </h1>
      {word.lists.length > 0 && (
        <p>
          {word.lists.map((l) => (
            <span key={l.code} className="badge">{l.name}</span>
          ))}
        </p>
      )}

      <section>
        <h2>Значения и переводы</h2>
        <ol>
          {word.senses.map((s) => (
            <li key={s.order}>
              <p className="muted">{s.definition}</p>
              <p className="translations">
                {s.translations.map((t, i) => (
                  <span key={i}>{show(t.text, t.text_alt_script)}</span>
                ))}
              </p>
            </li>
          ))}
        </ol>
      </section>

      <section>
        <h2>Примеры в контексте</h2>
        {examples.results.length === 0 && <p className="muted">Примеров пока нет.</p>}
        <ul className="examples">
          {examples.results.map((ex, i) => (
            <li key={i}>
              <p><Highlight text={ex.source.text} ranges={ex.highlights} /></p>
              <p className="muted">{show(ex.target.text, ex.target.text_alt_script)}</p>
              <p className="attribution">
                {ex.source.source}
                {ex.source.author && ` · ${ex.source.author}`}
              </p>
            </li>
          ))}
        </ul>
      </section>
    </article>
  );
}
