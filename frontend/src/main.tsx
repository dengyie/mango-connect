import React from "react";
import { createRoot } from "react-dom/client";
import "./styles/app.css";
import { readBootstrap } from "./lib/bootstrap";
import { App } from "./App";

const rootEl = document.getElementById("mc-root");
if (rootEl) {
  const bootstrap = readBootstrap(document);
  createRoot(rootEl).render(
    <React.StrictMode>
      <App bootstrap={bootstrap} />
    </React.StrictMode>
  );
}
