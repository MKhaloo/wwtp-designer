# WWTP Designer

سامانهٔ فارسی و RTL برای طراحی مقدماتی تصفیه‌خانه فاضلاب، ترسیم فلوشیت، شبکه
جمع‌آوری، متره و برآورد و تهیهٔ گزارش PDF/Excel قابل ممیزی.

> English summary: a Persian-first web platform for preliminary WWTP and sewer
> network engineering, traceable calculations, QTO/BOQ, and PDF/Excel reports.

## وضعیت مهندسی نسخه

- آداپترهای DWA/ATV-A131، Metcalf & Eddy و Qasim در کاتالوگ مرجع موجودند؛ عمق
  پیاده‌سازی هرکدام در API با `implementation_status` و `verification_status`
  اعلام می‌شود.
- موتور DWA و شبکه در این milestone محاسبات و trace مهندسی ارائه می‌کنند، اما
  بخش‌هایی هنوز `partial` یا `experimental` هستند.
- گزارش PDF از فونت Unicode و شکل‌دهی متن فارسی استفاده می‌کند؛ Excel شامل
  Summary، BOQ، نتایج واحدها و ردپای فرمول‌هاست.
- قیمت‌ها و مقادیر برآوردی موجود در seed صرفاً نمونهٔ برنامه‌ریزی‌اند. هر قلم
  فاقد قیمت به‌صراحت علامت‌گذاری می‌شود و نباید به‌عنوان برآورد قراردادی استفاده شود.

این نرم‌افزار ابزار کمک‌مهندسی است؛ کنترل واحدها، فرضیات، آیین‌نامهٔ جاری، شرایط
محلی، قیمت‌ها و تأیید مهندس مسئول برای هر پروژه الزامی است.

## اجرای توسعهٔ محلی

### API

```powershell
cd apps\api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:APP_ENV = "development"
$env:ALLOW_ANONYMOUS_DEV = "true"
uvicorn app.main:app --reload --port 8000
```

API: `http://localhost:8000` — health check: `http://localhost:8000/health`

### رابط وب

```powershell
cd apps\web
npm ci
npm run dev
```

UI توسعه: `http://localhost:5173`

حساب‌های نمونهٔ `engineer / engineer` و `admin / admin` فقط برای توسعهٔ محلی‌اند.
در محیط production، ورود نمونه عمداً غیرفعال است؛ پیش از بهره‌برداری سازمانی باید
سامانهٔ احراز هویت واقعی و مدیریت کاربران پیاده‌سازی و متصل شود.

## اجرای تست‌ها

```powershell
cd apps\api
pytest -q

cd ..\web
npm run typecheck
npm run build
```

## Docker Compose

فایل Compose به‌صورت پیش‌فرض production-like است: secretها اجباری، دسترسی
anonymous غیرفعال و پورت‌ها فقط روی localhost منتشر می‌شوند.

```powershell
Copy-Item deploy\.env.example deploy\.env
notepad deploy\.env
docker compose --env-file deploy\.env -f deploy\docker-compose.yml up -d --build
docker compose --env-file deploy\.env -f deploy\docker-compose.yml ps
```

UI: `http://localhost:18080` — راهنمای انتقال واقعی بدون اینترنت:
[`deploy/offline/README.md`](deploy/offline/README.md)


## نسخهٔ رایگان مرورگری (GitHub Pages)

این مخزن یک نسخهٔ ایستا و رایگان برای GitHub Pages نیز دارد. این نسخه در مرورگر اجرا می‌شود و برای استفاده از آن به API، سرور یا پایگاه‌داده نیاز نیست.

- محاسبات مقدماتی قطار لجن فعال و ۱۰ واحد فرایندی؛
- تغییر مبنای طراحی و پارامترهای واحدها با به‌روزرسانی زندهٔ نتایج؛
- ذخیرهٔ ورودی‌ها در حافظهٔ محلی مرورگر؛
- خروجی CSV و JSON و چاپ/ذخیرهٔ گزارش از طریق مرورگر؛
- مناسب برای مشاهده، آموزش و غربالگری اولیه؛ نه تأیید طراحی اجرایی.

**محدودیت نسخهٔ Pages:** مدیریت پروژهٔ چندکاربره، احراز هویت، ویرایشگر گراف کامل، طراحی شبکهٔ جمع‌آوری، متره و برآورد سروری و تولید PDF/Excel سمت API در این نسخه فعال نیستند. برای این قابلیت‌ها باید نسخهٔ کامل Docker همراه FastAPI و PostgreSQL اجرا شود.

### فعال‌سازی یک‌باره

1. در مخزن GitHub به Settings → Pages بروید.
2. در بخش Build and deployment، مقدار Source را روی GitHub Actions قرار دهید.
3. پس از آن، هر push به main نسخهٔ مرورگری را به‌صورت خودکار build و منتشر می‌کند.

نشانی مورد انتظار پس از انتشار: https://mkhaloo.github.io/wwtp-designer/

ساخت محلی نسخهٔ Pages:

    cd apps/web
    npm ci
    VITE_GITHUB_PAGES=true npm run build:pages


## وضعیت امنیت و انتشار

این مخزن کد منبع و ابزار توسعه را نگهداری می‌کند و به‌خودی‌خود یک سرویس آنلاین
میزبانی‌شده نیست. برای اجرای کامل، API و PostgreSQL باید روی زیرساخت جداگانه
مستقر شوند. مقادیر محرمانه فقط از متغیر محیطی یا فایل محلی `.env` تأمین شوند؛
فایل `.env` و پایگاه‌دادهٔ محلی نباید commit شوند.

## اسناد کلیدی

| سند | توضیح |
| --- | --- |
| [docs/PRD.md](docs/PRD.md) | نیازمندی‌ها و محدوده محصول |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | معماری سامانه |
| [docs/DESIGN_STANDARDS.md](docs/DESIGN_STANDARDS.md) | وضعیت مراجع DWA، M&E و Qasim |
| [docs/FLOW_EDITOR.md](docs/FLOW_EDITOR.md) | فلوشیت و ویرایشگر گراف |
| [docs/ACCEPTANCE_CRITERIA.md](docs/ACCEPTANCE_CRITERIA.md) | معیارهای پذیرش |

## ساختار مخزن

```text
apps/api   FastAPI، موتور محاسبات، گزارش و برآورد
apps/web   React، TypeScript و React Flow
docs       PRD، معماری و مستندات مهندسی
deploy     Docker Compose و راهنمای آفلاین
```
