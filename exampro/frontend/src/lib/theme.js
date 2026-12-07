// Theme preference: "light" | "dark" | "system", stored in localStorage key "theme".
// Nothing saved yet -> dark (the main theme of the design).
export const THEME_KEY = "theme";
export const THEMES = ["light", "dark", "system"];
export const DEFAULT_THEME = "dark";
const EVENT = "exampro:theme";

export function readTheme() {
  const value = window.localStorage.getItem(THEME_KEY);
  return THEMES.includes(value) ? value : DEFAULT_THEME;
}

function resolve(pref) {
  if (pref !== "system") return pref;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export function applyTheme(pref) {
  document.documentElement.dataset.theme = resolve(pref);
}

export function saveTheme(pref) {
  window.localStorage.setItem(THEME_KEY, pref);
  applyTheme(pref);
  window.dispatchEvent(new Event(EVENT));
}

export function subscribeTheme(callback) {
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  const onSystemChange = () => {
    if (readTheme() === "system") applyTheme("system");
    callback();
  };
  window.addEventListener(EVENT, callback);
  window.addEventListener("storage", onSystemChange);
  media.addEventListener("change", onSystemChange);
  return () => {
    window.removeEventListener(EVENT, callback);
    window.removeEventListener("storage", onSystemChange);
    media.removeEventListener("change", onSystemChange);
  };
}

// Runs inline in <head> before first paint (no flash). Must stay self-contained.
export const themeInitScript = `(function(){try{var p=localStorage.getItem("${THEME_KEY}");if(p==="system"){p=window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}else if(p!=="light"&&p!=="dark"){p="${DEFAULT_THEME}"}document.documentElement.dataset.theme=p}catch(e){document.documentElement.dataset.theme="${DEFAULT_THEME}"}})();`;
