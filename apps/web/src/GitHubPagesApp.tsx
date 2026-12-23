import { useEffect, useMemo, useState } from "react";
import "./github-pages.css";

type Basis = {
  name: string;
  q: number;
  bod: number;
  cod: number;
  tss: number;
  tn: number;
  tp: number;
  bodOut: number;
  tssOut: number;
  peak: number;
  minFlow: number;
  temperature: number;
  elevation: number;
  screenVelocity: number;
  screenChannels: number;
  screenDepth: number;
  barSpacing: number;
  screeningsRate: number;
  gritHrt: number;
  gritUnits: number;
  gritDepth: number;
  primaryEnabled: boolean;
  primarySor: number;
  primaryDepth: number;
  primaryUnits: number;
  primaryBodRemoval: number;
  primaryTssRemoval: number;
  mlss: number;
  fm: number;
  oxygenFactor: number;
  soe: number;
  aerationDepth: number;
  aerationBasins: number;
  srt: number;
  secondarySor: number;
  secondarySlr: number;
  secondaryDepth: number;
  secondaryUnits: number;
  rasRatio: number;
  wasFraction: number;
  rasPumps: number;
  wasPumps: number;
  thickenerLoading: number;
  feedSolids: number;
  underflowSolids: number;
  thickenerDepth: number;
  thickenerUnits: number;
  digesterSrt: number;
  digesterUnits: number;
  anaerobic: boolean;
  vsReduction: number;
  contactTime: number;
  chlorineDose: number;
  disinfectionChannels: number;
  useUv: boolean;
  pumpDutyFlow: number;
  pumpHead: number;
  pumpEfficiency: number;
  dutyPumps: number;
  standbyPumps: number;
};

const defaults: Basis = {
  name: "تصفیه‌خانه نمونه شهری",
  q: 10000, bod: 250, cod: 500, tss: 300, tn: 40, tp: 7,
  bodOut: 20, tssOut: 30, peak: 2, minFlow: 0.4, temperature: 20, elevation: 0,
  screenVelocity: 0.6, screenChannels: 2, screenDepth: 1.2, barSpacing: 20, screeningsRate: 40,
  gritHrt: 3, gritUnits: 2, gritDepth: 2,
  primaryEnabled: true, primarySor: 40, primaryDepth: 3.5, primaryUnits: 2,
  primaryBodRemoval: 0.30, primaryTssRemoval: 0.55,
  mlss: 3500, fm: 0.25, oxygenFactor: 1.1, soe: 2.5, aerationDepth: 5, aerationBasins: 2, srt: 12,
  secondarySor: 1, secondarySlr: 4, secondaryDepth: 4, secondaryUnits: 2,
  rasRatio: 0.75, wasFraction: 0.01, rasPumps: 3, wasPumps: 2,
  thickenerLoading: 50, feedSolids: 0.8, underflowSolids: 4, thickenerDepth: 3.5, thickenerUnits: 1,
  digesterSrt: 20, digesterUnits: 2, anaerobic: false, vsReduction: 0.4,
  contactTime: 30, chlorineDose: 5, disinfectionChannels: 2, useUv: false,
  pumpDutyFlow: 0, pumpHead: 12, pumpEfficiency: 0.7, dutyPumps: 2, standbyPumps: 1,
};

type Metric = { label: string; value: number | string; unit?: string };
type UnitResult = { id: string; title: string; subtitle: string; metrics: Metric[]; formula: string; note?: string };
type Calculation = {
  qPeak: number; qMin: number; bodLoad: number; codLoad: number; tssLoad: number; tnLoad: number; tpLoad: number;
  units: UnitResult[]; afterPrimary: { bod: number; tss: number }; effluent: { bod: number; tss: number };
  ras: number; was: number; thickened: number; totalConcrete: number; totalExcavation: number;
  oxygen: number; blowerPower: number; chlorine: number;
};

const STORE_KEY = "wwtp-designer.github-pages.v1";
const fmt = (value: number, digits = 2) =>
  new Intl.NumberFormat("fa-IR", { maximumFractionDigits: digits, minimumFractionDigits: 0 }).format(Number.isFinite(value) ? value : 0);
const round = (value: number) => Math.round((value + Number.EPSILON) * 1000) / 1000;
const safe = (value: number, fallback = 0) => Number.isFinite(value) ? value : fallback;
const diameter = (area: number) => Math.sqrt(Math.max(area, 0) * 4 / Math.PI);
function civil(volume: number, depth: number) {
  const area = depth ? volume / depth : 0;
  const wall = Math.sqrt(Math.max(area, 0)) * 4 * depth;
  return {
    area,
    concrete: volume * 0.18 + wall * 0.25,
    excavation: volume * 1.35,
    formwork: wall * 1.05,
  };
}

function calculate(b: Basis): Calculation {
  const q = Math.max(b.q, 0);
  const qPeak = q * b.peak;
  const qMin = q * b.minFlow;
  const initial = { q_m3_d: q, bod_mg_l: b.bod, cod_mg_l: b.cod, tss_mg_l: b.tss, tn_mg_l: b.tn, tp_mg_l: b.tp };
  const units: UnitResult[] = [];
  let stream = { ...initial };
  let totalConcrete = 0;
  let totalExcavation = 0;

  const addUnit = (id: string, title: string, subtitle: string, metrics: Metric[], formula: string, note?: string, concrete = 0, excavation = 0) => {
    totalConcrete += concrete;
    totalExcavation += excavation;
    units.push({ id, title, subtitle, metrics, formula, note });
  };

  const qPeakS = qPeak / 86400;
  const screenN = Math.max(1, b.screenChannels);
  const screenWidth = b.screenVelocity * b.screenDepth > 0 ? (qPeakS / screenN) / (b.screenVelocity * b.screenDepth) : 0;
  const screenLength = Math.max(4, screenWidth * 3);
  const screenHeadloss = 0.15 + 0.05 * (20 / Math.max(b.barSpacing, 1));
  const screenings = q * b.screeningsRate / 1000000;
  const screenVolume = screenN * screenWidth * b.screenDepth * screenLength;
  const screenConcrete = screenVolume * 0.35;
  const screenExcavation = screenVolume * 1.5;
  addUnit("screen", "آشغالگیر", "پیش‌تصفیه · کانال و تجهیزات", [
    { label: "عرض هر کانال", value: round(screenWidth), unit: "m" },
    { label: "طول کانال", value: round(screenLength), unit: "m" },
    { label: "عمق آب مبنا", value: round(b.screenDepth * 0.75), unit: "m" },
    { label: "افت هد تقریبی", value: round(screenHeadloss), unit: "m" },
    { label: "حجم آشغال", value: round(screenings), unit: "m³/d" },
    { label: "تعداد کانال", value: screenN, unit: "عدد" },
  ], "W = (Qpeak / n) / (v × h)", "برآورد اولیه هندسه کانال؛ کنترل افت واقعی و گرفتگی لازم است.", screenConcrete, screenExcavation);

  const gritHrtH = b.gritHrt / 60;
  const gritN = Math.max(1, b.gritUnits);
  const gritVolume = qPeak / 24 * gritHrtH;
  const gritVolumeEach = gritVolume / gritN;
  const gritAreaEach = gritVolumeEach / Math.max(b.gritDepth, 0.1);
  const gritLength = Math.sqrt(Math.max(gritAreaEach, 0)) * 2.5;
  const gritWidth = gritLength ? gritAreaEach / gritLength : 0;
  const gritProduction = q * 0.03 / 1000;
  const gritCivil = civil(gritVolume, b.gritDepth);
  addUnit("grit", "دانه‌گیر", "پیش‌تصفیه · حوض دانه‌گیری", [
    { label: "حجم کل", value: round(gritVolume), unit: "m³" },
    { label: "سطح کل", value: round(gritAreaEach * gritN), unit: "m²" },
    { label: "طول تقریبی هر واحد", value: round(gritLength), unit: "m" },
    { label: "عرض تقریبی هر واحد", value: round(gritWidth), unit: "m" },
    { label: "تولید دانه", value: round(gritProduction), unit: "m³/d" },
    { label: "تعداد واحد", value: gritN, unit: "عدد" },
  ], "V = Qpeak × HRT", "هندسه مستطیلی تقریبی؛ کنترل سرعت افقی و راندمان جداسازی مستقل لازم است.", gritCivil.concrete, gritCivil.excavation);

  let primaryBod = stream.bod_mg_l;
  let primaryTss = stream.tss_mg_l;
  if (b.primaryEnabled) {
    const n = Math.max(1, b.primaryUnits);
    const area = b.primarySor > 0 ? q / b.primarySor : 0;
    const volume = area * b.primaryDepth;
    primaryBod = stream.bod_mg_l * (1 - b.primaryBodRemoval);
    primaryTss = stream.tss_mg_l * (1 - b.primaryTssRemoval);
    const c = civil(volume, b.primaryDepth);
    addUnit("primary", "ته‌نشینی اولیه", "تصفیه اولیه · زلال‌ساز", [
      { label: "سطح کل", value: round(area), unit: "m²" },
      { label: "سطح هر حوض", value: round(area / n), unit: "m²" },
      { label: "قطر معادل هر حوض", value: round(diameter(area / n)), unit: "m" },
      { label: "حجم کل", value: round(volume), unit: "m³" },
      { label: "BOD پس از اولیه", value: round(primaryBod), unit: "mg/L" },
      { label: "TSS پس از اولیه", value: round(primaryTss), unit: "mg/L" },
    ], "A = Qavg / SOR", "در صورت استفاده از حذف‌های پیش‌فرض، راندمان واقعی باید با داده پایلوت/طراحی کنترل شود.", c.concrete, c.excavation);
    stream = { ...stream, bod_mg_l: primaryBod, tss_mg_l: primaryTss, cod_mg_l: stream.cod_mg_l * (1 - b.primaryBodRemoval * 0.8) };
  } else {
    addUnit("primary", "ته‌نشینی اولیه", "غیرفعال در این سناریو", [
      { label: "وضعیت", value: "غیرفعال" },
      { label: "BOD عبوری", value: round(primaryBod), unit: "mg/L" },
      { label: "TSS عبوری", value: round(primaryTss), unit: "mg/L" },
    ], "Bypass", "این واحد از قطار فرایندی حذف شده است.");
  }

  const bodLoad = q * stream.bod_mg_l / 1000;
  const aerationVolume = b.fm > 0 && b.mlss > 0 ? bodLoad / (b.fm * b.mlss / 1000) : 0;
  const aerationHrt = q > 0 ? aerationVolume / q * 24 : 0;
  const fmCheck = aerationVolume > 0 ? bodLoad / (b.mlss / 1000 * aerationVolume) : 0;
  const oxygen = bodLoad * b.oxygenFactor;
  const blowerPower = b.soe > 0 ? oxygen / 24 / b.soe : 0;
  const aerationCivil = civil(aerationVolume, b.aerationDepth);
  const aerationBod = Math.min(stream.bod_mg_l, Math.max(b.bodOut * 1.5, stream.bod_mg_l * 0.15));
  addUnit("aeration", "حوض هوادهی", "تصفیه بیولوژیکی · لجن فعال", [
    { label: "حجم مفید", value: round(aerationVolume), unit: "m³" },
    { label: "زمان ماند هیدرولیکی", value: round(aerationHrt), unit: "h" },
    { label: "F/M کنترل", value: round(fmCheck), unit: "kg/kg·d" },
    { label: "نیاز اکسیژن", value: round(oxygen), unit: "kg O₂/d" },
    { label: "توان تقریبی دمنده", value: round(blowerPower), unit: "kW" },
    { label: "سطح تقریبی حوض", value: round(aerationCivil.area), unit: "m²" },
    { label: "تعداد حوض", value: Math.max(2, b.aerationBasins), unit: "عدد" },
  ], "V = (Q × BOD / 1000) / (F/M × MLSS / 1000)", "مدل ساده‌شده F/M؛ سینتیک کامل DWA-A 131، نیتریفیکاسیون و انتقال واقعی اکسیژن در این نسخه حل نمی‌شود.", aerationCivil.concrete, aerationCivil.excavation);
  stream = { ...stream, bod_mg_l: aerationBod };

  const secondarySorArea = b.secondarySor > 0 ? (q / 24) / b.secondarySor : 0;
  const secondarySlrArea = b.secondarySlr > 0 ? (q / 24 * b.mlss / 1000) / b.secondarySlr : 0;
  const secondaryArea = Math.max(secondarySorArea, secondarySlrArea);
  const secondaryN = Math.max(1, b.secondaryUnits);
  const secondaryVolume = secondaryArea * b.secondaryDepth;
  const secondaryCivil = civil(secondaryVolume, b.secondaryDepth);
  addUnit("secondary", "ته‌نشینی ثانویه", "تصفیه بیولوژیکی · زلال‌ساز نهایی", [
    { label: "سطح کل", value: round(secondaryArea), unit: "m²" },
    { label: "سطح هر حوض", value: round(secondaryArea / secondaryN), unit: "m²" },
    { label: "قطر معادل هر حوض", value: round(diameter(secondaryArea / secondaryN)), unit: "m" },
    { label: "حجم کل", value: round(secondaryVolume), unit: "m³" },
  ], "A = max(Q/24/SOR, (Q/24 × MLSS/1000)/SLR)", "کنترل بار سطحی پیک، شار جامدات، ته‌نشینی و عملکرد لجن برگشتی باید تکمیل شود.", secondaryCivil.concrete, secondaryCivil.excavation);
  stream = { ...stream, bod_mg_l: b.bodOut, tss_mg_l: b.tssOut };

  const ras = q * b.rasRatio;
  const was = q * b.wasFraction;
  const rasPumpCount = Math.max(2, b.rasPumps);
  const wasPumpCount = Math.max(1, b.wasPumps);
  const rasPumpCapacity = (ras * b.peak / 24) / Math.max(rasPumpCount - 1, 1);
  addUnit("ras", "برگشت و دفع لجن", "خط لجن · RAS / WAS", [
    { label: "دبی برگشت RAS", value: round(ras), unit: "m³/d" },
    { label: "دبی دفع WAS", value: round(was), unit: "m³/d" },
    { label: "ظرفیت هر پمپ RAS", value: round(rasPumpCapacity), unit: "m³/h" },
    { label: "تعداد کل پمپ", value: rasPumpCount + wasPumpCount, unit: "عدد" },
  ], "Qras = Q × R ; Qwas = Q × fWAS", "توزیع پمپ‌ها و معیار N-1 باید با آرایش واقعی تجهیزات کنترل شود.");

  const solidsKgD = was * (b.feedSolids / 100) * 1000;
  const thickenerArea = b.thickenerLoading > 0 ? solidsKgD / b.thickenerLoading : 0;
  const thickenerVolume = thickenerArea * b.thickenerDepth;
  const thickened = b.underflowSolids > 0 ? solidsKgD / (b.underflowSolids / 100 * 1000) : 0;
  const thickenerCivil = civil(Math.max(thickenerVolume, 1), b.thickenerDepth);
  const thickenerN = Math.max(1, b.thickenerUnits);
  addUnit("thickener", "تغلیظ لجن", "خط لجن · ثقلی/مکانیکی", [
    { label: "سطح کل", value: round(thickenerArea), unit: "m²" },
    { label: "قطر معادل هر واحد", value: round(diameter(thickenerArea / thickenerN)), unit: "m" },
    { label: "حجم تقریبی", value: round(thickenerVolume), unit: "m³" },
    { label: "زیرگذر تغلیظ", value: round(thickened), unit: "m³/d" },
    { label: "جرم جامدات", value: round(solidsKgD), unit: "kg/d" },
  ], "A = Msolids / solids loading", "تولید WAS و درصد جامدات خوراک در این برآورد ساده‌سازی شده است.", thickenerCivil.concrete, thickenerCivil.excavation);

  const sludgeToDigester = Math.max(thickened, was * 0.2);
  const digesterVolume = sludgeToDigester * b.digesterSrt;
  const digesterCivil = civil(Math.max(digesterVolume, 1), 6);
  addUnit("digester", "هضم لجن", "خط لجن · هاضم", [
    { label: "حجم هاضم", value: round(digesterVolume), unit: "m³" },
    { label: "زمان ماند مبنا", value: b.digesterSrt, unit: "d" },
    { label: "کاهش VS هدف", value: round(b.vsReduction * 100), unit: "%" },
    { label: "تعداد تجهیزات تخمینی", value: Math.max(1, b.digesterUnits) + (b.anaerobic ? 1 : 2), unit: "عدد" },
  ], "V = Qsludge × SRT", "برآورد حجمی ساده؛ طراحی واقعی هضم هوازی/بی‌هوازی به موازنه جامدات، دما و بارگذاری نیاز دارد.", digesterCivil.concrete, digesterCivil.excavation);

  const disinfectionVolume = qPeak / 1440 * b.contactTime;
  const disinfectionLength = disinfectionVolume / (Math.max(1, b.disinfectionChannels) * 1.2 * 1.5);
  const chlorine = b.useUv ? 0 : q * b.chlorineDose / 1000;
  const disinfectionConcrete = disinfectionVolume * 0.4;
  const disinfectionExcavation = disinfectionVolume * 1.4;
  addUnit("disinfection", "گندزدایی", "تصفیه تکمیلی · تماس کلر/UV", [
    { label: "حجم تماس", value: round(disinfectionVolume), unit: "m³" },
    { label: "طول تقریبی کانال", value: round(disinfectionLength), unit: "m" },
    { label: "مصرف کلر", value: round(chlorine), unit: "kg/d" },
    { label: "روش", value: b.useUv ? "UV" : "کلرزنی" },
  ], "V = Qpeak × t / 1440", "زمان تماس، دوز و کیفیت نهایی باید با الزامات تخلیه/بازچرخانی و آزمون میدانی تطبیق داده شود.", disinfectionConcrete, disinfectionExcavation);

  const dutyFlow = b.pumpDutyFlow > 0 ? b.pumpDutyFlow : qPeak / 24;
  const pumpPowerEach = b.pumpEfficiency > 0 ? (1000 * 9.81 * (dutyFlow / 3600) * b.pumpHead) / (b.pumpEfficiency * 1000) : 0;
  const wetWell = dutyFlow * 5 / 60;
  const pumpConcrete = wetWell * 0.5;
  const pumpExcavation = wetWell * 1.6;
  addUnit("pump", "ایستگاه پمپاژ", "تجهیزات هیدرومکانیک", [
    { label: "دبی کار", value: round(dutyFlow), unit: "m³/h" },
    { label: "توان کل نصب‌شده", value: round(pumpPowerEach * b.dutyPumps), unit: "kW" },
    { label: "حجم چاه تر", value: round(wetWell), unit: "m³" },
    { label: "تعداد پمپ", value: Math.max(1, b.dutyPumps) + Math.max(0, b.standbyPumps), unit: "عدد" },
  ], "P = ρ × g × Q × H / η", "برآورد نمونه؛ افت مسیر، منحنی سیستم، NPSH و انتخاب پمپ بررسی نشده‌اند.", pumpConcrete, pumpExcavation);

  return {
    qPeak, qMin, bodLoad: q * b.bod / 1000, codLoad: q * b.cod / 1000, tssLoad: q * b.tss / 1000, tnLoad: q * b.tn / 1000, tpLoad: q * b.tp / 1000,
    units, afterPrimary: { bod: primaryBod, tss: primaryTss },
    effluent: { bod: b.bodOut, tss: b.tssOut }, ras, was, thickened,
    totalConcrete: round(totalConcrete), totalExcavation: round(totalExcavation),
    oxygen: round(oxygen), blowerPower: round(blowerPower), chlorine: round(chlorine),
  };
}

function NumberField({ label, value, unit, min = 0, max, step = "any", onChange }: {
  label: string; value: number; unit?: string; min?: number; max?: number; step?: number | "any"; onChange: (value: number) => void;
}) {
  return (
    <label className="gh-field">
      <span>{label}{unit && <small>{unit}</small>}</span>
      <input type="number" inputMode="decimal" min={min} max={max} step={step} value={value}
        onChange={(event) => onChange(event.target.value === "" ? 0 : Number(event.target.value))} />
    </label>
  );
}

function MetricValue({ metric }: { metric: Metric }) {
  return <span className="gh-metric-value">{typeof metric.value === "number" ? fmt(metric.value) : metric.value}{metric.unit ? <small>{metric.unit}</small> : null}</span>;
}

export default function GitHubPagesApp() {
  const [basis, setBasis] = useState<Basis>(() => {
    try {
      const saved = localStorage.getItem(STORE_KEY);
      return saved ? { ...defaults, ...JSON.parse(saved) } : defaults;
    } catch {
      return defaults;
    }
  });
  const [showAdvanced, setShowAdvanced] = useState(false);
  const result = useMemo(() => calculate(basis), [basis]);

  useEffect(() => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(basis)); } catch { /* private browsing may disable storage */ }
  }, [basis]);

  const set = (key: keyof Basis, value: number | string | boolean) => setBasis((current) => ({ ...current, [key]: value }));

  function exportCsv() {
    const rows = [
      ["WWTP Designer - Preliminary Design Report"],
      ["Project", basis.name],
      ["Average flow", basis.q, "m3/d"],
      ["Peak flow", result.qPeak, "m3/d"],
      ["Minimum flow", result.qMin, "m3/d"],
      ["Influent BOD load", result.bodLoad, "kg/d"],
      ["Influent COD load", result.codLoad, "kg/d"],
      ["Influent TSS load", result.tssLoad, "kg/d"],
      [],
      ["Unit", "Metric", "Value", "Unit"],
      ...result.units.flatMap((unit) => unit.metrics.map((metric) => [unit.title, metric.label, metric.value, metric.unit || ""])),
      [],
      ["Summary", "Value", "Unit"],
      ["Estimated concrete", result.totalConcrete, "m3"],
      ["Estimated excavation", result.totalExcavation, "m3"],
    ];
    const csv = "\uFEFF" + rows.map((row) => row.map((cell) => '"' + String(cell ?? "").replace(/"/g, '""') + '"').join(",")).join("\r\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "wwtp-preliminary-design.csv";
    link.click();
    URL.revokeObjectURL(url);
  }

  function exportJson() {
    const payload = { application: "WWTP Designer", mode: "browser-only-preliminary", basis, calculated_at: new Date().toISOString(), results: result };
    const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "wwtp-design-project.json";
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="gh-app" dir="rtl">
      <header className="gh-topbar">
        <a className="gh-brand" href="#top">
          <span className="gh-brand-mark">W</span>
          <span><strong>WWTP Designer</strong><small>مهندسی فرایند و طراحی تصفیه‌خانه</small></span>
        </a>
        <nav className="gh-nav">
          <a href="#calculator">مبنای طراحی</a>
          <a href="#results">نتایج محاسبات</a>
          <a href="#method">روش و مراجع</a>
        </nav>
        <span className="gh-free-pill">نسخه رایگان مرورگری</span>
      </header>

      <main id="top" className="gh-main">
        <section className="gh-hero">
          <div className="gh-hero-copy">
            <span className="gh-eyebrow"><i /> PRELIMINARY ENGINEERING WORKSPACE</span>
            <h1>از داده‌های فاضلاب تا <em>مبنای طراحی</em></h1>
            <p>محاسبات مقدماتی تصفیه‌خانه لجن فعال، برآورد ابعادی واحدها و جمع‌بندی بارهای فرایندی؛ مستقیماً در مرورگر شما و بدون نیاز به حساب کاربری.</p>
            <div className="gh-hero-actions">
              <a className="gh-button gh-button-primary" href="#calculator">شروع طراحی <span>←</span></a>
              <button className="gh-button gh-button-ghost" onClick={() => window.print()}>چاپ گزارش</button>
            </div>
            <div className="gh-hero-meta"><span>● پردازش محلی در مرورگر</span><span>● ذخیره خودکار ورودی‌ها</span><span>● خروجی CSV و JSON</span></div>
          </div>
          <div className="gh-hero-visual" aria-hidden="true">
            <div className="gh-orbit orbit-one" /><div className="gh-orbit orbit-two" />
            <div className="gh-watermark">WW</div>
            <div className="gh-flow-card">
              <span>PROCESS TRAIN</span>
              <div className="gh-flow-line"><b>01</b><i /> <b>02</b><i /> <b>03</b><i /> <b>04</b></div>
              <strong>SCREENING → BIOLOGICAL → CLARIFICATION</strong>
              <small>PRELIMINARY SIZING · DWA-A 131 PATH</small>
            </div>
            <div className="gh-floating-stat"><small>AVERAGE FLOW</small><strong>{fmt(basis.q, 0)}</strong><span>m³/day</span></div>
          </div>
        </section>

        <section className="gh-notice" role="note">
          <span className="gh-notice-icon">!</span>
          <div><strong>محدوده اعتبار محاسبات</strong><p>این نسخه یک ابزار غربالگری و طراحی مقدماتی است. بسته DWA-A 131 در پروژه اصلی با وضعیت «پیاده‌سازی جزئی و راستی‌آزمایی‌نشده» ثبت شده است؛ نتایج برای طراحی اجرایی، مناقصه یا ساخت کافی نیستند و باید توسط مهندس مسئول با ضوابط محلی، داده‌های واقعی و محاسبات مستقل کنترل شوند. در نسخه مرورگری، مدیریت چندکاربره، ویرایشگر گراف کامل، طراحی شبکه، متره و برآورد سروری و گزارش‌ساز API فعال نیستند.</p></div>
        </section>

        <section id="calculator" className="gh-section">
          <div className="gh-section-heading">
            <div><span className="gh-eyebrow">01 / DESIGN BASIS</span><h2>مبنای طراحی پروژه</h2><p>داده‌های ورودی را تغییر دهید؛ نتایج به‌صورت زنده به‌روزرسانی می‌شوند.</p></div>
            <div className="gh-heading-actions">
              <button className="gh-button gh-button-ghost" onClick={() => setBasis(defaults)}>بازنشانی</button>
              <button className="gh-button gh-button-outline" onClick={exportJson}>دریافت فایل پروژه</button>
            </div>
          </div>
          <div className="gh-panel">
            <div className="gh-panel-title"><div><span className="gh-step">A</span><div><strong>مشخصات پایه و کیفیت فاضلاب</strong><small>Project flow and influent characteristics</small></div></div><span className="gh-panel-tag">INPUT DATA</span></div>
            <div className="gh-field-grid">
              <NumberField label="ظرفیت نام پروژه" value={basis.q} unit="m³/d" min={1} step={100} onChange={(v) => set("q", v)} />
              <label className="gh-field"><span>نام پروژه</span><input type="text" value={basis.name} onChange={(e) => set("name", e.target.value)} /></label>
              <NumberField label="BOD₅ ورودی" value={basis.bod} unit="mg/L" min={0} onChange={(v) => set("bod", v)} />
              <NumberField label="COD ورودی" value={basis.cod} unit="mg/L" min={0} onChange={(v) => set("cod", v)} />
              <NumberField label="TSS ورودی" value={basis.tss} unit="mg/L" min={0} onChange={(v) => set("tss", v)} />
              <NumberField label="نیتروژن کل (TN)" value={basis.tn} unit="mg/L" min={0} onChange={(v) => set("tn", v)} />
              <NumberField label="فسفر کل (TP)" value={basis.tp} unit="mg/L" min={0} onChange={(v) => set("tp", v)} />
              <NumberField label="هدف BOD پساب" value={basis.bodOut} unit="mg/L" min={0} onChange={(v) => set("bodOut", v)} />
              <NumberField label="هدف TSS پساب" value={basis.tssOut} unit="mg/L" min={0} onChange={(v) => set("tssOut", v)} />
              <NumberField label="ضریب دبی پیک" value={basis.peak} unit="-" min={1} step={0.05} onChange={(v) => set("peak", v)} />
              <NumberField label="ضریب حداقل دبی" value={basis.minFlow} unit="-" min={0.05} max={1} step={0.05} onChange={(v) => set("minFlow", v)} />
              <NumberField label="دمای طراحی" value={basis.temperature} unit="°C" min={1} max={40} onChange={(v) => set("temperature", v)} />
              <NumberField label="ارتفاع از سطح دریا" value={basis.elevation} unit="m" min={-400} max={6000} onChange={(v) => set("elevation", v)} />
            </div>
            <div className="gh-panel-footer"><span>بار BOD/COD/TSS/TN/TP از دبی متوسط محاسبه می‌شود؛ طراحی حذف TN/TP و اصلاحات دما/ارتفاع در این نسخه اجرا نشده است.</span><strong>واحدها: mg/L · m³/d</strong></div>
          </div>

          <div className="gh-advanced-toggle">
            <button onClick={() => setShowAdvanced((v) => !v)} aria-expanded={showAdvanced}><span>{showAdvanced ? "−" : "+"}</span> تنظیم پارامترهای واحدهای فرایندی <small>مقادیر پیش‌فرض بسته مقدماتی DWA</small></button>
          </div>
          {showAdvanced && (
            <div className="gh-advanced-grid">
              <div className="gh-panel gh-compact-panel">
                <div className="gh-panel-title"><div><span className="gh-step">B</span><div><strong>پیش‌تصفیه و ته‌نشینی اولیه</strong><small>Screen · Grit · Primary</small></div></div></div>
                <div className="gh-field-grid">
                  <NumberField label="سرعت رویکرد آشغالگیر" value={basis.screenVelocity} unit="m/s" min={0.1} step={0.05} onChange={(v) => set("screenVelocity", v)} />
                  <NumberField label="تعداد کانال آشغالگیر" value={basis.screenChannels} unit="عدد" min={1} step={1} onChange={(v) => set("screenChannels", v)} />
                  <NumberField label="عمق کانال" value={basis.screenDepth} unit="m" min={0.2} step={0.1} onChange={(v) => set("screenDepth", v)} />
                  <NumberField label="فاصله میله‌ها" value={basis.barSpacing} unit="mm" min={1} onChange={(v) => set("barSpacing", v)} />
                  <NumberField label="زمان ماند دانه‌گیر" value={basis.gritHrt} unit="min" min={0.5} step={0.5} onChange={(v) => set("gritHrt", v)} />
                  <NumberField label="تعداد واحد دانه‌گیر" value={basis.gritUnits} unit="عدد" min={1} step={1} onChange={(v) => set("gritUnits", v)} />
                  <NumberField label="عمق دانه‌گیر" value={basis.gritDepth} unit="m" min={0.5} step={0.1} onChange={(v) => set("gritDepth", v)} />
                  <NumberField label="نرخ سرریز سطحی اولیه" value={basis.primarySor} unit="m³/m²·d" min={1} onChange={(v) => set("primarySor", v)} />
                  <NumberField label="عمق ته‌نشینی اولیه" value={basis.primaryDepth} unit="m" min={1} step={0.1} onChange={(v) => set("primaryDepth", v)} />
                  <NumberField label="تعداد حوض اولیه" value={basis.primaryUnits} unit="عدد" min={1} step={1} onChange={(v) => set("primaryUnits", v)} />
                  <NumberField label="حذف BOD اولیه" value={basis.primaryBodRemoval * 100} unit="%" min={0} max={80} onChange={(v) => set("primaryBodRemoval", v / 100)} />
                  <NumberField label="حذف TSS اولیه" value={basis.primaryTssRemoval * 100} unit="%" min={0} max={90} onChange={(v) => set("primaryTssRemoval", v / 100)} />
                </div>
                <label className="gh-check"><input type="checkbox" checked={basis.primaryEnabled} onChange={(e) => set("primaryEnabled", e.target.checked)} /> استفاده از ته‌نشینی اولیه</label>
              </div>
              <div className="gh-panel gh-compact-panel">
                <div className="gh-panel-title"><div><span className="gh-step">C</span><div><strong>لجن فعال و ته‌نشینی ثانویه</strong><small>Aeration · Secondary clarifier</small></div></div></div>
                <div className="gh-field-grid">
                  <NumberField label="MLSS" value={basis.mlss} unit="mg/L" min={500} step={100} onChange={(v) => set("mlss", v)} />
                  <NumberField label="نسبت F/M" value={basis.fm} unit="kg/kg·d" min={0.01} step={0.01} onChange={(v) => set("fm", v)} />
                  <NumberField label="ضریب نیاز اکسیژن" value={basis.oxygenFactor} unit="kg O₂/kg BOD" min={0.1} step={0.05} onChange={(v) => set("oxygenFactor", v)} />
                  <NumberField label="بازده انتقال استاندارد (SOE)" value={basis.soe} unit="kg O₂/kWh" min={0.1} step={0.1} onChange={(v) => set("soe", v)} />
                  <NumberField label="عمق حوض هوادهی" value={basis.aerationDepth} unit="m" min={1} step={0.5} onChange={(v) => set("aerationDepth", v)} />
                  <NumberField label="تعداد حوض هوادهی" value={basis.aerationBasins} unit="عدد" min={1} step={1} onChange={(v) => set("aerationBasins", v)} />
                  <NumberField label="سن لجن (SRT)" value={basis.srt} unit="d" min={1} step={1} onChange={(v) => set("srt", v)} />
                  <NumberField label="نرخ سطحی زلال‌ساز ثانویه" value={basis.secondarySor} unit="m³/m²·h" min={0.1} step={0.1} onChange={(v) => set("secondarySor", v)} />
                  <NumberField label="بارگذاری جامدات" value={basis.secondarySlr} unit="kg/m²·h" min={0.1} step={0.1} onChange={(v) => set("secondarySlr", v)} />
                  <NumberField label="عمق زلال‌ساز ثانویه" value={basis.secondaryDepth} unit="m" min={1} step={0.5} onChange={(v) => set("secondaryDepth", v)} />
                  <NumberField label="تعداد زلال‌ساز ثانویه" value={basis.secondaryUnits} unit="عدد" min={1} step={1} onChange={(v) => set("secondaryUnits", v)} />
                  <NumberField label="نسبت برگشت لجن (RAS)" value={basis.rasRatio} unit="Q/Q" min={0} step={0.05} onChange={(v) => set("rasRatio", v)} />
                  <NumberField label="نسبت دفع لجن (WAS/Q)" value={basis.wasFraction} unit="Q/Q" min={0} step={0.005} onChange={(v) => set("wasFraction", v)} />
                </div>
              </div>
              <div className="gh-panel gh-compact-panel">
                <div className="gh-panel-title"><div><span className="gh-step">D</span><div><strong>خط لجن، گندزدایی و پمپاژ</strong><small>Sludge · Disinfection · Pumping</small></div></div></div>
                <div className="gh-field-grid">
                  <NumberField label="بارگذاری سطحی تغلیظ" value={basis.thickenerLoading} unit="kg/m²·d" min={1} onChange={(v) => set("thickenerLoading", v)} />
                  <NumberField label="جامدات خوراک تغلیظ" value={basis.feedSolids} unit="%" min={0.1} step={0.1} onChange={(v) => set("feedSolids", v)} />
                  <NumberField label="جامدات زیرگذر" value={basis.underflowSolids} unit="%" min={0.1} step={0.1} onChange={(v) => set("underflowSolids", v)} />
                  <NumberField label="عمق تغلیظ" value={basis.thickenerDepth} unit="m" min={1} step={0.1} onChange={(v) => set("thickenerDepth", v)} />
                  <NumberField label="SRT هاضم" value={basis.digesterSrt} unit="d" min={1} onChange={(v) => set("digesterSrt", v)} />
                  <NumberField label="کاهش VS هدف" value={basis.vsReduction * 100} unit="%" min={0} max={90} onChange={(v) => set("vsReduction", v / 100)} />
                  <NumberField label="زمان تماس گندزدایی" value={basis.contactTime} unit="min" min={1} onChange={(v) => set("contactTime", v)} />
                  <NumberField label="دوز کلر" value={basis.chlorineDose} unit="mg/L" min={0} step={0.5} onChange={(v) => set("chlorineDose", v)} />
                  <NumberField label="هد پمپ" value={basis.pumpHead} unit="m" min={0} step={0.5} onChange={(v) => set("pumpHead", v)} />
                  <NumberField label="بازده پمپ" value={basis.pumpEfficiency * 100} unit="%" min={10} max={95} onChange={(v) => set("pumpEfficiency", v / 100)} />
                  <NumberField label="دبی کار اختیاری پمپ" value={basis.pumpDutyFlow} unit="m³/h · صفر=پیک" min={0} onChange={(v) => set("pumpDutyFlow", v)} />
                  <NumberField label="پمپ‌های در مدار" value={basis.dutyPumps} unit="عدد" min={1} step={1} onChange={(v) => set("dutyPumps", v)} />
                </div>
                <div className="gh-switch-row">
                  <label className="gh-check"><input type="checkbox" checked={basis.anaerobic} onChange={(e) => set("anaerobic", e.target.checked)} /> هضم بی‌هوازی</label>
                  <label className="gh-check"><input type="checkbox" checked={basis.useUv} onChange={(e) => set("useUv", e.target.checked)} /> استفاده از UV به‌جای کلر</label>
                </div>
              </div>
            </div>
          )}
        </section>

        <section id="results" className="gh-section gh-results-section">
          <div className="gh-section-heading">
            <div><span className="gh-eyebrow">02 / CALCULATION OUTPUT</span><h2>خلاصه نتایج طراحی</h2><p>با هر تغییر در ورودی‌ها، این نتایج در مرورگر دوباره محاسبه می‌شوند.</p></div>
            <div className="gh-heading-actions no-print">
              <button className="gh-button gh-button-outline" onClick={exportCsv}>خروجی Excel-compatible CSV</button>
              <button className="gh-button gh-button-primary" onClick={() => window.print()}>چاپ / ذخیره PDF</button>
            </div>
          </div>

          <div className="gh-kpi-grid">
            <div className="gh-kpi"><small>دبی متوسط</small><strong>{fmt(basis.q, 0)}</strong><span>m³/d</span></div>
            <div className="gh-kpi"><small>دبی پیک</small><strong>{fmt(result.qPeak, 0)}</strong><span>m³/d</span></div>
            <div className="gh-kpi"><small>بار BOD ورودی</small><strong>{fmt(result.bodLoad, 1)}</strong><span>kg/d</span></div>
            <div className="gh-kpi"><small>حجم حوض هوادهی</small><strong>{fmt(result.units.find((u) => u.id === "aeration")?.metrics[0]?.value as number || 0, 0)}</strong><span>m³ · تخمینی</span></div>
          </div>

          <div className="gh-process-strip">
            {result.units.map((unit, index) => <div className="gh-process-step" key={unit.id}><span>{String(index + 1).padStart(2, "0")}</span><strong>{unit.title}</strong></div>)}
          </div>

          <div className="gh-results-grid">
            {result.units.map((unit) => (
              <article className="gh-unit-card" key={unit.id}>
                <div className="gh-unit-head"><span className="gh-unit-index">{String(result.units.indexOf(unit) + 1).padStart(2, "0")}</span><div><h3>{unit.title}</h3><small>{unit.subtitle}</small></div><span className="gh-unit-dot" /></div>
                <div className="gh-metrics">
                  {unit.metrics.map((metric) => <div className="gh-metric" key={metric.label}><span>{metric.label}</span><MetricValue metric={metric} /></div>)}
                </div>
                <div className="gh-formula"><small>رابطه مبنا</small><code>{unit.formula}</code></div>
                {unit.note && <p className="gh-unit-note">{unit.note}</p>}
              </article>
            ))}
          </div>

          <div className="gh-panel gh-summary-panel">
            <div className="gh-panel-title"><div><span className="gh-step">Σ</span><div><strong>جمع‌بندی و موازنه مقدماتی</strong><small>Design summary · indicative quantities</small></div></div></div>
            <div className="gh-summary-grid">
              <div><small>دبی حداقل</small><strong>{fmt(result.qMin, 0)} <i>m³/d</i></strong></div>
              <div><small>بار TN ورودی</small><strong>{fmt(result.tnLoad, 1)} <i>kg/d</i></strong></div>
              <div><small>بار TP ورودی</small><strong>{fmt(result.tpLoad, 1)} <i>kg/d</i></strong></div>
              <div><small>BOD پس از ته‌نشینی اولیه</small><strong>{fmt(result.afterPrimary.bod)} <i>mg/L</i></strong></div>
              <div><small>TSS پس از ته‌نشینی اولیه</small><strong>{fmt(result.afterPrimary.tss)} <i>mg/L</i></strong></div>
              <div><small>BOD هدف خروجی</small><strong>{fmt(result.effluent.bod)} <i>mg/L</i></strong></div>
              <div><small>TSS هدف خروجی</small><strong>{fmt(result.effluent.tss)} <i>mg/L</i></strong></div>
              <div><small>دبی RAS</small><strong>{fmt(result.ras, 1)} <i>m³/d</i></strong></div>
              <div><small>دبی WAS</small><strong>{fmt(result.was, 1)} <i>m³/d</i></strong></div>
              <div><small>زیرگذر تغلیظ</small><strong>{fmt(result.thickened, 2)} <i>m³/d</i></strong></div>
              <div><small>نیاز اکسیژن</small><strong>{fmt(result.oxygen, 1)} <i>kg O₂/d</i></strong></div>
              <div><small>توان دمنده</small><strong>{fmt(result.blowerPower, 1)} <i>kW</i></strong></div>
              <div><small>مصرف کلر</small><strong>{fmt(result.chlorine, 1)} <i>kg/d</i></strong></div>
              <div><small>بتن تقریبی مجموع</small><strong>{fmt(result.totalConcrete, 1)} <i>m³</i></strong></div>
              <div><small>خاکبرداری تقریبی مجموع</small><strong>{fmt(result.totalExcavation, 1)} <i>m³</i></strong></div>
            </div>
          </div>
        </section>

        <section id="method" className="gh-section gh-method-section">
          <div className="gh-section-heading"><div><span className="gh-eyebrow">03 / METHOD & REFERENCES</span><h2>روش محاسبه و مراجع</h2><p>شفافیت درباره سطح بلوغ، فرضیات و مرز اعتبار نتایج.</p></div></div>
          <div className="gh-method-grid">
            <article className="gh-panel"><span className="gh-method-no">01</span><h3>DWA-A 131:2016</h3><p>مرجع اصلی مسیر مقدماتی لجن فعال در نسخه فعلی پروژه. پیاده‌سازی موجود جزئی است و به‌عنوان محاسبه تأییدشده مستقل معرفی نمی‌شود.</p><a href="https://www.dinmedia.de/en/technical-rule/dwa-a-131/255921935" target="_blank" rel="noreferrer">مشاهده مشخصات مرجع ↗</a></article>
            <article className="gh-panel"><span className="gh-method-no">02</span><h3>ضابطه ۱۲۹ ایران</h3><p>مرجع بومی برای تکمیل مبنای طراحی و کنترل الزامات عمومی. انطباق کامل این نسخه با ضابطه ۱۲۹ ادعا نمی‌شود.</p><a href="https://faolex.fao.org/docs/pdf/ira236471.pdf" target="_blank" rel="noreferrer">مشاهده سند ↗</a></article>
            <article className="gh-panel"><span className="gh-method-no">03</span><h3>مرز استفاده</h3><p>خروجی‌ها برای امکان‌سنجی، مقایسه اولیه گزینه‌ها و آموزش مناسب‌اند. طراحی اجرایی به کنترل هیدرولیک، موازنه جرم، سینتیک، اقلیم، سایت و ضوابط محلی نیاز دارد.</p><span className="gh-method-status">PRELIMINARY · NOT VERIFIED</span></article>
          </div>
        </section>

        <footer className="gh-footer">
          <div><strong>WWTP Designer</strong><span>ابزار متن‌باز محاسبات مقدماتی تصفیه‌خانه فاضلاب</span></div>
          <div className="gh-footer-links"><a href="https://github.com/MKhaloo/wwtp-designer" target="_blank" rel="noreferrer">کد منبع در GitHub ↗</a><span>v0.1 · Browser Edition</span></div>
        </footer>
      </main>
    </div>
  );
}
