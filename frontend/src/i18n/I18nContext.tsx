import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { en } from "./en";
import { pt } from "./pt";

export type Language = "pt" | "en";
type TranslationKey = keyof typeof pt;

interface I18nContextValue {
  language: Language;
  setLanguage: (language: Language) => void;
  t: (key: TranslationKey) => string;
  localize: (portuguese: string, english: string) => string;
}

const STORAGE_KEY = "curupira_language";
const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [language, setLanguageState] = useState<Language>(() => {
    if (typeof window === "undefined") return "pt";
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved === "pt" || saved === "en") return saved;
    return window.navigator.language.toLowerCase().startsWith("pt") ? "pt" : "en";
  });

  useEffect(() => {
    if (typeof window === "undefined") return;
    window.localStorage.setItem(STORAGE_KEY, language);
    window.document.documentElement.lang = language === "pt" ? "pt-BR" : "en";
    window.document.title =
      language === "pt" ? "Plataforma de Monitoramento Florestal" : "Forest Monitoring Platform";
  }, [language]);

  const setLanguage = (nextLanguage: Language) => {
    if (typeof window !== "undefined") {
      window.localStorage.setItem(STORAGE_KEY, nextLanguage);
      window.document.documentElement.lang = nextLanguage === "pt" ? "pt-BR" : "en";
      window.document.title =
        nextLanguage === "pt" ? "Plataforma de Monitoramento Florestal" : "Forest Monitoring Platform";
    }
    setLanguageState(nextLanguage);
  };
  const dictionary = language === "pt" ? pt : en;
  const value: I18nContextValue = {
    language,
    setLanguage,
    t: (key) => dictionary[key],
    localize: (portuguese, english) => (language === "pt" ? portuguese : english),
  };

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n() {
  const context = useContext(I18nContext);
  if (!context) throw new Error("useI18n must be used within I18nProvider");
  return context;
}
