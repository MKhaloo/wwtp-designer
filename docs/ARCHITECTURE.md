# معماری فنی — WWTP Designer

**نسخه:** 0.1 · **آینه:** [ARCHITECTURE.en.md](ARCHITECTURE.en.md)

## ۱. نمای کلی

```
React (RTL/FA) + React Flow  →  FastAPI  →  PostgreSQL
                                    ↓
                         Calc Engine (آداپترهای استاندارد)
                                    ↓
                         QTO / BOQ / Reports
```

## ۲. استک قفل‌شده

| لایه | فناوری |
| --- | --- |
| Frontend | React 18+، TypeScript، Vite، React Router، TanStack Query، UI RTL، `@xyflow/react` |
| Backend | FastAPI، SQLAlchemy 2، Alembic، Pydantic v2، JWT |
| Database | PostgreSQL 16 |
| گزارش | ReportLab (PDF)، openpyxl (Excel) |
| استقرار | Docker Compose؛ پروفایل آفلاین ویندوز با پورت مجزا |

## ۳. مرز ماژول‌ها

| ماژول | مسئولیت |
| --- | --- |
| `auth` | کاربران و نقش‌ها (Admin / Engineer / Viewer) |
| `projects` | پروژه، نسخه، ورودی‌های کیفی/ظرفیت/سایت |
| `flowsheet` | گره‌ها، یال‌ها، پالت واحدها |
| `design` | اجرای طراحی با `standard_id` |
| `calc` | رجیستری فرمول و آداپترهای DWA / M&E / قسیم |
| `qto` | متره از ابعاد پارامتریک |
| `estimate` | نگاشت فهرست‌بها و هزینه |
| `reports` | دفترچه محاسبات و گزارش مالی |

## ۴. موتور محاسبه

مسیر کد: `apps/api/app/calc/`

- `registry.py` — ثبت استانداردها
- `standards/dwa_a131/` — مسیر اجرایی اول
- `standards/metcalf_eddy/` — آداپتر (ابتدا placeholder)
- `standards/qasim/` — آداپتر (ابتدا placeholder)
- `trace.py` — ذخیرهٔ ردپای فرمول

هیچ وابستگی اجباری به WaterTAP یا QSDsan در هسته وجود ندارد.

## ۵. استقرار

- **آنلاین/توسعه:** `deploy/docker-compose.yml` (web + api + db)
- **آفلاین ویندوز:** همان ایمیج‌ها؛ پورت پیشنهادی `18080`؛ بدون نیاز به اینترنت پس از pull اولیه

## ۶. امنیت پایه v0.1

JWT، نقش‌های ساده، CORS محدود به فرانت، بدون SSO.
