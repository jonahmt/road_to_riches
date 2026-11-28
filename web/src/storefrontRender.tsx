import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { OriginalStorefrontPreview, type OriginalStorefrontVariant } from "./board3d/OriginalStorefrontModels";

const root = document.getElementById("root");
if (!root) throw new Error("Missing storefront render root");
const requested = new URLSearchParams(window.location.search).get("variant");
const variant: OriginalStorefrontVariant = requested === "midnight" ? "midnight" : "merchant";

document.documentElement.style.cssText = "background:transparent";
document.body.style.cssText = "margin:0;width:400px;height:320px;overflow:hidden;background:transparent";

createRoot(root).render(
  <StrictMode>
    <div data-storefront-render={variant} style={{ width: 400, height: 320 }}>
      <OriginalStorefrontPreview variant={variant} />
    </div>
  </StrictMode>,
);
