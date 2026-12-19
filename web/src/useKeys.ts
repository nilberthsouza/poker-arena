import { useEffect, useRef } from "react";

/** Atalhos de teclado; ignora campos de texto, modificadores e tecla presa. */
export function useKeys(active: boolean, handler: (key: string) => void) {
  const latest = useRef(handler);
  latest.current = handler;

  useEffect(() => {
    if (!active) return;
    const listen = (event: KeyboardEvent) => {
      if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target as HTMLElement;
      if (target instanceof Element && target.closest("select, textarea, input:not([type=checkbox]):not([type=range])")) return;
      latest.current(event.key.toLowerCase());
    };
    window.addEventListener("keydown", listen);
    return () => window.removeEventListener("keydown", listen);
  }, [active]);
}
