import { useEffect, useState } from "react";
import { stability, type City, type Dealbreaker, type Factor, type Stability, type Weights } from "./lib/score";

/**
 * Runs the stability check once the visitor pauses and has let go of the slider.
 * Returns null while the answer for the current settings is still to come.
 */
export function useStability(cities: City[], factors: Factor[], weights: Weights, dealbreakers: Dealbreaker[]): Stability | null {
  const [done, setDone] = useState<{ key: unknown[]; result: Stability } | null>(null);
  useEffect(() => {
    const run = () => setDone({ key: [cities, weights, dealbreakers], result: stability(cities, factors, weights, dealbreakers) });
    let timer = 0;
    const wait = () => {
      clearTimeout(timer);
      timer = window.setTimeout(() => (pressed ? wait() : run()), 250);
    };
    wait();
    return () => clearTimeout(timer);
  }, [cities, factors, weights, dealbreakers]);
  const fresh = done && done.key[0] === cities && done.key[1] === weights && done.key[2] === dealbreakers;
  return fresh ? done.result : null;
}

let pressed = false;
window.addEventListener("pointerdown", () => { pressed = true; }, true);
for (const e of ["pointerup", "pointercancel", "blur"]) window.addEventListener(e, () => { pressed = false; }, true);
