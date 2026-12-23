# WWTP Designer

سامانهٔ فارسی و RTL برای طراحی مقدماتی تصفیه‌خانه فاضلاب، ترسیم فلوشیت، شبکه
جمع‌آوری، متره و برآورد و تهیهٔ گزارش PDF/Excel قابل ممیزی.

> English summary: a Persian-first web platform for preliminary WWTP and sewer
> network engineering, traceable calculations, QTO/BOQ, and PDF/Excel reports.

## وضعیت مهندسی نسخه

- آداپترهای DWA/ATV-A131، Metcalf & Eddy و Qasim در کاتالوگ مرجع موجودند؛ عمق
  پیاده‌سازی هرکدام در API با `implementation_status` و `verification_status`
  اعلام می‌شود.
- موتور DWA و شبکه محاسبات و trace مهندسی ارائه می‌کنند، اما بخش‌هایی هنوز
  `partial` یا `experimental` هستند. مسیر شبکه اکنون پارامتر مستقل هر گره،
  حل عمق جریان جزئی لوله دایره‌ای و پروفیل مقدماتی تراز کف را پشتیبانی می‌کند.
- گزارش طراحی، بار جرمی مقدماتی BOD/COD/TSS و در حالت شبکه، پروفیل هیدرولیکی،
  کنترل پیوستگی دبی و نتایج مستقل گره‌ها را در Excel/PDF ارائه می‌کند.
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


## نسخهٔ میزبانی‌شده (GitHub Pages + API + PostgreSQL)

GitHub Pages فقط فایل‌های رابط وب را میزبانی می‌کند؛ API و پایگاه‌داده روی سرویس‌های جداگانه اجرا می‌شوند. نسخهٔ آنلاین کامل از این معماری استفاده می‌کند:

- **Frontend:** React و TypeScript روی GitHub Pages؛
- **Backend:** FastAPI روی Render؛
- **Database:** PostgreSQL روی Neon یا PostgreSQL سازگار؛
- **Authentication:** حساب‌های پایدار دیتابیسی، JWT، هش رمز PBKDF2 و کنترل نقش/دسترسی پروژه.

برای انتشار رابط وب، متغیر `VITE_API_BASE` باید در Workflow انتشار به آدرس API production اشاره کند. GitHub Pages به‌تنهایی میزبان FastAPI یا PostgreSQL نیست.

### نقش‌ها و دسترسی‌ها

- `admin`: مدیریت کاربران، نقش‌ها، فعال‌سازی حساب‌ها و دسترسی پروژه‌ها؛ دسترسی کامل به همه پروژه‌ها؛
- `engineer`: ایجاد پروژه و ویرایش پروژه‌های متعلق به خود یا پروژه‌های اشتراک‌گذاری‌شده با نقش Editor؛
- `viewer`: مشاهده پروژه‌ها و گزارش‌ها بدون امکان تغییر فلوشیت، پارامترها یا اجرای عملیات تغییردهنده.

دسترسی هر پروژه جداگانه با نقش‌های `editor` و `viewer` قابل اعطا یا لغو است. مدیر اولیه فقط یک بار از `ADMIN_USERNAME` و `ADMIN_PASSWORD` در محیط production ساخته می‌شود؛ رمز کاربران در دیتابیس به‌صورت PBKDF2 ذخیره می‌شود. کاربران ساخته‌شده توسط مدیر در اولین ورود باید رمز اولیه را تغییر دهند.

### انتشار GitHub Pages

1. در مخزن GitHub به Settings → Pages بروید.
2. در بخش Build and deployment، مقدار Source را روی GitHub Actions قرار دهید.
3. در Workflow انتشار، `VITE_API_BASE` را به آدرس HTTPS سرویس API production تنظیم کنید.
4. پس از push به شاخهٔ `main`، رابط وب به‌صورت خودکار build و منتشر می‌شود.

نشانی مورد انتظار: https://mkhaloo.github.io/wwtp-designer/

پنل مدیر سامانه پس از ورود با حساب دارای نقش admin در مسیر `/admin/users` در دسترس است. مدیر اولیه پس از نخستین ورود باید رمز عبور خود را تغییر دهد.

ساخت محلی نسخهٔ Pages:

    cd apps/web
    npm ci
    VITE_API_BASE=https://your-api.example.com npm run build:pages

### مهاجرت پایگاه‌داده

در شروع API، مهاجرت افزایشی و بدون حذف داده اجرا می‌شود: جدول‌های کاربران و دسترسی پروژه ایجاد و ستون مالکیت به جدول پروژه‌های قبلی اضافه می‌شود. پروژه‌های قدیمی بدون مالک به مدیر اولیه منتسب می‌شوند تا دسترسی آن‌ها حفظ شود. هیچ جدول یا رکورد مهندسی موجود حذف یا بازنشانی نمی‌شود.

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
