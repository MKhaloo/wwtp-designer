import { useEffect, useState, type ReactNode } from "react";

type Props = {
  toolbar: ReactNode;
  palette: ReactNode;
  canvas: ReactNode;
  inspector: ReactNode;
  canvasTitle: string;
  storageKey?: string;
};

function loadCollapsed(key: string, side: "palette" | "inspector"): boolean {
  try {
    return localStorage.getItem(`${key}:${side}`) === "1";
  } catch {
    return false;
  }
}

function saveCollapsed(key: string, side: "palette" | "inspector", value: boolean) {
  try {
    localStorage.setItem(`${key}:${side}`, value ? "1" : "0");
  } catch {
    // The workspace remains usable when browser storage is unavailable.
  }
}

export default function WorkspaceLayout({
  toolbar,
  palette,
  canvas,
  inspector,
  canvasTitle,
  storageKey = "nww-eng-shell",
}: Props) {
  const [paletteCollapsed, setPaletteCollapsed] = useState(() => loadCollapsed(storageKey, "palette"));
  const [inspectorCollapsed, setInspectorCollapsed] = useState(() => loadCollapsed(storageKey, "inspector"));

  useEffect(() => {
    setPaletteCollapsed(loadCollapsed(storageKey, "palette"));
    setInspectorCollapsed(loadCollapsed(storageKey, "inspector"));
  }, [storageKey]);

  function togglePalette() {
    setPaletteCollapsed((current) => {
      const next = !current;
      saveCollapsed(storageKey, "palette", next);
      return next;
    });
  }

  function toggleInspector() {
    setInspectorCollapsed((current) => {
      const next = !current;
      saveCollapsed(storageKey, "inspector", next);
      return next;
    });
  }

  const bodyClass = [
    "eng-body",
    paletteCollapsed ? "palette-collapsed" : "",
    inspectorCollapsed ? "inspector-collapsed" : "",
  ].filter(Boolean).join(" ");

  return (
    <div className="eng-shell">
      <header className="eng-toolbar">{toolbar}</header>

      <div className={bodyClass}>
        <aside
          className={`eng-side eng-inspector ${inspectorCollapsed ? "is-collapsed" : ""}`}
          aria-label="برگه واحد"
        >
          <div className="eng-side-head">
            {!inspectorCollapsed && (
              <div className="eng-side-heading">
                <span>برگه واحد</span>
                <small>راهنما، ورودی‌ها و نتایج محاسبات</small>
              </div>
            )}
            <button
              type="button"
              className="ghost-btn panel-toggle"
              onClick={toggleInspector}
              aria-label={inspectorCollapsed ? "باز کردن برگه واحد" : "جمع کردن برگه واحد"}
              aria-expanded={!inspectorCollapsed}
              title={inspectorCollapsed ? "باز کردن برگه واحد" : "جمع کردن برگه واحد"}
            >
              {inspectorCollapsed ? "›" : "‹"}
            </button>
          </div>
          {!inspectorCollapsed && <div className="eng-side-body">{inspector}</div>}
        </aside>

        <section className="eng-canvas" aria-label={canvasTitle}>
          <div className="eng-canvas-head">
            <div className="eng-side-heading">
              <span>{canvasTitle}</span>
              <small>محیط اصلی ترسیم و اتصال واحدهای فرایندی</small>
            </div>
            <div className="eng-canvas-tools">
              {inspectorCollapsed && (
                <button type="button" className="ghost-btn" onClick={toggleInspector}>برگه واحد</button>
              )}
              {paletteCollapsed && (
                <button type="button" className="ghost-btn" onClick={togglePalette}>پالت واحدها</button>
              )}
            </div>
          </div>
          <div className="eng-canvas-body">{canvas}</div>
        </section>

        <aside
          className={`eng-side eng-palette ${paletteCollapsed ? "is-collapsed" : ""}`}
          aria-label="پالت واحدها"
        >
          <div className="eng-side-head">
            {!paletteCollapsed && (
              <div className="eng-side-heading">
                <span>پالت واحدها</span>
                <small>افزودن تجهیزات به فلوشیت</small>
              </div>
            )}
            <button
              type="button"
              className="ghost-btn panel-toggle"
              onClick={togglePalette}
              aria-label={paletteCollapsed ? "باز کردن پالت واحدها" : "جمع کردن پالت واحدها"}
              aria-expanded={!paletteCollapsed}
              title={paletteCollapsed ? "باز کردن پالت واحدها" : "جمع کردن پالت واحدها"}
            >
              {paletteCollapsed ? "‹" : "›"}
            </button>
          </div>
          {!paletteCollapsed && <div className="eng-side-body">{palette}</div>}
        </aside>
      </div>
    </div>
  );
}
