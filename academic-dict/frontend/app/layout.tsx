import type { Metadata } from "next";
import Link from "next/link";
import { ScriptProvider, ScriptToggle } from "@/components/ScriptToggle";
import "./globals.css";

export const metadata: Metadata = {
  title: "Academic Dictionary",
  description: "Академический словарь с примерами в контексте: English, Русский, Oʻzbekcha, Türkçe, 中文",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ru">
      <body>
        <ScriptProvider>
          <header className="header">
            <Link href="/" className="logo">Academic Dictionary</Link>
            <ScriptToggle />
          </header>
          <main className="main">{children}</main>
          <footer className="footer muted">
            Примеры предложений — из открытых источников, с указанием авторов и лицензий.
          </footer>
        </ScriptProvider>
      </body>
    </html>
  );
}
