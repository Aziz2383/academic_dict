import { SearchBox } from "@/components/SearchBox";

export default function HomePage() {
  return (
    <>
      <h1>Академический словарь</h1>
      <p className="muted">Переводы и примеры в контексте для академической лексики.</p>
      <SearchBox />
    </>
  );
}
