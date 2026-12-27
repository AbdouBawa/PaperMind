import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "@/app/App";

// Schriften liegen lokal im Projekt (kein Abruf von fremden Servern)
import "@fontsource/lora/latin-500.css";
import "@fontsource/figtree/latin-400.css";
import "@fontsource/figtree/latin-500.css";
import "@fontsource/figtree/latin-600.css";
import "@fontsource/figtree/latin-700.css";
import "./index.css";

const root = document.getElementById("root");
if (!root) throw new Error("In index.html fehlt das Element mit der ID root.");

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
