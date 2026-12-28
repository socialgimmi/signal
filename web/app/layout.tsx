import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Segnali long Italia e USA", template: "%s | Segnali long" },
  robots: { index: false, follow: false },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

// Applica il tema scelto prima del primo disegno, per evitare lampi.
const theme = `try{var t=localStorage.getItem("tema");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch{}`;

export default function Root({ children }: { children: ReactNode }) {
  return (
    <html lang="it" suppressHydrationWarning>
      <body>
        <script dangerouslySetInnerHTML={{ __html: theme }} />
        {children}
        <footer className="site">
          <div className="wrap">
            Strumento informativo personale, non è consulenza finanziaria. Puoi perdere il capitale investito.
          </div>
        </footer>
      </body>
    </html>
  );
}
