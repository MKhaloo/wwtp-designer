# مدل دامنه

**آینه:** [DOMAIN_MODEL.en.md](DOMAIN_MODEL.en.md)

## موجودیت‌های اصلی

| موجودیت | توضیح |
| --- | --- |
| `User` | کاربر سامانه |
| `Organization` | سازمان مالک پروژه‌ها |
| `Project` | تصفیه‌خانه / طرح |
| `ProjectVersion` | نسخهٔ طرح با `standard_id` |
| `InfluentSpec` | مشخصات فاضلاب ورودی |
| `EffluentLimits` | الزامات خروجی |
| `SiteConditions` | شرایط سایت/محیطی |
| `Flowsheet` | دیاگرام فرایندی نسخه |
| `FlowNode` | واحد روی فلو شیت |
| `FlowEdge` | اتصال جریان |
| `UnitTypeCatalog` | کاتالوگ نوع واحد (پورت، آیکون، پیش‌فرض) |
| `DesignRun` | یک اجرای طراحی |
| `FormulaTrace` | ردپای یک فرمول در اجرا |
| `QuantityItem` | ردیف متره |
| `BoqLine` | ردیف برآورد |
| `PriceBookItem` | ردیف فهرست‌بها |
| `ReportArtifact` | فایل خروجی PDF/Excel |

## روابط کلیدی

`Project` 1—N `ProjectVersion`  
`ProjectVersion` 1—1 `Flowsheet`  
`ProjectVersion` 1—N `DesignRun`  
`DesignRun` 1—N `FormulaTrace`  
`DesignRun` 1—N `QuantityItem` → `BoqLine`
