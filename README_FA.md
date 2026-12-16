# MSC Part Expansion — نسخه 0.3.0

این پروژه یک مود MSCLoader برای **My Summer Car** است که هشت قطعه افترمارکت سه‌بعدی را به‌صورت اشیای فیزیکی قابل برداشتن به محیط بازی اضافه می‌کند.

## محتویات

- ۸ مدل سه‌بعدی OBJ با واحد متر
- ۱۲ متریال با نقشه‌های ۱۰۲۴×۱۰۲۴
- نقشه‌های Albedo، Normal، Roughness، Height و Metallic/Smoothness
- بارگذاری Albedo، Normal و Metallic/Smoothness در Unity Standard Shader
- استفاده اختیاری از Height Map در Parallax، در صورت پشتیبانی شیدر
- هموارسازی نرمال رأس‌های تکراری مدل‌ها برای کاهش ظاهر چندوجهی سطوح منحنی
- برخورد فیزیکی و Rigidbody مستقل برای هر قطعه

## قطعات

1. Performance Air Filter
2. Alternator Assembly
3. Oil Cooler
4. Coilover Suspension
5. Stainless Exhaust Header
6. Performance Radiator
7. Performance Battery
8. Ventilated Brake Assembly

## کنترل‌ها

- `F6`: ظاهر کردن قطعه بعدی
- `F7`: ظاهر کردن هر ۸ قطعه در یک ردیف‌بندی

## ساخت DLL در ویندوز

ساخت DLL به اسمبلی‌های نصب‌شده روی سیستم بازی نیاز دارد؛ این پروژه UnityEngine.dll یا MSCLoader.dll را داخل بسته توزیع نمی‌کند.

1. Visual Studio 2022 یا Visual Studio Build Tools را با workload مربوط به .NET desktop build tools نصب کنید.
2. MSCLoader را نصب کنید. فایل اصلی `MSCLoader.dll` معمولاً در مسیر `mysummercar_Data\Managed` داخل پوشه بازی قرار می‌گیرد؛ پوشه `Mods\References` برای DLLهای مرجع اضافی مودهاست و لزوماً محل فایل اصلی MSCLoader نیست.
3. فایل `Build.bat` را اجرا کنید. در صورت درخواست، مسیر پوشه بازی را بدهید و برای سؤال مربوط به `MSCLoader.dll` معمولاً مسیر `...\My Summer Car\mysummercar_Data\Managed` را وارد کنید.
4. خروجی در `Release/Mods/` و بسته نصب در `MSCPartExpansion_v0.3.0_Install.zip` ساخته می‌شود.
5. بسته نصب را داخل پوشه Mods انتخاب‌شده توسط MSCLoader استخراج کنید.

همچنین می‌توان `Build-Windows.ps1` را مستقیماً اجرا کرد. برای نصب دستی پس از Build، فایل `Install-Mod.ps1` را اجرا کنید.

## وضعیت و محدودیت‌ها

- کد مود برای MSCLoader نوشته شده، اما در این محیط اسمبلی‌های واقعی بازی و کامپایلر C# موجود نیست؛ بنابراین این بسته هنوز DLL کامپایل‌شده یا تست درون‌بازی ندارد.
- این نسخه قطعات را به‌شکل اشیای فیزیکی قابل برداشتن ظاهر می‌کند. هنوز قطعات با پیچ به محل نصب Satsuma متصل نمی‌شوند و عملکرد موتور/ترمز/تعلیق اصلی را تغییر نمی‌دهند.
- برای تبدیل شدن به قطعات واقعاً قابل مونتاژ باید از MscModApi، AssetBundle ساخته‌شده با نسخه مناسب Unity و محل‌های نصب دقیق استخراج‌شده از نسخه نصب‌شده بازی استفاده شود. این موارد بدون نصب/اسمبلی‌های محلی و آزمایش در خود بازی قابل تأیید نیستند.

## فایل‌های مهم

- `Source/MSCPartExpansion.cs`: سورس مود
- `MSCPartExpansion.csproj`: تنظیمات پروژه و ارجاع به اسمبلی‌های محلی بازی
- `Assets/MSCPartExpansion/Parts`: مدل‌های OBJ
- `Assets/MSCPartExpansion/Textures`: نقشه‌های متریال
- `Tools/validate_package.py`: اعتبارسنجی ساختاری مدل‌ها و تکسچرها

## کامپایل با GitHub Actions (بدون نصب Visual Studio روی کامپیوتر)

این پروژه یک workflow در مسیر `.github/workflows/build.yml` دارد که روی Runner ویندوزی GitHub اجرا می‌شود و DLL و ZIP نصب را به‌عنوان Artifact تحویل می‌دهد.

1. یک مخزن **Private** در GitHub بسازید.
2. کل محتویات این پروژه را در ریشه مخزن قرار دهید.
3. دو فایل مرجع شخصی خودتان را طبق راهنمای `References/README_FA.txt` در `References/` قرار دهید. کل پوشه بازی را آپلود نکنید و این DLLها را در مخزن عمومی منتشر نکنید.
4. Commit و Push کنید؛ workflow با هر Push به شاخه `main` یا `master` اجرا می‌شود. همچنین از زبانه Actions می‌توانید `Build MSC Part Expansion` را با `Run workflow` دستی اجرا کنید.
5. پس از موفقیت، در صفحه اجرای workflow بخش Artifacts را باز کنید و `MSCPartExpansion-v0.3.0` را دریافت کنید. داخل آن DLL و ZIP نصب قرار می‌گیرند.

Workflow از MSBuild آماده‌شده در Runner ویندوزی و NuGet package مربوط به .NET Framework reference assemblies استفاده می‌کند. این روش نصب چندین گیگابایتی Visual Studio Build Tools را روی رایانه شما لازم ندارد.

توجه: اضافه‌شدن workflow به معنی تأیید کامپایل یا تست در بازی نیست. نتیجه واقعی پس از اجرای workflow مشخص می‌شود؛ خطاهای احتمالی API یا ناسازگاری نسخه بازی در لاگ همان اجرا نمایش داده خواهند شد.
