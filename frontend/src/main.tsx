import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/inter";
import "@fontsource-variable/sora";
import App from "./App";
import { getTheme } from "./theme";
import "./styles.css";

document.documentElement.dataset.theme = getTheme();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
