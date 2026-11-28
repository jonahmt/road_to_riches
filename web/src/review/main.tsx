import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { ReviewApp } from "./ReviewApp";
import "./review.css";
const root = document.getElementById("root");
if (!root) throw new Error("Missing review root");
createRoot(root).render(<StrictMode><ReviewApp /></StrictMode>);
