# استقرار آفلاین ویندوز

این راهنما برای انتقال یک نسخهٔ ازپیش‌ساخته‌شده به شبکهٔ بدون اینترنت است. اجرای
`docker compose up --build` روی ماشین آفلاین فقط در صورتی کار می‌کند که همهٔ
ایمیج‌های پایه و بسته‌های نرم‌افزاری از قبل در cache موجود باشند؛ روش قابل اتکا،
ساخت و بسته‌بندی ایمیج‌ها روی یک ماشین متصل و سپس انتقال فایل آرشیو است.

## پیش‌نیازها

- Docker Desktop با Docker Compose v2 روی هر دو ماشین
- فضای آزاد کافی برای سه ایمیج و دادهٔ PostgreSQL
- یک رسانهٔ انتقال کنترل‌شده و امکان بررسی SHA-256

## ۱. آماده‌سازی روی ماشین متصل

از ریشهٔ مخزن اجرا کنید:

```powershell
Copy-Item deploy\.env.example deploy\.env
notepad deploy\.env
docker compose --env-file deploy\.env -f deploy\docker-compose.yml build
docker pull postgres:16-alpine
docker save -o deploy\offline\wwtp-offline-images.tar wwtp-api:0.2.0 wwtp-web:0.2.0 postgres:16-alpine
Get-FileHash deploy\offline\wwtp-offline-images.tar -Algorithm SHA256 | Format-List
```

در `deploy\.env` دو مقدار `POSTGRES_PASSWORD` و `SECRET_KEY` را با مقادیر بلند،
تصادفی و متفاوت جایگزین کنید. برای رمز پایگاه‌داده فقط از نویسه‌های URL-safe
استفاده کنید، چون مقدار در نشانی اتصال قرار می‌گیرد. فایل `.env` را در مخزن
commit نکنید.

فایل‌های زیر را به ماشین آفلاین منتقل کنید:

- پوشهٔ `deploy` شامل `docker-compose.yml` و فایل `.env` مخصوص مقصد
- فایل `wwtp-offline-images.tar`
- مقدار SHA-256 ثبت‌شده (در کانالی جدا از فایل، در صورت امکان)

## ۲. بارگذاری و اجرا روی ماشین آفلاین

ابتدا hash فایل انتقال‌یافته را با مقدار مبدأ مقایسه کنید، سپس:

```powershell
Get-FileHash .\wwtp-offline-images.tar -Algorithm SHA256 | Format-List
docker load -i .\wwtp-offline-images.tar
docker compose --env-file ..\.env -f ..\docker-compose.yml up -d --no-build
docker compose --env-file ..\.env -f ..\docker-compose.yml ps
```

رابط کاربری در `http://localhost:18080` و health check سرویس API در
`http://localhost:8000/health` در دسترس است. پورت‌ها فقط روی loopback منتشر
شده‌اند؛ برای دسترسی شبکه‌ای از reverse proxy دارای TLS و کنترل دسترسی استفاده
کنید و binding پورت‌ها را آگاهانه تغییر دهید.

## ۳. بررسی و عیب‌یابی

```powershell
docker compose --env-file ..\.env -f ..\docker-compose.yml ps
docker compose --env-file ..\.env -f ..\docker-compose.yml logs --tail 200 api
docker compose --env-file ..\.env -f ..\docker-compose.yml logs --tail 200 db
```

راه‌اندازی API به‌صورت additive جدول‌ها/ستون‌های شناخته‌شده را ایجاد می‌کند و
دادهٔ موجود را پاک نمی‌کند. در این نسخه هنوز Alembic baseline وجود ندارد؛ پیش از
هر ارتقای نسخه از PostgreSQL پشتیبان بگیرید.

## پشتیبان‌گیری PostgreSQL

از پوشهٔ `deploy`:

```powershell
docker compose exec -T db pg_dump -U wwtp -d wwtp -Fc > wwtp-backup.dump
Get-FileHash .\wwtp-backup.dump -Algorithm SHA256 | Format-List
```

فرمان بازیابی عمداً خودکار نشده است، چون می‌تواند دادهٔ مقصد را بازنویسی کند.
بازیابی را ابتدا روی پایگاه‌دادهٔ آزمایشی با `pg_restore` تمرین و سپس با تأیید
مسئول داده اجرا کنید.

## حدود نسخهٔ آفلاین

- فونت Unicode گزارش PDF داخل ایمیج API نصب می‌شود و تولید PDF به اینترنت وابسته نیست.
- قیمت‌های فایل نمونه برای برآورد مقدماتی‌اند و باید با فهرست‌بهای معتبر پروژه جایگزین شوند.
- موتور طراحی فعلی در بخش‌هایی وضعیت `partial`/`experimental` دارد؛ خروجی، طراحی نهایی مهرشده نیست.
- ورود نمونه برای توسعه است و جایگزین مدیریت هویت سازمانی در استقرار عمومی نیست.
