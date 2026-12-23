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

export default function WorkspaceLayout({
  toolbar,
  palette,
  canvas,
  inspector,
  canvasTitle,
  storageKey = "nww-eng-shell",
}: Props) {
  const [paletteCollapsed, setPaletteCollapsed] = useState(() => loadCollapsed(storageKey, "palette"));
  const [inspectorCollapsed, setInspectorCollapsed] = useState(() =>
    loadCollapsed(storageKey, "inspector")
  );

  useEffect(() => {
    setPaletteCollapsed(loadCollapsed(storageKey, "palette"));
    setInspectorCollapsed(loadCollapsed(storageKey, "inspector"));
  }, [storageKey]);

  function togglePalette() {
    setPaletteCollapsed((v) => {
      const next = !v;
      localStorage.setItem(`${storageKey}:palette`, next ? "1" : "0");
      return next;
    });
  }

  function toggleInspector() {
    setInspectorCollapsed((v) => {
      const next = !v;
      localStorage.setItem(`${storageKey}:inspector`, next ? "1" : "0");
      return next;
    });
  }

  const bodyClass = [
    "eng-body",
    paletteCollapsed ? "palette-collapsed" : "",
    inspectorCollapsed ? "inspector-collapsed" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className="eng-shell">
      <header className="eng-toolbar">{toolbar}</header>

      <div className={bodyClass}>
        <aside
          className={`eng-side eng-palette ${paletteCollapsed ? "is-collapsed" : ""}`}
          aria-label="پالت واحدها"
        >
          <div className="eng-side-head">
            {!paletteCollapsed && <span>پالت</span>}
            <button type="button" className="ghost-btn" onClick={togglePalette} title="جمع/باز پالت">
              {paletteCollapsed ? "›" : "‹"}
            </button>
          </div>
          {!paletteCollapsed && <div className="eng-side-body">{palette}</div>}
        </aside>

        <section className="eng-canvas" aria-label={canvasTitle}>
          <div className="eng-canvas-head">
            <span>{canvasTitle}</span>
            <div className="eng-canvas-tools">
              {paletteCollapsed && (
                <button type="button" className="ghost-btn" onClick={togglePalette}>
                  پالت
                </button>
              )}
              {inspectorCollapsed && (
                <button type="button" className="ghost-btn" onClick={toggleInspector}>
                  برگه واحد
                </button>
              )}
            </div>
          </div>
          <div className="eng-canvas-body">{canvas}</div>
        </section>

        <aside
          className={`eng-side eng-inspector ${inspectorCollapsed ? "is-collapsed" : ""}`}
          aria-label="برگه واحد"
        >
          <div className="eng-side-head">
            {!inspectorCollapsed && <span>برگه واحد</span>}
            <button type="button" className="ghost-btn" onClick={toggleInspector} title="جمع/باز برگه">
              {inspectorCollapsed ? "‹" : "›"}
            </button>
          </div>
          {!inspectorCollapsed && <div className="eng-side-body">{inspector}</div>}
        </aside>
      </div>
    </div>
  );
}
