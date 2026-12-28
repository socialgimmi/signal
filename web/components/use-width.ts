"use client";
import { useEffect, useRef, useState } from "react";

/** Larghezza reale del contenitore: il testo dei grafici resta leggibile anche da telefono. */
export function useWidth(initial = 640) {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(initial);
  useEffect(() => {
    if (!ref.current) return;
    const o = new ResizeObserver(([e]) => { if (e) setWidth(Math.max(260, e.contentRect.width)); });
    o.observe(ref.current);
    return () => o.disconnect();
  }, []);
  return [ref, width] as const;
}
