import { useEffect, useMemo, useState } from "react";
import { loadData, type SiteData } from "./data";
import { decodeSettings, encodeSettings, type Settings } from "./lib/settings";
import { Explorer } from "./Explorer";
import { Start } from "./Start";
import { Header, Icon, withTransition } from "./ui";

export function App() {
  const [data, setData] = useState<SiteData | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    loadData().then(setData, () => setFailed(true));
  }, []);
  if (data) return <Finder data={data} />;
  return (
    <>
      <Header><a className="btn ghost" href="/methods.html">Methods</a></Header>
      {failed
        ? <p className="message" role="alert">The city data didn’t load. Check your connection, then reload the page.</p>
        : <p className="message">Loading cities…</p>}
    </>
  );
}

function Finder({ data }: { data: SiteData }) {
  // A factor whose source is not in yet has no values anywhere. It is shown, but cannot be used.
  const factors = useMemo(() => data.factors.filter((f) => data.cities.some((c) => c.values[f.id])), [data]);
  const ids = useMemo(() => factors.map((f) => f.id), [factors]);
  const [settings, setSettings] = useState<Settings | null>(() => decodeSettings(window.location.search, ids));

  // Browsers limit how often the address may change, so wait for a pause.
  useEffect(() => {
    const t = setTimeout(() => {
      const query = settings ? `?${encodeSettings(settings, ids)}` : "";
      window.history.replaceState(null, "", window.location.pathname + query);
    }, 200);
    return () => clearTimeout(t);
  }, [settings, ids]);

  const go = (s: Settings | null) => withTransition(() => {
    setSettings(s);
    window.scrollTo(0, 0);
  });
  return (
    <>
      <Header>
        <a className="btn ghost" href="/methods.html">Methods</a>
        {settings && <button type="button" className="btn ghost" onClick={() => go(null)}>Start over</button>}
        {settings && <CopyLink />}
      </Header>
      {settings
        ? <Explorer data={data} factors={factors} settings={settings} onChange={setSettings} />
        : <Start data={data} factors={factors} onStart={go} />}
    </>
  );
}

function CopyLink() {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");
  const copy = async () => {
    await new Promise((r) => setTimeout(r, 250)); // let a just-made change reach the address
    try {
      await navigator.clipboard.writeText(window.location.href);
      setState("copied");
    } catch {
      setState("failed");
    }
    setTimeout(() => setState("idle"), 3000);
  };
  return (
    <button type="button" className="btn copy" onClick={copy}>
      <Icon name={state === "copied" ? "check" : "link"} />
      <span aria-live="polite">{{ idle: "Copy link", copied: "Link copied", failed: "Copy it from the address bar" }[state]}</span>
    </button>
  );
}
