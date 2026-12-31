import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { flushSync } from "react-dom";

const PATHS = {
  link: "M6.5 9.5l3-3M7.5 4.5l1-1a2.8 2.8 0 014 4l-1 1M8.5 11.5l-1 1a2.8 2.8 0 01-4-4l1-1",
  tune: "M2.5 5h6M12.5 5h1M2.5 11h1M7.5 11h6M10.5 3v4M5.5 9v4",
  close: "M4 4l8 8M12 4l-8 8",
  check: "M3.5 8.5l3 3 6-7",
  map: "M8 14s4.5-4.2 4.5-7.5a4.5 4.5 0 00-9 0C3.5 9.800 8 14 8 14zM8 8a1.500 1.500 0 100-3 1.500 1.500 0 000 3z",
  search: "M7 11.500a4.500 4.500 0 100-9 4.500 4.500 0 000 9zM10.300 10.300L13.500 13.500",
};
export function Icon({ name }: { name: keyof typeof PATHS }) {
  return <svg className="icon" viewBox="0 0 16 16" aria-hidden="true"><path d={PATHS[name]} /></svg>;
}

export function Header({ children }: { children: ReactNode }) {
  return (
    <header className="header">
      <a className="brand" href="/">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 15s5.500-5 5.500-9a5.500 5.500 0 00-11 0c0 4 5.500 9 5.500 9z" /><circle cx="8" cy="6" r="2.200" /></svg>
        City Finder
      </a>
      <nav>{children}</nav>
    </header>
  );
}

export function useMedia(query: string): boolean {
  const [on, setOn] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const m = window.matchMedia(query);
    const update = () => setOn(m.matches);
    update();
    m.addEventListener("change", update);
    return () => m.removeEventListener("change", update);
  }, [query]);
  return on;
}

const calm = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Rows glide to their new place when the ranking changes. `keys` is the order now on screen. */
export function useGlide(keys: string) {
  const list = useRef<HTMLOListElement>(null);
  const tops = useRef(new Map<string, number>());
  useLayoutEffect(() => {
    const next = new Map<string, number>();
    for (const row of list.current?.children ?? []) {
      const { id, offsetTop } = row as HTMLElement;
      const before = tops.current.get(id);
      next.set(id, offsetTop);
      if (before !== undefined && before !== offsetTop && !calm())
        row.animate([{ transform: `translateY(${before - offsetTop}px)` }, { transform: "none" }], { duration: 180, easing: "cubic-bezier(.2,.8,.2,1)" });
    }
    tops.current = next;
  }, [keys]);
  // Opening a city moves the rows below it, so keep the remembered places fresh.
  useEffect(() => {
    if (!list.current) return;
    const watch = new ResizeObserver(() => {
      for (const row of list.current?.children ?? []) tops.current.set(row.id, (row as HTMLElement).offsetTop);
    });
    watch.observe(list.current);
    return () => watch.disconnect();
  }, []);
  return list;
}

const OPEN_MS = 280;

/** Unfolds its content, and folds it away again before removing it. */
export function Reveal({ open, children }: { open: boolean; children: ReactNode }) {
  const [shown, setShown] = useState(open);
  const last = useRef(children);
  if (open) last.current = children;
  if (open && !shown) setShown(true);
  useEffect(() => {
    if (open || !shown) return;
    const t = setTimeout(() => setShown(false), calm() ? 0 : OPEN_MS);
    return () => clearTimeout(t);
  }, [open, shown]);
  if (!open && !shown) return null;
  return <div className={open ? "reveal" : "reveal closing"} inert={!open}><div>{last.current}</div></div>;
}

let stopGlide = () => {};
/** Scrolls until `id` sits under the header. It aims again on every frame, because rows fold and unfold on the way. */
export function glideTo(id: string, focus?: string) {
  stopGlide();
  const from = window.scrollY;
  let frame = 0, length = 0, done = 0, before = performance.now();
  const stop = () => {
    cancelAnimationFrame(frame);
    for (const e of ["wheel", "touchstart", "keydown"]) window.removeEventListener(e, stop);
  };
  const step = (now: number) => {
    const el = document.getElementById(id);
    if (!el) return stop();
    length ||= Math.abs(el.getBoundingClientRect().top) > window.innerHeight * 2 ? 700 : 450;
    // A slow frame slows the glide down instead of making it skip ahead.
    done += Math.min(32, Math.max(0, now - before));
    before = now;
    const t = calm() ? 1 : Math.min(1, done / length);
    const eased = t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
    const head = document.querySelector<HTMLElement>(".header")?.offsetHeight ?? 0;
    const target = el.getBoundingClientRect().top + window.scrollY - head;
    window.scrollTo({ top: from + (target - from) * eased, behavior: "instant" });
    if (t < 1) frame = requestAnimationFrame(step);
    else {
      stop();
      if (focus) document.getElementById(focus)?.focus({ preventScroll: true });
    }
  };
  // The visitor's own scrolling always wins.
  for (const e of ["wheel", "touchstart", "keydown"]) window.addEventListener(e, stop, { passive: true });
  stopGlide = stop;
  frame = requestAnimationFrame(step);
}

/** Morphs the map from one screen to the next where the browser can. */
export function withTransition(change: () => void) {
  if (!document.startViewTransition || calm()) return change();
  document.startViewTransition(() => flushSync(change));
}
