/** Dark by default; the choice is remembered on this device. */
export type Theme = "dark" | "light";
const KEY = "rido.theme";

export function getTheme(): Theme {
  try {
    return localStorage.getItem(KEY) === "light" ? "light" : "dark";
  } catch {
    return "dark";
  }
}

export function setTheme(t: Theme): Theme {
  document.documentElement.dataset.theme = t;
  try {
    localStorage.setItem(KEY, t);
  } catch { /* private window: the theme just isn't remembered */ }
  return t;
}
