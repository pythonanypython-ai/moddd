پوشه فایل‌های مرجع موردنیاز کامپایل در GitHub Actions

این مخزن را Private نگه دارید؛ فایل‌های DLL بازی را در مخزن عمومی منتشر نکنید.

دو فایل زیر را از نصب شخصی خودتان کپی کنید:

1) UnityEngine.dll
   از مسیر:
   <پوشه بازی>\mysummercar_Data\Managed\UnityEngine.dll
   مقصد:
   References\UnityEngine.dll

2) MSCLoader.dll
   از مسیر نصب MSCLoader. در نصب‌های متداول، آن را در:
   <پوشه بازی>\mysummercar_Data\Managed\MSCLoader.dll
   بررسی کنید.
   مقصد:
   References\MSCLoader.dll

فقط همین دو فایل مرجع لازم هستند؛ کل پوشه بازی را آپلود نکنید.
