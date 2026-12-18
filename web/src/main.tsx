import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

const root = document.getElementById("root");

if (!root) {
  throw new Error("Missing root element");
}

const Screen = location.pathname.replace(/\/$/, "") === "/atlas" ? lazy(() => import("./atlas/Atlas")) : App;
createRoot(root).render(
  <StrictMode>
    <Suspense fallback={null}><Screen /></Suspense>
  </StrictMode>,
);
