import type { UnitGuide } from "../api";
import FormulaBlock from "./FormulaBlock";

type Mode = "full" | "intro" | "safety";

export default function UnitGuidePanel({
  guide,
  mode = "full",
}: {
  guide: UnitGuide;
  mode?: Mode;
}) {
  if (!guide?.summary_fa && !guide?.purpose_fa && !(guide?.safety_fa && guide.safety_fa.length > 0)) {
    return <p className="muted">برای این واحد هنوز راهنما ثبت نشده است.</p>;
  }

  if (mode === "safety") {
    return (
      <div className="guide-block dense">
        {guide.when_to_use_fa && (
          <div>
            <h4>چه زمانی استفاده شود؟</h4>
            <p>{guide.when_to_use_fa}</p>
          </div>
        )}
        {guide.standards_note_fa && (
          <div>
            <h4>یادداشت استاندارد</h4>
            <p>{guide.standards_note_fa}</p>
          </div>
        )}
        <div>
          <h4>ایمنی و HSE</h4>
          {guide.safety_fa?.length ? (
            <ul className="guide-tips safety">
              {guide.safety_fa.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">نکته ایمنی ثبت نشده است.</p>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="guide-block dense">
      <div>
        <h4>معرفی</h4>
        <p>{guide.summary_fa}</p>
      </div>
      <div>
        <h4>هدف</h4>
        <p>{guide.purpose_fa}</p>
      </div>
      <div>
        <h4>چگونه کار می‌کند؟</h4>
        <p>{guide.how_it_works_fa}</p>
      </div>
      {mode === "intro" && guide.when_to_use_fa && (
        <div>
          <h4>کاربرد</h4>
          <p>{guide.when_to_use_fa}</p>
        </div>
      )}
      {guide.tips_fa?.length > 0 && (
        <div>
          <h4>نکات طراحی</h4>
          <ul className="guide-tips">
            {guide.tips_fa.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
        </div>
      )}
      {mode === "full" && guide.formulas?.length > 0 && (
        <div>
          <h4>فرمول‌های کلیدی</h4>
          <div className="param-sheet">
            {guide.formulas.map((f) => (
              <FormulaBlock
                key={f.name_fa + f.equation}
                name={f.name_fa}
                equation={f.equation}
                meaning={f.meaning_fa}
                variables={f.variables_fa}
              />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
