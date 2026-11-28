import { useEffect, useRef, useState } from "react";
import {
  DESIGN_REVIEW_API_BASE,
  type ReviewArtwork,
  type ReviewFeedback,
  type ReviewPin,
  type ReviewSelection,
  type ReviewStage,
  type ReviewUiStyle,
} from "../designReviewContract";
import { StyleSetSamples } from "./StyleSetSamples";

const stages: ReviewStage[] = ["turn-menu", "purchase", "settled", "rent"];
const variants: ReviewUiStyle[] = ["merchant", "midnight"];
const artworks: ReviewArtwork[] = ["storefront", "mark"];
const stageLabel: Record<ReviewStage, string> = {
  "turn-menu": "Turn menu",
  purchase: "Buying a shop",
  settled: "Shop acquired",
  rent: "Rent payment",
};
const styleLabel: Record<ReviewUiStyle, string> = { merchant: "Merchant Brass", midnight: "Arcade Marquee" };
const styleSummary: Record<ReviewUiStyle, string> = {
  merchant: "Dark translucent panes, warm brass rules, and restrained merchant-sign details.",
  midnight: "Cream ticket surfaces, navy linework, amber accents, and numbered arcade glyphs.",
};
const artLabel: Record<ReviewArtwork, string> = { storefront: "Storefront", mark: "Shop mark" };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${DESIGN_REVIEW_API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  const body = await response.json();
  if (!response.ok) throw new Error(body?.error?.message ?? `Request failed (${response.status})`);
  return body as T;
}

function ReferenceImage({ name, alt }: { name: string; alt: string }) {
  const [unavailable, setUnavailable] = useState(false);
  if (unavailable) return <span className="reference-unavailable">Reference unavailable</span>;
  return <img src={`/reference/${name}.png`} alt={alt} onError={() => setUnavailable(true)} />;
}

function Live3DScene({ url, title }: { url: string; title: string }) {
  const host = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(1);
  useEffect(() => {
    const node = host.current;
    if (!node) return;
    const update = () => setScale(node.clientWidth / 1280);
    update();
    const observer = new ResizeObserver(update);
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return <div className="live-3d-viewport" ref={host}>
    <iframe className="live-3d-scene" src={url} title={title} loading="eager"
      style={{ transform: `scale(${scale})` }} />
  </div>;
}

export function ReviewApp() {
  const [stage, setStage] = useState<ReviewStage>("purchase");
  const [variant, setVariant] = useState<ReviewUiStyle>("merchant");
  const [artwork, setArtwork] = useState<ReviewArtwork>("storefront");
  const [saved, setSaved] = useState<ReviewSelection | null>(null);
  const [feedback, setFeedback] = useState<ReviewFeedback[]>([]);
  const [text, setText] = useState("");
  const [pin, setPin] = useState<ReviewPin | null>(null);
  const [pinning, setPinning] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("Loading saved choice…");
  const [environment, setEnvironment] = useState<{ backdrop: "project" | "original-wii"; label: string; privateCaptureBaseUrl: string | null }>({
    backdrop: "project", label: "Project board · project shop and UI", privateCaptureBaseUrl: null,
  });

  const loadFeedback = () => request<{ feedback: ReviewFeedback[] }>(`/feedback?scene=shop&stage=${stage}&limit=100`)
    .then((result) => setFeedback(result.feedback))
    .catch((error) => setNotice(error.message));

  useEffect(() => {
    request<typeof environment>("/environment").then(setEnvironment).catch(() => undefined);
    request<ReviewSelection>("/selection")
      .then((selection) => {
        setSaved(selection);
        setVariant(selection.picks.uiStyle);
        setArtwork(selection.picks.artwork);
        setNotice(`Saved ${styleLabel[selection.picks.uiStyle]} · ${artLabel[selection.picks.artwork]}`);
      })
      .catch((error) => setNotice(error.message));
  }, []);

  useEffect(() => { void loadFeedback(); }, [stage]);

  async function save() {
    setBusy(true);
    try {
      const selection = await request<ReviewSelection>("/selection", {
        method: "PUT",
        body: JSON.stringify({
          expectedRevision: saved?.revision ?? 0,
          picks: { uiStyle: variant, artwork },
        }),
      });
      setSaved(selection);
      window.postMessage({ type: "rtr:shop-design-selection", selection }, window.location.origin);
      setNotice(`Saved ${styleLabel[variant]} · ${artLabel[artwork]}`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not save");
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    if (!text.trim()) return;
    setBusy(true);
    try {
      await request<ReviewFeedback>("/feedback", {
        method: "POST",
        body: JSON.stringify({ scene: "shop", stage, variant, artwork, pin, text: text.trim() }),
      });
      setText("");
      setPin(null);
      setPinning(false);
      setNotice("Feedback saved to Beads.");
      await loadFeedback();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not send feedback");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="review-shell">
      <header>
        <div>
          <p className="eyebrow">Road to Riches · design review</p>
          <h1>Shop quality studio</h1>
        </div>
        <p className="saved-state" aria-live="polite">{notice}</p>
      </header>

      <nav className="stage-tabs" aria-label="Shop stage">
        {stages.map((item) => (
          <button key={item} className={stage === item ? "active" : ""} onClick={() => setStage(item)}>
            {stageLabel[item]}
          </button>
        ))}
      </nav>
      {environment.backdrop === "original-wii" && <p className="environment-badge original-wii">{environment.label}</p>}

      <section className="workspace">
        <div className="comparison-wall">
          <div className="scene-card reference-lane">
            <div className="scene-head">
              <div><span>Wii reference · read only</span><strong>{stageLabel[stage]}</strong></div>
              <div className="scene-tools"><a href={`/reference/${stage}.png`} target="_blank" rel="noreferrer">Open original</a></div>
            </div>
            <a className="reference-hero" href={`/reference/${stage}.png`} target="_blank" rel="noreferrer">
              <ReferenceImage name={stage} alt={`Original Fortune Street ${stageLabel[stage]}`} />
            </a>
            <div className="reference-grid">
              {stages.map((item) => (
                <button key={item} onClick={() => setStage(item)}>
                  <ReferenceImage name={item} alt="" />
                  <span>{stageLabel[item]}</span>
                </button>
              ))}
              <a className="reference-object" href="/reference/shop-art.png" target="_blank" rel="noreferrer"><ReferenceImage name="shop-art" alt="Original shop artwork" /><span>Shop art</span></a>
              <a className="reference-object" href="/reference/currency.png" target="_blank" rel="noreferrer"><ReferenceImage name="currency" alt="Original currency glyph" /><span>Currency</span></a>
            </div>
          </div>

          {variants.map((candidate) => {
            const url = `/review-scene?variant=${candidate}&artwork=${artwork}&stage=${stage}`;
            return (
              <div className={`scene-card ${variant === candidate ? "chosen" : ""}`} key={candidate}>
                <div className="scene-head">
                  <div><span>{styleLabel[candidate]}</span><strong>{stageLabel[stage]}</strong></div>
                  <div className="scene-tools">
                    <a href={url} target="_blank" rel="noreferrer">Open full size</a>
                    <button onClick={() => setVariant(candidate)}>Choose set</button>
                  </div>
                </div>
                <div className="scene-frame">
                  <Live3DScene url={url} title={`${styleLabel[candidate]} ${stageLabel[stage]} on the 3D board`} />
                  <p className="scene-inspection-hint">Drag to rotate · scroll to zoom · inspect the shop in place</p>
                  {pinning && variant === candidate && (
                    <button
                      className="pin-layer"
                      aria-label="Place feedback point"
                      onClick={(event) => {
                        const bounds = event.currentTarget.getBoundingClientRect();
                        setPin({
                          x: (event.clientX - bounds.left) / bounds.width,
                          y: (event.clientY - bounds.top) / bounds.height,
                        });
                        setPinning(false);
                      }}
                    />
                  )}
                  {pin && variant === candidate && (
                    <span className="pin-dot" style={{ left: `${pin.x * 100}%`, top: `${pin.y * 100}%` }}>+</span>
                  )}
                </div>
                <StyleSetSamples variant={candidate} artwork={artwork} onOpenStage={setStage}
                  captureBaseUrl={environment.privateCaptureBaseUrl} />
              </div>
            );
          })}

          <div className="sample-strip">
            <div className="art-choice">
              <b>Art preference</b>
              {artworks.map((item) => (
                <button key={item} className={artwork === item ? "selected" : ""} onClick={() => setArtwork(item)}>
                  {artLabel[item]}
                </button>
              ))}
            </div>
            <button className={pinning ? "pin active" : "pin"} onClick={() => setPinning((value) => !value)}>
              {pinning ? "Click chosen preview" : pin ? "Move feedback point" : "Add feedback point"}
            </button>
          </div>
        </div>

        <aside>
          <section className="choice-card">
            <h2>Compare treatment</h2>
            <fieldset>
              <legend>UI style</legend>
              {variants.map((item) => (
                <button key={item} className={variant === item ? "selected" : ""} onClick={() => setVariant(item)}>
                  <strong>{styleLabel[item]}</strong>
                  <span>{styleSummary[item]}</span>
                </button>
              ))}
            </fieldset>
            <fieldset>
              <legend>Shop art</legend>
              <div className="segmented">
                {artworks.map((item) => (
                  <button key={item} className={artwork === item ? "selected" : ""} onClick={() => setArtwork(item)}>
                    {artLabel[item]}
                  </button>
                ))}
              </div>
            </fieldset>
            <button className="primary" disabled={busy} onClick={save}>Use in game</button>
            {saved && <small>Saved revision {saved.revision} · {new Date(saved.updatedAt).toLocaleString()}</small>}
          </section>

          <section className="feedback-card">
            <h2>Feedback</h2>
            <label htmlFor="feedback">Comment on this exact view</label>
            <textarea id="feedback" value={text} onChange={(event) => setText(event.target.value)} placeholder="What should change?" rows={3} />
            <div className="feedback-actions">
              <span>{pin ? "Point attached" : "No point attached"}</span>
              <button disabled={busy || !text.trim()} onClick={submit}>Send feedback</button>
            </div>
          </section>
        </aside>
      </section>

      <section className="feedback-list">
        <div><p className="eyebrow">Beads status</p><h2>Feedback for {stageLabel[stage]}</h2></div>
        {feedback.length === 0 ? <p className="empty">No feedback for this stage.</p> : (
          <div className="feedback-grid">
            {feedback.map((item) => (
              <article key={item.id}>
                <span className={`status ${item.status}`}>{item.status.replace("_", " ")}</span>
                <p>{item.text}</p>
                <small>{styleLabel[item.variant]} · {artLabel[item.artwork]} · {item.issueId}</small>
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
