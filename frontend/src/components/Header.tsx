import { Globe2, Paintbrush2, Ruler, Sparkles } from "lucide-react";
import type { StudioScreen } from "../hooks/usePaintStudio";
import type { Locale } from "../i18n/translations";

type Props = {
  activeScreen: StudioScreen;
  onSelectScreen: (screen: StudioScreen) => void;
  roomCount: number;
  compareCount: number;
  locale: Locale;
  mode: string;
  modePillLabel: string;
  agentReady: boolean;
  onToggleLocale: () => void;
  t: (key: string) => string;
};

export function Header({
  activeScreen,
  onSelectScreen,
  roomCount,
  compareCount,
  locale,
  mode,
  modePillLabel,
  agentReady,
  onToggleLocale,
  t,
}: Props) {
  return (
    <header className="topbar">
      <a
        className="brand"
        href="#home"
        aria-label={t("brand")}
        onClick={(event) => {
          event.preventDefault();
          onSelectScreen("discover");
        }}
      >
        <span className="brand-mark">
          <Paintbrush2 size={20} />
        </span>
        <span>{t("brand")}</span>
      </a>

      <nav className="segmented-nav" role="tablist" aria-label="Studio screens">
        <button
          type="button"
          role="tab"
          aria-selected={activeScreen === "discover"}
          className={`segmented-nav__tab ${activeScreen === "discover" ? "segmented-nav__tab--active" : ""}`}
          onClick={() => onSelectScreen("discover")}
        >
          <Sparkles size={15} />
          <span>{t("navDiscover")}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={activeScreen === "plan"}
          className={`segmented-nav__tab ${activeScreen === "plan" ? "segmented-nav__tab--active" : ""}`}
          onClick={() => onSelectScreen("plan")}
        >
          <Ruler size={15} />
          <span>{t("navPlan")}</span>
          {(roomCount > 0 || compareCount > 0) && (
            <span className="nav-badge">{roomCount + compareCount}</span>
          )}
        </button>
      </nav>

      <div className="topbar__actions">
        <span
          className={`mode-pill ${mode !== "offline" && !agentReady ? "mode-pill--warn" : ""}`}
          title={modePillLabel}
        >
          <span />
          {modePillLabel}
        </span>
        <button className="locale-toggle" onClick={onToggleLocale} aria-label="Switch language">
          <Globe2 size={16} />
          <span>{locale === "en" ? "عربي" : "English"}</span>
        </button>
      </div>
    </header>
  );
}
