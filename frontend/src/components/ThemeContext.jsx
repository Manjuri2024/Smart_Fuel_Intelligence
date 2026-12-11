
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useAuth } from "./AuthContext.jsx";
import { getSettings } from "../services/settingsService.js";

const ThemeContext = createContext(null);

export function ThemeProvider({ children }) {
  const { isUser } = useAuth();
  const [theme, setThemeState] = useState("light");

  const setTheme = useCallback((value) => {
    if (["light", "dark", "system"].includes(value)) {
      setThemeState(value);
    }
  }, []);

  // Load the saved preference whenever a user signs in.
  useEffect(() => {
    let cancelled = false;

    if (!isUser) {
      setThemeState("light");
      return;
    }

    getSettings()
      .then((settings) => {
        if (!cancelled) {
          setThemeState(settings.theme || "light");
        }
      })
      .catch((error) => {
        console.error("Could not load theme preference:", error);
      });

    return () => {
      cancelled = true;
    };
  }, [isUser]);

  // Apply the selected theme, including system preference changes.
  useEffect(() => {
    const root = document.documentElement;
    const media = window.matchMedia("(prefers-color-scheme: dark)");

    const applyTheme = () => {
      const dark =
        theme === "dark" ||
        (theme === "system" && media.matches);

      root.classList.toggle("dark", dark);
      root.style.colorScheme = dark ? "dark" : "light";
    };

    applyTheme();

    if (theme === "system") {
      media.addEventListener("change", applyTheme);
      return () => media.removeEventListener("change", applyTheme);
    }
  }, [theme]);

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  const context = useContext(ThemeContext);

  if (!context) {
    throw new Error("useTheme must be used inside ThemeProvider");
  }

  return context;
}
