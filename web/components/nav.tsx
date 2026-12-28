"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const PAGES = [["/", "Oggi"], ["/risultati", "Risultati"], ["/metodo", "Metodo"]] as const;

export function Nav() {
  const path = usePathname();
  function toggle() {
    const root = document.documentElement;
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("tema", root.dataset.theme); } catch { /* scelta valida solo per questa pagina */ }
  }
  return (
    <header className="site">
      <div className="wrap">
        <nav aria-label="Pagine">
          {PAGES.map(([href, label]) => (
            <Link key={href} href={href} aria-current={path === href ? "page" : undefined}>{label}</Link>
          ))}
        </nav>
        <button type="button" onClick={toggle} aria-label="Cambia tema chiaro o scuro">Tema</button>
      </div>
    </header>
  );
}
