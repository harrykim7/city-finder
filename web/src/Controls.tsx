import { useRef, useState, type CSSProperties } from "react";
import { PRESETS, presetWeights, withoutPreset } from "./lib/view";
import { GROUPS, people, type FactorText } from "./factors";
import type { Factor } from "./lib/score";
import { COLD_RANGE, HOT_RANGE, IDEAL_RANGE, MAX_WEIGHT, SIZES, type Settings } from "./lib/settings";
import { Icon } from "./ui";

const percent = (x: number) => `${Math.round(x * 100)}%`;
/** How much of the track to colour in. */
const fill = (value: number, min: number, max: number) => ({ "--fill": (value - min) / (max - min) }) as CSSProperties;

export function Controls({ settings, shares, factors, onChange, open, collapsed, onToggle }: {
  settings: Settings; shares: Record<string, number>; factors: Factor[]; onChange: (s: Settings) => void; open: boolean;
  collapsed: boolean; onToggle: () => void;
}) {
  const ids = factors.map((f) => f.id);
  const [tuning, setTuning] = useState<string | null>(null);
  const isOn = (weights: Record<string, number>) => ids.every((id) => weights[id] === settings.weights[id]);
  const own = useRef<Record<string, number> | null>(null); // the visitor's weights from before they picked a preset
  if (!PRESETS.some((p) => isOn(presetWeights(p, ids)))) own.current = settings.weights;
  return (
    <section id="controls" className={open ? "controls open" : "controls"} aria-labelledby="controls-title">
      <h2 id="controls-title">
        <button type="button" className="fold" aria-expanded={!collapsed} aria-label="What matters to you" title={collapsed ? "Show what matters to you" : "Hide"} onClick={onToggle}>
          <span>What matters to you</span><Icon name={collapsed ? "tune" : "close"} />
        </button>
      </h2>
      {!collapsed && <div className="controls-body">
      <div className="presets" role="group" aria-label="Presets">
        {PRESETS.map((p) => {
          const weights = presetWeights(p, ids);
          const on = isOn(weights);
          return (
            <button key={p.label} type="button" className="chip" aria-pressed={on}
              onClick={() => onChange({ ...settings, weights: on ? withoutPreset(p.label, ids, own.current) : weights })}>
              {p.label}{on && <Icon name="close" />}
            </button>
          );
        })}
      </div>
      {GROUPS.map((g) => (
        <section key={g.id} className={`weights g-${g.id}`} aria-labelledby={`g-${g.id}`}>
          <h3 id={`g-${g.id}`}>
            <span><span className="key" aria-hidden="true" />{g.label}</span>
            <span className="share">{percent(g.factors.reduce((n, f) => n + (shares[f.id] ?? 0), 0))}</span>
          </h3>
          {g.factors.map((f) =>
            ids.includes(f.id)
              ? <FactorRow key={f.id} factor={f} settings={settings} share={shares[f.id] ?? 0} onChange={onChange}
                  open={tuning === f.id} onOpen={() => setTuning(tuning === f.id ? null : f.id)} />
              : <p key={f.id} className="factor unavailable">{f.label}, coming soon</p>)}
        </section>
      ))}
      </div>}
    </section>
  );
}

/** What the visitor has set beyond the weight, short enough for a button. */
function summary(f: FactorText, s: Settings): string {
  const limit = s.limits[f.id];
  const own = f.id === "temperature" ? `${s.ideal} °C` : f.id === "extremes" ? `${s.cold} to ${s.hot} °C` : f.id === "size" ? people(s.size) : "";
  if (limit === undefined) return own; // a limit matters more, and there is room for one
  const sign = f.limit.before.startsWith("at least") ? "≥" : "≤";
  return `${sign} ${f.limit.before.endsWith("$") ? "$" : ""}${limit.toLocaleString("en")}`;
}

function FactorRow({ factor: f, settings, share, onChange, open, onOpen }: {
  factor: FactorText; settings: Settings; share: number; onChange: (s: Settings) => void; open: boolean; onOpen: () => void;
}) {
  const weight = settings.weights[f.id] ?? 0;
  const limit = settings.limits[f.id];
  const set = summary(f, settings);
  const setLimit = (value: number | undefined) => {
    const { [f.id]: _old, ...rest } = settings.limits;
    onChange({ ...settings, limits: value === undefined ? rest : { ...rest, [f.id]: value } });
  };
  return (
    <div className={weight === 0 ? "factor off" : "factor"}>
      <div className="factor-top">
        <label htmlFor={`w-${f.id}`}>{f.label}</label>
        <button type="button" className={limit === undefined ? "tune" : "tune limited"} aria-expanded={open} aria-controls={`t-${f.id}`} aria-label={`Options for ${f.label}${set && `: ${set}`}`} onClick={onOpen}>
          {set}<Icon name="tune" />
        </button>
        <span className="share">{percent(share)}</span>
      </div>
      <input id={`w-${f.id}`} type="range" min={0} max={MAX_WEIGHT} step={1} value={weight} style={fill(weight, 0, MAX_WEIGHT)}
        aria-valuetext={`${weight} out of ${MAX_WEIGHT}, ${percent(share)} of the total`}
        onChange={(e) => onChange({ ...settings, weights: { ...settings.weights, [f.id]: Number(e.target.value) } })} />
      {open && (
        <div id={`t-${f.id}`} className="options">
          <p>{f.measure}.</p>
          {f.id === "temperature" && (
            <Degrees id="ideal" label="Ideal" value={settings.ideal} range={IDEAL_RANGE} onChange={(ideal) => onChange({ ...settings, ideal })} />
          )}
          {f.id === "extremes" && (
            <>
              <Degrees id="hot" label="Too hot from" value={settings.hot} range={HOT_RANGE} onChange={(hot) => onChange({ ...settings, hot })} />
              <Degrees id="cold" label="Too cold below" value={settings.cold} range={COLD_RANGE} onChange={(cold) => onChange({ ...settings, cold })} />
            </>
          )}
          {f.id === "size" && (
            <div className="ideal">
              <label htmlFor="size">You prefer: <strong>about {people(settings.size)} people</strong></label>
              <input id="size" type="range" min={0} max={SIZES.length - 1} value={SIZES.indexOf(settings.size)} style={fill(SIZES.indexOf(settings.size), 0, SIZES.length - 1)}
                aria-valuetext={`about ${people(settings.size)} people`}
                onChange={(e) => onChange({ ...settings, size: SIZES[Number(e.target.value)]! })} />
            </div>
          )}
          <div className="limit">
            <label>
              <input type="checkbox" checked={limit !== undefined}
                onChange={(e) => setLimit(e.target.checked ? f.limit.start : undefined)} />
              Must be {f.limit.before}{limit === undefined && " …"}
            </label>
            {limit !== undefined && (
              <>
                <LimitInput label={`Limit for ${f.label}`} value={limit} step={f.limit.step} onChange={setLimit} />
                <span>{f.limit.after}</span>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function Degrees({ id, label, value, range, onChange }: {
  id: string; label: string; value: number; range: readonly [number, number]; onChange: (v: number) => void;
}) {
  return (
    <div className="ideal">
      <label htmlFor={id}>{label}: <strong>feels like {value} °C</strong></label>
      <input id={id} type="range" min={range[0]} max={range[1]} value={value} style={fill(value, ...range)} aria-valuetext={`feels like ${value} degrees Celsius`}
        onChange={(e) => onChange(Number(e.target.value))} />
    </div>
  );
}

/** Keeps the visitor's text while they type, so clearing the box doesn't jump to 0. */
function LimitInput({ label, value, step, onChange }: {
  label: string; value: number; step: number; onChange: (v: number) => void;
}) {
  const [text, setText] = useState(String(value));
  return (
    <input type="number" aria-label={label} min={0} step={step} value={text}
      onChange={(e) => {
        setText(e.target.value);
        const v = Number(e.target.value);
        if (e.target.value !== "" && Number.isFinite(v) && v >= 0) onChange(v);
      }}
      onBlur={() => setText(String(value))} />
  );
}
