# -*- coding: utf-8 -*-
"""
سامانه مدیریت نگهداری و تعمیرات - نسخه تک‌کاربره
نیازمندی: Python 3.8+ و کتابخانه‌های arabic-reshaper، python-bidi و Pillow برای نمایش گرافیکی پیام‌ها
نصب کتابخانه‌ها: py -m pip install arabic-reshaper python-bidi Pillow
اجرا: python net.py
پایگاه داده cmms.db کنار همین فایل ساخته می‌شود.
"""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime, timedelta
import shutil
import os
import csv
import re
import json
import hashlib
import subprocess
import platform
import sys

try:
    import winreg
except ImportError:
    winreg = None
import math
import base64
import html
import tempfile
import webbrowser
from pathlib import Path

def persian_error_message(exc):
    """تبدیل خطاهای فنی به پیام قابل‌فهم و کاملاً فارسی برای کاربر."""
    raw = str(exc or "").strip()
    # خطاهایی که از اعتبارسنجی خود برنامه می‌آیند و متن فارسی دارند، حفظ می‌شوند.
    has_persian = any("\u0600" <= ch <= "\u06ff" for ch in raw)
    has_latin = any(("a" <= ch.lower() <= "z") for ch in raw)
    if raw and has_persian and not has_latin:
        return raw
    if isinstance(exc, PermissionError):
        return "دسترسی لازم برای انجام این عملیات وجود ندارد. مجوز فایل یا پوشه را بررسی کنید."
    if isinstance(exc, FileNotFoundError):
        return "فایل یا مسیر موردنظر پیدا نشد. محل ذخیره یا فایل انتخاب‌شده را بررسی کنید."
    if isinstance(exc, IsADirectoryError):
        return "به‌جای فایل، یک پوشه انتخاب شده است. لطفاً فایل مناسب را انتخاب کنید."
    if isinstance(exc, (ImportError, ModuleNotFoundError)):
        return "کتابخانه موردنیاز نصب نیست. راهنمای نصب برنامه را بررسی کنید."
    if isinstance(exc, sqlite3.IntegrityError):
        return "ثبت اطلاعات انجام نشد؛ احتمالاً کد تکراری است یا اطلاعات وابسته به این رکورد وجود دارد."
    if isinstance(exc, sqlite3.Error):
        return "در ارتباط با پایگاه داده خطایی رخ داد. برنامه را دوباره اجرا و اطلاعات را بررسی کنید."
    if isinstance(exc, ValueError):
        return "یکی از مقدارهای واردشده معتبر نیست. اطلاعات و قالب تاریخ را بررسی کنید."
    if isinstance(exc, OSError):
        return "در خواندن، نوشتن یا دسترسی به فایل خطایی رخ داد. فضای ذخیره‌سازی و دسترسی‌ها را بررسی کنید."
    return "انجام عملیات با خطا روبه‌رو شد. اطلاعات واردشده و دسترسی به فایل را بررسی کنید."

# پشتیبانی از نمایش صحیح متن فارسی و ترکیب فارسی/انگلیسی در Tkinter
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    RTL_SUPPORT = True
except ImportError:
    RTL_SUPPORT = False

# ساخت تصویر واقعی برای متن پیام‌ها (برای جلوگیری از مشکلات تراز و شکل‌دهی متن)
try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    PIL_SUPPORT = True
except ImportError:
    PIL_SUPPORT = False

FIRST_LINE_IMAGE_B64 = "iVBORw0KGgoAAAANSUhEUgAAAmwAAAA6CAYAAAAN3QXmAAAWjklEQVR4nO2dedgdRZWH3wTCGgUBWX7IFrYgA7LIJiI7somIuCAKSkRJVHAGdARRNmVRkEVBRGEGnUGUQUMEeZRFREF2BCQsCiLBoyiyBwNCMn+cam5/N31v913T+XLe5/me7vt1dS3dVdWnTp06NWbOnDkEQRAEQRAE9WXsvM5AEARBEARB0J4Q2IIgCIIgCGpOCGxBEARBEAQ1JwS2IAiCIAiCmhMCWxAEQRAEQc0JgS0IgiAIgqDmhMAWBEEQBEFQc0JgC4IgCIIgqDkhsAVBEARBENScENiCIAiCIAhqTghsQRAEQRAENScEtiAIgiAIgpoTAlsQBEEQBEHNCYEtCIIgCIKg5oTAFgRBEARBUHNCYAt6QtIYSRvO63wMmwW13N0iaVFJp0iaIemoeZ2foDULct2W9MYe7+/p2fWafp1YkOvRoAiBLegaSTsAtwPHzeu8DJPRXm5JCw0g2q8CnwXeAOw5gPiDPtCPui1pC0m79i9Xg0XSYpImSboTuFfSm7qMp6tn16/068Ro7yPnFSGwBV0h6ZvANcDGwGLzODtDo27lljRe0k4tri0qaT9JyzX9fx1JBxSNflNHe4+klTvMx0GSVmkTZIPc+ZaS1ugk/mDw9KNuS1oPuBz4saRd+pi9viNpBUnHAzOA7wAbZZe6iKvjZ9fP9OtE3frI0UQIbAGS1pA0TdLrOrgtLwQsSI2yNuWWtBJwB3CZpBUKgmwEXARsl7vnfcC9wIXAnZI+lbt2MPBzYD2gssAm6QP4B+cXbYS2v+fOxwCbV41/2HTZHkYDPdVtSeNwYW25dP95khbuU976Rnq/ZwOPAF9gZLmfBG7uItrKz25A6deJ2vSRo40Q2BZwJC0F/Bp4B3BtB9Nhf86dL0iNsk7lPhpYG1gCOLTg+h7p+BcASYsAXweyj+hY4AxJb5P0FuAcIHv/j1XJgKT1ge/iQtiawAktgv4ld36Omf2gSvzDpof2MBroqW6b2b+AycBM4J/AB8zs5T7lrWckrSXpv4AHgSmMLONs4MfA5mb2ZBfRlz67AadfJ+rUR44qQmALdgW+DPwLuAC4Kk1rlLGgNso6lXut3PlBeW1G0nRlQtz0dNwVeH1THGPx938yDUHuUjOzKhkws3tpCGkPAoe3CPrX3PmzVeKeR3TbHkYDPddtM/s5sC3wTjO7sS+56gOSzgTuBz5Mo56DC5ffAiaa2T5m9lCXSbR9dkNIv07UqY8cVYTAtgAj6QTgYmAzYCvgIGB74HpJa5bcnv+gD6VRSlpJ0ltzv49JZRgmQy93G36ZO18RuETSYZK+BNwKLAXcZ2ZPpTBvScfN8CnJGen3W4Ft0vk9wEc7yYSZHQd8CNjJzP7RIlhewzbQfkfSPpnwKml1SddLWr3Cfb20h9FAX+q2md1uZlf1IT99QdLSwKdoaI9nA9cDk4AVzewQM/t9j8m0fHZDSj9LK/rIUUzt7AuCzpG0BT7VtaWZza54z0Tgc+nnu4GzgGz64gHg0ZIohtooJa0IXAu8QdIewBbAsenaLDP78qDzkKhTZ3QucCQwPv3eO/3luSh3ntml/cvM7pJ0APCL3PWngd3M7OlOM2Jm/1MSpNmGbSBIOgJfkfpDSf+JGz9PAK6TtLmZ/a3Ffb22h3lCN22/DXWq20g6CNjbzPbqMapN8Dr3G+B84HIze7zX/DXR7tkNI/3oIxcAQsM2n5MMff8P1wpsXPU+M7sfeA/+kf6Amd2JaxO+DuyV7FHakdeYlBnZTpD0+ap5a8HRwERcOPkUPkoFmIV3Ul0haSNJB0qqagRfudyDJtm6fLtNkIdwwSPjlXT8cLr/OkZq6Y42s/x0Rj/JC2xzBpFA0qJl2oS9gfVplPmWpjyMoA/toZv89tQuum37yei9yBde3+p2H8r2Hly42bNk9XEV1k/HLXBN8A6S+j1oaPfshpE+RB/ZEkmrSjpW0i2SnpL0nKSb0ur2gQ0g+00IbPM/6+C+rQB27uRGM5sKrGpml6ffz5vZoXmjV0l7JEPZuW7PnbdslJI2wFc9HdFjw/gP4AfAb4GPmtlpwP7A/mb2m04jk7S4pIuAO4H/Bm6WdHWL1ZZ5BjJ6bPOcy/gmIwWgF4Fn8Ge1rZnl7cXuT8fJkiak80vS8V7aC3+lSPqYpFaj+Lxmq2uBTdK2kgqnbM3sEXyhxVN4HbkCnwY+CzjAzNqmW6U99Is+tYuO235aJHIz8O8Fl/tSt/tUtinpOAb4YMV0W9WNWek4Frevuwi4XdKWnWSopH63e3Z9Sb8C0UfOfc+iks4AHgaOwQc3S+NC7Rb4oODSVouLJC0h6VRJj0u6M01vt0prmZTHgyXtKek1neS1CiGwzf/kP8gdOyQ1s+daXZP0DuAyYPeC+54FXkg/2zXK8/Fl3ksz0ki+JZK2kTRi1aOZvQTsB7zNzJ5J/7vIzH5UJc6m+Mfgtkr7NV3aEbhV0mqt7u2g3J3kp+VzLiPZvuSNu6eY2dJm9v4CbdnP0nFR4LR0fimwE7BBesZdkaavvgW8v0WQnjVsknYGrgIOaRXGzK4F1jCz76XfT5jZYWY2q9U9Tfe3bA99puN2UUA3bf98fOHJcs2aqz7W7X6ULW8LeWBZ4JK68T18BeZMGuXbGLdNLFpdXRR/2/pd8ux6Tr8gP9FHVuMbwGE07AeLeBcu7DanuQRepw4HlsfdJH22Rf6OxM0mLgfOA34CPCbpi5IW7TDPLQmBbT7HzGYAmcHqlhVGP4VIGifpI5Lyo9nMzcPyKnakmo2k2lXIlXLnm1TMzhTc4HtkYmZz+vRB/SDQyi5mFfyD044q5S6ky+dcxk9z5//WKlCa5nsk/dxb0lZm9lczu6ZM+1SBL6TjhKRhaU57Jg1NQ7e2VqcB44BNcxrCucg+Vr1Q9J4kLSzpEkl/SzZvvdBNuxhBl20/X7+K0u26bufouWz4quWsnqxbQRvVsm6Y2ay0AnM8sBq++pcU/kxJn6mQn7b1O0sqHUc8uz6l30z0kdV4b+78BXxG4TjgKNw2NaNoUPAdGgu1MiYlU4R8fncGTgSWbAr72pTWXZK27yDPLQmBbXSQGZYvBLyvXUBJi0j6uKRNmy4di3ck++b+t0TuvKjjzTQ4Y9qMIvIq7Kqd98bA4hXDFiLp9UmF/aikZZsuH4X7iToTXyG5It7Y1geOwEdl7Sgtd5+fcxk35M5XLQmbn/bs1a4wT/597dsiTDa1+EqL62XkNUJt63mGfCeIKWmEXnS97D3tnfvfXnjZxtNYYdtVunTXLoqo3PYL0i2ye6vSppG0pKTJkt5Zkka3wuhtuP1gRtm0aKW6kTSuk/Cp80zre4qkMg1llfpd+ux6SL+Z6COr8Uju/ELgfWZ2rJmdhM8sZCzVlLedaWgXX075mYlr2pp38Gg5SE6si/t0vFLSrq2mX6sQAtvo4Fwgm84qc8lwSgr/qgGp3AXCpPQz79D0h7nzos4971y1ler7NBrTG1U3Al4JWEVSL+r0I3EV9pN5VxPyzZUnAtPN7NNmdoOZPW5mL5jZdDM7LdkytaNKufv5nMu4L3de5p3/HNywHmA3Sf3aBufy3Pl7W4TJ3It060w1bzj9nor3fB04mwJtRCJ7T6/u35g61Cx8/t18KB1/ljSGvaTbTbsoopO2D3A6jfdfpCmqUrfBP9jnkBawNNGvsh2FL5wB2LfkQ9dR3TCzn+If/rtwO7kzS+KvUr+rPrtu0m8m+shqTAY+gw8SJzNyEdbzNMwzbmm6L1sxfjewSRKyf5f+1zxN/Ct8ocWncYF2PN6fnMPI2YRdgSuBx5Om/hhJhyThsBIhsI0CzOyv+OgBYAO13ltyAvAJ/IN5Se7SHsAKeKW+Mvf/02lUuPWZm3yjHF9wPZueOiX9XL1lIUYyCx89TioLWIR8n8qPpZ9nNF1eOx3fJGn5buKnpNwDeM5tSa4qnkg/27bp5LLjq7mwhXWlC07CFzwATFSx37JeBbav5s43Vsl+pHKHtwekn3NpBNJ7moJ33PkPwm64RuFF0nSzfD/WbOeIqb2kC123i6J4KrX9XPincukWTSuXtmlJG9GYQjq9II1+le0FGu14BdprVjqqGyn+x4AdgD/gz+LNbYJXqd+lz66H9JuJPrICZnajmZ2KL76YDXxSvlp0DD6wGJPycHIub6vi7+UGYGszuyddujsd363c/sxJG7yGmZ2ZBNqZZna3mX0Cn1LNHJdnLItrD4/FF42tU7U8IbDNR0jaVAUbdieOp2EjdKZ8i538vePwOflxwM/N7Inc5cnp+EfcwzsAZvYgbngKxZ17flpomTZZvxjv7KraVjycjqdLOlS+pVIpkpaSdCDuW2xJvCzNI6fMtmJh4OyiUa2ksZI2k68O+pOk5rK1LPeAnnMVshWgVYzrz6KhAdmuy/RGYO6h/ZTcv95eECyzLevKRYaZ3QTk/b3t1ipsGqmfhfdxD5jZNU3Xs/e0CPBjM3s+dzkzXL869/8P4u8U4LZu022icrvope0X8L8p3ecLrrVt03JD7G/gH7r7zez6Fmn0pWxpEUlmNN/SeXEndaOJp3EjcWijna5Yv6v2hx2nX0D0kR1gvhXekennMfgezJn2+9NmdmsueOZ4+B5GMi0dF8MF+Hz8LzaFzTSV29DGnRC+A0yZPeCrhOPcmiJp5YJVfl8BtpN0Dd7InsAr/TL4ht2Z5uKN+MbeU/EP0rPAO9P/Af4oaRIu6W9Io/NZC5gh6TK8Qf8OH4W8H5+/b+au3PnPJP0QFxyWwuf6l0/5ehNe166uWPwrgC1T2c4Ejpb06xT30/iHYDF8hLksbsi7Jq7Gzw9CxuEGn5fi04Yv4R+Qp/DOcV/ctmAqPgpcLsWxCSM3MF6dhv1VUbmnpfsfZTDPuQpZ/p5oGwp3VyHpa/gWTFt0mV4RJ+GCzQT8vTeTCWxzdW4dcDi+UmwZ4KRk/zI9F+dYfIT+rlwe1pX0W+CmdN8fGPmeZkv6JF6fNqShSXtZ0uHAGoy0i7pD0hX4+14c79jbpXsNbtMzju7bRTdtf1xKdzG8vq+C1+91U36LfHO1atOvw9vZvnh9Btc03Yf78lsBFyL6VbYlUlxvxl0xQGN6tBVFdeNe/MM/Fu8LF8eNwZfH2/WGeH/1UlPZiyir362e3bg+pZ8n+sgOMbOvSNoFX+m6Ufr3DGBl+cKPhfAV1NmuL4cA+6eyX5vykD2Xjybt43Ry9nr4u1wrxdEsWL6C1+8H8fa6FHBF1RXsAGPmzBmID8ugB5K6+B7g+8Bhmb2MpOeooGrvM7PxivglM/tiUz4Xwhtg3g7qUYoN32cDa5r7ymqLpNfhHe1KZWHb8AD+YeqVx/B8v+ryokW5e6Xlc66CpAvxabhjzOz4CuGXwUfSL6fVa31BboQ+FZhqZu9qunYu8HHgEDP7Vg9pHIJPJWTMoiYOOtswk7lXkUHFdjGAtv8KPo0zYvFEh226jH6W7c/AKmWrmXuoG0ea2cllgUrqdy/PrlL6ubSij+wQSfvii3TGlYXtM8/g9qxnWY87XMSUaD05CR9hTgJuy82XP1jh3hsYOdKpylMUT1WNxRvJ1OYLZvYK/gEum+KaiXvRf6RKRpKdzW64WrwTZuMj+t3xEfCpHd6fZwa+2m17a/JP1kG5i+j4OVfk6XT8XbtAGebOYKcBS6ppmXqPXI53UM8WXMv+14uGDXw6pSj+Zp7CNWP3lQWsyHO4zVvZiLhqup20i362/SeBzzULa1C5br+Cr569tU2Yfpft2xVdz1StGxkPAe/tQFhqWb+77Bc6TT9LK/rIDpC0Az6lOgv/rp5N9w68q943E5/FWM3MPt+rsAahYasd8v3gHqHhv+YFYIKZPZ6MIY/HDSKXxyvO4/hH+pfAZWb2YNLQHYdP7SyJN+pb8A52G3yKYSV82fYTuBr96JTuTsDWuHp6Aq4iftjMXl1FV5DnzfCVOFvjndkEfN7+t7iz1oub7BSqPosl8ZV578CnWJbFp1lm4vY3/8D9UN2Pq+CvM7O/N8WxS8rbVrgQ/DLeGcyiofr/U4rnD+lvupnlt1cpK/d2KW+/Z4DPuSQv6+Gd8PfNzMrCp3vWABY3s2aj2K6RtD9uS3SymR3ZdG1zXNtwvbXY07NiGnvgH85f4VM+q+HTMy/h9e/PwHXA2Wb2kHwl3aH4B2QNfBrj1+n+nfH3sAouiDyDv8fH8eli4e9vOnCimU1Lz+1wYB/8/b5Yku6H8Pe7NF22iy7b/mtSelk7uQ3fgeB6K9lqq6BNr5niuhk4w8x+lez1puDG42un8vejbOBC5e/x/TenJhu1KnEV1Y1laNjTGd7+7sCnuX5TURDM4m9Zv3Nhmp/dOv1KvyCt6CPL8/AavP0uBmxnZvem/08EPpLSWBuf6nwJb1PfSXncC1/FulbK5xLAwcCm+HNfOpfU86kMd+MLJn6QBOu+EQJbDUkf3/PxBtSRqjwI5hWS3oBreVYFdjezK0tu6SaN1wPX43Y0e5pvPxUEA68bw6jfQf+RdDC+sGPHtIhlXuRhkWYtZDfElGgNMbP78NHHFHpTWdeCqiuYgvmXtMrvWvxj9gxuaN/vNNbDDZAn4qP+6/qdxjCZn9tF3fI+6LoxjPodDIy9gNvnobB2EHBjhdXbpcQq0ZqSbAC+WRqw5kg6EfcPtU/ZNExQfySdgG9v9DA+BbAsPqWwHW5fAj512Mu+pF/ENzV/BJ/aWRbXNu9AY5B5hpU7rx0qknbM3HjIt885DziwaGpwmO1C0lbAXWb2gtzr/EW44fadXcY3Dpgm6SYzO7aPWa2S9kDrxjDqdzB0VqOxhdtQkbQf3g8sBFwtaZdepklDYAsGhqSjaPi++ZGkd0dHN9+zCznP5AXcQYEz1Q7ZnfbuRm5jpE+seU5y/3GqpLPwvF2FG3VfLWkby+3vOMx2IXekOw24Ka2SuwB3q7BtyldHCzKS3drFuPuFt0saY2bH9DvfbRh03RhG/Q6Gy0vAWyQtYe6MeZhsS2Pj+YWp5iezJTElGgyEtKx729y/5tClw9SgVuwC/KTFtVuAnfqgMXp7mzRuBvYqclQ5r5C0Pu5LDNzx5+Y0nIX+jZzfqGG2C0mLA9/Dje+3x7dUytxAzEx565RlafiwguG36UHXjWHU72C4TMd3LpkmabWywJIWlzuI7geTga/hGuE9zOyfvUQWiw6CgZFWyX0XV0nv2ORNPpiPSXYZn8cFgHtxweDcfmqKcmksg68euxC4oI5aWrn3+POAyWZ2QVpJ+mXc59yzTWGH1i4kbYGvmvyRmX1c0njcpcGJZvZAl3GunOK8w3yPxaEz6LoxjPodDAdJW+OrwsFXgt+Ia0qNhp++zJHxxPR3lJl9Za7Ius/Da5v7gW4IgS0YKPI928bnp4SCYDQiaZUi32Ytwg6tXSQB6y9mNrs0cPU4lwRmJVvbIKg1ks6hse1VGTcAU8zs7tKQQyYEtiAIgiAIRi2SxgJfAo6g9U4HM3Db0ot68Y03SEJgC4IgCIJg1CNpbWB/3BZyNRrOfM8DzrMO9vWcF4TAFgRBEARBUHNilWgQBEEQBEHNCYEtCIIgCIKg5oTAFgRBEARBUHNCYAuCIAiCIKg5IbAFQRAEQRDUnBDYgiAIgiAIak4IbEEQBEEQBDUnBLYgCIIgCIKaEwJbEARBEARBzQmBLQiCIAiCoOaEwBYEQRAEQVBzQmALgiAIgiCoOf8PB5hZDAjAQ/AAAAAASUVORK5CYII="

def fix_leading_punctuation(value):
    """نقطه یا علامت‌هایی که به‌اشتباه اول جمله می‌آیند را به آخر همان جمله می‌برد."""
    if not isinstance(value, str) or not value:
        return value
    leading = ".,;:!?…۔"
    parts = value.split("\n")
    fixed_parts = []
    for part in parts:
        s = part
        moved = ""
        while s and s[0] in leading:
            moved += s[0]
            s = s[1:].lstrip()
        if moved:
            s = s.rstrip()
            if s and s[-1] in leading:
                pass  # نقطهٔ پایانی از قبل هست
            else:
                s = s + moved[0]
        fixed_parts.append(s)
    return "\n".join(fixed_parts)


def rtl_text(value):
    """Prepare Persian text for correct right-to-left display when libraries exist."""
    if not isinstance(value, str) or not RTL_SUPPORT:
        return fix_leading_punctuation(value) if isinstance(value, str) else value
    try:
        # جاسازی راست‌به‌چپ باعث می‌شود عدد ابتدای جمله در جای درست (قبل از متن) بماند.
        protected = "‫" + value + "‬"
        result = get_display(arabic_reshaper.reshape(protected))
        return fix_leading_punctuation(result)
    except Exception:
        return fix_leading_punctuation(value)

def to_persian_digits(value):
    """تبدیل ارقام لاتین به فارسی برای نمایش راست‌چین و خوانا."""
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def center_window(win, width=None, height=None):
    """قرار دادن پنجره در وسط صفحه مانیتور."""
    win.update_idletasks()
    if width is None or height is None:
        width = width or win.winfo_reqwidth()
        height = height or win.winfo_reqheight()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = max(0, (sw - width) // 2)
    y = max(0, (sh - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")


# پنجره‌های پیام سفارشی؛ از messagebox بومی ویندوز استفاده نمی‌کنیم
# چون ممکن است متنِ از قبل راست‌به‌چپ‌شده را دوباره معکوس کند.
def _custom_message(kind, title="پیام", message="", *args, **kwargs):
    parent = kwargs.pop("parent", None) or tk._default_root
    if parent is None:
        return "no" if kind == "askquestion" else False if kind.startswith("ask") else "ok"

    win = tk.Toplevel(parent)
    win.title(title or "پیام برنامه")
    win.transient(parent)
    win.resizable(False, False)
    win.grab_set()

    outer = ttk.Frame(win, padding=18)
    outer.pack(fill="both", expand=True)
    raw_message = to_persian_digits(str(message))
    message_image = None
    if PIL_SUPPORT:
        try:
            font_paths = [
                r"C:\Windows\Fonts\tahoma.ttf",
                r"C:\Windows\Fonts\arial.ttf",
            ]
            font = None
            for font_path in font_paths:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, 14)
                    break
            if font is None:
                font = ImageFont.load_default()

            image_width = 560
            margin_right = 30
            margin_left = 30
            max_text_width = image_width - margin_left - margin_right
            measure = Image.new("RGB", (image_width, 10), "white")
            measure_draw = ImageDraw.Draw(measure)

            def shape_line_for_pil(line_text):
                """اتصال حروف فارسی و معکوس کردن ترتیب کلمات تا عدد قبل از متن در جای درست بماند."""
                if not line_text:
                    return ""
                words = line_text.split(" ")
                shaped_words = []
                for word in words:
                    if not word:
                        shaped_words.append(word)
                        continue
                    if RTL_SUPPORT:
                        try:
                            shaped_words.append(arabic_reshaper.reshape(word))
                        except Exception:
                            shaped_words.append(word)
                    else:
                        shaped_words.append(word)
                # رسم از چپ به راست: اولین کلمه منطقی جمله در سمت راست دیده می‌شود
                return fix_leading_punctuation(" ".join(reversed(shaped_words)))

            rendered_lines = []
            for paragraph in raw_message.split("\n"):
                if not paragraph:
                    rendered_lines.append("")
                    continue
                words = paragraph.split(" ")
                current = ""
                for word in words:
                    candidate = word if not current else current + " " + word
                    shaped_candidate = shape_line_for_pil(candidate)
                    if current and measure_draw.textlength(shaped_candidate, font=font) > max_text_width:
                        rendered_lines.append(shape_line_for_pil(current))
                        current = word
                    else:
                        current = candidate
                if current:
                    rendered_lines.append(shape_line_for_pil(current))

            line_height = 24
            image_height = max(68, 20 + line_height * len(rendered_lines))
            message_image = Image.new("RGB", (image_width, image_height), "#FFFFFF")
            draw = ImageDraw.Draw(message_image)
            text_block_height = line_height * len(rendered_lines)
            y = max(8, (image_height - text_block_height) // 2)
            for line in rendered_lines:
                if line:
                    # محاسبه محدوده واقعی حروف مانع بریده‌شدن ابتدای متن می‌شود.
                    bbox = draw.textbbox((0, 0), line, font=font)
                    text_width = bbox[2] - bbox[0]
                    # راست‌چین‌کردن متن پیام و نگه داشتن اعداد در جای صحیح
                    x = image_width - margin_right - text_width - bbox[0]
                    draw.text((x, y - bbox[1]), line, font=font, fill="#202020")
                y += line_height
            message_image = ImageTk.PhotoImage(message_image)
            image_label = ttk.Label(outer, image=message_image, anchor="center")
            image_label.image = message_image
            image_label.pack(fill="x", pady=(0, 12))
        except Exception:
            message_image = None

    if message_image is None:
        # مسیر جایگزین در صورت نصب نبودن Pillow یا نبود فونت مناسب
        label = ttk.Label(
            outer, text=rtl_text(raw_message), justify="right", anchor="e",
            wraplength=520, font=("Tahoma", 10)
        )
        label.pack(fill="both", expand=True, pady=(2, 18))

    result = {"value": None}
    buttons = ttk.Frame(outer)
    buttons.pack(fill="x")

    def finish(value):
        result["value"] = value
        try:
            win.grab_release()
        except Exception:
            pass
        win.destroy()

    if kind in ("askyesno", "askokcancel", "askretrycancel", "askquestion"):
        yes_label = "بله" if kind in ("askyesno", "askquestion") else "تأیید"
        no_label = "خیر" if kind in ("askyesno", "askquestion") else "لغو"
        ttk.Button(buttons, text=rtl_text(no_label), command=lambda: finish(False if kind != "askquestion" else "no")).pack(side="right", padx=5)
        ttk.Button(buttons, text=rtl_text(yes_label), command=lambda: finish(True if kind != "askquestion" else "yes")).pack(side="right", padx=5)
    else:
        ttk.Button(buttons, text=rtl_text("تأیید"), command=lambda: finish("ok")).pack(side="right", padx=5)

    win.protocol("WM_DELETE_WINDOW", lambda: finish(False if kind != "askquestion" else "no") if kind.startswith("ask") else finish("ok"))
    win.update_idletasks()
    width = max(360, min(600, win.winfo_reqwidth()))
    height = max(150, win.winfo_reqheight())
    x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
    y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.wait_window()
    return result["value"]

for _message_name in ("showinfo", "showwarning", "showerror", "askyesno",
                      "askokcancel", "askretrycancel", "askquestion"):
    setattr(messagebox, _message_name,
            (lambda name: (lambda title="پیام", message="", *args, **kwargs:
                           _custom_message(name, title, message, *args, **kwargs)))(_message_name))



# -------------------- مجوز دائمی آفلاین ALOMCO --------------------
ALOMCO_PUBLIC_KEY_PEM = b"""-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEA5iid1Vbktf8Mz86ptOxdfsbFRQlU1wDzymer1o/ZhLs=
-----END PUBLIC KEY-----
"""

def get_device_id():
    """همان الگوریتم شناسه دستگاه برای حفظ سازگاری مجوزها."""
    if platform.system() != "Windows" or winreg is None:
        raise OSError("این نسخه مجوز فقط برای ویندوز ۱۰ و ۱۱ طراحی شده است.")

    source = ""
    source_type = "SYSTEM_UUID"
    command = [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "(Get-CimInstance -ClassName Win32_ComputerSystemProduct).UUID"
    ]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        value = (result.stdout or "").strip().upper()
        invalid = {
            "", "UNKNOWN", "NONE",
            "00000000-0000-0000-0000-000000000000",
            "FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF"
        }
        if result.returncode == 0 and value not in invalid:
            source = value
    except Exception:
        source = ""

    if not source:
        source_type = "WINDOWS_MACHINE_GUID"
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
                0, winreg.KEY_READ | getattr(winreg, "KEY_WOW64_64KEY", 0)
            )
            try:
                value, _ = winreg.QueryValueEx(key, "MachineGuid")
                source = str(value).strip().upper()
            finally:
                winreg.CloseKey(key)
        except Exception:
            source = ""

    if not source:
        raise RuntimeError("شناسه معتبر دستگاه از ویندوز دریافت نشد.")

    digest = hashlib.sha256(
        ("ALOMCO-CMMS-DEVICE-V1|" + source_type + "|" + source).encode("utf-8")
    ).hexdigest().upper()
    return "ALM-" + "-".join(digest[i:i + 8] for i in range(0, 32, 8))


def _license_canonical_json(data):
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def verify_license_file(license_path, expected_device_id):
    """فایل مجوز را بدون اینترنت و با کلید عمومی بررسی می‌کند."""
    try:
        from cryptography.hazmat.primitives import serialization
        document = json.loads(Path(license_path).read_text(encoding="utf-8"))
        payload = document["payload"]
        signature = base64.b64decode(document["signature"], validate=True)

        public_key = serialization.load_pem_public_key(ALOMCO_PUBLIC_KEY_PEM)
        public_key.verify(signature, _license_canonical_json(payload))

        return (
            payload.get("product") == "ALOMCO_CMMS"
            and payload.get("license_type") == "permanent"
            and payload.get("license_version") == 1
            and payload.get("device_id") == expected_device_id
        )
    except Exception:
        return False


def ensure_permanent_license():
    """در صورت نبود مجوز معتبر، فقط صفحه فعال‌سازی نمایش داده می‌شود."""
    license_path = APP_DIR / "ALOMCO_LICENSE.almlic"
    try:
        device_id = get_device_id()
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("خطای شناسه دستگاه", persian_error_message(exc))
        root.destroy()
        return False

    if license_path.is_file() and verify_license_file(license_path, device_id):
        return True

    root = tk.Tk()
    root.title("فعال‌سازی نرم‌افزار آسان نت")
    center_window(root, 560, 270)
    root.resizable(False, False)

    ttk.Label(
        root, text="برای استفاده از نرم‌افزار، مجوز دائمی را بارگذاری کنید.",
        font=("Tahoma", 11)
    ).pack(pady=(20, 12))

    ttk.Label(root, text="شناسه این رایانه:", font=("Tahoma", 10, "bold")).pack()
    id_var = tk.StringVar(value=device_id)
    id_entry = ttk.Entry(root, textvariable=id_var, justify="center",
                         font=("Consolas", 10), width=48, state="readonly")
    id_entry.pack(pady=7)

    status_var = tk.StringVar(value="فایل مجوز را از فروشنده دریافت کنید.")
    ttk.Label(root, textvariable=status_var, foreground="#9A6500",
              wraplength=500).pack(pady=8)

    def copy_id():
        root.clipboard_clear()
        root.clipboard_append(device_id)
        status_var.set("شناسه رایانه کپی شد؛ آن را برای فروشنده ارسال کنید.")

    def load_license():
        selected = filedialog.askopenfilename(
            parent=root, title="انتخاب فایل مجوز دائمی",
            filetypes=[("مجوز نرم‌افزار", "*.almlic"), ("همه فایل‌ها", "*.*")]
        )
        if not selected:
            return
        if not verify_license_file(selected, device_id):
            status_var.set("مجوز نامعتبر است یا برای این رایانه صادر نشده است.")
            messagebox.showerror(
                "فعال‌سازی ناموفق",
                "فایل مجوز معتبر نیست یا به رایانه دیگری تعلق دارد.",
                parent=root
            )
            return
        try:
            import shutil
            temp_path = APP_DIR / "ALOMCO_LICENSE.almlic.tmp"
            shutil.copyfile(selected, temp_path)
            os.replace(str(temp_path), str(license_path))
            status_var.set("مجوز با موفقیت فعال شد.")
            messagebox.showinfo(
                "فعال‌سازی موفق",
                "مجوز دائمی این رایانه فعال شد. برنامه اکنون اجرا می‌شود.",
                parent=root
            )
            root.destroy()
        except Exception as exc:
            status_var.set("ذخیره مجوز انجام نشد.")
            messagebox.showerror("خطا", persian_error_message(exc), parent=root)

    buttons = ttk.Frame(root)
    buttons.pack(pady=10)
    ttk.Button(buttons, text="کپی شناسه رایانه", command=copy_id).pack(side="right", padx=6)
    ttk.Button(buttons, text="بارگذاری فایل مجوز", command=load_license).pack(side="right", padx=6)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
    return license_path.is_file() and verify_license_file(license_path, device_id)

# -----------------------------------------------------------------

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "cmms.db"
BACKUP_DIR = APP_DIR / "Backups"
SETTINGS_PATH = APP_DIR / "cmms_settings.json"
BACKUP_RETENTION_DAYS = 30
OVERDUE_ORDER_DAYS = 30


def load_app_settings():
    """خواندن تنظیمات محلی برنامه (مثل غیرفعال‌سازی موقت هشدارها)."""
    defaults = {"overdue_order_alert_snooze_until": ""}
    try:
        if SETTINGS_PATH.is_file():
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                defaults.update({k: data.get(k, defaults[k]) for k in defaults})
    except Exception:
        pass
    return defaults


def save_app_settings(settings):
    """ذخیره تنظیمات محلی برنامه در فایل کنار برنامه."""
    try:
        SETTINGS_PATH.write_text(
            json.dumps(settings, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        return True
    except Exception:
        return False

# تبدیل تاریخ شمسی و میلادی؛ اطلاعات پایگاه داده همچنان به‌صورت استاندارد میلادی
# ذخیره می‌شود تا محاسبات و سازگاری نسخه‌های قبلی بدون خطر باقی بماند.
def gregorian_to_jalali(gy, gm, gd):
    g_days = [0,31,59,90,120,151,181,212,243,273,304,334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365*gy + (gy2+3)//4 - (gy2+99)//100 + (gy2+399)//400 + gd + g_days[gm-1]
    jy = -1595 + 33*(days//12053)
    days %= 12053
    jy += 4*(days//1461)
    days %= 1461
    if days > 365:
        jy += (days-1)//365
        days = (days-1)%365
    if days < 186:
        jm = 1 + days//31; jd = 1 + days%31
    else:
        jm = 7 + (days-186)//30; jd = 1 + (days-186)%30
    return jy, jm, jd

def jalali_to_gregorian(jy, jm, jd):
    jy += 1595
    days = -355668 + 365*jy + (jy//33)*8 + ((jy%33)+3)//4 + jd
    if jm < 7: days += (jm-1)*31
    else: days += 186 + (jm-7)*30
    gy = 400*(days//146097)
    days %= 146097
    if days > 36524:
        gy += 100*((days-1)//36524)
        days = (days-1)%36524
        if days >= 365: days += 1
    gy += 4*(days//1461)
    days %= 1461
    if days > 365:
        gy += (days-1)//365
        days = (days-1)%365
    gd = days+1
    leap = (gy%4==0 and gy%100!=0) or gy%400==0
    month_days = [31,29 if leap else 28,31,30,31,30,31,31,30,31,30,31]
    gm=1
    while gm <= 12 and gd > month_days[gm-1]:
        gd -= month_days[gm-1]; gm += 1
    return gy, gm, gd

def jalali_today():
    return format_jalali(date.today().isoformat())

def format_jalali(value):
    if not value: return value
    value = str(value).strip().replace('/', '-')
    try:
        parts=value.split('-')
        if len(parts)==3 and len(parts[0])==4:
            y,m,d=map(int,parts)
            if y >= 1700:
                jy,jm,jd=gregorian_to_jalali(y,m,d)
                return f"{jy:04d}/{jm:02d}/{jd:02d}"
            return f"{y:04d}/{m:02d}/{d:02d}"
        if len(parts)==2 and len(parts[0])==4:
            y,m=map(int,parts)
            if y >= 1700:
                jy,jm,_=gregorian_to_jalali(y,m,1)
                return f"{jy:04d}/{jm:02d}"
            return f"{y:04d}/{m:02d}"
    except (ValueError, IndexError):
        pass
    return str(value)

def parse_jalali(value, allow_empty=False):
    """اعتبارسنجی و تبدیل ورودی تاریخ شمسی به تاریخ میلادیِ پایگاه داده."""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()

    value = str(value or "").strip()
    # حذف نویسه‌های نامرئی راست‌به‌چپ که گاهی هنگام کپی‌کردن تاریخ وارد می‌شوند.
    for invisible in (chr(8204), chr(8206), chr(8207), chr(8234), chr(8235),
                      chr(8236), chr(8294), chr(8295), chr(8296), chr(8297), chr(65279)):
        value = value.replace(invisible, "")
    value = value.translate(str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"
    ))
    value = value.replace("／", "/").replace("٫", "/").replace(".", "/").replace("-", "/")
    value = re.sub(r"\s+", "", value)

    if not value:
        if allow_empty:
            return ""
        raise ValueError("تاریخ وارد نشده است.")
    parts = value.split("/")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise ValueError("تاریخ باید فقط شامل عدد و به شکل سال/ماه/روز باشد؛ نمونه: ۱۴۰۵/۰۹/۱۸.")
    if len(parts[0]) != 4:
        raise ValueError("سال تاریخ باید چهار رقم باشد؛ نمونه: ۱۴۰۵/۰۹/۱۸.")

    year, month, day = map(int, parts)
    if year == 0:
        raise ValueError("سال تاریخ نمی‌تواند صفر باشد.")
    if year >= 1700:
        # برای سازگاری، تاریخ میلادی استاندارد مانند 2026-12-24 نیز پذیرفته می‌شود.
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            raise ValueError("تاریخ میلادی واردشده معتبر نیست.")

    if year < 1:
        raise ValueError("سال تاریخ معتبر نیست.")
    if not (1 <= month <= 12 and 1 <= day <= (31 if month <= 6 else 30)):
        raise ValueError("ماه یا روز تاریخ شمسی خارج از محدوده معتبر است.")
    try:
        gy, gm, gd = jalali_to_gregorian(year, month, day)
        result = date(gy, gm, gd)
    except (ValueError, OverflowError):
        raise ValueError("تاریخ شمسی واردشده در تقویم وجود ندارد.")
    if gregorian_to_jalali(gy, gm, gd) != (year, month, day):
        raise ValueError("تاریخ شمسی واردشده در تقویم وجود ندارد.")
    return result.isoformat()

def display_backup_filename(name):
    # نام واقعی فایل برای سازگاری دست‌نخورده می‌ماند؛ فقط نام نمایشی فارسی می‌شود.
    name = name.replace("cmms_before_restore_", "نسخه_اضطراری_پیش_از_بازیابی_")
    name = name.replace("cmms_backup_", "پشتیبان_خودکار_")
    name = name.replace("cmms_backup", "نسخه_پشتیبان")
    match=re.search(r'(\d{4}-\d{2}-\d{2})', name)
    if match:
        return name.replace(match.group(1), format_jalali(match.group(1)).replace('/', '-'))
    match=re.search(r'(\d{8})_(\d{6})', name)
    if match:
        stamp=match.group(1)
        if int(stamp[:4]) >= 1700:
            try:
                dt=datetime.strptime(stamp, '%Y%m%d')
                jalali=format_jalali(dt.strftime('%Y-%m-%d')).replace('/', '')
                return name.replace(match.group(1), jalali)
            except ValueError:
                pass
    return name

def parse_jalali_month(value):
    value=(value or '').strip().translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩','01234567890123456789')).replace('-', '/')
    if not value: return ''
    parts=value.split('/')
    if len(parts)!=2: raise ValueError('ماه باید به شکل ۱۴۰۵/۰۹ باشد.')
    jy,jm=map(int,parts)
    if not 1 <= jm <= 12: raise ValueError('ماه نامعتبر است.')
    gy,gm,gd=jalali_to_gregorian(jy,jm,1)
    return date(gy,gm,gd).isoformat()


def jalali_month_end_exclusive(month_start_iso):
    """اولین روز میلادیِ ماه شمسی بعدی (پایان بازه نیمه‌باز)."""
    gy, gm, gd = map(int, str(month_start_iso).split("-"))
    jy, jm, _ = gregorian_to_jalali(gy, gm, gd)
    if jm == 12:
        njy, njm = jy + 1, 1
    else:
        njy, njm = jy, jm + 1
    egy, egm, egd = jalali_to_gregorian(njy, njm, 1)
    return date(egy, egm, egd).isoformat()


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS equipment(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            location TEXT, category TEXT, maker TEXT, model TEXT,
            serial TEXT, install_date TEXT, description TEXT, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS personnel(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            phone TEXT, mobile TEXT, specialty TEXT, notes TEXT
        );
        CREATE TABLE IF NOT EXISTS pm_programs(
            program_code TEXT PRIMARY KEY,
            title TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS pm_plans(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_code TEXT UNIQUE,
            program_code TEXT,
            title TEXT NOT NULL, equipment_code TEXT NOT NULL,
            interval_days INTEGER NOT NULL DEFAULT 30,
            last_date TEXT, next_date TEXT NOT NULL,
            instructions TEXT, assigned_to TEXT,
            FOREIGN KEY(equipment_code) REFERENCES equipment(code) ON UPDATE CASCADE
        );
        CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_no TEXT UNIQUE, order_type TEXT NOT NULL,
            equipment_code TEXT NOT NULL, title TEXT NOT NULL,
            created_date TEXT NOT NULL, due_date TEXT,
            priority TEXT, assigned_to TEXT, description TEXT, failure_cause TEXT,
            requester TEXT, approver TEXT, status TEXT DEFAULT 'باز',
            FOREIGN KEY(equipment_code) REFERENCES equipment(code) ON UPDATE CASCADE
        );
        CREATE TABLE IF NOT EXISTS history(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_no TEXT, order_type TEXT, equipment_code TEXT,
            title TEXT, created_date TEXT, completed_date TEXT,
            assigned_to TEXT, description TEXT, failure_cause TEXT, work_done TEXT,
            requester TEXT, approver TEXT, action_result TEXT,
            downtime_hours REAL DEFAULT 0,
            maintenance_cost REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS personnel_work(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            work_date TEXT NOT NULL, personnel_code TEXT NOT NULL,
            equipment_code TEXT, order_no TEXT, activity TEXT NOT NULL,
            work_hours REAL DEFAULT 0, overtime_hours REAL DEFAULT 0,
            notes TEXT,
            FOREIGN KEY(personnel_code) REFERENCES personnel(code) ON UPDATE CASCADE,
            FOREIGN KEY(equipment_code) REFERENCES equipment(code) ON UPDATE CASCADE
        );
        """)
        # مهاجرت خودکار بانک‌های اطلاعاتی نسخه‌های قبلی

        # مهاجرت ستون تلفن همراه پرسنل
        person_cols = [row[1] for row in c.execute("PRAGMA table_info(personnel)").fetchall()]
        if "mobile" not in person_cols:
            c.execute("ALTER TABLE personnel ADD COLUMN mobile TEXT")

        order_cols = [row[1] for row in c.execute("PRAGMA table_info(orders)").fetchall()]
        if "failure_cause" not in order_cols:
            c.execute("ALTER TABLE orders ADD COLUMN failure_cause TEXT")
        if "requester" not in order_cols:
            c.execute("ALTER TABLE orders ADD COLUMN requester TEXT")
        if "approver" not in order_cols:
            c.execute("ALTER TABLE orders ADD COLUMN approver TEXT")
        order_extra_columns = {
            "pm_plan_code": "TEXT",
            "unit_name": "TEXT", "request_no": "TEXT", "request_description": "TEXT",
            "requester_signature": "TEXT", "unit_manager": "TEXT", "unit_manager_signature": "TEXT",
            "received_date": "TEXT", "received_time": "TEXT", "work_type": "TEXT",
            "team_members": "TEXT", "referral_date": "TEXT",
            "maintenance_supervisor": "TEXT", "maintenance_supervisor_signature": "TEXT"
        }
        for column, sql_type in order_extra_columns.items():
            if column not in order_cols:
                c.execute(f"ALTER TABLE orders ADD COLUMN {column} {sql_type}")
        pm_cols = [row[1] for row in c.execute("PRAGMA table_info(pm_plans)").fetchall()]
        if "plan_code" not in pm_cols:
            c.execute("ALTER TABLE pm_plans ADD COLUMN plan_code TEXT")
        if "program_code" not in pm_cols:
            c.execute("ALTER TABLE pm_plans ADD COLUMN program_code TEXT")
        if "approver" not in pm_cols:
            c.execute("ALTER TABLE pm_plans ADD COLUMN approver TEXT")
        # برای برنامه‌های قدیمی، کد مستقل ایجاد می‌شود و اطلاعات قبلی باقی می‌ماند.
        old_plans = c.execute("SELECT id FROM pm_plans WHERE plan_code IS NULL OR TRIM(plan_code)='' ORDER BY id").fetchall()
        for old_plan in old_plans:
            c.execute("UPDATE pm_plans SET plan_code=? WHERE id=?", (f"PM-{old_plan['id']:04d}", old_plan["id"]))
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_pm_plans_plan_code ON pm_plans(plan_code)")
        # انتقال شرح برنامه‌های قبلی به بانک مشترک؛ برنامه‌های هم‌شرح از یک کد استفاده می‌کنند.
        existing_programs = {
            str(row[0]): str(row[1])
            for row in c.execute("SELECT program_code,title FROM pm_programs").fetchall()
        }
        title_to_program = {title: code for code, title in existing_programs.items()}
        numeric_codes = [int(code) for code in existing_programs if str(code).isdigit()]
        next_program = max(numeric_codes, default=1000) + 1
        legacy_plans = c.execute(
            "SELECT id,plan_code,title,program_code FROM pm_plans ORDER BY id"
        ).fetchall()
        for old_plan in legacy_plans:
            if str(old_plan[3] or "").strip():
                continue
            old_title = str(old_plan[2] or "شرح برنامه پیشگیرانه")
            program_code = title_to_program.get(old_title)
            if not program_code:
                old_code = str(old_plan[1] or "").strip()
                if old_code.isdigit() and old_code not in existing_programs:
                    program_code = old_code
                else:
                    while str(next_program) in existing_programs:
                        next_program += 1
                    program_code = str(next_program)
                    next_program += 1
                c.execute("INSERT OR IGNORE INTO pm_programs(program_code,title) VALUES(?,?)",
                          (program_code, old_title))
                existing_programs[program_code] = old_title
                title_to_program[old_title] = program_code
            c.execute("UPDATE pm_plans SET program_code=? WHERE id=?",
                      (program_code, old_plan[0]))
        c.execute("CREATE INDEX IF NOT EXISTS idx_pm_plans_program_code ON pm_plans(program_code)")
        equipment_extra_columns = {
            "voltage_v": "TEXT", "phase": "TEXT", "frequency_hz": "TEXT", "power_kw": "TEXT",
            "current_a": "TEXT", "rpm": "TEXT", "motor_type": "TEXT", "electrical_protection": "TEXT",
            "control_voltage": "TEXT", "electrical_panel": "TEXT", "electrical_notes": "TEXT",
            "lubricant_type": "TEXT", "lubricant_grade": "TEXT", "lubricant_capacity": "TEXT",
            "lubrication_points": "TEXT", "lubrication_interval": "TEXT", "lubrication_notes": "TEXT",
            "supplier_company": "TEXT", "support_company": "TEXT", "support_contact": "TEXT",
            "support_phone": "TEXT", "support_contract": "TEXT", "support_notes": "TEXT"
        }
        equipment_cols = [row[1] for row in c.execute("PRAGMA table_info(equipment)").fetchall()]
        for column, sql_type in equipment_extra_columns.items():
            if column not in equipment_cols:
                c.execute(f"ALTER TABLE equipment ADD COLUMN {column} {sql_type}")
        history_cols = [row[1] for row in c.execute("PRAGMA table_info(history)").fetchall()]
        if "maintenance_cost" not in history_cols:
            c.execute("ALTER TABLE history ADD COLUMN maintenance_cost REAL DEFAULT 0")
        if "failure_cause" not in history_cols:
            c.execute("ALTER TABLE history ADD COLUMN failure_cause TEXT")
        if "requester" not in history_cols:
            c.execute("ALTER TABLE history ADD COLUMN requester TEXT")
        if "approver" not in history_cols:
            c.execute("ALTER TABLE history ADD COLUMN approver TEXT")
        if "action_result" not in history_cols:
            c.execute("ALTER TABLE history ADD COLUMN action_result TEXT")
        history_extra_columns = {
            "pm_plan_code": "TEXT",
            "unit_name": "TEXT", "request_no": "TEXT", "request_description": "TEXT",
            "requester_signature": "TEXT", "unit_manager": "TEXT", "unit_manager_signature": "TEXT",
            "received_date": "TEXT", "received_time": "TEXT", "work_type": "TEXT",
            "team_members": "TEXT", "referral_date": "TEXT",
            "maintenance_supervisor": "TEXT", "maintenance_supervisor_signature": "TEXT",
            "work_start_date": "TEXT", "work_start_time": "TEXT", "work_end_date": "TEXT",
            "work_responsible": "TEXT", "handover_manager": "TEXT",
            "handover_manager_signature": "TEXT", "handover_receiver": "TEXT",
            "handover_receiver_signature": "TEXT", "handover_unit": "TEXT"
        }
        for column, sql_type in history_extra_columns.items():
            if column not in history_cols:
                c.execute(f"ALTER TABLE history ADD COLUMN {column} {sql_type}")
        c.commit()


JALALI_MONTH_NAMES = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
]
JALALI_WEEKDAY_NAMES = ["ش", "ی", "د", "س", "چ", "پ", "ج"]


def is_jalali_date_field(key):
    return str(key).endswith("_date") or str(key) in {"date_from", "date_to"}


def is_time_field(key):
    """فیلدهای ساعت ورودی در فرم‌ها."""
    key = str(key)
    return key.endswith("_time") or key in {"request_time", "time"}


def format_time(value):
    """نمایش یکنواخت ساعت به صورت HH:MM."""
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    text = text.replace(".", ":").replace("-", ":").replace(" ", "")
    parts = [p for p in text.split(":") if p != ""]
    try:
        if len(parts) >= 2:
            hour, minute = int(parts[0]), int(parts[1])
        elif len(parts) == 1 and len(parts[0]) in (3, 4) and parts[0].isdigit():
            raw = parts[0].zfill(4)
            hour, minute = int(raw[:2]), int(raw[2:])
        else:
            return str(value).strip()
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return str(value).strip()
        return f"{hour:02d}:{minute:02d}"
    except ValueError:
        return str(value).strip()


def parse_time(value, allow_empty=False):
    """اعتبارسنجی و استانداردسازی ساعت به HH:MM."""
    text = str(value or "").strip()
    text = text.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    text = text.replace(".", ":").replace("-", ":").replace(" ", "")
    if not text:
        if allow_empty:
            return ""
        raise ValueError("ساعت وارد نشده است.")
    parts = [p for p in text.split(":") if p != ""]
    try:
        if len(parts) >= 2:
            hour, minute = int(parts[0]), int(parts[1])
        elif len(parts) == 1 and parts[0].isdigit() and len(parts[0]) in (3, 4):
            raw = parts[0].zfill(4)
            hour, minute = int(raw[:2]), int(raw[2:])
        else:
            raise ValueError
    except ValueError:
        raise ValueError("ساعت باید به شکل ۲۴ ساعته باشد؛ نمونه: ۱۴:۳۰")
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("ساعت یا دقیقه خارج از محدوده معتبر است.")
    return f"{hour:02d}:{minute:02d}"


class TimeEntry(ttk.Frame):
    """ورودی ساعت با جدول انتخاب ساعت و دقیقه (مشابه تقویم)."""
    def __init__(self, master, value="", width=8, **kwargs):
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(self, width=width, justify="center", font=("Tahoma", 9))
        self.entry.grid(row=0, column=0, sticky="ew")
        self.button = ttk.Button(self, text="◷", width=3, command=self.open_picker)
        self.button.grid(row=0, column=1, padx=(3, 0))
        if value:
            self.set(value)

    def get(self):
        return self.entry.get().strip()

    def set(self, value):
        self.entry.delete(0, "end")
        if value not in (None, ""):
            self.entry.insert(0, format_time(value))

    def delete(self, first, last=None):
        self.entry.delete(first, last)

    def insert(self, index, value):
        self.entry.insert(index, value)

    def configure(self, cnf=None, **kwargs):
        state = kwargs.pop("state", None)
        result = super().configure(cnf, **kwargs)
        if state is not None and hasattr(self, "entry"):
            self.entry.configure(state=state)
            self.button.configure(state="disabled" if state == "disabled" else "normal")
        return result

    config = configure

    def open_picker(self):
        current = format_time(self.get())
        try:
            if current and ":" in current:
                hour, minute = map(int, current.split(":")[:2])
            else:
                now = datetime.now()
                hour, minute = now.hour, (now.minute // 5) * 5
        except Exception:
            now = datetime.now()
            hour, minute = now.hour, (now.minute // 5) * 5
        minute = max(0, min(55, (minute // 5) * 5))

        popup = tk.Toplevel(self.winfo_toplevel())
        popup.title("انتخاب ساعت")
        popup.transient(self.winfo_toplevel())
        popup.resizable(False, False)
        popup.configure(padx=10, pady=10)

        state = {"hour": hour, "minute": minute}
        title_var = tk.StringVar()

        def refresh_title():
            title_var.set(f"{state['hour']:02d}:{state['minute']:02d}")

        ttk.Label(popup, textvariable=title_var, font=("Tahoma", 14, "bold"),
                  anchor="center").pack(fill="x", pady=(0, 8))

        ttk.Label(popup, text="ساعت", font=("Tahoma", 9, "bold")).pack(anchor="e")
        hour_grid = ttk.Frame(popup)
        hour_grid.pack(pady=(2, 8))

        ttk.Label(popup, text="دقیقه", font=("Tahoma", 9, "bold")).pack(anchor="e")
        minute_grid = ttk.Frame(popup)
        minute_grid.pack(pady=(2, 8))

        style = ttk.Style(popup)
        style.configure("TimeSel.TButton", font=("Tahoma", 9, "bold"))

        def draw_hours():
            for child in hour_grid.winfo_children():
                child.destroy()
            for h in range(24):
                btn = ttk.Button(
                    hour_grid, text=f"{h:02d}", width=3,
                    style="TimeSel.TButton" if h == state["hour"] else "TButton",
                    command=lambda val=h: choose_hour(val)
                )
                btn.grid(row=h // 6, column=h % 6, padx=1, pady=1)

        def draw_minutes():
            for child in minute_grid.winfo_children():
                child.destroy()
            for idx, m in enumerate(range(0, 60, 5)):
                btn = ttk.Button(
                    minute_grid, text=f"{m:02d}", width=3,
                    style="TimeSel.TButton" if m == state["minute"] else "TButton",
                    command=lambda val=m: choose_minute(val)
                )
                btn.grid(row=idx // 6, column=idx % 6, padx=1, pady=1)

        def choose_hour(val):
            state["hour"] = val
            refresh_title()
            draw_hours()

        def choose_minute(val):
            state["minute"] = val
            refresh_title()
            draw_minutes()

        def apply_now():
            now = datetime.now()
            state["hour"] = now.hour
            state["minute"] = (now.minute // 5) * 5
            refresh_title()
            draw_hours()
            draw_minutes()

        def confirm():
            self.set(f"{state['hour']:02d}:{state['minute']:02d}")
            popup.destroy()
            self.entry.focus_set()

        refresh_title()
        draw_hours()
        draw_minutes()

        actions = ttk.Frame(popup)
        actions.pack(fill="x", pady=(6, 0))
        ttk.Button(actions, text="تأیید", command=confirm).pack(side="right", padx=4)
        ttk.Button(actions, text="اکنون", command=apply_now).pack(side="right", padx=4)
        ttk.Button(actions, text="پاک کردن", command=lambda: (self.set(""), popup.destroy())).pack(side="left", padx=4)

        popup.update_idletasks()
        sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
        pw, ph = max(300, popup.winfo_reqwidth()), max(280, popup.winfo_reqheight())
        popup.geometry(f"{pw}x{ph}+{(sw - pw) // 2}+{(sh - ph) // 2}")
        popup.grab_set()
        popup.focus_force()


class JalaliDateEntry(ttk.Frame):
    """ورودی تاریخ شمسی همراه با تقویم انتخاب تاریخ."""
    def __init__(self, master, value="", width=12, **kwargs):
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(self, width=width, justify="center", font=("Tahoma", 9))
        self.entry.grid(row=0, column=0, sticky="ew")
        self.button = ttk.Button(self, text="▦", width=3, command=self.open_calendar)
        self.button.grid(row=0, column=1, padx=(3, 0))
        if value:
            self.set(value)

    def get(self):
        return self.entry.get().strip()

    def set(self, value):
        self.entry.delete(0, "end")
        if value:
            self.entry.insert(0, format_jalali(value))

    def delete(self, first, last=None):
        self.entry.delete(first, last)

    def insert(self, index, value):
        self.entry.insert(index, value)

    def configure(self, cnf=None, **kwargs):
        state = kwargs.pop("state", None)
        result = super().configure(cnf, **kwargs)
        if state is not None and hasattr(self, "entry"):
            self.entry.configure(state=state)
            self.button.configure(state="disabled" if state == "disabled" else "normal")
        return result

    config = configure

    def open_calendar(self):
        current = self.get()
        try:
            if current:
                gdate = date.fromisoformat(parse_jalali(current))
                jy, jm, _ = gregorian_to_jalali(gdate.year, gdate.month, gdate.day)
            else:
                jy, jm, _ = gregorian_to_jalali(date.today().year, date.today().month, date.today().day)
        except Exception:
            jy, jm, _ = gregorian_to_jalali(date.today().year, date.today().month, date.today().day)

        popup = tk.Toplevel(self.winfo_toplevel())
        popup.title("انتخاب تاریخ شمسی")
        popup.transient(self.winfo_toplevel())
        popup.resizable(False, False)
        popup.configure(padx=8, pady=8)
        header = ttk.Frame(popup)
        header.pack(fill="x", pady=(0, 6))
        title_var = tk.StringVar()
        ttk.Button(header, text="◀", width=3, command=lambda: move_month(-1)).pack(side="right")
        ttk.Label(header, textvariable=title_var, font=("Tahoma", 10, "bold"), anchor="center").pack(side="right", expand=True, fill="x", padx=8)
        ttk.Button(header, text="▶", width=3, command=lambda: move_month(1)).pack(side="left")
        grid = ttk.Frame(popup)
        grid.pack()
        today_g = date.today()
        today_jy, today_jm, today_jd = gregorian_to_jalali(today_g.year, today_g.month, today_g.day)
        cal_style = ttk.Style(popup)
        cal_style.configure("Today.TButton", font=("Tahoma", 9, "bold"),
                            background="#cfe4f7", foreground="#123b5d", borderwidth=2)
        cal_style.map("Today.TButton", background=[("active", "#a9d0ef")])

        state = {"year": jy, "month": jm}

        def move_month(delta):
            state["month"] += delta
            if state["month"] < 1:
                state["month"] = 12
                state["year"] -= 1
            elif state["month"] > 12:
                state["month"] = 1
                state["year"] += 1
            draw_calendar()

        def choose(day):
            self.set(f"{state['year']:04d}/{state['month']:02d}/{day:02d}")
            popup.destroy()
            self.entry.focus_set()

        def choose_today():
            self.set(f"{today_jy:04d}/{today_jm:02d}/{today_jd:02d}")
            popup.destroy()
            self.entry.focus_set()

        ttk.Button(popup, text="امروز", command=choose_today).pack(fill="x", pady=(7, 0))

        def draw_calendar():
            for child in grid.winfo_children():
                child.destroy()
            year, month = state["year"], state["month"]
            title_var.set(f"{JALALI_MONTH_NAMES[month - 1]} {year}")
            for col, name in enumerate(JALALI_WEEKDAY_NAMES):
                ttk.Label(grid, text=name, width=4, anchor="center", font=("Tahoma", 9, "bold")).grid(row=0, column=col, padx=1, pady=2)
            gy, gm, gd = jalali_to_gregorian(year, month, 1)
            first_weekday = (date(gy, gm, gd).weekday() + 2) % 7  # شنبه ستون صفر
            days = (date(*jalali_to_gregorian(year + 1, 1, 1)) - date(*jalali_to_gregorian(year, 1, 1))).days if month == 12 else (date(*jalali_to_gregorian(year, month + 1, 1)) - date(gy, gm, gd)).days
            for day in range(1, days + 1):
                idx = first_weekday + day - 1
                is_today = (year == today_jy and month == today_jm and day == today_jd)
                btn = ttk.Button(grid, text=str(day), width=4,
                                 command=lambda d=day: choose(d),
                                 style="Today.TButton" if is_today else "TButton")
                btn.grid(row=1 + idx // 7, column=idx % 7, padx=1, pady=1, sticky="nsew")

        draw_calendar()
        popup.update_idletasks()
        sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
        pw, ph = max(280, popup.winfo_reqwidth()), max(260, popup.winfo_reqheight())
        popup.geometry(f"{pw}x{ph}+{(sw - pw) // 2}+{(sh - ph) // 2}")
        popup.grab_set()
        popup.focus_force()


class LinkedCodeEntry(ttk.Frame):
    """ورودی کد همراه با نام متناظر و دکمه انتخاب از فهرست کدها."""
    def __init__(self, master, lookup_kind, value="", width=11, on_match=None):
        super().__init__(master)
        self.lookup_kind = lookup_kind
        self.on_match = on_match
        self.on_miss = None
        self.picker = None
        self._last_code = None
        self._last_match = None
        self.columnconfigure(0, weight=1)
        self.name_entry = ttk.Entry(self, width=18, justify="right", font=("Tahoma", 9), state="readonly")
        self.name_entry.grid(row=0, column=0, sticky="ew", padx=(30, 4))
        ttk.Label(self, text="نام:", font=("Tahoma", 8)).grid(row=0, column=0, sticky="w", padx=(4, 0))
        self.code_entry = ttk.Entry(self, width=width, justify="center", font=("Tahoma", 9))
        self.code_entry.grid(row=0, column=1, sticky="ew", padx=(2, 2))
        ttk.Label(self, text="کد:", font=("Tahoma", 8)).grid(row=0, column=2, sticky="e", padx=(1, 3))
        self.pick_button = ttk.Button(self, text="کدها", width=5, command=self.open_picker)
        self.pick_button.grid(row=0, column=3, sticky="e", padx=(2, 0))
        self.code_entry.bind("<KeyRelease>", self._on_change)
        self.code_entry.bind("<FocusOut>", self._on_change)
        self.code_entry.bind("<Double-Button-1>", self._on_double_click)
        self.code_entry.bind("<F4>", self._on_f4)
        if value:
            self.set(value)
        else:
            self._show_name("")

    def set_picker(self, callback):
        self.picker = callback

    def open_picker(self):
        if self.picker:
            self.picker()

    def _on_double_click(self, _event=None):
        self.open_picker()
        return "break"

    def _on_f4(self, _event=None):
        self.open_picker()
        return "break"

    def _show_name(self, value):
        self.name_entry.configure(state="normal")
        self.name_entry.delete(0, "end")
        if value:
            self.name_entry.insert(0, str(value))
        self.name_entry.configure(state="readonly")

    def _find(self, code):
        if not code:
            return None
        queries = {
            "equipment": "SELECT code,name FROM equipment WHERE code=?",
            "personnel": "SELECT code,name FROM personnel WHERE code=?",
            "pm_plan": ("SELECT plan_code,title,equipment_code,assigned_to,interval_days,last_date,next_date,instructions "
                        "FROM pm_plans WHERE plan_code=?"),
            "pm_program": "SELECT program_code,title FROM pm_programs WHERE program_code=?",
        }
        query = queries.get(self.lookup_kind)
        if not query:
            return None
        with db() as con:
            row = con.execute(query, (code,)).fetchone()
            return dict(row) if row else None

    def _on_change(self, _event=None):
        self._refresh_lookup()

    def _refresh_lookup(self):
        code = self.code_entry.get().strip()
        if code == self._last_code:
            return
        self._last_code = code
        row = self._find(code)
        self._last_match = row
        if not code:
            self._show_name("")
            if self.on_miss:
                self.on_miss()
        elif row:
            self._show_name(row.get("name") or row.get("title") or "")
            if self.on_match:
                self.on_match(row)
        else:
            self._show_name("کد پیدا نشد")
            if self.on_miss:
                self.on_miss()

    def set_on_match(self, callback):
        self.on_match = callback
        if self._last_match and callback:
            callback(self._last_match)

    def set_on_miss(self, callback):
        self.on_miss = callback

    def get_match(self):
        self._refresh_lookup()
        return self._last_match

    def get(self):
        return self.code_entry.get().strip()

    def set(self, value):
        self.code_entry.delete(0, "end")
        if value:
            self.code_entry.insert(0, str(value))
        self._last_code = None
        self._refresh_lookup()

    def delete(self, first, last=None):
        self.code_entry.delete(first, last)
        self._last_code = None
        self._refresh_lookup()

    def insert(self, index, value):
        self.code_entry.insert(index, value)
        self._last_code = None
        self._refresh_lookup()

    def configure(self, cnf=None, **kwargs):
        state = kwargs.pop("state", None)
        result = super().configure(cnf, **kwargs)
        if state is not None and hasattr(self, "code_entry"):
            self.code_entry.configure(state=state)
        return result

    config = configure


def linked_lookup_kind(field_key):
    return {"equipment_code": "equipment", "personnel_code": "personnel",
            "assigned_to": "personnel", "pm_plan_code": "pm_plan",
            "program_code": "pm_program"}.get(field_key)


class JalaliMonthEntry(ttk.Frame):
    """ورودی ماه شمسی با پنجره انتخاب ماه و سال."""
    def __init__(self, master, value="", width=12):
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.entry = ttk.Entry(self, width=width, justify="center", font=("Tahoma", 9))
        self.entry.grid(row=0, column=0, sticky="ew")
        ttk.Button(self, text="▦", width=3, command=self.open_calendar).grid(row=0, column=1, padx=(3, 0))
        if value:
            self.set(value)

    def get(self):
        return self.entry.get().strip()

    def set(self, value):
        self.entry.delete(0, "end")
        if value:
            self.entry.insert(0, format_jalali(value)[:7])

    def delete(self, first, last=None):
        self.entry.delete(first, last)

    def insert(self, index, value):
        self.entry.insert(index, value)

    def open_calendar(self):
        current = self.get().replace("-", "/")
        try:
            year, month = map(int, current.split("/")) if current else (gregorian_to_jalali(date.today().year, date.today().month, 1)[0:2])
            if not 1 <= month <= 12:
                raise ValueError
        except Exception:
            year, month = gregorian_to_jalali(date.today().year, date.today().month, 1)[0:2]
        popup = tk.Toplevel(self.winfo_toplevel())
        popup.title("انتخاب ماه شمسی")
        popup.transient(self.winfo_toplevel())
        popup.resizable(False, False)
        popup.configure(padx=10, pady=10)
        state = {"year": year}
        title_var = tk.StringVar()
        header = ttk.Frame(popup); header.pack(fill="x", pady=(0, 8))
        ttk.Button(header, text="◀", width=3, command=lambda: change_year(-1)).pack(side="right")
        ttk.Label(header, textvariable=title_var, font=("Tahoma", 10, "bold")).pack(side="right", expand=True)
        ttk.Button(header, text="▶", width=3, command=lambda: change_year(1)).pack(side="left")
        body = ttk.Frame(popup); body.pack()

        def change_year(delta):
            state["year"] += delta
            draw()

        def choose(month_no):
            self.set(f"{state['year']:04d}/{month_no:02d}")
            popup.destroy()

        def draw():
            for child in body.winfo_children(): child.destroy()
            title_var.set(str(state["year"]))
            for i, name in enumerate(JALALI_MONTH_NAMES):
                ttk.Button(body, text=name, width=12, command=lambda m=i+1: choose(m)).grid(row=i//3, column=i%3, padx=3, pady=3, sticky="ew")
        draw()
        popup.update_idletasks()
        sw, sh = popup.winfo_screenwidth(), popup.winfo_screenheight()
        pw, ph = max(320, popup.winfo_reqwidth()), max(220, popup.winfo_reqheight())
        popup.geometry(f"{pw}x{ph}+{(sw - pw) // 2}+{(sh - ph) // 2}")
        popup.grab_set()


class CMMSApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("سامانه مدیریت نگهداری و تعمیرات")
        # خطاهای پیش‌بینی‌نشده در رویدادهای گرافیکی نباید برنامه را ببندند.
        self.report_callback_exception = self._show_callback_error
        self.geometry("1250x760")
        self.minsize(1000, 620)
        self.configure(bg="#edf1f5")
        self.style = ttk.Style(self)
        try: self.style.theme_use("clam")
        except Exception: pass
        self.style.configure("Treeview", rowheight=24, font=("Tahoma", 9))
        self.style.configure("Treeview.Heading", font=("Tahoma", 9, "bold"))
        self.style.configure("TButton", font=("Tahoma", 9), padding=(5, 3))
        self.style.configure("TLabel", font=("Tahoma", 9))
        self.style.configure("Header.TLabel", font=("Tahoma", 16, "bold"), foreground="#17324d")
        self.style.configure("TLabelframe.Label", font=("Tahoma", 10, "bold"))
        self.app_settings = load_app_settings()
        self.build_ui()
        self.refresh_all()
        # هشدار یک‌باره هنگام شروع برنامه (فقط در صورت وجود مورد سررسیدشده)
        self.after(1200, self.notify_startup_alerts)
        # پشتیبان‌گیری خودکار هنگام اجرای برنامه (حداکثر یک بار در روز)
        self.after(1000, self.auto_backup)

    def _show_callback_error(self, exc_type, exc_value, exc_traceback):
        """نمایش خطای رویدادهای رابط کاربری بدون بستن برنامه یا فرم فعال."""
        try:
            parent=self
            try:
                focused=self.focus_get()
                if focused is not None:
                    parent=focused.winfo_toplevel()
            except Exception:
                pass
            messagebox.showerror(
                "خطای عملیات",
                persian_error_message(exc_value),
                parent=parent
            )
        except Exception:
            # اگر نمایش پیام هم ممکن نبود، رفتار پیش‌فرض Tkinter حفظ شود.
            try:
                tk.Tk.report_callback_exception(self, exc_type, exc_value, exc_traceback)
            except Exception:
                pass

    def build_ui(self):
        top = tk.Frame(self, bg="#17324d", height=64)
        self.header_bar = top
        top.pack(fill="x")
        # نمایش تاریخ جلالی و ساعت زنده در گوشه بالای سمت چپ صفحه اصلی
        self.header_clock_frame = tk.Frame(top, bg="#17324d")
        self.header_clock_frame.pack(side="left", padx=(14, 8), pady=4)
        self.header_time_label = tk.Label(
            self.header_clock_frame, text="", bg="#17324d", fg="white",
            font=("Tahoma", 12, "bold"), anchor="w", justify="left"
        )
        self.header_time_label.pack(anchor="w")
        self.header_date_label = tk.Label(
            self.header_clock_frame, text="", bg="#17324d", fg="#dce8f2",
            font=("Tahoma", 9), anchor="w", justify="left"
        )
        self.header_date_label.pack(anchor="w")
        self.update_header_clock()

        self.header_title = tk.Label(top, text="سیستم مدیریت نگهداری و تعمیرات",
                                     bg="#17324d", fg="white", font=("Tahoma", 15, "bold"))
        self.header_title.pack(side="right", padx=22)
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)
        self.pages = {}
        self.pages_main = {}  # فریم اصلی هر سربرگ (قبل از جایگزینی زیرصفحه)
        for key, title in [
            ("dash","داشبورد"), ("reports","گزارشات"), ("equipment","شناسنامه تجهیزات"),
            ("plans","برنامه پیشگیرانه"),
            ("orders","دستورکارها"), ("history","سوابق تعمیرات"),
            ("personnel_group","پرسنل"), ("settings","تنظیمات"), ("help","راهنما")
        ]:
            frame = ttk.Frame(self.tabs, padding=10)
            self.tabs.add(frame, text=title)
            self.pages[key] = frame
            self.pages_main[key] = frame

        # زیر گروه «برنامه پیشگیرانه»: ثبت برنامه + شرح برنامه (سیستم)
        self.plans_tabs = ttk.Notebook(self.pages["plans"])
        self.plans_tabs.pack(fill="both", expand=True)
        plans_page = ttk.Frame(self.plans_tabs, padding=10)
        programs_page = ttk.Frame(self.plans_tabs, padding=10)
        self.plans_tabs.add(plans_page, text="برنامه‌های پیشگیرانه")
        self.plans_tabs.add(programs_page, text="شرح برنامه پیشگیرانه")
        self.pages["plans"] = plans_page
        self.pages["programs"] = programs_page
        self.pages["system"] = programs_page  # سازگاری با ارجاع‌های قبلی
        self.system_tabs = self.plans_tabs

        # زیرگروه‌های عملیاتی پرسنل در جای قبلی خود باقی می‌مانند.
        self.personnel_tabs = ttk.Notebook(self.pages["personnel_group"])
        self.personnel_tabs.pack(fill="both", expand=True)
        personnel_page = ttk.Frame(self.personnel_tabs, padding=10)
        worklog_page = ttk.Frame(self.personnel_tabs, padding=10)
        self.personnel_tabs.add(personnel_page, text="فهرست پرسنل")
        self.personnel_tabs.add(worklog_page, text="ثبت کارکرد پرسنل")
        self.pages["personnel"] = personnel_page
        self.pages["worklog"] = worklog_page

        # گزارش دستورکارهای یک تجهیز در بخش شناسنامه تجهیزات قرار می‌گیرد؛
        # چون این صفحه فعلاً ابزار چاپ مستقل ندارد، زیرگروه گزارشات نیست.
        self.equipment_tabs = ttk.Notebook(self.pages["equipment"])
        self.equipment_tabs.pack(fill="both", expand=True)
        equipment_list_page = ttk.Frame(self.equipment_tabs, padding=10)
        equipment_orders_page = ttk.Frame(self.equipment_tabs, padding=10)
        self.equipment_tabs.add(equipment_list_page, text="فهرست تجهیزات")
        self.equipment_tabs.add(equipment_orders_page, text="دستورکارهای تجهیزات")
        self.pages["equipment"] = equipment_list_page
        self.pages["equipment_report"] = equipment_orders_page

        self.build_dashboard()
        self.build_reports()
        self.build_equipment()
        self.build_equipment_orders_report(self.pages["equipment_report"])
        self.build_personnel()
        self.build_programs()
        self.build_plans()
        self.build_orders()
        self.build_history()
        self.build_worklog()
        self.build_settings()
        self.build_help()
        self.apply_theme("سبز")
        bottom = tk.Frame(self, bg="#edf1f5")
        bottom.pack(fill="x", padx=12, pady=(0,8))
        tk.Label(bottom, text="اطلاعات به‌صورت محلی در پایگاه داده برنامه ذخیره می‌شود.",
                 bg="#edf1f5", fg="#526575", font=("Tahoma",8)).pack(side="right")

    def update_header_clock(self):
        """به‌روزرسانی زنده ساعت و تاریخ جلالی سربرگ صفحه اصلی."""
        now = datetime.now()
        persian_digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
        weekdays = (
            "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه",
            "جمعه", "شنبه", "یکشنبه"
        )
        date_text = format_jalali(now.strftime("%Y-%m-%d"))
        date_text = f"{weekdays[now.weekday()]}  {date_text}".translate(persian_digits)
        # فرمت ۲۴ ساعته یکنواخت؛ ثانیه برای نمایش زنده سربرگ
        time_text = now.strftime("%H:%M:%S").translate(persian_digits)
        self.header_time_label.configure(text=time_text)
        self.header_date_label.configure(text=date_text)
        self.after(1000, self.update_header_clock)

    def build_help(self):
        """راهنمای فارسی ویژه کاربر نهایی نرم‌افزار."""
        page = self.pages["help"]
        for child in page.winfo_children():
            child.destroy()

        outer = ttk.Frame(page)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(1, weight=1)

        ttk.Label(
            outer, text="راهنمای کار با نرم‌افزار", style="Header.TLabel"
        ).grid(row=0, column=0, columnspan=2, sticky="e", pady=(0, 8))

        side = ttk.Frame(outer)
        side.grid(row=1, column=1, sticky="ns", padx=(10, 0))
        ttk.Label(side, text="فهرست مطالب", font=("Tahoma", 10, "bold")).pack(anchor="e", pady=(0, 6))

        topics = [
            ("intro", "معرفی نرم‌افزار"),
            ("start", "شروع کار گام‌به‌گام"),
            ("license", "فعال‌سازی برنامه"),
            ("dashboard", "داشبورد"),
            ("equipment", "شناسنامه تجهیزات"),
            ("pm", "برنامه پیشگیرانه"),
            ("orders", "دستورکارها"),
            ("history", "سوابق تعمیرات"),
            ("personnel", "پرسنل و کارکرد"),
            ("reports", "گزارش‌ها"),
            ("settings", "تنظیمات و پشتیبان"),
            ("dates", "تاریخ شمسی"),
            ("faq", "پرسش‌های پرتکرار"),
        ]
        topic_list = tk.Listbox(
            side, height=20, width=28, font=("Tahoma", 10),
            exportselection=False, justify="right", activestyle="dotbox"
        )
        topic_list.pack(fill="y", expand=True)
        for _, title in topics:
            topic_list.insert("end", title)

        content_wrap = ttk.Frame(outer, relief="solid", borderwidth=1)
        content_wrap.grid(row=1, column=0, sticky="nsew")
        content_wrap.columnconfigure(0, weight=1)
        content_wrap.rowconfigure(0, weight=1)

        canvas = tk.Canvas(content_wrap, highlightthickness=0, bg="#ffffff")
        scroll = ttk.Scrollbar(content_wrap, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        body_frame = tk.Frame(canvas, bg="#ffffff", padx=18, pady=14)
        body_window = canvas.create_window((0, 0), window=body_frame, anchor="nw")

        def _sync_scroll(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            try:
                canvas.itemconfigure(body_window, width=max(240, canvas.winfo_width() - 4))
            except Exception:
                pass

        body_frame.bind("<Configure>", _sync_scroll)
        canvas.bind("<Configure>", _sync_scroll)

        def _on_mousewheel(event):
            delta = 0
            if getattr(event, "delta", 0):
                delta = -1 if event.delta > 0 else 1
            elif getattr(event, "num", None) == 4:
                delta = -1
            elif getattr(event, "num", None) == 5:
                delta = 1
            if delta:
                canvas.yview_scroll(delta, "units")

        def _bind_wheel(_event=None):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
            canvas.bind_all("<Button-4>", _on_mousewheel)
            canvas.bind_all("<Button-5>", _on_mousewheel)

        def _unbind_wheel(_event=None):
            canvas.unbind_all("<MouseWheel>")
            canvas.unbind_all("<Button-4>")
            canvas.unbind_all("<Button-5>")

        canvas.bind("<Enter>", _bind_wheel)
        canvas.bind("<Leave>", _unbind_wheel)

        # متن‌ها فقط برای کاربر نهایی — بدون مطالب فروشنده
        # kind: title | h | p | b | s | note
        help_pages = {
            "intro": [
                ("title", "معرفی نرم‌افزار"),
                ("p", "این نرم‌افزار برای مدیریت نگهداری و تعمیرات تجهیزات ساخته شده است"),
                ("p", "با استفاده از این برنامه مشخصات دستگاه‌ها را ثبت می‌کنید"),
                ("p", "بازدیدهای دوره‌ای و دستورکارهای تعمیراتی را پیگیری می‌کنید"),
                ("p", "کارکرد پرسنل را ثبت می‌کنید و گزارش تهیه می‌نمایید"),
                ("h", "امکانات اصلی"),
                ("b", "ثبت شناسنامه تجهیزات"),
                ("b", "زمان‌بندی تعمیرات پیشگیرانه"),
                ("b", "صدور و پیگیری دستورکار"),
                ("b", "ثبت کارکرد پرسنل تعمیرات"),
                ("b", "تهیه گزارش و خروجی اکسل"),
                ("h", "سربرگ‌های برنامه"),
                ("p", "داشبورد"),
                ("p", "گزارشات"),
                ("p", "شناسنامه تجهیزات"),
                ("p", "برنامه پیشگیرانه"),
                ("p", "دستورکارها"),
                ("p", "سوابق تعمیرات"),
                ("p", "پرسنل"),
                ("p", "تنظیمات"),
                ("p", "راهنما"),
            ],
            "start": [
                ("title", "شروع کار گام‌به‌گام"),
                ("p", "اگر برای اولین بار با برنامه کار می‌کنید این ترتیب را رعایت کنید"),
                ("s", "از سربرگ پرسنل نام تعمیرکاران را وارد کنید"),
                ("s", "از سربرگ شناسنامه تجهیزات دستگاه‌ها را ثبت کنید"),
                ("s", "در شرح برنامه پیشگیرانه کارهای تکراری را بنویسید"),
                ("s", "در برنامه‌های پیشگیرانه برای هر دستگاه زمان‌بندی بگذارید"),
                ("s", "هنگام نیاز دستورکار بسازید و پس از انجام آن را تکمیل کنید"),
                ("s", "کارکرد روزانه پرسنل را ثبت کنید"),
                ("s", "هر چند وقت یک‌بار از اطلاعات نسخه پشتیبان بگیرید"),
                ("note", "تا وقتی تجهیز و پرسنل تعریف نشده باشند ثبت دستورکار درست انجام نمی‌شود"),
            ],
            "license": [
                ("title", "فعال‌سازی برنامه"),
                ("p", "اگر برنامه مجوز بخواهد صفحه فعال‌سازی نرم‌افزار آسان نت باز می‌شود"),
                ("h", "مراحل کار"),
                ("s", "دکمه کپی شناسه رایانه را بزنید"),
                ("s", "شناسه را به یکی از راه‌های زیر ارسال کنید"),
                ("p", "شماره تماس: ۰۹۹۱۳۶۲۰۴۲۹"),
                ("p", "رایانامه: hshs13491001@gmail.com"),
                ("s", "فایل مجوزی که برایتان فرستاده می‌شود را دریافت کنید"),
                ("s", "بارگذاری فایل مجوز را بزنید و فایل را انتخاب کنید"),
                ("s", "پس از تأیید مجوز برنامه باز می‌شود"),
                ("note", "این مجوز فقط روی همین رایانه کار می‌کند و نباید پاک شود"),
            ],
            "dashboard": [
                ("title", "داشبورد"),
                ("p", "داشبورد وضعیت کلی نگهداری و تعمیرات را در یک نگاه نشان می‌دهد"),
                ("h", "کارت‌های آماری"),
                ("b", "تعداد تجهیزات فعال"),
                ("b", "تعداد دستورکارهای باز"),
                ("b", "تعداد برنامه‌های پیشگیرانه"),
                ("b", "تعداد تعمیرات انجام‌شده"),
                ("h", "هشدارها"),
                ("p", "وقتی موعد برنامه پیشگیرانه برسد هشدار آن در داشبورد دیده می‌شود"),
                ("p", "اگر دستورکاری مدت زیادی باز بماند هشدار جداگانه‌ای نمایش داده می‌شود"),
                ("p", "با کلیک روی هشدار می‌توانید جزئیات را ببینید"),
                ("h", "سایر بخش‌ها"),
                ("b", "فهرست دستورکارهای باز"),
                ("b", "تجهیزات پراشکال"),
                ("b", "علت‌های پرتکرار خرابی"),
                ("b", "نمودار ماهانه تعمیرات و توقف"),
            ],
            "equipment": [
                ("title", "شناسنامه تجهیزات"),
                ("p", "در این بخش مشخصات هر دستگاه ثبت می‌شود"),
                ("h", "فهرست تجهیزات"),
                ("p", "برای هر دستگاه یک کد یکتا و یک نام لازم است"),
                ("p", "محل نصب گروه سازنده مدل و سایر مشخصات را هم می‌توانید وارد کنید"),
                ("h", "امکانات"),
                ("b", "افزودن دستگاه جدید"),
                ("b", "ویرایش اطلاعات دستگاه"),
                ("b", "مشاهده شناسنامه و سوابق"),
                ("b", "حذف دستگاه"),
                ("h", "دستورکارهای تجهیزات"),
                ("p", "یک دستگاه را انتخاب کنید و دستورکارهای همان دستگاه را ببینید"),
                ("note", "کد دستگاه بعداً در دستورکار و برنامه پیشگیرانه استفاده می‌شود"),
            ],
            "pm": [
                ("title", "برنامه پیشگیرانه"),
                ("p", "با این بخش بازدید و سرویس دوره‌ای دستگاه‌ها را برنامه‌ریزی می‌کنید"),
                ("h", "شرح برنامه پیشگیرانه"),
                ("p", "کارهای تکراری را یک‌بار اینجا بنویسید"),
                ("p", "بعد فقط همان مورد را در برنامه انتخاب می‌کنید"),
                ("h", "برنامه‌های پیشگیرانه"),
                ("p", "برای هر دستگاه نوع کار دوره زمانی و مسئول انجام را مشخص کنید"),
                ("p", "تاریخ انجام و موعد بعدی هم در همین بخش ثبت می‌شود"),
                ("h", "ترتیب کار"),
                ("s", "شرح کار را بسازید"),
                ("s", "برنامه را به دستگاه وصل کنید"),
                ("s", "وقتی موعد رسید کار را انجام دهید"),
                ("s", "تاریخ انجام را به‌روز کنید"),
            ],
            "orders": [
                ("title", "دستورکارها"),
                ("p", "دستورکار برگه کار تعمیراتی است"),
                ("p", "تا وقتی باز باشد در این سربرگ می‌ماند و بعد از تکمیل به سوابق می‌رود"),
                ("h", "انواع دستورکار"),
                ("b", "اضطراری برای خرابی و کار فوری"),
                ("b", "پیشگیرانه برای کارهای برنامه‌ای و دوره‌ای"),
                ("h", "چه چیزهایی ثبت می‌شود"),
                ("b", "شماره نوع و عنوان کار"),
                ("b", "دستگاه مربوط"),
                ("b", "تاریخ ثبت و سررسید"),
                ("b", "اولویت و مسئول انجام"),
                ("b", "شرح درخواست"),
                ("h", "کارهای قابل انجام"),
                ("b", "ثبت دستورکار جدید"),
                ("b", "ویرایش دستورکار باز"),
                ("b", "تکمیل کار و ثبت گزارش انجام"),
                ("b", "چاپ فرم دستورکار"),
            ],
            "history": [
                ("title", "سوابق تعمیرات"),
                ("p", "دستورکارهایی که تمام شده‌اند در این بخش نگه داشته می‌شوند"),
                ("h", "کاربرد"),
                ("b", "دیدن تاریخچه تعمیر هر دستگاه"),
                ("b", "بررسی مدت توقف و هزینه"),
                ("b", "پیدا کردن خرابی‌های تکراری"),
                ("p", "در جزئیات هر سابقه علت خرابی و اقدامات انجام‌شده را می‌بینید"),
            ],
            "personnel": [
                ("title", "پرسنل و کارکرد"),
                ("h", "فهرست پرسنل"),
                ("p", "نام کد تلفن تخصص و توضیحات تعمیرکاران را اینجا ثبت کنید"),
                ("h", "ثبت کارکرد"),
                ("p", "برای هر روز مشخص کنید چه کسی روی چه دستگاهی کار کرده است"),
                ("p", "ساعت کار عادی و اضافه‌کاری را هم می‌توانید ثبت کنید"),
                ("h", "پیشنهاد"),
                ("s", "اول پرسنل را ثبت کنید"),
                ("s", "در دستورکار مسئول را انتخاب کنید"),
                ("s", "در پایان روز کارکرد را وارد کنید"),
            ],
            "reports": [
                ("title", "گزارش‌ها"),
                ("h", "گزارش دستورکارها"),
                ("p", "با انتخاب تاریخ می‌توانید گزارش ماهانه را ببینید"),
                ("p", "آمار دستگاه‌ها و فهرست دستورکارها هم قابل مشاهده است"),
                ("p", "در صورت نیاز گزارش را در فایل اکسل ذخیره کنید"),
                ("h", "گزارش کارکرد پرسنل"),
                ("b", "گزارش کارکرد یک نفر در بازه دلخواه"),
                ("b", "گزارش ماهانه همه پرسنل"),
                ("b", "خروجی کامل کارکرد"),
            ],
            "settings": [
                ("title", "تنظیمات و پشتیبان"),
                ("h", "نسخه پشتیبان"),
                ("p", "با پشتیبان‌گیری یک نسخه از اطلاعات ذخیره می‌شود"),
                ("p", "با بازیابی می‌توانید اطلاعات را از روی همان فایل برگردانید"),
                ("note", "بازیابی اطلاعات فعلی را عوض می‌کند. فقط وقتی مطمئن هستید این کار را انجام دهید"),
                ("h", "هشدارها"),
                ("p", "در صورت نیاز می‌توانید هشدار دستورکارهای قدیمی را برای مدتی خاموش کنید"),
                ("p", "هر زمان بخواهید دوباره آن را روشن نمایید"),
                ("h", "ظاهر برنامه"),
                ("p", "رنگ پوسته برنامه را می‌توانید از بین گزینه‌های موجود عوض کنید"),
            ],
            "dates": [
                ("title", "تاریخ شمسی"),
                ("p", "تاریخ‌ها در برنامه به صورت شمسی وارد و نمایش داده می‌شوند"),
                ("h", "نمونه تاریخ"),
                ("p", "نمونه روز: ۱۴۰۵/۰۹/۱۸"),
                ("p", "نمونه ماه: ۱۴۰۵/۰۹"),
                ("p", "بهتر است از دکمه تقویم کنار فیلد تاریخ استفاده کنید"),
                ("p", "کد دستگاه و کد پرسنل باید یکتا و خوانا باشد"),
            ],
            "faq": [
                ("title", "پرسش‌های پرتکرار"),
                ("h", "صفحه فعال‌سازی باز می‌شود"),
                ("p", "شناسه رایانه را کپی کنید و برای فروشنده نرم‌افزار بفرستید"),
                ("p", "بعد فایل مجوزی که دریافت می‌کنید را در همان صفحه بارگذاری کنید"),
                ("h", "نمی‌توانم دستورکار ثبت کنم"),
                ("p", "اول دستگاه را در شناسنامه تجهیزات بسازید"),
                ("p", "اگر لازم است پرسنل مسئول را هم از قبل ثبت کنید"),
                ("h", "هشدار برنامه پیشگیرانه آمده است"),
                ("p", "موعد کار رسیده یا گذشته است"),
                ("p", "کار را انجام دهید و تاریخ برنامه را به‌روز کنید"),
                ("h", "خروجی اکسل خطا می‌دهد"),
                ("p", "برای نصب پیش‌نیاز خروجی اکسل از راهنمایی پشتیبانی فنی بهره بگیرید"),
                ("h", "بعد از بازیابی اطلاعات تغییر کرد"),
                ("p", "بازیابی یعنی جایگزینی اطلاعات فعلی با فایل پشتیبان"),
                ("p", "اگر اشتباه شده از نسخه پشتیبان قبلی استفاده کنید"),
            ],
        }

        key_by_index = [k for k, _ in topics]

        def clear_body():
            for child in body_frame.winfo_children():
                child.destroy()

        def add_line(kind, raw):
            raw = str(raw or "").strip()
            # نقطه نباید اول جمله دیده شود
            while raw and raw[0] in ".,;:!?…۔":
                raw = raw[1:].lstrip()
            while raw and raw[-1] in ".,;:!?…۔":
                raw = raw[:-1].rstrip()
            if not raw:
                tk.Label(body_frame, text=" ", bg="#ffffff").pack(anchor="e", fill="x", pady=2)
                return

            text_value = to_persian_digits(raw)
            if kind == "title":
                font, pady, fg = ("Tahoma", 13, "bold"), (0, 12), "#12324f"
            elif kind == "h":
                font, pady, fg = ("Tahoma", 11, "bold"), (14, 5), "#1f4e78"
            elif kind == "note":
                font, pady, fg = ("Tahoma", 10), (10, 8), "#9a4d00"
                # «نکته» در ابتدای منطقی جمله
                if not text_value.startswith("نکته"):
                    text_value = "نکته: " + text_value
            elif kind == "b":
                font, pady, fg = ("Tahoma", 10), (2, 2), "#222222"
            elif kind == "s":
                font, pady, fg = ("Tahoma", 10), (3, 3), "#222222"
            else:
                font, pady, fg = ("Tahoma", 10), (4, 4), "#222222"

            tk.Label(
                body_frame,
                text=text_value,
                font=font,
                fg=fg,
                bg="#ffffff",
                anchor="e",
                justify="right",
                wraplength=760,
            ).pack(anchor="e", fill="x", pady=pady)

        def show_topic(index=0):
            key = key_by_index[index] if 0 <= index < len(key_by_index) else "intro"
            blocks = help_pages.get(key, [])
            clear_body()
            for kind, raw in blocks:
                add_line(kind, raw)
            body_frame.update_idletasks()
            canvas.yview_moveto(0)
            _sync_scroll()

        def on_select(_event=None):
            sel = topic_list.curselection()
            if sel:
                show_topic(sel[0])

        topic_list.bind("<<ListboxSelect>>", on_select)
        topic_list.selection_set(0)
        page.after(80, lambda: show_topic(0))

    def build_settings(self):

        page = self.pages["settings"]
        backup_box = ttk.LabelFrame(page, text="پشتیبان‌گیری و بازیابی اطلاعات", padding=16)
        backup_box.pack(fill="x", padx=12, pady=12)
        ttk.Label(backup_box, text="برای حفظ اطلاعات، پیش از تغییرات مهم نسخه پشتیبان تهیه کنید.").pack(anchor="e", pady=(0, 10))
        buttons = ttk.Frame(backup_box)
        buttons.pack(anchor="e", fill="x")
        ttk.Button(buttons, text="پشتیبان‌گیری از اطلاعات", command=self.backup).pack(side="right", padx=5)
        ttk.Button(buttons, text="بازیابی از نسخه پشتیبان", command=self.restore_backup).pack(side="right", padx=5)

        alert_box = ttk.LabelFrame(page, text="تنظیمات هشدارها", padding=16)
        alert_box.pack(fill="x", padx=12, pady=12)
        ttk.Label(
            alert_box,
            text="هشدار فقط وقتی نمایش داده می‌شود که مورد سررسیدشده وجود داشته باشد. هشدار دستورکارهای بازِ بیش از یک ماه را می‌توان برای ۳۰ روز غیرفعال کرد."
        ).pack(anchor="e", pady=(0, 8))
        self.overdue_snooze_status = tk.StringVar(value="")
        ttk.Label(alert_box, textvariable=self.overdue_snooze_status, foreground="#526575").pack(anchor="e", pady=(0, 8))
        alert_buttons = ttk.Frame(alert_box)
        alert_buttons.pack(anchor="e", fill="x")
        ttk.Button(
            alert_buttons, text="غیرفعال کردن هشدار دستورکار برای یک ماه",
            command=self.snooze_overdue_order_alert
        ).pack(side="right", padx=5)
        ttk.Button(
            alert_buttons, text="فعال‌سازی مجدد هشدار دستورکار",
            command=self.clear_overdue_order_alert_snooze
        ).pack(side="right", padx=5)
        self.refresh_overdue_snooze_status()

        theme_box = ttk.LabelFrame(page, text="تنظیم رنگ و ظاهر برنامه", padding=16)
        theme_box.pack(fill="x", padx=12, pady=12)
        ttk.Label(theme_box, text="رنگ پوسته برنامه:").pack(side="right", padx=8)
        self.theme_choice = tk.StringVar(value="سبز")
        theme_combo = ttk.Combobox(theme_box, textvariable=self.theme_choice,
                                   values=["سبز", "آبی", "بنفش", "تیره"],
                                   state="readonly", width=16, justify="right")
        theme_combo.pack(side="right", padx=8)
        theme_combo.bind("<<ComboboxSelected>>", lambda event: self.apply_theme(self.theme_choice.get()))
        ttk.Label(theme_box, text="با انتخاب رنگ، ظاهر اصلی برنامه تغییر می‌کند.").pack(side="right", padx=12)

    def apply_theme(self, name):
        palettes = {
            "آبی": {"header":"#17324d", "background":"#edf1f5", "panel":"#ffffff", "accent":"#dce8f2", "foreground":"#17324d"},
            "سبز": {"header":"#09243b", "background":"#f3f6f3", "panel":"#ffffff", "accent":"#dcefe4", "foreground":"#172b25"},
            "بنفش": {"header":"#503b69", "background":"#f2eef6", "panel":"#ffffff", "accent":"#e5dcef", "foreground":"#49345f"},
            "تیره": {"header":"#202a35", "background":"#303b47", "panel":"#3b4855", "accent":"#526273", "foreground":"#f2f5f8"},
        }
        colors = palettes.get(name, palettes["آبی"])
        self.configure(bg=colors["background"])
        self.header_bar.configure(bg=colors["header"])
        self.header_clock_frame.configure(bg=colors["header"])
        self.header_time_label.configure(bg=colors["header"], fg="white")
        self.header_date_label.configure(bg=colors["header"], fg="#dce8f2")
        self.header_title.configure(bg=colors["header"])
        self.style.configure("TFrame", background=colors["background"])
        self.style.configure("TLabel", background=colors["background"], foreground=colors["foreground"])
        self.style.configure("TLabelframe", background=colors["background"])
        self.style.configure("TLabelframe.Label", background=colors["background"], foreground=colors["foreground"], font=("Tahoma", 10, "bold"))
        self.style.configure("TNotebook", background=colors["background"])
        self.style.configure("TNotebook.Tab", padding=(12, 7))
        self.style.map("TNotebook.Tab", background=[("selected", colors["panel"])])
        self.style.configure("TButton", font=("Tahoma", 9), padding=(9, 6),
                             background="#ffffff", foreground=colors["foreground"], borderwidth=1)
        self.style.map("TButton", background=[("active", colors["accent"]), ("pressed", colors["accent"])])
        self.style.configure("TEntry", padding=7, fieldbackground="#ffffff", foreground="#263238")
        self.style.configure("TCombobox", padding=6, fieldbackground="#ffffff", foreground="#263238")
        self.style.configure("Treeview", rowheight=29, font=("Tahoma", 9),
                             background="#ffffff", fieldbackground="#ffffff", foreground="#263238")
        self.style.configure("Treeview.Heading", font=("Tahoma", 9, "bold"),
                             background="#e8f3ec", foreground="#214b38", padding=7)
        self.style.map("Treeview", background=[("selected", "#cfe8d8")],
                       foreground=[("selected", "#173b2a")])
        self.update_idletasks()

    def make_tree(self, parent, columns, headings, widths=None, height=None):
        wrap = ttk.Frame(parent)
        wrap.pack(fill="both", expand=True, pady=7)
        tree_kwargs = {"columns": columns, "show": "headings", "selectmode": "browse"}
        if height is not None:
            tree_kwargs["height"] = height
        tree = ttk.Treeview(wrap, **tree_kwargs)
        for i, (col, head) in enumerate(zip(columns, headings)):
            tree.heading(col, text=head, anchor="center")
            tree.column(col, width=(widths[i] if widths else 120), anchor="center")
        sy = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0,column=0,sticky="nsew")
        sy.grid(row=0,column=1,sticky="ns")
        sx.grid(row=1,column=0,sticky="ew")
        wrap.rowconfigure(0,weight=1); wrap.columnconfigure(0,weight=1)
        return tree

    def actionbar(self, parent, actions):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=4)
        for label, fn in actions:
            ttk.Button(bar, text=label, command=fn).pack(side="right", padx=3)

    def _bind_dashboard_card(self, widget, callback):
        """قابل‌کلیک‌کردن کارت داشبورد و نوشته‌های داخل آن."""
        try:
            widget.configure(cursor="hand2")
        except Exception:
            pass
        widget.bind("<Button-1>", lambda _event, fn=callback: fn(), add="+")

    def _open_dashboard_tab(self, key, refresh_method=None):
        """رفتن مستقیم از داشبورد یا هشدارها به بخش مربوط در سربرگ‌ها."""
        page = self.pages.get(key)
        if page is None:
            return
        main = getattr(self, "pages_main", {}).get(key)

        def select_main_by_title(title):
            for i in range(self.tabs.index("end")):
                if str(self.tabs.tab(i, "text")) == title:
                    self.tabs.select(i)
                    return True
            return False

        try:
            if page.master is self.tabs:
                self.tabs.select(page)
            elif main is not None and main.master is self.tabs:
                self.tabs.select(main)
                # زیر‌صفحه مرتبط را هم فعال کن
                if page.master is getattr(self, "plans_tabs", None):
                    self.plans_tabs.select(page)
                elif page.master is getattr(self, "reports_tabs", None):
                    self.reports_tabs.select(page)
                elif page.master is getattr(self, "personnel_tabs", None):
                    self.personnel_tabs.select(page)
                elif page.master is getattr(self, "equipment_tabs", None):
                    self.equipment_tabs.select(page)
            elif page.master is getattr(self, "plans_tabs", None) or page.master is getattr(self, "system_tabs", None):
                select_main_by_title("برنامه پیشگیرانه")
                self.plans_tabs.select(page)
            elif page.master is getattr(self, "reports_tabs", None):
                select_main_by_title("گزارشات")
                self.reports_tabs.select(page)
            elif page.master is getattr(self, "personnel_tabs", None):
                select_main_by_title("پرسنل")
                self.personnel_tabs.select(page)
            elif page.master is getattr(self, "equipment_tabs", None):
                select_main_by_title("شناسنامه تجهیزات")
                self.equipment_tabs.select(page)
            else:
                # آخرین تلاش: اگر کلید سربرگ اصلی باشد
                if main is not None:
                    self.tabs.select(main)
        except Exception:
            pass
        if refresh_method:
            refresh_method()

    def open_dashboard_equipment(self):
        self._open_dashboard_tab("equipment", self.refresh_equipment)

    def open_dashboard_orders(self):
        self._open_dashboard_tab("orders", self.refresh_orders)

    def open_dashboard_plans(self):
        self._open_dashboard_tab("plans", self.refresh_plans)

    def open_dashboard_history(self):
        self._open_dashboard_tab("history", self.refresh_history)

    def show_dashboard_failures(self):
        """نمایش فهرست کامل تجهیزات بر اساس تعداد خرابی و امکان بازکردن شناسنامه."""
        with db() as c:
            rows = c.execute("""
                SELECT h.equipment_code, COALESCE(e.name,''), COUNT(*) AS failure_count
                FROM history h
                LEFT JOIN equipment e ON e.code=h.equipment_code
                WHERE h.order_type='EM'
                GROUP BY h.equipment_code, e.name
                ORDER BY failure_count DESC, h.equipment_code
            """).fetchall()

        win = tk.Toplevel(self)
        win.title("فهرست تجهیزات بر اساس بیشترین خرابی")
        win.transient(self)
        center_window(win, 650, 470)
        win.minsize(520, 340)
        ttk.Label(win, text="برای مشاهده شناسنامه، یک تجهیز را انتخاب کنید.",
                  font=("Tahoma", 9, "bold")).pack(anchor="e", padx=10, pady=(10, 2))
        tree = self.make_tree(win, ("code", "name", "count"),
                              ("کد تجهیز", "نام دستگاه", "تعداد خرابی"), (130, 330, 120))
        self.fill(tree, rows)

        def open_selected(_event=None):
            selection = tree.selection()
            if not selection:
                return
            code = str(tree.item(selection[0], "values")[0])
            win.destroy()
            self.open_dashboard_equipment()
            for item in self.eq_tree.get_children():
                values = self.eq_tree.item(item, "values")
                if values and str(values[0]) == code:
                    self.eq_tree.selection_set(item)
                    self.eq_tree.focus(item)
                    self.eq_tree.see(item)
                    self.show_equipment_detail()
                    break

        tree.bind("<Double-1>", open_selected)
        bar = ttk.Frame(win)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(bar, text="مشاهده شناسنامه تجهیز", command=open_selected).pack(side="right", padx=4)
        ttk.Button(bar, text="بستن", command=win.destroy).pack(side="right", padx=4)

    def show_dashboard_cause_records(self, cause):
        """نمایش دستورکارها و سوابق مرتبط با علت خرابی انتخاب‌شده."""
        with db() as c:
            orders = c.execute("""
                SELECT 'دستورکار باز', o.order_no, o.equipment_code, COALESCE(e.name,''),
                       o.title, o.created_date, o.status
                FROM orders o LEFT JOIN equipment e ON e.code=o.equipment_code
                WHERE o.order_type='EM' AND TRIM(COALESCE(o.failure_cause,''))=?
            """, (cause,)).fetchall()
            history = c.execute("""
                SELECT 'سابقه تعمیرات', h.order_no, h.equipment_code, COALESCE(e.name,''),
                       h.title, h.completed_date, 'تکمیل‌شده'
                FROM history h LEFT JOIN equipment e ON e.code=h.equipment_code
                WHERE h.order_type='EM' AND TRIM(COALESCE(h.failure_cause,''))=?
            """, (cause,)).fetchall()
        rows = list(orders) + list(history)
        rows.sort(key=lambda row: str(row[5] or ""), reverse=True)

        win = tk.Toplevel(self)
        win.title("جزئیات علت خرابی")
        win.transient(self)
        center_window(win, 1050, 480)
        win.minsize(760, 350)
        ttk.Label(win, text=f"علت خرابی: {cause}", font=("Tahoma", 10, "bold")).pack(
            anchor="e", padx=10, pady=(10, 2))
        tree = self.make_tree(win, ("source", "no", "code", "name", "title", "date", "status"),
                              ("بخش", "شماره دستورکار", "کد تجهیز", "نام تجهیز", "شرح کار", "تاریخ", "وضعیت"),
                              (105, 115, 95, 145, 260, 110, 110))
        self.fill(tree, rows)
        ttk.Button(win, text="بستن", command=win.destroy).pack(anchor="e", padx=10, pady=(0, 10))

    def show_dashboard_causes(self):
        """بازکردن فهرست کامل علت‌های پرتکرار خرابی."""
        with db() as c:
            rows = c.execute("""
                SELECT cause, COUNT(*) AS cause_count
                FROM (
                    SELECT TRIM(failure_cause) AS cause FROM orders
                    WHERE order_type='EM' AND failure_cause IS NOT NULL AND TRIM(failure_cause)<>''
                    UNION ALL
                    SELECT TRIM(failure_cause) AS cause FROM history
                    WHERE order_type='EM' AND failure_cause IS NOT NULL AND TRIM(failure_cause)<>''
                )
                GROUP BY cause ORDER BY cause_count DESC, cause
            """).fetchall()

        win = tk.Toplevel(self)
        win.title("فهرست موارد پرتکرار خرابی")
        win.transient(self)
        center_window(win, 610, 450)
        win.minsize(480, 320)
        ttk.Label(win, text="برای مشاهده دستورکارها و سوابق، روی علت خرابی دوبار کلیک کنید.",
                  font=("Tahoma", 9, "bold")).pack(anchor="e", padx=10, pady=(10, 2))
        tree = self.make_tree(win, ("cause", "count"), ("علت خرابی", "تعداد تکرار"), (400, 140))
        self.fill(tree, rows)

        def open_cause(_event=None):
            selection = tree.selection()
            if not selection:
                return
            cause = str(tree.item(selection[0], "values")[0])
            self.show_dashboard_cause_records(cause)

        tree.bind("<Double-1>", open_cause)
        bar = ttk.Frame(win)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(bar, text="نمایش دستورکارها و سوابق", command=open_cause).pack(side="right", padx=4)
        ttk.Button(bar, text="بستن", command=win.destroy).pack(side="right", padx=4)

    def open_dashboard_order_row(self, _event=None):
        """نمایش همان دستورکار انتخاب‌شده در جدول گزارشات."""
        selection = self.dash_tree.selection()
        if not selection:
            return
        values = self.dash_tree.item(selection[0], "values")
        if values:
            self.open_dashboard_report("orders")

    def open_dashboard_failure_row(self, _event=None):
        """نمایش گزارش‌های همان تجهیز انتخاب‌شده در صفحه گزارشات."""
        selection = self.failure_tree.selection()
        if not selection:
            return
        values = self.failure_tree.item(selection[0], "values")
        if values:
            self.open_dashboard_report("equipment", equipment_code=str(values[0]))

    def open_dashboard_cause_row(self, _event=None):
        selection = self.cause_tree.selection()
        if not selection:
            return
        values = self.cause_tree.item(selection[0], "values")
        if values:
            self.open_dashboard_report("orders", failure_cause=str(values[0]))

    def build_dashboard(self):
        p = self.pages["dash"]
        ttk.Label(p, text="نمای کلی وضعیت نگهداری و تعمیرات", style="Header.TLabel").pack(anchor="e", pady=(5,8))
        # ظرف هشدارها؛ فقط وقتی مورد سررسیدشده باشد نمایش داده می‌شود
        self.alert_box = ttk.Frame(p)
        self.pm_alert_var = tk.StringVar(value="")
        self.pm_alert_label = tk.Label(
            self.alert_box, textvariable=self.pm_alert_var, bg="#fff0f0", fg="#b42318",
            font=("Tahoma", 10, "bold"), anchor="e", padx=10, pady=7, cursor="hand2"
        )
        self.pm_alert_label.pack(fill="x", pady=(0, 4))
        self.pm_alert_label.bind("<Button-1>", lambda _event: self.open_dashboard_plans())

        self.order_alert_var = tk.StringVar(value="")
        self.order_alert_label = tk.Label(
            self.alert_box, textvariable=self.order_alert_var, bg="#fff5e6", fg="#9a4d00",
            font=("Tahoma", 10, "bold"), anchor="e", padx=10, pady=7, cursor="hand2"
        )
        self.order_alert_label.pack(fill="x", pady=(0, 4))
        self.order_alert_label.bind("<Button-1>", lambda _event: self.open_dashboard_orders())
        self.order_alert_label.bind("<Button-3>", lambda _event: self.snooze_overdue_order_alert())

        # وضعیت چشمک‌زن هشدارها
        self._alert_blink_job = None
        self._alert_blink_on = False
        self._alert_blink_active = False
        self._alert_blink_labels = []

        self.dash_cards = ttk.Frame(p)
        self.dash_cards.pack(fill="x", pady=5)
        self.card_vars = {}
        card_actions = {
            "equipment": lambda: self.open_dashboard_report("equipment"),
            "open": lambda: self.open_dashboard_report("orders"),
            "pm": lambda: self.open_dashboard_report("orders"),
            "history": lambda: self.open_dashboard_report("orders"),
        }
        for key, label in [("equipment","تعداد تجهیزات"),("open","دستورکار باز"),
                           ("pm","برنامه‌های پیشگیرانه"),("history","تعمیرات ثبت‌شده")]:
            box = tk.Frame(self.dash_cards, bg="white", highlightbackground="#d6e0e8",
                           highlightthickness=1, cursor="hand2")
            box.pack(side="right", expand=True, fill="x", padx=6, ipady=13)
            title_label = tk.Label(box, text=label, bg="white", fg="#526575",
                                   font=("Tahoma",10), cursor="hand2")
            title_label.pack(pady=(8,2))
            var = tk.StringVar(value="0")
            self.card_vars[key] = var
            value_label = tk.Label(box, textvariable=var, bg="white", fg="#17324d",
                                   font=("Tahoma",22,"bold"), cursor="hand2")
            value_label.pack(pady=(0,8))
            for widget in (box, title_label, value_label):
                self._bind_dashboard_card(widget, card_actions[key])

        chart_row = ttk.Frame(p)
        chart_row.pack(fill="x", pady=(12,5))
        self.dashboard_charts = {}
        chart_actions = {"repairs": lambda: self.open_dashboard_report("monthly"),
                         "downtime": lambda: self.open_dashboard_report("monthly")}
        for key, title in [("repairs", "تعداد تعمیرات"), ("downtime", "ساعات توقف")]:
            panel = ttk.LabelFrame(chart_row, text="", padding=5)
            panel.pack(side="right", fill="both", expand=True, padx=4)
            ttk.Button(panel, text=f"{title} - مشاهده سوابق", command=chart_actions[key]).pack(
                fill="x", pady=(0, 4))
            canvas = tk.Canvas(panel, height=190, bg="white", highlightthickness=0, cursor="hand2")
            canvas.pack(fill="both", expand=True)
            canvas.bind("<Double-1>", lambda _event, fn=chart_actions[key]: fn())
            canvas.bind("<Button-1>", lambda _event, fn=chart_actions[key]: fn())
            canvas.bind("<Configure>", lambda event, chart_key=key: self.redraw_one_dashboard_chart(chart_key))
            self.dashboard_charts[key] = {"canvas": canvas, "values": []}

        dash_bottom = ttk.Frame(p)
        dash_bottom.pack(fill="both", expand=True, pady=(8,2))

        failures_panel = ttk.LabelFrame(dash_bottom, text="", padding=5)
        failures_panel.pack(side="right", fill="both", expand=True, padx=(4,2))
        ttk.Button(failures_panel, text="بیشترین خرابی تجهیزات - مشاهده فهرست کامل",
                   command=lambda: self.open_dashboard_report("equipment")).pack(fill="x", pady=(0, 3))
        self.failure_tree = self.make_tree(
            failures_panel, ("code","name","count"),
            ("کد تجهیز","نام دستگاه","تعداد خرابی"), (115,230,100), height=16
        )
        self.failure_tree.bind("<Double-1>", self.open_dashboard_failure_row)

        causes_panel = ttk.LabelFrame(dash_bottom, text="", padding=5)
        causes_panel.pack(side="right", fill="both", expand=True, padx=4)
        ttk.Button(causes_panel, text="موارد پرتکرار خرابی - مشاهده فهرست کامل",
                   command=lambda: self.open_dashboard_report("orders")).pack(fill="x", pady=(0, 3))
        self.cause_tree = self.make_tree(
            causes_panel, ("cause","count"),
            ("علت خرابی","تعداد تکرار"), (260,100), height=16
        )
        self.cause_tree.bind("<Double-1>", self.open_dashboard_cause_row)

        orders_panel = ttk.LabelFrame(dash_bottom, text="", padding=5)
        orders_panel.pack(side="right", fill="both", expand=True, padx=(2,4))
        ttk.Button(orders_panel, text="دستورکارهای باز و سررسیدشده - مشاهده همه",
                   command=lambda: self.open_dashboard_report("orders")).pack(fill="x", pady=(0, 3))
        self.dash_tree = self.make_tree(orders_panel,
            ("no","type","eq","eq_name","title","due","status"),
            ("شماره","نوع","کد تجهیز","نام تجهیز","شرح","سررسید","وضعیت"),
            (95,60,90,130,185,95,75), height=16)
        self.dash_tree.bind("<Double-1>", self.open_dashboard_order_row)

        self.actionbar(p, [("به‌روزرسانی",self.refresh_all),
                           ("ایجاد دستورکارهای پیشگیرانه سررسیدشده",self.generate_pm)])

    def build_reports(self):
        """فقط زیرگروه‌های دارای خروجی قابل چاپ در سربرگ گزارشات قرار می‌گیرند."""
        outer = self.pages["reports"]
        self.reports_tabs = ttk.Notebook(outer)
        self.reports_tabs.pack(fill="both", expand=True)

        management_page = ttk.Frame(self.reports_tabs, padding=10)
        worklog_report_page = ttk.Frame(self.reports_tabs, padding=10)
        self.reports_tabs.add(management_page, text="گزارش دستورکارها")
        self.reports_tabs.add(worklog_report_page, text="گزارش کارکرد پرسنل")
        self.pages["reports_management"] = management_page
        self.pages["worklog_report"] = worklog_report_page

        p = management_page
        ttk.Label(p,text="گزارش دستورکارهای اضطراری و پیشگیرانه",style="Header.TLabel").pack(anchor="e",pady=(4,10))
        bar=ttk.Frame(p); bar.pack(fill="x",pady=5)
        ttk.Label(bar,text="از تاریخ:").pack(side="right",padx=3)
        self.report_from=JalaliDateEntry(bar,width=12); self.report_from.pack(side="right",padx=2)
        ttk.Label(bar,text="تا تاریخ:").pack(side="right",padx=3)
        self.report_to=JalaliDateEntry(bar,width=12); self.report_to.pack(side="right",padx=2)

        ttk.Label(bar,text="تجهیز:").pack(side="right",padx=(8,2))
        self.report_equipment_var = tk.StringVar(value="همه تجهیزات")
        self.report_equipment_combo = ttk.Combobox(
            bar, textvariable=self.report_equipment_var, values=["همه تجهیزات"],
            state="readonly", width=28, justify="right"
        )
        self.report_equipment_combo.pack(side="right",padx=2)
        self.report_equipment_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: self.refresh_management_report()
        )

        ttk.Label(bar,text="حداکثر ردیف (همه تجهیزات):").pack(side="right",padx=(8,2))
        self.eq_report_limit = tk.Spinbox(bar, from_=5, to=500, width=5, font=("Tahoma", 9), justify="center")
        self.eq_report_limit.delete(0, "end"); self.eq_report_limit.insert(0, "20")
        self.eq_report_limit.pack(side="right", padx=2)

        ttk.Label(bar, text="نوع:").pack(side="right", padx=(8,2))
        self.report_type_var = tk.StringVar(value="همه")
        self.report_type_combo = ttk.Combobox(
            bar, textvariable=self.report_type_var,
            values=["همه", "اضطراری", "پیشگیرانه"], state="readonly",
            width=11, justify="right"
        )
        self.report_type_combo.pack(side="right", padx=2)
        ttk.Label(bar, text="وضعیت:").pack(side="right", padx=(8,2))
        self.report_status_var = tk.StringVar(value="همه")
        self.report_status_combo = ttk.Combobox(
            bar, textvariable=self.report_status_var,
            values=["همه", "باز", "تکمیل‌شده"], state="readonly",
            width=11, justify="right"
        )
        self.report_status_combo.pack(side="right", padx=2)
        ttk.Button(bar,text="نمایش گزارش",command=self.refresh_management_report).pack(side="right",padx=5)
        ttk.Button(bar,text="پاک‌کردن تاریخ",command=self.clear_report_dates).pack(side="right",padx=3)

        # کارت‌های خلاصه آمار (مطابق چیدمان صفحه گزارشات)
        cards=ttk.Frame(p); cards.pack(fill="x",pady=7); self.report_cards={}
        for key,label in [("equipment","تعداد تجهیزات"),("open","دستورکار باز"),("repairs","تعمیرات تکمیل‌شده"),("downtime","توقف (ساعت)"),("cost","هزینه تعمیرات"),("hours","ساعت کار پرسنل")]:
            box=ttk.LabelFrame(cards,text=label,padding=7); box.pack(side="right",expand=True,fill="x",padx=3)
            v=tk.StringVar(value="0"); self.report_cards[key]=v
            ttk.Label(box,textvariable=v,font=("Tahoma",11,"bold")).pack()

        # نوار دکمه‌های یکپارچه مطابق تصویر رابط کاربری
        # ترتیب از چپ به راست در تصویر:
        # گزارش تجهیزات | گزارش ماهانه | گزارش کامل | آمار تجهیزات | دستورکارهای اضطراری و پیشگیرانه
        nav_bar = ttk.Frame(p)
        nav_bar.pack(fill="x", pady=(6, 2))
        self._report_nav_buttons = {}

        def _make_nav(text_label, action, key=None):
            btn = ttk.Button(nav_bar, text=text_label, command=action)
            btn.pack(side="left", padx=2, pady=2)
            if key:
                self._report_nav_buttons[key] = btn
            return btn

        _make_nav("گزارش تجهیزات", lambda: self._report_nav_action("equipment"), "equipment")
        _make_nav("گزارش ماهانه", lambda: self._report_nav_action("monthly"), "monthly")
        _make_nav("گزارش کامل", lambda: self._report_nav_action("monthly"))
        _make_nav("آمار تجهیزات", lambda: self._report_nav_action("equipment"), "equipment_view")
        _make_nav("دستورکارهای اضطراری و پیشگیرانه", lambda: self._report_nav_action("orders"), "orders")
        _make_nav("خروجی اکسل گزارش انتخاب‌شده", lambda: self.export_management_report(
            getattr(self, "_active_report_view", "orders")))

        # محتوای گزارش‌ها بدون نوار تب جداگانه (کنترل از دکمه‌های بالا)
        content = ttk.Frame(p)
        content.pack(fill="both", expand=True, pady=5)
        self.report_content = content

        self.report_month_frame = ttk.Frame(content)
        self.report_eq_frame = ttk.Frame(content)
        self.report_orders_frame = ttk.Frame(content)

        self.report_month_tree = self.make_tree(
            self.report_month_frame, ("month", "count", "pm", "em", "down", "cost"),
            ("ماه", "تعداد تعمیرات", "پیشگیرانه", "اضطراری", "توقف ساعت", "هزینه"),
            (130, 130, 90, 90, 130, 150)
        )
        self.report_eq_tree = self.make_tree(
            self.report_eq_frame, ("code", "name", "count", "down", "cost"),
            ("کد تجهیز", "نام دستگاه", "تعداد تعمیرات", "توقف ساعت", "هزینه"),
            (130, 250, 130, 130, 150)
        )
        self.report_orders_tree = self.make_tree(
            self.report_orders_frame,
            ("no", "type", "eq", "eq_name", "title", "created", "due", "priority", "person", "requester", "description", "status"),
            ("شماره دستورکار", "نوع درخواست", "کد تجهیز", "نام تجهیز", "عنوان کار", "تاریخ درخواست",
             "سررسید / تکمیل", "اولویت", "کد پرسنل", "درخواست‌کننده", "شرح درخواست", "وضعیت"),
            (110, 105, 95, 140, 200, 105, 105, 75, 95, 120, 240, 100)
        )

        self._active_report_view = "monthly"
        self._show_report_view("monthly")

        # این صفحه فقط امکانات تهیه خروجی گزارش دارد؛ ثبت و حذف کارکرد در سربرگ پرسنل است.
        self.build_worklog_report(worklog_report_page)
        self.refresh_report_equipment_options()
        self.refresh_management_report()

    def build_worklog_report(self, parent):
        """گزارش کارکرد پرسنل با نمایش روی صفحه و خروجی اکسل."""
        ttk.Label(parent, text="گزارش کارکرد پرسنل", style="Header.TLabel").pack(anchor="e", pady=(4, 8))

        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=4)

        ttk.Label(bar, text="پرسنل:").pack(side="right", padx=(8, 2))
        self.worklog_report_person_var = tk.StringVar(value="همه پرسنل")
        self.worklog_report_person_combo = ttk.Combobox(
            bar, textvariable=self.worklog_report_person_var, values=["همه پرسنل"],
            state="readonly", width=28, justify="right"
        )
        self.worklog_report_person_combo.pack(side="right", padx=2)

        ttk.Label(bar, text="از تاریخ:").pack(side="right", padx=(8, 2))
        self.worklog_report_from = JalaliDateEntry(bar, width=12)
        self.worklog_report_from.pack(side="right", padx=2)
        ttk.Label(bar, text="تا تاریخ:").pack(side="right", padx=(8, 2))
        self.worklog_report_to = JalaliDateEntry(bar, width=12)
        self.worklog_report_to.pack(side="right", padx=2)

        ttk.Button(bar, text="نمایش کارکرد", command=self.refresh_worklog_report_view).pack(side="right", padx=5)
        ttk.Button(bar, text="خروجی اکسل همین گزارش", command=self.export_worklog_report_view).pack(side="right", padx=5)
        ttk.Button(bar, text="گزارش ماهانه پرسنل", command=self.show_work_summary).pack(side="right", padx=5)
        ttk.Button(bar, text="خروجی کامل همه پرسنل", command=self.export_worklog).pack(side="right", padx=5)

        self.worklog_report_tree = self.make_tree(
            parent,
            ("date", "person_code", "person_name", "eq_code", "eq_name", "order", "activity", "hours", "overtime", "total", "notes"),
            ("تاریخ", "کد پرسنل", "نام پرسنل", "کد تجهیز", "نام تجهیز", "شماره دستورکار", "شرح فعالیت", "ساعت عادی", "اضافه‌کاری", "جمع", "توضیحات"),
            (100, 90, 130, 90, 140, 110, 200, 80, 80, 70, 160)
        )
        self.refresh_worklog_report_person_options()
        self.refresh_worklog_report_view(show_message=False)

    def refresh_worklog_report_person_options(self):
        if not hasattr(self, "worklog_report_person_combo"):
            return
        previous = self.worklog_report_person_var.get() if hasattr(self, "worklog_report_person_var") else "همه پرسنل"
        with db() as c:
            rows = c.execute("SELECT code, name FROM personnel ORDER BY code").fetchall()
        self.worklog_report_person_map = {"همه پرسنل": ""}
        values = ["همه پرسنل"]
        for row in rows:
            label = f"{row['code']} — {row['name']}"
            self.worklog_report_person_map[label] = row["code"]
            values.append(label)
        self.worklog_report_person_combo.configure(values=values)
        self.worklog_report_person_var.set(previous if previous in self.worklog_report_person_map else "همه پرسنل")

    def _worklog_report_filters(self, show_message=True):
        """برگرداندن فیلتر تاریخ و پرسنل برای گزارش کارکرد."""
        start_text = self.worklog_report_from.get().strip() if hasattr(self, "worklog_report_from") else ""
        end_text = self.worklog_report_to.get().strip() if hasattr(self, "worklog_report_to") else ""
        try:
            start = parse_jalali(start_text, allow_empty=True)
            end = parse_jalali(end_text, allow_empty=True)
            if start and end and start > end:
                raise ValueError("تاریخ شروع نباید بعد از تاریخ پایان باشد.")
        except ValueError as exc:
            if show_message:
                messagebox.showerror("تاریخ نامعتبر", str(exc))
            return None
        label = self.worklog_report_person_var.get() if hasattr(self, "worklog_report_person_var") else "همه پرسنل"
        person_code = getattr(self, "worklog_report_person_map", {}).get(label, "")
        return start, end, person_code

    def query_worklog_report_rows(self, start, end, person_code):
        where, args = [], []
        if start:
            where.append("w.work_date>=?"); args.append(start)
        if end:
            where.append("w.work_date<=?"); args.append(end)
        if person_code:
            where.append("w.personnel_code=?"); args.append(person_code)
        sql = """
            SELECT w.work_date, w.personnel_code, COALESCE(p.name,''),
                   COALESCE(w.equipment_code,''), COALESCE(e.name,''),
                   COALESCE(w.order_no,''), w.activity, w.work_hours, w.overtime_hours,
                   (COALESCE(w.work_hours,0)+COALESCE(w.overtime_hours,0)),
                   COALESCE(w.notes,'')
            FROM personnel_work w
            LEFT JOIN personnel p ON p.code=w.personnel_code
            LEFT JOIN equipment e ON e.code=w.equipment_code
        """
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY w.work_date DESC, w.personnel_code, w.id DESC"
        with db() as c:
            return c.execute(sql, tuple(args)).fetchall()

    def refresh_worklog_report_view(self, show_message=True):
        """نمایش کارکرد فیلترشده در جدول صفحه گزارش."""
        if not hasattr(self, "worklog_report_tree"):
            return
        self.refresh_worklog_report_person_options()
        filters = self._worklog_report_filters(show_message=show_message)
        if filters is None:
            return
        start, end, person_code = filters
        rows = self.query_worklog_report_rows(start, end, person_code)
        display = []
        for row in rows:
            out = list(row)
            out[0] = format_jalali(out[0]) if out[0] else ""
            display.append(out)
        self.fill(self.worklog_report_tree, display)
        if show_message:
            messagebox.showinfo("نتیجه گزارش", f"تعداد ردیف‌های یافت‌شده: {len(display)}")

    def export_worklog_report_view(self):
        """خروجی اکسل همان چیزی که در جدول گزارش کارکرد دیده می‌شود."""
        filters = self._worklog_report_filters(show_message=True)
        if filters is None:
            return
        start, end, person_code = filters
        rows = self.query_worklog_report_rows(start, end, person_code)
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror("نیاز به نصب کتابخانه", "در خط فرمان ویندوز وارد کنید: py -m pip install openpyxl")
            return
        period = (format_jalali(start).replace("/", "-") if start else "ابتدا") + "_تا_" + (format_jalali(end).replace("/", "-") if end else "امروز")
        suffix = f"_پرسنل_{person_code}" if person_code else "_همه"
        name = f"گزارش_کارکرد{suffix}_{period}.xlsx"
        target = filedialog.asksaveasfilename(
            parent=self, title="ذخیره گزارش کارکرد", initialfile=name,
            defaultextension=".xlsx", filetypes=[("فایل اکسل", "*.xlsx")]
        )
        if not target:
            return
        wb = Workbook()
        ws = wb.active
        ws.title = "کارکرد پرسنل"
        ws.sheet_view.rightToLeft = True
        headers = ["تاریخ", "کد پرسنل", "نام پرسنل", "کد تجهیز", "نام تجهیز", "شماره دستورکار",
                   "شرح فعالیت", "ساعت عادی", "اضافه‌کاری", "جمع ساعت", "توضیحات"]
        ws.append(headers)
        for row in rows:
            out = list(row)
            out[0] = format_jalali(out[0]) if out[0] else ""
            ws.append(out)
        total_row = ws.max_row + 1
        if ws.max_row >= 2:
            ws.cell(total_row, 7, "جمع کل")
            ws.cell(total_row, 8, f"=SUM(H2:H{total_row-1})")
            ws.cell(total_row, 9, f"=SUM(I2:I{total_row-1})")
            ws.cell(total_row, 10, f"=SUM(J2:J{total_row-1})")
        fill = PatternFill(fill_type="solid", fgColor="1F4E78")
        font = Font(name="Tahoma", color="FFFFFF", bold=True)
        for cell in ws[1]:
            cell.fill = fill
            cell.font = font
            cell.alignment = Alignment(horizontal="center", wrap_text=True)
        for col in range(1, ws.max_column + 1):
            vals = [len(str(ws.cell(r, col).value or "")) for r in range(1, min(ws.max_row, 80) + 1)]
            ws.column_dimensions[get_column_letter(col)].width = min(max(max(vals or [12]) + 3, 12), 40)
        ws.freeze_panes = "A2"
        try:
            wb.save(target)
            messagebox.showinfo("خروجی اکسل", f"گزارش کارکرد ذخیره شد:\n{target}")
        except Exception as e:
            messagebox.showerror("خطا در ذخیره فایل", persian_error_message(e))

    def build_equipment_orders_report(self, parent):
        """ساخت زیرگروه «تجهیزات» برای مشاهده دستورکارهای یک تجهیز مشخص."""
        ttk.Label(parent, text="گزارش دستورکارهای تجهیز انتخاب‌شده",
                  style="Header.TLabel").pack(anchor="e", pady=(2, 7))
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=4)

        ttk.Label(bar, text="تجهیز:").pack(side="right", padx=(8, 2))
        self.equipment_orders_var = tk.StringVar(value="")
        self.equipment_orders_combo = ttk.Combobox(
            bar, textvariable=self.equipment_orders_var, values=[],
            state="readonly", width=32, justify="right"
        )
        self.equipment_orders_combo.pack(side="right", padx=3)
        self.equipment_orders_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.refresh_equipment_orders_report(show_message=False)
        )

        ttk.Label(bar, text="از تاریخ:").pack(side="right", padx=(8, 2))
        self.equipment_orders_from = JalaliDateEntry(bar, width=12)
        self.equipment_orders_from.pack(side="right", padx=2)
        ttk.Label(bar, text="تا تاریخ:").pack(side="right", padx=(8, 2))
        self.equipment_orders_to = JalaliDateEntry(bar, width=12)
        self.equipment_orders_to.pack(side="right", padx=2)
        ttk.Button(bar, text="نمایش گزارش", command=lambda: self.refresh_equipment_orders_report(show_message=True)).pack(side="right", padx=5)
        ttk.Button(bar, text="پاک‌کردن تاریخ", command=self.clear_equipment_orders_dates).pack(side="right", padx=3)
        ttk.Button(bar, text="خروجی اکسل", command=self.export_equipment_orders_report).pack(side="right", padx=5)

        self.equipment_orders_tree = self.make_tree(
            parent,
            ("no", "type", "title", "created", "due_completed", "priority", "assigned", "status", "description"),
            ("شماره دستورکار", "نوع", "عنوان کار", "تاریخ ثبت", "سررسید / تکمیل", "اولویت", "مسئول انجام", "وضعیت", "شرح درخواست"),
            (115, 95, 190, 105, 115, 80, 120, 95, 260)
        )
        self.refresh_equipment_orders_options()
        self.refresh_equipment_orders_report(show_message=False)

    def refresh_equipment_orders_options(self):
        """بارگذاری فهرست تجهیزات در زیرگروه گزارش تجهیزات."""
        if not hasattr(self, "equipment_orders_combo"):
            return
        previous = self.equipment_orders_var.get()
        with db() as c:
            rows = c.execute("SELECT code, name FROM equipment ORDER BY code").fetchall()
        self.equipment_orders_map = {}
        values = []
        for row in rows:
            label = f"{row['code']} — {row['name']}"
            self.equipment_orders_map[label] = row['code']
            values.append(label)
        self.equipment_orders_combo.configure(values=values)
        if previous in self.equipment_orders_map:
            self.equipment_orders_var.set(previous)
        elif values:
            self.equipment_orders_var.set(values[0])
        else:
            self.equipment_orders_var.set("")

    def clear_equipment_orders_dates(self):
        self.equipment_orders_from.delete(0, "end")
        self.equipment_orders_to.delete(0, "end")
        self.refresh_equipment_orders_report(show_message=False)

    def refresh_equipment_orders_report(self, show_message=False):
        """نمایش دستورکارهای باز و تکمیل‌شده تجهیز انتخاب‌شده در بازه زمانی."""
        if not hasattr(self, "equipment_orders_tree"):
            return
        self.refresh_equipment_orders_options()
        selected = self.equipment_orders_var.get().strip()
        equipment_code = self.equipment_orders_map.get(selected, "")
        if not equipment_code:
            self.fill(self.equipment_orders_tree, [])
            if show_message:
                messagebox.showwarning("انتخاب تجهیز", "ابتدا یک تجهیز را انتخاب کنید.", parent=self)
            return
        try:
            start_text = self.equipment_orders_from.get().strip()
            end_text = self.equipment_orders_to.get().strip()
            start = parse_jalali(start_text, allow_empty=True)
            end = parse_jalali(end_text, allow_empty=True)
            if start and end and start > end:
                raise ValueError("تاریخ شروع نباید بعد از تاریخ پایان باشد.")
        except ValueError as exc:
            if show_message:
                messagebox.showerror("تاریخ نامعتبر", str(exc), parent=self)
            return

        open_where = ["o.equipment_code=?"]
        done_where = ["h.equipment_code=?"]
        open_args = [equipment_code]
        done_args = [equipment_code]
        if start:
            open_where.append("o.created_date>=?")
            done_where.append("h.created_date>=?")
            open_args.append(start)
            done_args.append(start)
        if end:
            open_where.append("o.created_date<=?")
            done_where.append("h.created_date<=?")
            open_args.append(end)
            done_args.append(end)

        with db() as c:
            open_rows = c.execute("""
                SELECT o.order_no, o.order_type, o.title, o.created_date,
                       COALESCE(o.due_date,''), COALESCE(o.priority,''),
                       COALESCE(o.assigned_to,''), COALESCE(o.status,'باز'),
                       COALESCE(NULLIF(o.request_description,''),o.description,'')
                FROM orders o
                WHERE """ + " AND ".join(open_where) + " ORDER BY o.created_date,o.order_no", tuple(open_args)).fetchall()
            completed_rows = c.execute("""
                SELECT h.order_no, h.order_type, h.title, h.created_date,
                       COALESCE(h.completed_date,''), '', COALESCE(h.assigned_to,''),
                       'تکمیل‌شده', COALESCE(NULLIF(h.request_description,''),h.description,'')
                FROM history h
                WHERE """ + " AND ".join(done_where) + " ORDER BY h.created_date,h.order_no", tuple(done_args)).fetchall()

        type_labels = {"PM": "پیشگیرانه", "EM": "اضطراری", "پیشگیرانه": "پیشگیرانه", "اضطراری": "اضطراری"}
        display_rows = []
        for row in list(open_rows) + list(completed_rows):
            values = list(row)
            values[1] = type_labels.get(str(values[1]), str(values[1] or ""))
            values[3] = format_jalali(values[3]) if values[3] else ""
            values[4] = format_jalali(values[4]) if values[4] else ""
            display_rows.append(values)
        display_rows.sort(key=lambda row: (str(row[3] or ""), str(row[0] or "")))
        self.fill(self.equipment_orders_tree, display_rows)

    def export_equipment_orders_report(self):
        """خروجی اکسل دستورکارهای یک تجهیز انتخاب‌شده."""
        label = (self.equipment_orders_var.get() if hasattr(self, "equipment_orders_var") else "") or ""
        equipment_code = getattr(self, "equipment_orders_map", {}).get(label, "")
        if not equipment_code:
            messagebox.showwarning("تجهیز انتخاب نشده", "ابتدا یک تجهیز را از فهرست انتخاب کنید.")
            return
        # اطمینان از نمایش به‌روز قبل از خروجی
        self.refresh_equipment_orders_report(show_message=False)
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror("نیاز به نصب کتابخانه", "در خط فرمان ویندوز وارد کنید: py -m pip install openpyxl")
            return

        start_text = self.equipment_orders_from.get().strip() if hasattr(self, "equipment_orders_from") else ""
        end_text = self.equipment_orders_to.get().strip() if hasattr(self, "equipment_orders_to") else ""
        try:
            start = parse_jalali(start_text, allow_empty=True)
            end = parse_jalali(end_text, allow_empty=True)
        except ValueError as exc:
            messagebox.showerror("تاریخ نامعتبر", str(exc))
            return

        period = (format_jalali(start).replace("/", "-") if start else "ابتدا") + "_تا_" + (format_jalali(end).replace("/", "-") if end else "امروز")
        safe_code = str(equipment_code).replace("/", "-").replace("\\", "-").replace(" ", "_")
        name = f"گزارش_دستورکار_تجهیز_{safe_code}_{period}.xlsx"
        target = filedialog.asksaveasfilename(
            parent=self, title="ذخیره گزارش تجهیز", initialfile=name,
            defaultextension=".xlsx", filetypes=[("فایل اکسل", "*.xlsx")]
        )
        if not target:
            return

        headers = ("شماره دستورکار", "نوع", "عنوان کار", "تاریخ ثبت", "سررسید / تکمیل", "اولویت", "مسئول انجام", "وضعیت", "شرح درخواست")
        rows = []
        for item_id in self.equipment_orders_tree.get_children():
            rows.append(self.equipment_orders_tree.item(item_id, "values"))

        wb = Workbook()
        sh = wb.active
        sh.title = "دستورکارهای تجهیز"
        sh.sheet_view.rightToLeft = True
        sh.append(list(headers))
        for row in rows:
            sh.append(list(row))

        # خلاصه کارکرد روی همین تجهیز
        pw_where, pw_args = ["w.equipment_code=?"], [equipment_code]
        if start:
            pw_where.append("w.work_date>=?"); pw_args.append(start)
        if end:
            pw_where.append("w.work_date<=?"); pw_args.append(end)
        with db() as c:
            work_rows = c.execute("""
                SELECT w.work_date, w.personnel_code, COALESCE(p.name,''), w.order_no,
                       w.activity, w.work_hours, w.overtime_hours,
                       (COALESCE(w.work_hours,0)+COALESCE(w.overtime_hours,0))
                FROM personnel_work w
                LEFT JOIN personnel p ON p.code=w.personnel_code
                WHERE """ + " AND ".join(pw_where) + """
                ORDER BY w.work_date, w.personnel_code
            """, tuple(pw_args)).fetchall()
            eq = c.execute("SELECT code, name FROM equipment WHERE code=?", (equipment_code,)).fetchone()

        info = wb.create_sheet("خلاصه تجهیز")
        info.sheet_view.rightToLeft = True
        info.append(["عنوان", "مقدار"])
        info.append(["کد تجهیز", equipment_code])
        info.append(["نام تجهیز", eq["name"] if eq else ""])
        info.append(["از تاریخ", format_jalali(start) if start else "—"])
        info.append(["تا تاریخ", format_jalali(end) if end else "—"])
        info.append(["تعداد دستورکارها", len(rows)])

        work_sh = wb.create_sheet("کارکرد پرسنل")
        work_sh.sheet_view.rightToLeft = True
        work_sh.append(["تاریخ", "کد پرسنل", "نام پرسنل", "شماره دستورکار", "فعالیت", "ساعت عادی", "اضافه‌کاری", "جمع"])
        for row in work_rows:
            out = list(row)
            out[0] = format_jalali(out[0]) if out[0] else ""
            work_sh.append(out)

        fill = PatternFill(fill_type="solid", fgColor="17324D")
        font = Font(name="Tahoma", color="FFFFFF", bold=True)
        for sh in wb.worksheets:
            sh.freeze_panes = "A2"
            for cell in sh[1]:
                cell.fill = fill
                cell.font = font
                cell.alignment = Alignment(horizontal="center", wrap_text=True)
            for col in range(1, sh.max_column + 1):
                vals = [len(str(sh.cell(r, col).value or "")) for r in range(1, min(sh.max_row, 80) + 1)]
                sh.column_dimensions[get_column_letter(col)].width = min(max(max(vals or [12]) + 3, 14), 42)
        try:
            wb.save(target)
            messagebox.showinfo("خروجی اکسل", "گزارش تجهیز ذخیره شد:\n" + target)
        except Exception as e:
            messagebox.showerror("خطا در ذخیره فایل", persian_error_message(e))

    def refresh_report_equipment_options(self):
        """به‌روزرسانی فهرست انتخاب تجهیز در صفحه گزارشات."""
        if not hasattr(self, "report_equipment_combo"):
            return
        selected = self.report_equipment_var.get() or "همه تجهیزات"
        with db() as c:
            rows = c.execute("SELECT code,name FROM equipment ORDER BY code").fetchall()
        self.report_equipment_map = {"همه تجهیزات": ""}
        values = ["همه تجهیزات"]
        for row in rows:
            label = f"{row['code']} — {row['name']}"
            self.report_equipment_map[label] = row["code"]
            values.append(label)
        self.report_equipment_combo.configure(values=values)
        self.report_equipment_var.set(selected if selected in self.report_equipment_map else "همه تجهیزات")

    def _show_report_view(self, kind):
        """نمایش یکی از سه نمای گزارش و برجسته‌کردن دکمه فعال."""
        frames = {
            "monthly": getattr(self, "report_month_frame", None),
            "equipment": getattr(self, "report_eq_frame", None),
            "orders": getattr(self, "report_orders_frame", None),
        }
        for key, frame in frames.items():
            if frame is None:
                continue
            if key == kind:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        # وضعیت دکمه‌های ناوبری (برجسته‌سازی نمای فعال)
        buttons = getattr(self, "_report_nav_buttons", {}) or {}
        for key, btn in buttons.items():
            try:
                if key == kind:
                    btn.state(["pressed"])
                else:
                    btn.state(["!pressed"])
            except Exception:
                pass

    def _report_nav_action(self, kind, export=False):
        """تعویض نمای جدول گزارش؛ خروجی اکسل فقط با فرمان مستقل کاربر اجرا می‌شود."""
        view = kind if kind in ("monthly", "equipment", "orders") else "monthly"
        self._active_report_view = view
        self._show_report_view(view)
        self.refresh_management_report()
        if export:
            self.export_management_report(view)

    def open_dashboard_report(self, kind="orders", equipment_code=None, failure_cause=None):
        """نمایش اطلاعات انتخاب‌شده از داشبورد در سربرگ گزارشات."""
        try:
            if hasattr(self, "tabs") and hasattr(self, "pages"):
                self.tabs.select(self.pages["reports"])
                self.reports_tabs.select(self.pages["reports_management"])
            if equipment_code and hasattr(self, "report_equipment_map"):
                label = next((k for k, v in self.report_equipment_map.items()
                              if v == equipment_code), "همه تجهیزات")
                self.report_equipment_var.set(label)
            if failure_cause:
                self.report_type_var.set("اضطراری")
                self.report_status_var.set("همه")
                self._report_cause_filter = failure_cause
            else:
                self._report_cause_filter = ""
            view = kind if kind in ("monthly", "equipment", "orders") else "orders"
            self._report_nav_action(view)
        except Exception as exc:
            messagebox.showerror("نمایش گزارش", persian_error_message(exc))

    def clear_report_dates(self):
        self.report_from.delete(0,"end"); self.report_to.delete(0,"end")
        self.refresh_management_report()

    def management_data(self):
        start_text=self.report_from.get().strip()
        end_text=self.report_to.get().strip()
        try:
            start=parse_jalali(start_text, allow_empty=True)
            end=parse_jalali(end_text, allow_empty=True)
            if start and end and start>end:
                raise ValueError("تاریخ شروع نباید بعد از تاریخ پایان باشد.")
        except ValueError as exc:
            messagebox.showerror("تاریخ نامعتبر",str(exc) or "قالب تاریخ را بررسی کنید.")
            return None

        selected_label = self.report_equipment_var.get() if hasattr(self, "report_equipment_var") else "همه تجهیزات"
        equipment_code = getattr(self, "report_equipment_map", {}).get(selected_label, "")
        def clause(date_col, equipment_col=None):
            parts=[]; args=[]
            if start:
                parts.append(date_col+">=?"); args.append(start)
            if end:
                parts.append(date_col+"<=?"); args.append(end)
            if equipment_code and equipment_col:
                parts.append(equipment_col+"=?"); args.append(equipment_code)
            return (" WHERE "+" AND ".join(parts) if parts else ""),tuple(args)

        hw,ha=clause("completed_date","equipment_code")
        ww,wa=clause("work_date","equipment_code")
        ow,oa=clause("created_date","equipment_code")
        with db() as c:
            if equipment_code:
                active=c.execute("SELECT COUNT(*) FROM equipment WHERE active=1 AND code=?",(equipment_code,)).fetchone()[0]
                opened=c.execute("SELECT COUNT(*) FROM orders WHERE status='باز' AND equipment_code=?",(equipment_code,)).fetchone()[0]
            else:
                active=c.execute("SELECT COUNT(*) FROM equipment WHERE active=1").fetchone()[0]
                opened=c.execute("SELECT COUNT(*) FROM orders WHERE status='باز'").fetchone()[0]

            stats=c.execute("SELECT COUNT(*),COALESCE(SUM(downtime_hours),0),COALESCE(SUM(maintenance_cost),0) FROM history"+hw,ha).fetchone()
            wh=c.execute("SELECT COALESCE(SUM(work_hours),0),COALESCE(SUM(overtime_hours),0) FROM personnel_work"+ww,wa).fetchone()
            monthly=c.execute("""SELECT substr(completed_date,1,7),COUNT(*),
                SUM(CASE WHEN order_type='PM' THEN 1 ELSE 0 END),
                SUM(CASE WHEN order_type='EM' THEN 1 ELSE 0 END),
                COALESCE(SUM(downtime_hours),0),COALESCE(SUM(maintenance_cost),0)
                FROM history"""+hw+" GROUP BY substr(completed_date,1,7) ORDER BY 1",ha).fetchall()

            eqw=hw.replace("completed_date","h.completed_date").replace("equipment_code","h.equipment_code")
            try:
                eq_limit=max(1,min(500,int(str(self.eq_report_limit.get() or "20"))))
            except Exception:
                eq_limit=20
            if equipment_code:
                # گزارش یک تجهیز خاص — بدون محدودیت تعداد ردیف
                eq=c.execute("""SELECT h.equipment_code,COALESCE(e.name,''),COUNT(*),
                    COALESCE(SUM(h.downtime_hours),0),COALESCE(SUM(h.maintenance_cost),0)
                    FROM history h LEFT JOIN equipment e ON e.code=h.equipment_code"""+eqw+
                    " GROUP BY h.equipment_code,e.name ORDER BY COUNT(*) DESC",ha).fetchall()
                if not eq:
                    # حتی اگر سابقه تعمیر نداشت، ردیف تجهیز را نشان بده
                    erow=c.execute("SELECT code,COALESCE(name,'') FROM equipment WHERE code=?",(equipment_code,)).fetchone()
                    if erow:
                        eq=[(erow[0],erow[1],0,0,0)]
            else:
                eq=c.execute("""SELECT h.equipment_code,COALESCE(e.name,''),COUNT(*),
                    COALESCE(SUM(h.downtime_hours),0),COALESCE(SUM(h.maintenance_cost),0)
                    FROM history h LEFT JOIN equipment e ON e.code=h.equipment_code"""+eqw+
                    " GROUP BY h.equipment_code,e.name ORDER BY COUNT(*) DESC LIMIT ?",ha+(eq_limit,)).fetchall()

            # فهرست یکپارچه درخواست‌های اضطراری و پیشگیرانه:
            # درخواست‌های باز از جدول orders و درخواست‌های تکمیل‌شده از جدول history خوانده می‌شوند.
            ow_orders=ow.replace("created_date","o.created_date").replace("equipment_code","o.equipment_code")
            open_rows=c.execute("""SELECT o.order_no,o.order_type,o.equipment_code,COALESCE(e.name,''),
                o.title,o.created_date,COALESCE(o.due_date,''),COALESCE(o.priority,''),
                COALESCE(o.assigned_to,''),COALESCE(o.requester,''),
                COALESCE(NULLIF(o.request_description,''),o.description,''),
                COALESCE(o.status,'باز')
                FROM orders o LEFT JOIN equipment e ON e.code=o.equipment_code"""+ow_orders,oa).fetchall()

            ow_history=ow.replace("created_date","h.created_date").replace("equipment_code","h.equipment_code")
            completed_rows=c.execute("""SELECT h.order_no,h.order_type,h.equipment_code,COALESCE(e.name,''),
                h.title,h.created_date,COALESCE(h.completed_date,''),'',
                COALESCE(h.assigned_to,''),COALESCE(h.requester,''),
                COALESCE(NULLIF(h.request_description,''),h.description,''),
                'تکمیل‌شده'
                FROM history h LEFT JOIN equipment e ON e.code=h.equipment_code"""+ow_history,oa).fetchall()
            order_rows=list(open_rows)+list(completed_rows)
            order_rows.sort(key=lambda row: (str(row[5] or ""), str(row[0] or "")), reverse=True)

            # فیلترهای تکمیلی گزارش دستورکارها
            selected_type = getattr(self, "report_type_var", None)
            selected_type = selected_type.get() if selected_type else "همه"
            selected_status = getattr(self, "report_status_var", None)
            selected_status = selected_status.get() if selected_status else "همه"
            cause_filter = str(getattr(self, "_report_cause_filter", "") or "").strip()
            if selected_type != "همه":
                wanted = "EM" if selected_type == "اضطراری" else "PM"
                order_rows = [r for r in order_rows if str(r[1]) in (wanted, selected_type)]
            if selected_status != "همه":
                order_rows = [r for r in order_rows if str(r[11]) == selected_status]
            if cause_filter:
                # علت خرابی روی ردیف‌های جدول گزارشات نیز در شرح قابل جست‌وجو است؛
                # فیلتر دقیق علت از داده‌های مبدا اعمال می‌شود.
                cause_rows = c.execute("""
                    SELECT order_no FROM orders WHERE TRIM(COALESCE(failure_cause,''))=?
                    UNION
                    SELECT order_no FROM history WHERE TRIM(COALESCE(failure_cause,''))=?
                """, (cause_filter, cause_filter)).fetchall()
                allowed = {str(r[0] or "") for r in cause_rows}
                order_rows = [r for r in order_rows if str(r[0] or "") in allowed]
            try:
                order_limit = max(1, min(5000, int(str(self.eq_report_limit.get() or "100"))))
            except Exception:
                order_limit = 100
            order_rows = order_rows[:order_limit]

        return {
            "start":start,"end":end,"equipment_code":equipment_code,
            "summary":[["عنوان","مقدار"],["تجهیزات فعال",active],["دستورکار باز فعلی",opened],
                ["تعمیرات تکمیل‌شده",stats[0]],["مجموع توقف ساعت",float(stats[1] or 0)],
                ["هزینه تعمیرات",float(stats[2] or 0)],["ساعت عادی پرسنل",float(wh[0] or 0)],
                ["اضافه‌کاری پرسنل",float(wh[1] or 0)],
                ["جمع ساعت پرسنل",float((wh[0] or 0)+(wh[1] or 0))]],
            "cards":{"equipment":active,"open":opened,"repairs":stats[0],
                "downtime":round(float(stats[1] or 0),2),
                "cost":format(float(stats[2] or 0),",.2f"),
                "hours":round(float((wh[0] or 0)+(wh[1] or 0)),2)},
            "monthly":monthly,"equipment_rows":eq,"orders":order_rows
        }

    def refresh_management_report(self):
        self.refresh_report_equipment_options()
        d=self.management_data()
        if d is None:return
        for k,v in d["cards"].items():
            self.report_cards[k].set(str(v))
        self.fill(self.report_month_tree,d["monthly"])
        self.fill(self.report_eq_tree,d["equipment_rows"])
        order_display_rows=[]
        order_type_labels={"PM":"پیشگیرانه","EM":"اضطراری","پیشگیرانه":"پیشگیرانه","اضطراری":"اضطراری"}
        for row in d["orders"]:
            values=list(row)
            values[1]=order_type_labels.get(str(values[1]),str(values[1]))
            values[5]=format_jalali(values[5]) if values[5] else ""
            values[6]=format_jalali(values[6]) if values[6] else ""
            order_display_rows.append(values)
        self.fill(self.report_orders_tree,order_display_rows)

    def export_management_report(self, report_kind="full"):
        d=self.management_data()
        if d is None:return
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font,PatternFill,Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror("نیاز به نصب کتابخانه","در خط فرمان ویندوز وارد کنید: py -m pip install openpyxl")
            return

        period=(format_jalali(d["start"]).replace("/","-") if d["start"] else "ابتدا")+"_تا_"+(format_jalali(d["end"]).replace("/","-") if d["end"] else "امروز")
        kind_titles={"monthly":"گزارش_ماهانه","equipment":"گزارش_تجهیزات","orders":"گزارش_دستورکارها","full":"گزارش_کامل"}
        eq_suffix = ""
        if d.get("equipment_code"):
            safe_code = str(d["equipment_code"]).replace("/", "-").replace(chr(92), "-").replace(" ", "_")
            eq_suffix = "_تجهیز_" + safe_code
        name=kind_titles.get(report_kind,"گزارش_کامل")+eq_suffix+"_"+period+".xlsx"
        dialog_title={"monthly":"ذخیره گزارش ماهانه","equipment":"ذخیره گزارش تجهیزات",
                      "orders":"ذخیره گزارش دستورکارها","full":"ذخیره گزارش کامل"}.get(report_kind,"ذخیره گزارش")
        if d.get("equipment_code") and report_kind in ("equipment", "full", "orders"):
            dialog_title = dialog_title + " (تجهیز انتخاب‌شده)"
        target=filedialog.asksaveasfilename(parent=self,title=dialog_title,initialfile=name,
            defaultextension=".xlsx",filetypes=[("فایل اکسل","*.xlsx")])
        if not target:return

        wb=Workbook()
        sections=[]
        if report_kind=="full":
            summary=wb.active
            summary.title="خلاصه"
            summary.sheet_view.rightToLeft=True
            for row in d["summary"]:
                summary.append(row)
        if report_kind in ("monthly","full"):
            sections.append(("گزارش ماهانه",["ماه","تعداد تعمیرات","پیشگیرانه","اضطراری","توقف ساعت","هزینه"],d["monthly"],True))
        if report_kind in ("equipment","full"):
            sections.append(("گزارش تجهیزات",["کد تجهیز","نام دستگاه","تعداد تعمیرات","توقف ساعت","هزینه"],d["equipment_rows"],False))
            # اگر یک تجهیز خاص انتخاب شده باشد، جزئیات دستورکارها و کارکرد همان تجهیز هم در اکسل می‌آید
            if d.get("equipment_code"):
                sections.append(("دستورکارهای تجهیز",
                    ["شماره دستورکار","نوع درخواست","کد تجهیز","نام تجهیز","عنوان","تاریخ درخواست",
                     "تاریخ سررسید/تکمیل","اولویت","کد پرسنل","درخواست‌کننده","شرح","وضعیت"],
                    d.get("orders") or [], False))
                # کارکرد پرسنل روی همین تجهیز
                try:
                    pw_where, pw_args = [], []
                    if d.get("start"):
                        pw_where.append("w.work_date>=?"); pw_args.append(d["start"])
                    if d.get("end"):
                        pw_where.append("w.work_date<=?"); pw_args.append(d["end"])
                    pw_where.append("w.equipment_code=?"); pw_args.append(d["equipment_code"])
                    with db() as c:
                        work_rows = c.execute("""
                            SELECT w.work_date,w.personnel_code,COALESCE(p.name,''),w.order_no,
                                   w.activity,w.work_hours,w.overtime_hours,
                                   (COALESCE(w.work_hours,0)+COALESCE(w.overtime_hours,0))
                            FROM personnel_work w
                            LEFT JOIN personnel p ON p.code=w.personnel_code
                            WHERE """ + " AND ".join(pw_where) + """
                            ORDER BY w.work_date,w.personnel_code
                        """, tuple(pw_args)).fetchall()
                    work_display = []
                    for row in work_rows:
                        out = list(row)
                        out[0] = format_jalali(out[0]) if out[0] else ""
                        work_display.append(out)
                    sections.append(("کارکرد پرسنل روی تجهیز",
                        ["تاریخ","کد پرسنل","نام پرسنل","شماره دستورکار","فعالیت","ساعت عادی","اضافه‌کاری","جمع"],
                        work_display, False))
                except Exception:
                    pass
        if report_kind in ("orders","full"):
            sections.append(("درخواست‌های اضطراری و پیشگیرانه",
                ["شماره دستورکار","نوع درخواست","کد تجهیز","نام تجهیز","عنوان درخواست/کار","تاریخ درخواست",
                 "تاریخ سررسید/تکمیل","اولویت","کد پرسنل مسئول","درخواست‌کننده","شرح درخواست","وضعیت"],
                d["orders"],False))

        first=True
        for title,headers,rows,is_month in sections:
            if report_kind=="full" or not first:
                sh=wb.create_sheet(title)
            else:
                sh=wb.active
                sh.title=title
            first=False
            sh.sheet_view.rightToLeft=True
            sh.append(headers)
            for row in rows:
                out=list(row)
                if is_month and out:
                    out[0]=format_jalali(out[0])
                elif title in ("درخواست‌های اضطراری و پیشگیرانه", "دستورکارهای تجهیز"):
                    # نوع دستورکار به عبارت فارسی تبدیل می‌شود و تاریخ‌ها شمسی نمایش داده می‌شوند.
                    out[1]={"PM":"پیشگیرانه","EM":"اضطراری","پیشگیرانه":"پیشگیرانه","اضطراری":"اضطراری"}.get(str(out[1]),str(out[1]))
                    out[5]=format_jalali(out[5]) if out[5] else ""
                    out[6]=format_jalali(out[6]) if out[6] else ""
                sh.append(out)

        fill=PatternFill(fill_type="solid",fgColor="17324D")
        font=Font(name="Tahoma",color="FFFFFF",bold=True)
        for sh in wb.worksheets:
            sh.freeze_panes="A2"
            try:
                sh.auto_filter.ref=sh.dimensions
            except Exception:
                pass
            for cell in sh[1]:
                cell.fill=fill
                cell.font=font
                cell.alignment=Alignment(horizontal="center",wrap_text=True)
            for col in range(1,sh.max_column+1):
                vals=[len(str(sh.cell(r,col).value or "")) for r in range(1,min(sh.max_row,100)+1)]
                sh.column_dimensions[get_column_letter(col)].width=min(max(max(vals or [12])+3,14),42)
        try:
            wb.save(target)
            messagebox.showinfo("خروجی اکسل",f"{dialog_title.replace('ذخیره ','')} ذخیره شد:\\n"+target)
        except Exception as e:
            messagebox.showerror("خطا در ذخیره فایل",persian_error_message(e))

    def build_equipment(self):
        # فهرست تجهیزات در همان صفحه شناسنامه تجهیزات نمایش داده می‌شود؛
        # صفحه جداگانه «لیست کل تجهیزات» ایجاد نمی‌شود تا فهرست تکراری نباشد.
        p = self.pages["equipment"]
        self.actionbar(p, [("افزودن تجهیز", self.add_equipment),
                           ("ویرایش انتخاب‌شده", self.edit_equipment),
                           ("شناسنامه و سوابق تجهیز", self.show_equipment_detail),
                           ("حذف انتخاب‌شده", self.delete_equipment),
                           ("به‌روزرسانی", self.refresh_equipment)])
        columns = ("code", "name", "location", "category", "maker", "model", "serial")
        headings = ("کد تجهیز", "نام دستگاه", "محل استقرار", "گروه", "سازنده", "مدل", "شماره سریال")
        widths = (120, 220, 160, 120, 130, 130, 150)
        self.eq_tree = self.make_tree(p, columns, headings, widths)
        self.eq_tree.bind("<Double-1>", lambda _event: self.show_equipment_detail())

    def show_equipment_detail(self, code=None):
        if code is None:
            selected = self.selected(self.eq_tree)
            if not selected:
                return
            code = selected[0]
        with db() as c:
            equipment = c.execute("SELECT * FROM equipment WHERE code=?", (code,)).fetchone()
        if not equipment:
            messagebox.showerror("خطا", "تجهیز پیدا نشد.")
            return
        win = tk.Toplevel(self)
        win.title("شناسنامه و تاریخچه تجهیز - " + code)
        center_window(win, 1120, 700)
        win.transient(self)
        export_bar = ttk.Frame(win)
        export_bar.pack(fill="x", padx=10, pady=(8, 0))
        ttk.Button(export_bar, text="خروجی اکسل پرونده تجهیز", 
                   command=lambda equipment_code=code: self.export_equipment_excel(equipment_code)).pack(side="right")
        info = ttk.LabelFrame(win, text="مشخصات تجهیز", padding=10)
        info.pack(fill="x", padx=10, pady=8)
        details = [
            ("کد تجهیز", equipment["code"]), ("نام دستگاه", equipment["name"]),
            ("محل استقرار", equipment["location"] or "-"), ("گروه", equipment["category"] or "-"),
            ("سازنده", equipment["maker"] or "-"), ("مدل", equipment["model"] or "-"),
            ("شماره سریال", equipment["serial"] or "-"), ("تاریخ نصب", format_jalali(equipment["install_date"]) or "-"),
            ("ولتاژ", equipment["voltage_v"] or "-"), ("فاز / نوع برق", equipment["phase"] or "-"),
            ("فرکانس", equipment["frequency_hz"] or "-"), ("توان (کیلووات)", equipment["power_kw"] or "-"),
            ("جریان (آمپر)", equipment["current_a"] or "-"), ("سرعت (دور بر دقیقه)", equipment["rpm"] or "-"),
            ("نوع موتور", equipment["motor_type"] or "-"), ("حفاظت برقی", equipment["electrical_protection"] or "-"),
            ("ولتاژ فرمان", equipment["control_voltage"] or "-"), ("تابلو", equipment["electrical_panel"] or "-"),
            ("توضیحات برقی", equipment["electrical_notes"] or "-"), ("نوع روان‌کننده", equipment["lubricant_type"] or "-"),
            ("گرید روان‌کننده", equipment["lubricant_grade"] or "-"), ("مقدار / حجم", equipment["lubricant_capacity"] or "-"),
            ("نقاط روانکاری", equipment["lubrication_points"] or "-"), ("دوره روانکاری", equipment["lubrication_interval"] or "-"),
            ("نکات روانکاری", equipment["lubrication_notes"] or "-"), ("تأمین‌کننده", equipment["supplier_company"] or "-"),
            ("شرکت پشتیبان", equipment["support_company"] or "-"), ("رابط پشتیبانی", equipment["support_contact"] or "-"),
            ("تلفن پشتیبانی", equipment["support_phone"] or "-"), ("قرارداد پشتیبانی", equipment["support_contract"] or "-"),
            ("شرح پشتیبانی", equipment["support_notes"] or "-"), ("توضیحات عمومی", equipment["description"] or "-")]
        for i, (label, value) in enumerate(details):
            ttk.Label(info, text=label + ":", font=("Tahoma", 9, "bold")).grid(row=i//4, column=(i%4)*2+1, sticky="e", padx=4, pady=4)
            ttk.Label(info, text=value).grid(row=i//4, column=(i%4)*2, sticky="w", padx=4, pady=4)
        summary = ttk.Frame(win); summary.pack(fill="x", padx=10, pady=5)
        with db() as c:
            stats = c.execute("""SELECT COUNT(*), COALESCE(SUM(downtime_hours),0),
                COALESCE(SUM(maintenance_cost),0) FROM history WHERE equipment_code=?""", (code,)).fetchone()
            open_count = c.execute("SELECT COUNT(*) FROM orders WHERE equipment_code=?", (code,)).fetchone()[0]
            work_hours = c.execute("SELECT COALESCE(SUM(work_hours+overtime_hours),0) FROM personnel_work WHERE equipment_code=?", (code,)).fetchone()[0]
        for label, value in [("تعمیرات تکمیل‌شده", stats[0]), ("دستورکار باز", open_count),
                             ("مجموع توقف (ساعت)", round(stats[1], 2)), ("هزینه ثبت‌شده", format(stats[2], ",.2f")),
                             ("ساعات کار پرسنل", round(work_hours, 2))]:
            card = ttk.LabelFrame(summary, text=label, padding=8); card.pack(side="right", expand=True, fill="x", padx=3)
            ttk.Label(card, text=str(value), font=("Tahoma", 12, "bold")).pack()
        tabs = ttk.Notebook(win); tabs.pack(fill="both", expand=True, padx=10, pady=8)
        # تاریخچه تعمیرات تکمیل‌شده
        hist_page = ttk.Frame(tabs, padding=5); tabs.add(hist_page, text="سوابق تعمیرات و هزینه")
        hist_tree = self.make_tree(hist_page, ("no","type","title","created","completed","person_code","person_name","downtime","cost"),
            ("شماره دستورکار","نوع","شرح کار","تاریخ ثبت","تاریخ تکمیل","کد پرسنل","نام پرسنل","توقف ساعت","هزینه"),
            (120,65,210,100,100,90,135,90,110))
        with db() as c:
            rows = c.execute("""SELECT h.order_no,h.order_type,h.title,h.created_date,h.completed_date,COALESCE(h.assigned_to,''),
                COALESCE(p.name,''),h.downtime_hours,h.maintenance_cost
                FROM history h LEFT JOIN personnel p ON p.code=h.assigned_to
                WHERE h.equipment_code=? ORDER BY h.completed_date DESC""", (code,)).fetchall()
        self.fill(hist_tree, rows)
        # دستورکارهای باز
        open_page=ttk.Frame(tabs,padding=5); tabs.add(open_page,text="دستورکارهای باز")
        open_tree=self.make_tree(open_page,("no","type","title","created","due","person_code","person_name","priority"),
            ("شماره","نوع","شرح کار","تاریخ ثبت","سررسید","کد پرسنل","نام پرسنل","اولویت"),(110,65,220,100,100,90,135,80))
        with db() as c:
            rows=c.execute("""SELECT o.order_no,o.order_type,o.title,o.created_date,o.due_date,COALESCE(o.assigned_to,''),
                COALESCE(p.name,''),o.priority FROM orders o LEFT JOIN personnel p ON p.code=o.assigned_to
                WHERE o.equipment_code=? ORDER BY o.due_date""",(code,)).fetchall()
        self.fill(open_tree,rows)
        # برنامه پیشگیرانه
        pm_page=ttk.Frame(tabs,padding=5); tabs.add(pm_page,text="برنامه‌های پیشگیرانه")
        pm_tree=self.make_tree(pm_page,("plan_code","program_code","title","interval","last","next","person_code","person_name"),
            ("شناسه ثبت","کد شرح برنامه","شرح فعالیت پیشگیرانه","دوره روز","آخرین انجام","موعد بعدی","کد پرسنل","نام پرسنل"),(100,100,220,80,100,100,90,130))
        with db() as c:
            rows=c.execute("""SELECT pm.plan_code,COALESCE(pm.program_code,''),pm.title,pm.interval_days,COALESCE(pm.last_date,''),pm.next_date,
                COALESCE(pm.assigned_to,''),COALESCE(p.name,'') FROM pm_plans pm
                LEFT JOIN personnel p ON p.code=pm.assigned_to
                WHERE pm.equipment_code=? ORDER BY pm.next_date""",(code,)).fetchall()
        self.fill(pm_tree,rows)
        # کارکرد ثبت‌شده پرسنل روی این دستگاه
        work_page=ttk.Frame(tabs,padding=5); tabs.add(work_page,text="کارکرد پرسنل")
        work_tree=self.make_tree(work_page,("date","person_code","person_name","order","activity","hours","overtime"),
            ("تاریخ","کد پرسنل","نام پرسنل","شماره دستورکار","شرح فعالیت","ساعت عادی","اضافه‌کاری"),(100,90,135,110,250,90,90))
        with db() as c:
            rows=c.execute("""SELECT w.work_date,w.personnel_code,COALESCE(p.name,''),COALESCE(w.order_no,''),
                w.activity,w.work_hours,w.overtime_hours FROM personnel_work w
                LEFT JOIN personnel p ON p.code=w.personnel_code
                WHERE w.equipment_code=? ORDER BY w.work_date DESC""",(code,)).fetchall()
        self.fill(work_tree,rows)

    def export_equipment_excel(self, code):
        """Export the selected equipment dossier and related records to an XLSX workbook."""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror(
                "نیاز به نصب کتابخانه",
                "برای ساخت فایل اکسل، کتابخانه موردنیاز باید نصب شود.\n\n"
                "این دستور را در خط فرمان ویندوز وارد کنید:\npy -m pip install openpyxl"
            )
            return

        with db() as c:
            equipment = c.execute("SELECT * FROM equipment WHERE code=?", (code,)).fetchone()
            if not equipment:
                messagebox.showerror("خطا", "تجهیز پیدا نشد.")
                return
            history_rows = c.execute("""SELECT h.order_no,h.order_type,h.title,h.created_date,
                h.completed_date,h.assigned_to,COALESCE(p.name,''),h.description,h.work_done,h.downtime_hours,h.maintenance_cost
                FROM history h LEFT JOIN personnel p ON p.code=h.assigned_to
                WHERE h.equipment_code=? ORDER BY h.completed_date DESC""", (code,)).fetchall()
            order_rows = c.execute("""SELECT o.order_no,o.order_type,o.title,o.created_date,o.due_date,
                o.priority,o.assigned_to,COALESCE(p.name,''),o.description,o.status FROM orders o
                LEFT JOIN personnel p ON p.code=o.assigned_to
                WHERE o.equipment_code=? ORDER BY o.due_date""", (code,)).fetchall()
            pm_rows = c.execute("""SELECT pm.plan_code,COALESCE(pm.program_code,''),pm.title,pm.interval_days,pm.last_date,pm.next_date,
                pm.instructions,COALESCE(pm.assigned_to,''),COALESCE(p.name,'') FROM pm_plans pm
                LEFT JOIN personnel p ON p.code=pm.assigned_to
                WHERE pm.equipment_code=? ORDER BY pm.next_date""", (code,)).fetchall()
            work_rows = c.execute("""SELECT w.work_date, w.personnel_code, COALESCE(p.name,''),
                w.order_no, w.activity, w.work_hours, w.overtime_hours, w.notes
                FROM personnel_work w LEFT JOIN personnel p ON p.code=w.personnel_code
                WHERE w.equipment_code=? ORDER BY w.work_date DESC""", (code,)).fetchall()
            stats = c.execute("""SELECT COUNT(*), COALESCE(SUM(downtime_hours),0),
                COALESCE(SUM(maintenance_cost),0) FROM history WHERE equipment_code=?""", (code,)).fetchone()
            open_count = c.execute("SELECT COUNT(*) FROM orders WHERE equipment_code=?", (code,)).fetchone()[0]
            work_hours = c.execute("""SELECT COALESCE(SUM(work_hours+overtime_hours),0)
                FROM personnel_work WHERE equipment_code=?""", (code,)).fetchone()[0]

        target = filedialog.asksaveasfilename(
            parent=self, title="ذخیره پرونده تجهیز به صورت اکسل",
            initialfile=f"پرونده_{code}.xlsx",
            defaultextension=".xlsx", filetypes=[("فایل اکسل", "*.xlsx")]
        )
        if not target:
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "خلاصه و مشخصات"
        ws.sheet_view.rightToLeft = True
        summary_data = [
            ["عنوان", "مقدار"],
            ["کد تجهیز", equipment["code"]], ["نام دستگاه", equipment["name"]],
            ["محل استقرار", equipment["location"] or ""], ["گروه تجهیز", equipment["category"] or ""],
            ["سازنده", equipment["maker"] or ""], ["مدل", equipment["model"] or ""],
            ["شماره سریال", equipment["serial"] or ""], ["تاریخ نصب", format_jalali(equipment["install_date"]) or ""],
            ["توضیحات", equipment["description"] or ""],
            ["تعمیرات تکمیل‌شده", stats[0]], ["تعداد دستورکار باز", open_count],
            ["مجموع توقف (ساعت)", float(stats[1] or 0)],
            ["هزینه ثبت‌شده", float(stats[2] or 0)], ["ساعات کار پرسنل", float(work_hours or 0)]
        ]
        for row in summary_data:
            ws.append(row)

        sheets = [
            ("سوابق تعمیرات", ["شماره دستورکار", "نوع", "شرح کار", "تاریخ ثبت", "تاریخ تکمیل", "کد پرسنل", "نام پرسنل", "شرح خرابی/دستورالعمل", "اقدامات انجام‌شده", "توقف (ساعت)", "هزینه"], history_rows),
            ("دستورکارهای باز", ["شماره دستورکار", "نوع", "شرح کار", "تاریخ ثبت", "سررسید", "اولویت", "کد پرسنل", "نام پرسنل", "توضیحات", "وضعیت"], order_rows),
            ("برنامه‌های پیشگیرانه", ["شناسه ثبت تجهیز", "کد شرح برنامه", "شرح فعالیت پیشگیرانه", "دوره (روز)", "آخرین انجام", "موعد بعدی", "دستورالعمل", "کد پرسنل", "نام پرسنل"], pm_rows),
            ("کارکرد پرسنل", ["تاریخ", "کد پرسنل", "نام پرسنل", "شماره دستورکار", "شرح فعالیت", "ساعت عادی", "اضافه‌کاری", "توضیحات"], work_rows),
        ]
        for title, headers, rows in sheets:
            sheet = wb.create_sheet(title=title)
            sheet.sheet_view.rightToLeft = True
            sheet.append(headers)
            for row in rows:
                out=list(row)
                date_columns={"سوابق تعمیرات":[3,4], "دستورکارهای باز":[3,4],
                              "برنامه‌های پیشگیرانه":[4,5], "کارکرد پرسنل":[0]}
                for index in date_columns.get(title, []):
                    if index < len(out): out[index]=format_jalali(out[index])
                sheet.append(out)

        header_fill = PatternFill(fill_type="solid", fgColor="17324D")
        header_font = Font(name="Tahoma", color="FFFFFF", bold=True)
        body_font = Font(name="Tahoma", size=10)
        for sheet in wb.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions if sheet.max_row > 1 else "A1"
            for cell in sheet[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            sheet.row_dimensions[1].height = 30
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    cell.font = body_font
                    cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
            for col_idx in range(1, sheet.max_column + 1):
                values = [str(sheet.cell(row=r, column=col_idx).value or "") for r in range(1, min(sheet.max_row, 100) + 1)]
                width = min(max(max((len(v) for v in values), default=10) + 3, 14), 42)
                sheet.column_dimensions[get_column_letter(col_idx)].width = width

        try:
            wb.save(target)
            messagebox.showinfo("خروجی اکسل", f"پرونده تجهیز با موفقیت ذخیره شد:\n{target}")
        except Exception as exc:
            messagebox.showerror("خطا در ذخیره فایل", persian_error_message(exc))

    def build_personnel(self):
        p=self.pages["personnel"]
        self.actionbar(p,[("افزودن پرسنل",self.add_person),("ویرایش انتخاب‌شده",self.edit_person),
                          ("حذف انتخاب‌شده",self.delete_person),("به‌روزرسانی",self.refresh_personnel)])
        self.person_tree=self.make_tree(p,("code","name","phone","mobile","specialty","notes"),
            ("کد پرسنل","نام و نام خانوادگی","تلفن","تلفن همراه","تخصص","توضیحات"),(110,200,120,120,150,250))

    def build_programs(self):
        """بانک مرکزی شرح برنامه‌های پیشگیرانه؛ هر کد برای همه تجهیزات قابل استفاده است."""
        p=self.pages["programs"]
        self.actionbar(p,[("تعریف شرح برنامه جدید",self.add_program),
                          ("ویرایش برنامه انتخاب‌شده",self.edit_program),
                          ("حذف برنامه انتخاب‌شده",self.delete_program),
                          ("به‌روزرسانی",self.refresh_programs)])
        self.program_tree=self.make_tree(p,("code","title"),
            ("کد عددی شرح برنامه","شرح برنامه پیشگیرانه"),(150,650))

    def build_plans(self):
        p=self.pages["plans"]
        self.actionbar(p,[("ثبت برنامه پیشگیرانه",self.add_plan),
                          ("ویرایش انتخاب‌شده",self.edit_plan),
                          ("حذف انتخاب‌شده",self.delete_plan),("چاپ برنامه پیشگیرانه انتخاب‌شده",self.print_pm_plan),
                          ("تولید دستورکارهای سررسیدشده",self.generate_pm),
                          ("به‌روزرسانی",self.refresh_plans)])
        self.plan_tree=self.make_tree(p,("code","program_code","title","eq_code","eq_name","interval","last","next","person_code","person_name"),
            ("شناسه ثبت تجهیز","کد شرح برنامه","شرح فعالیت پیشگیرانه","کد تجهیز","نام تجهیز","دوره (روز)","آخرین انجام","موعد بعدی","کد پرسنل","نام پرسنل"),
            (105,100,220,95,140,80,100,100,85,125))

    def build_orders(self):
        p=self.pages["orders"]
        self.actionbar(p,[("دستورکار جدید",self.add_order),("تکمیل دستورکار انتخاب‌شده",self.complete_order),
                          ("چاپ دستور کار",self.print_open_order),
                          ("حذف دستورکار",self.delete_order),("تولید برنامه پیشگیرانه سررسیدشده",self.generate_pm),
                          ("به‌روزرسانی",self.refresh_orders)])
        self.order_tree=self.make_tree(p,("id","no","type","pm_code","eq","eq_name","title","created","due","priority","person_code","person_name","status"),
            ("شناسه","شماره","نوع","کد برنامه پیشگیرانه","کد تجهیز","نام تجهیز","شرح کار","تاریخ ثبت","سررسید","اولویت","کد پرسنل","نام پرسنل","وضعیت"),
            (45,100,60,95,90,130,190,90,90,70,85,125,70))

    def build_history(self):
        p=self.pages["history"]
        self.actionbar(p,[("مشاهده جزئیات",self.view_history),("چاپ دستور کار",self.print_history_order),
                          ("به‌روزرسانی",self.refresh_history)])
        self.hist_tree=self.make_tree(p,("id","no","type","pm_code","eq","eq_name","title","created","completed","person_code","person_name","downtime"),
            ("شناسه","شماره","نوع","کد برنامه پیشگیرانه","کد تجهیز","نام تجهیز","شرح کار","تاریخ ثبت","تاریخ تکمیل","کد پرسنل","نام پرسنل","توقف (ساعت)"),
            (45,100,60,95,90,130,190,90,90,85,125,90))

    def build_worklog(self):
        p=self.pages["worklog"]
        self.actionbar(p,[("ثبت کارکرد جدید",self.add_worklog),
                          ("حذف رکورد انتخاب‌شده",self.delete_worklog),
                          ("به‌روزرسانی",self.refresh_worklog)])
        ttk.Label(p,text="ثبت ساعات فعالیت و اضافه‌کاری هر تکنسین",font=("Tahoma",10,"bold")).pack(anchor="e",pady=(4,2))
        self.work_tree=self.make_tree(p,("id","date","person_code","person_name","equipment_code","equipment_name","order","activity","hours","overtime","total"),
            ("شناسه","تاریخ","کد پرسنل","نام پرسنل","کد تجهیز","نام تجهیز","شماره دستورکار","شرح فعالیت","ساعت کار","اضافه‌کاری","جمع ساعت"),
            (50,100,90,130,90,140,110,220,80,80,80))

    def dialog(self,title,fields,initial=None,readonly=(),columns=3,text_height=3,on_submit=None):
        """فرم عمومی فشرده؛ دو ستونه، راست‌چین و با تقویم جلالی."""
        win=tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.configure(bg="#f3f6f3")
        win.grab_set()
        sw,sh=win.winfo_screenwidth(),win.winfo_screenheight()
        text_count=sum(1 for _,_,kind in fields if kind=="text")
        normal_count=len(fields)-text_count
        rows=(normal_count+max(1,columns)-1)//max(1,columns)
        compact_person = title == "اطلاعات پرسنل"
        compact_plan = title == "برنامه پیشگیرانه"
        height = min(sh-100, 340) if compact_person else (
            min(sh-100, 390) if compact_plan else min(sh-130,max(310,145+rows*43+text_count*72))
        )
        width=min(700 if compact_person else (960 if compact_plan else 1080),sw-80)
        win.minsize(min(700 if compact_person else (820 if compact_plan else 760),width),
                    min(340 if compact_person else (360 if compact_plan else 300),height))
        center_window(win, width, height)
        win.columnconfigure(0,weight=1)
        win.rowconfigure(1,weight=1)
        header=tk.Frame(win,bg="#f7fbf8",height=54,highlightbackground="#dce7df",highlightthickness=1)
        header.grid(row=0,column=0,columnspan=2,sticky="ew")
        header.grid_propagate(False)
        tk.Label(header,text="❧",bg="#e4f3e9",fg="#39845f",font=("Tahoma",18,"bold"),
                 width=3).pack(side="right",padx=(12,5),pady=7)
        tk.Label(header,text=title,bg="#f7fbf8",fg="#172b25",font=("Tahoma",13,"bold"),
                 anchor="e").pack(side="right",padx=8)
        tk.Button(header,text="×",command=win.destroy,bg="#f7fbf8",fg="#52615a",
                  activebackground="#e8f3ec",relief="flat",font=("Tahoma",16),bd=0,
                  cursor="hand2").pack(side="left",padx=12)
        canvas=tk.Canvas(win,highlightthickness=0,bd=0,bg="#ffffff")
        scrollbar=ttk.Scrollbar(win,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=1,column=0,sticky="nsew")
        scrollbar.grid(row=1,column=1,sticky="ns")
        form=ttk.Frame(canvas,padding=(8,6,8,3))
        window_id=canvas.create_window((0,0),window=form,anchor="nw")
        for col in range(columns*2):
            if compact_person:
                if col == 0:
                    # کادر کد پرسنل و تلفن باریک‌تر از کادرهای متنی
                    form.columnconfigure(col, weight=3, minsize=140)
                elif col == 2:
                    # کادر نام و تخصص عریض‌تر
                    form.columnconfigure(col, weight=5, minsize=245)
                else:
                    form.columnconfigure(col, weight=0, minsize=105)
            elif compact_plan:
                form.columnconfigure(col,weight=1 if col%2==0 else 0,
                                     minsize=(100 if col%2==0 else 76))
            else:
                form.columnconfigure(col,weight=1 if col%2==0 else 0,
                                     minsize=(135 if col%2==0 else 105))
        form.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(window_id,width=e.width))
        widgets={}
        layout_row=0
        layout_col=0
        for key,label,kind in fields:
            if kind=="text":
                if layout_col:
                    layout_row+=1
                layout_col=0
                text_start_col = 2 if compact_person else 0
                text_span = 2 if compact_person else (columns*2 if compact_plan else max(2,columns*2-2))
                ttk.Label(form,text=label,anchor="e",justify="right",wraplength=620,
                          font=("Tahoma",9,"bold")).grid(row=layout_row,column=text_start_col,columnspan=text_span,
                          sticky="e",padx=6,pady=(5,1))
                w=tk.Text(form,height=max(2,min(text_height,3)),font=("Tahoma",9),wrap="word",
                          relief="solid",bd=1,undo=True)
                w.tag_configure("rtl",justify="right")
                w.grid(row=layout_row+1,column=text_start_col,columnspan=text_span,sticky="ew",padx=6,pady=(0,5))
                if initial and initial.get(key):w.insert("1.0",str(initial[key]),"rtl")
                widgets[key]=w
                layout_row+=2
                continue
            row=layout_row
            pair_col=layout_col*2
            ttk.Label(form,text=label,anchor="e",justify="right",wraplength=155,
                      font=("Tahoma",9)).grid(row=row,column=pair_col+1,sticky="w",padx=(1,2),pady=3)
            lookup_kind = None if kind == "plain" else linked_lookup_kind(key)
            if lookup_kind:
                value = initial.get(key, "") if initial else ""
                w=LinkedCodeEntry(form,lookup_kind,value=value,width=11)
                w.set_picker(lambda target=w, kind=lookup_kind: self.choose_linked_code(kind, target))
            elif kind.startswith("choice:"):
                vals=kind.split(":",1)[1].split("|")
                w=ttk.Combobox(form,values=vals,width=25,state="readonly",justify="right",font=("Tahoma",9))
                if initial and initial.get(key) is not None:w.set(str(initial[key]))
                elif vals:w.set(vals[0])
            elif is_jalali_date_field(key):
                value=format_jalali(initial[key]) if initial and initial.get(key) else ""
                w=JalaliDateEntry(form,value=value,width=12)
            elif is_time_field(key):
                value=format_time(initial[key]) if initial and initial.get(key) else ""
                w=TimeEntry(form,value=value,width=12)
            else:
                entry_width = (8 if key in ("code", "phone", "mobile") else 18) if compact_person else 25
                w=ttk.Entry(form,width=entry_width,justify="right",font=("Tahoma",9))
                if initial and initial.get(key) is not None:w.insert(0,str(initial[key]))
            w.grid(row=row,column=pair_col,sticky="ew",padx=(2,1),pady=3)
            if key in readonly:w.configure(state="readonly")
            widgets[key]=w
            layout_col+=1
            if layout_col>=columns:
                layout_row+=1
                layout_col=0
        if isinstance(widgets.get("program_code"), LinkedCodeEntry) and isinstance(widgets.get("title"), ttk.Entry):
            title_widget = widgets["title"]
            def fill_program_description(program):
                title_widget.configure(state="normal")
                title_widget.delete(0, "end")
                title_widget.insert(0, program.get("title", ""))
                title_widget.configure(state="readonly")
            def clear_program_description():
                title_widget.configure(state="normal")
                title_widget.delete(0, "end")
                title_widget.configure(state="readonly")
            widgets["program_code"].set_on_match(fill_program_description)
            widgets["program_code"].set_on_miss(clear_program_description)
        buttons=tk.Frame(win,bg="#f7fbf8",highlightbackground="#dce7df",highlightthickness=1)
        buttons.grid(row=2,column=0,columnspan=2,sticky="ew")
        result={}
        def save():
            data={key:(w.get("1.0","end-1c").strip() if isinstance(w,tk.Text) else w.get().strip())
                  for key,w in widgets.items()}
            if on_submit is not None:
                try:
                    accepted=on_submit(data,win)
                except Exception as exc:
                    messagebox.showerror("خطا در ثبت اطلاعات",persian_error_message(exc),parent=win)
                    return
                if accepted is False:
                    return
                result["saved"]=True
            else:
                result.update(data)
            win.destroy()
        tk.Button(buttons,text="ذخیره  ✓",command=save,bg="#69b995",fg="white",
                  activebackground="#4da47c",activeforeground="white",relief="flat",
                  font=("Tahoma",10,"bold"),padx=24,pady=8,cursor="hand2").pack(side="right",padx=12,pady=9)
        tk.Button(buttons,text="انصراف",command=win.destroy,bg="#ffffff",fg="#27332d",
                  activebackground="#e8f3ec",relief="solid",bd=1,
                  font=("Tahoma",10),padx=20,pady=7,cursor="hand2").pack(side="right",padx=5,pady=9)
        canvas.bind_all("<MouseWheel>",lambda e:canvas.yview_scroll(int(-1*(e.delta/120)),"units"))
        win.wait_window()
        try:canvas.unbind_all("<MouseWheel>")
        except Exception:pass
        return result if result else None

    def choose_linked_code(self, lookup_kind, target):
        """نمایش فهرست کدها؛ انتخاب و تأیید، پنجره را می‌بندد و کد را در فرم می‌نشاند."""
        if lookup_kind == "equipment":
            title = "انتخاب کد تجهیز"
            headings = ("کد تجهیز", "نام دستگاه", "محل استقرار")
            with db() as con:
                rows = [tuple(row) for row in con.execute(
                    "SELECT code,COALESCE(name,''),COALESCE(location,'') FROM equipment ORDER BY code"
                ).fetchall()]
        elif lookup_kind == "personnel":
            title = "انتخاب کد پرسنل"
            headings = ("کد پرسنل", "نام و نام خانوادگی", "تخصص")
            with db() as con:
                rows = [tuple(row) for row in con.execute(
                    "SELECT code,COALESCE(name,''),COALESCE(specialty,'') FROM personnel ORDER BY code"
                ).fetchall()]
        elif lookup_kind == "pm_plan":
            title = "انتخاب کد برنامه پیشگیرانه"
            headings = ("شناسه ثبت برنامه تجهیز", "شرح برنامه پیشگیرانه", "کد تجهیز / موعد بعدی")
            with db() as con:
                raw_rows = con.execute("""SELECT p.plan_code,p.title,p.equipment_code,p.next_date
                    FROM pm_plans p ORDER BY p.plan_code""").fetchall()
            rows = [(r[0], r[1], f"{r[2]} / {format_jalali(r[3]) if r[3] else ''}")
                    for r in raw_rows]
        elif lookup_kind == "pm_program":
            title = "انتخاب کد شرح برنامه پیشگیرانه"
            headings = ("کد عددی شرح برنامه", "شرح برنامه", "قابل استفاده برای")
            with db() as con:
                raw_rows = con.execute("""SELECT program_code,title,'همه تجهیزات'
                    FROM pm_programs ORDER BY CAST(program_code AS INTEGER),program_code""").fetchall()
            rows = [tuple(r) for r in raw_rows]
        else:
            return

        if not rows:
            label = "تجهیزی ثبت نشده است." if lookup_kind == "equipment" else (
                "پرسنلی ثبت نشده است." if lookup_kind == "personnel" else (
                    "شرح برنامه‌ای در بانک تعریف نشده است." if lookup_kind == "pm_program" else
                    "برنامه پیشگیرانه‌ای ثبت نشده است."
                )
            )
            messagebox.showinfo("فهرست کدها", label, parent=self)
            return

        popup = tk.Toplevel(self)
        popup.title(title)
        popup.transient(self)
        center_window(popup, 760, 500)
        popup.minsize(600, 360)
        popup.grab_set()
        popup.columnconfigure(0, weight=1)
        popup.rowconfigure(2, weight=1)

        top = ttk.Frame(popup, padding=(10, 10, 10, 5))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="جست‌وجو در کد و نام:", font=("Tahoma", 9, "bold")).grid(
            row=0, column=2, padx=(5, 8), sticky="e"
        )
        search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=search_var, justify="right", font=("Tahoma", 9))
        search_entry.grid(row=0, column=1, sticky="ew")

        hint = ttk.Label(popup, text="یک ردیف را انتخاب کنید و سپس دکمه «تأیید انتخاب» را بزنید.",
                         anchor="e", font=("Tahoma", 8))
        hint.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 5))

        list_frame = ttk.Frame(popup, padding=(10, 0, 10, 5))
        list_frame.grid(row=2, column=0, sticky="nsew")
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        tree = ttk.Treeview(list_frame, columns=("code", "name", "detail"), show="headings", height=14)
        for col, heading, width in zip(("code", "name", "detail"), headings, (150, 300, 220)):
            tree.heading(col, text=heading, anchor="center")
            tree.column(col, width=width, minwidth=80, anchor="center")
        sy = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(list_frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")

        visible = {}
        def populate(*_args):
            term = search_var.get().strip().casefold()
            for item in tree.get_children():
                tree.delete(item)
            visible.clear()
            for index, row_data in enumerate(rows):
                if term and not any(term in str(value or "").casefold() for value in row_data):
                    continue
                iid = f"row_{index}"
                visible[iid] = row_data
                tree.insert("", "end", iid=iid, values=row_data)
            current_code = target.get() if target.winfo_exists() else ""
            for iid, row_data in visible.items():
                if str(row_data[0]) == str(current_code):
                    tree.selection_set(iid)
                    tree.focus(iid)
                    tree.see(iid)
                    break

        search_var.trace_add("write", populate)
        populate()

        buttons = ttk.Frame(popup, padding=(10, 5, 10, 10))
        buttons.grid(row=3, column=0, sticky="ew")
        def confirm():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("انتخاب کد", "ابتدا یک کد از فهرست انتخاب کنید.", parent=popup)
                return
            row_data = visible.get(selection[0])
            if not row_data:
                return
            if target.winfo_exists():
                target.set(str(row_data[0]))
                try:
                    target.code_entry.focus_set()
                except Exception:
                    pass
            popup.destroy()

        ttk.Button(buttons, text="تأیید انتخاب", command=confirm).pack(side="right", padx=4)
        ttk.Button(buttons, text="انصراف", command=popup.destroy).pack(side="right", padx=4)
        tree.bind("<Double-1>", lambda _event: confirm())
        search_entry.bind("<Return>", lambda _event: (tree.focus_set(), "break"))
        popup.bind("<Escape>", lambda _event: popup.destroy())
        popup.update_idletasks()
        center_window(popup, max(760, popup.winfo_reqwidth()), max(500, popup.winfo_reqheight()))
        search_entry.focus_set()
        popup.wait_window()

    def selected(self,tree):
        s=tree.selection()
        if not s:
            messagebox.showwarning("انتخاب", "ابتدا یک ردیف را انتخاب کنید."); return None
        return tree.item(s[0],"values")

    def add_equipment(self): self.equipment_form()
    def edit_equipment(self):
        v=self.selected(self.eq_tree)
        if v:
            with db() as c: r=dict(c.execute("SELECT * FROM equipment WHERE code=?",(v[0],)).fetchone())
            self.equipment_form(r)
    def equipment_dialog(self, fields, initial=None, on_submit=None):
        """فرم شناسنامه تجهیز؛ سه‌ستونه، کم‌عرض و بخش‌بندی‌شده."""
        win=tk.Toplevel(self)
        win.title("شناسنامه کامل تجهیز")
        win.transient(self)
        win.grab_set()
        sw,sh=win.winfo_screenwidth(),win.winfo_screenheight()
        center_window(win, min(1080,sw-80), min(770,sh-130))
        win.minsize(min(800,sw-40),min(520,sh-60))
        win.configure(bg="#edf2f7")
        win.columnconfigure(0,weight=1)
        win.rowconfigure(0,weight=1)
        outer=tk.Frame(win,bg="#edf2f7",padx=5,pady=5)
        outer.grid(row=0,column=0,sticky="nsew")
        outer.columnconfigure(0,weight=1)
        outer.rowconfigure(0,weight=1)
        canvas=tk.Canvas(outer,bg="#edf2f7",highlightthickness=0,bd=0)
        sb=ttk.Scrollbar(outer,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        canvas.grid(row=0,column=0,sticky="nsew")
        sb.grid(row=0,column=1,sticky="ns")
        form=tk.Frame(canvas,bg="#edf2f7",padx=7,pady=4)
        wid=canvas.create_window((0,0),window=form,anchor="nw")
        for c in range(6):
            form.columnconfigure(c,weight=1 if c in (0,2,4) else 0,
                                 minsize=135 if c in (0,2,4) else 100)
        form.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(wid,width=e.width))
        widgets={}

        def field(key,label,row,col):
            tk.Label(form,text=label,bg="#edf2f7",fg="#17365d",font=("Tahoma",9),
                     anchor="e",justify="right",wraplength=145).grid(
                         row=row,column=col+1,sticky="w",padx=(1,2),pady=3)
            if is_jalali_date_field(key):
                value=format_jalali(initial[key]) if initial and initial.get(key) else ""
                w=JalaliDateEntry(form,value=value,width=11)
            elif is_time_field(key):
                value=format_time(initial[key]) if initial and initial.get(key) else ""
                w=TimeEntry(form,value=value,width=11)
            else:
                w=ttk.Entry(form,font=("Tahoma",9),justify="right",width=17)
                if initial and initial.get(key) is not None:w.insert(0,str(initial[key]))
            w.grid(row=row,column=col,sticky="ew",padx=(2,1),pady=3)
            widgets[key]=w

        def section(title,row):
            tk.Label(form,text=title,bg="#dce8f2",fg="#17365d",font=("Tahoma",9,"bold"),
                     anchor="e",padx=8,pady=4).grid(row=row,column=0,columnspan=6,sticky="ew",pady=(7,2))

        def textfield(key,label,row):
            # کادرهای متنی به جای تمام عرض، حدود دوسوم فرم را می‌گیرند و سه خط دارند.
            tk.Label(form,text=label,bg="#edf2f7",fg="#17365d",font=("Tahoma",9),
                     anchor="e",justify="right").grid(row=row,column=0,columnspan=4,sticky="e",padx=6,pady=(3,1))
            w=tk.Text(form,height=3,font=("Tahoma",9),wrap="word",bg="white",fg="#172b4d",relief="solid",bd=1)
            w.tag_configure("rtl",justify="right")
            w.grid(row=row+1,column=0,columnspan=4,sticky="ew",padx=6,pady=(0,3))
            if initial and initial.get(key):w.insert("1.0",str(initial[key]),"rtl")
            widgets[key]=w

        # مشخصات پایه در سه گروه کنار هم
        field("code","کد تجهیز *",0,0); field("name","نام دستگاه *",0,2); field("category","گروه تجهیز",0,4)
        field("location","محل استقرار",1,0); field("maker","سازنده / برند",1,2); field("model","مدل",1,4)
        field("serial","شماره سریال",2,0); field("install_date","تاریخ نصب",2,2)
        section("توضیحات عمومی تجهیز",3); textfield("description","شرح کلی تجهیز",4)
        row=6
        section("مشخصات برق و موتور",row); row+=1
        electrical=[
            ("phase","تعداد فاز / نوع برق"),("voltage_v","ولتاژ نامی (ولت)"),
            ("power_kw","توان (کیلووات)"),("frequency_hz","فرکانس (هرتز)"),
            ("rpm","سرعت (دور بر دقیقه)"),("current_a","جریان نامی (آمپر)"),
            ("electrical_protection","حفاظت‌های برقی"),("motor_type","نوع موتور / محرک"),
            ("electrical_panel","تابلو / شماره تابلو"),("control_voltage","ولتاژ مدار فرمان")]
        for i,(key,label) in enumerate(electrical):
            if i and i%3==0: row+=1
            field(key,label,row,(i%3)*2)
        row+=1
        textfield("electrical_notes","سایر مشخصات برقی و نکات سیم‌کشی",row); row+=2
        section("مشخصات روانکاری",row); row+=1
        lubrication=[("lubricant_type","نوع روان‌کننده"),("lubricant_grade","گرید / استاندارد روان‌کننده"),
                     ("lubrication_interval","دوره و تناوب روانکاری"),("lubricant_capacity","حجم یا مقدار مصرف")]
        for i,(key,label) in enumerate(lubrication):
            if i and i%3==0: row+=1
            field(key,label,row,(i%3)*2)
        row+=1
        textfield("lubrication_points","نقاط روانکاری / محل مصرف",row); row+=2
        textfield("lubrication_notes","نکات و دستورالعمل روانکاری",row); row+=2
        section("اطلاعات سازنده و پشتیبانی",row); row+=1
        support=[("supplier_company","شرکت سازنده / تأمین‌کننده"),
                 ("support_company","شرکت پشتیبان / خدمات‌دهنده"),
                 ("support_contact","نام کارشناس پشتیبانی"),
                 ("support_phone","تلفن پشتیبانی"),
                 ("support_contract","شماره و مدت قرارداد پشتیبانی")]
        for i,(key,label) in enumerate(support):
            if i and i%3==0: row+=1
            field(key,label,row,(i%3)*2)
        row+=1
        textfield("support_notes","شرح خدمات، ضمانت و سایر اطلاعات پشتیبانی",row)

        buttons=tk.Frame(win,bg="#edf2f7",padx=8,pady=5)
        buttons.grid(row=1,column=0,sticky="ew")
        result={}
        def save():
            data={key:(w.get("1.0","end-1c").strip() if isinstance(w,tk.Text) else w.get().strip())
                  for key,w in widgets.items()}
            if on_submit is not None:
                try:
                    accepted=on_submit(data,win)
                except Exception as exc:
                    messagebox.showerror("خطا در ثبت اطلاعات",persian_error_message(exc),parent=win)
                    return
                if accepted is False:
                    return
                result["saved"]=True
            else:
                result.update(data)
            win.destroy()
        ttk.Button(buttons,text="ذخیره اطلاعات",command=save).pack(side="right",padx=4)
        ttk.Button(buttons,text="انصراف",command=win.destroy).pack(side="right",padx=4)
        win.wait_window()
        return result if result else None

    def equipment_form(self,r=None):
        fields=[
            ("code","کد تجهیز *","entry"),("name","نام دستگاه *","entry"),
            ("location","محل استقرار","entry"),("category","گروه تجهیز","entry"),
            ("maker","سازنده / برند","entry"),("model","مدل","entry"),
            ("serial","شماره سریال","entry"),("install_date","تاریخ نصب (مثلاً 1405/01/01)","entry"),
            ("description","توضیحات عمومی تجهیز","text"),
            ("voltage_v","ولتاژ نامی (ولت)","entry"),("phase","تعداد فاز / نوع برق","entry"),
            ("frequency_hz","فرکانس (هرتز)","entry"),("power_kw","توان (کیلووات)","entry"),
            ("current_a","جریان نامی (آمپر)","entry"),("rpm","سرعت (دور بر دقیقه)","entry"),
            ("motor_type","نوع موتور / محرک","entry"),("electrical_protection","حفاظت‌های برقی (فیوز، بی‌متال،…)","entry"),
            ("control_voltage","ولتاژ مدار فرمان","entry"),("electrical_panel","تابلو / شماره تابلو","entry"),
            ("electrical_notes","سایر مشخصات برقی و نکات سیم‌کشی","text"),
            ("lubricant_type","نوع روان‌کننده (روغن / گریس)","entry"),("lubricant_grade","گرید / استاندارد روان‌کننده","entry"),
            ("lubricant_capacity","حجم یا مقدار مصرف","entry"),("lubrication_points","نقاط روانکاری / محل مصرف","text"),
            ("lubrication_interval","دوره و تناوب روانکاری","entry"),("lubrication_notes","نکات و دستورالعمل روانکاری","text"),
            ("supplier_company","شرکت سازنده / تأمین‌کننده","entry"),("support_company","شرکت پشتیبان / خدمات‌دهنده","entry"),
            ("support_contact","نام کارشناس / رابط پشتیبانی","entry"),("support_phone","تلفن پشتیبانی","entry"),
            ("support_contract","شماره و مدت قرارداد پشتیبانی","entry"),("support_notes","شرح خدمات، ضمانت و سایر اطلاعات پشتیبانی","text")
        ]
        def save_equipment(d,form_win):
            if not d.get("code") or not d.get("name"):
                messagebox.showerror("اطلاعات ناقص","کد تجهیز و نام دستگاه الزامی است.",parent=form_win)
                return False
            try:
                install_date=parse_jalali(d.get("install_date",""),allow_empty=True)
                keys=[f[0] for f in fields]
                with db() as c:
                    if r:
                        update_cols=keys[1:]
                        update_values=[d[k] for k in update_cols]
                        update_values[update_cols.index("install_date")]=install_date
                        c.execute("UPDATE equipment SET "+",".join(k+"=?" for k in update_cols)+" WHERE code=?",
                                  tuple(update_values)+(r["code"],))
                    else:
                        values=[d[k] for k in keys]
                        values[keys.index("install_date")]=install_date
                        c.execute("INSERT INTO equipment("+",".join(keys)+") VALUES("+",".join("?" for _ in keys)+")",values)
                self.refresh_all()
                return True
            except ValueError as exc:
                messagebox.showerror("تاریخ نامعتبر",persian_error_message(exc),parent=form_win)
                return False
            except sqlite3.IntegrityError:
                messagebox.showerror("خطا","کد تجهیز تکراری است یا در اطلاعات دیگر استفاده شده است.",parent=form_win)
                return False
            except Exception as exc:
                messagebox.showerror("خطا در ذخیره تجهیز",persian_error_message(exc),parent=form_win)
                return False
        self.equipment_dialog(fields,r,on_submit=save_equipment)
    def delete_equipment(self):
        v=self.selected(self.eq_tree)
        if v and messagebox.askyesno("حذف","تجهیز انتخاب‌شده حذف شود؟"):
            try:
                with db() as c:c.execute("DELETE FROM equipment WHERE code=?",(v[0],))
                self.refresh_all()
            except sqlite3.IntegrityError:messagebox.showerror("امکان حذف نیست","برای این تجهیز برنامه یا دستورکار ثبت شده است.")

    def add_person(self):self.person_form()
    def edit_person(self):
        v=self.selected(self.person_tree)
        if v:
            with db() as c:r=dict(c.execute("SELECT * FROM personnel WHERE code=?",(v[0],)).fetchone())
            self.person_form(r)
    def person_form(self,r=None):
        def save_person(d,form_win):
            if not d.get("code") or not d.get("name"):
                messagebox.showerror("اطلاعات ناقص","کد و نام پرسنل الزامی است.",parent=form_win)
                return False
            try:
                with db() as c:
                    if r:
                        c.execute("UPDATE personnel SET code=?,name=?,phone=?,mobile=?,specialty=?,notes=? WHERE code=?",
                            (d["code"],d["name"],d["phone"],d.get("mobile",""),d["specialty"],d["notes"],r["code"]))
                    else:
                        c.execute("INSERT INTO personnel(code,name,phone,mobile,specialty,notes) VALUES(?,?,?,?,?,?)",
                            tuple(d.get(k,"") for k in ["code","name","phone","mobile","specialty","notes"]))
                self.refresh_all()
                return True
            except sqlite3.IntegrityError:
                messagebox.showerror("کد تکراری","کد پرسنلی تکراری است.",parent=form_win)
                return False
            except Exception as exc:
                messagebox.showerror("خطا در ذخیره پرسنل",persian_error_message(exc),parent=form_win)
                return False
        self.dialog("اطلاعات پرسنل",[("code","کد پرسنل *","entry"),("name","نام و نام خانوادگی *","entry"),
            ("phone","تلفن ثابت *","entry"),("mobile","تلفن همراه *","entry"),
            ("specialty","تخصص *","entry"),("notes","توضیحات تکمیلی","text")],
            r,columns=2,text_height=2,on_submit=save_person)
    def delete_person(self):
        v=self.selected(self.person_tree)
        if v and messagebox.askyesno("حذف","پرسنل انتخاب‌شده حذف شود؟"):
            with db() as c:c.execute("DELETE FROM personnel WHERE code=?",(v[0],))
            self.refresh_all()

    def equipment_codes(self):
        with db() as c:return [x[0] for x in c.execute("SELECT code FROM equipment ORDER BY code")]
    def person_codes(self):
        with db() as c:return [x[0] for x in c.execute("SELECT code FROM personnel ORDER BY code")]

    def next_plan_code(self):
        """شناسه یکتای ثبت برنامه برای هر تجهیز؛ مستقل از کد مشترک شرح برنامه."""
        with db() as c:
            values=[str(row[0]).strip() for row in c.execute("SELECT plan_code FROM pm_plans")]
        numeric=[int(value) for value in values if value.isdigit()]
        next_id=max(numeric, default=0)+1
        while str(next_id) in values:
            next_id+=1
        return str(next_id)

    def next_program_code(self):
        """تولید کد عددی بعدی برای بانک مشترک شرح برنامه‌ها."""
        with db() as c:
            values=[str(row[0]).strip() for row in c.execute("SELECT program_code FROM pm_programs")]
        numeric=[int(value) for value in values if value.isdigit()]
        next_id=max(numeric, default=1000)+1
        while str(next_id) in values:
            next_id+=1
        return str(next_id)

    def add_program(self):
        self.program_form()

    def edit_program(self):
        v=self.selected(self.program_tree)
        if v:
            with db() as c:
                row=c.execute("SELECT * FROM pm_programs WHERE program_code=?",(v[0],)).fetchone()
            if row:
                self.program_form(dict(row))

    def program_form(self,r=None):
        initial=dict(r or {})
        initial.setdefault("program_code",self.next_program_code())
        def save_program(d,form_win):
            code=(d.get("program_code") or "").strip()
            title=(d.get("title") or "").strip()
            if not code.isdigit():
                messagebox.showerror("کد نامعتبر","کد شرح برنامه باید فقط عدد باشد؛ مانند 1001.",parent=form_win)
                return False
            if not title:
                messagebox.showerror("شرح ناقص","شرح برنامه پیشگیرانه را وارد کنید.",parent=form_win)
                return False
            try:
                with db() as c:
                    if r:
                        old_code=str(r.get("program_code") or "")
                        c.execute("UPDATE pm_programs SET program_code=?,title=? WHERE program_code=?",
                                  (code,title,old_code))
                        c.execute("UPDATE pm_plans SET program_code=?,title=? WHERE program_code=?",
                                  (code,title,old_code))
                    else:
                        c.execute("INSERT INTO pm_programs(program_code,title) VALUES(?,?)",(code,title))
                self.refresh_all()
                return True
            except sqlite3.IntegrityError:
                messagebox.showerror("کد تکراری","این کد شرح برنامه قبلاً تعریف شده است. کد عددی دیگری وارد کنید.",parent=form_win)
                return False
            except Exception as exc:
                messagebox.showerror("خطا در ذخیره شرح برنامه",persian_error_message(exc),parent=form_win)
                return False
        self.dialog("برنامه‌های پیشگیرانه",[
            ("program_code","کد عددی شرح برنامه *","plain"),
            ("title","شرح برنامه پیشگیرانه *","text")],initial,columns=2,text_height=4,on_submit=save_program)
    def delete_program(self):
        v=self.selected(self.program_tree)
        if not v:return
        with db() as c:
            used=c.execute("SELECT COUNT(*) FROM pm_plans WHERE program_code=?",(v[0],)).fetchone()[0]
        if used:
            messagebox.showwarning("امکان حذف نیست",
                f"این شرح برنامه برای {used} تجهیز استفاده شده است. ابتدا برنامه‌های وابسته را تغییر دهید یا حذف کنید.")
            return
        if messagebox.askyesno("حذف شرح برنامه","شرح برنامه انتخاب‌شده از بانک حذف شود؟"):
            with db() as c:c.execute("DELETE FROM pm_programs WHERE program_code=?",(v[0],))
            self.refresh_all()

    def add_plan(self):self.plan_form()
    def edit_plan(self):
        v=self.selected(self.plan_tree)
        if v:
            with db() as c:r=dict(c.execute("SELECT * FROM pm_plans WHERE plan_code=?",(v[0],)).fetchone())
            self.plan_form(r)

    def plan_form(self,r=None):
        codes=self.equipment_codes()
        if not codes:
            messagebox.showwarning("تجهیزات","ابتدا تجهیزات را ثبت کنید.")
            return
        with db() as c:
            program_count=c.execute("SELECT COUNT(*) FROM pm_programs").fetchone()[0]
        if not program_count:
            messagebox.showwarning("بانک شرح برنامه‌ها",
                "ابتدا وارد صفحه «بانک شرح برنامه‌ها» شوید و شرح برنامه را همراه کد عددی تعریف کنید.")
            return
        initial=dict(r or {})
        initial.setdefault("plan_code",self.next_plan_code())
        initial.setdefault("next_date",jalali_today())
        def save_plan(d,form_win):
            if not d.get("plan_code") or not d.get("equipment_code") or not d.get("program_code"):
                messagebox.showerror("اطلاعات ناقص","انتخاب تجهیز و وارد کردن کد معتبر شرح برنامه الزامی است.",parent=form_win)
                return False
            if not d["plan_code"].isdigit() and not (r and d["plan_code"]==str(r.get("plan_code",""))):
                messagebox.showerror("شناسه نامعتبر","شناسه ثبت جدید باید عددی باشد.",parent=form_win)
                return False
            if not d["program_code"].isdigit():
                messagebox.showerror("کد نامعتبر","کد شرح برنامه باید فقط عدد باشد.",parent=form_win)
                return False
            try:
                interval=int(d["interval_days"])
                next_date=parse_jalali(d["next_date"])
                last_date=parse_jalali(d["last_date"],allow_empty=True)
                if interval<1:
                    raise ValueError("دوره تکرار باید عدد مثبت باشد.")
                if d["equipment_code"] not in self.equipment_codes():
                    raise ValueError("کد تجهیز در شناسنامه تجهیزات ثبت نشده است.")
                if d["assigned_to"] and d["assigned_to"] not in self.person_codes():
                    raise ValueError("کد پرسنل مسئول در فهرست پرسنل ثبت نشده است.")
                with db() as c:
                    program=c.execute("SELECT title FROM pm_programs WHERE program_code=?",(d["program_code"],)).fetchone()
                    if not program:
                        raise ValueError("کد شرح برنامه در بانک برنامه‌های پیشگیرانه تعریف نشده است.")
                    title=program[0]
                    if r:
                        old_plan_code=r.get("plan_code") or ""
                        if old_plan_code and old_plan_code!=d["plan_code"]:
                            c.execute("UPDATE orders SET pm_plan_code=? WHERE pm_plan_code=?",(d["plan_code"],old_plan_code))
                            c.execute("UPDATE history SET pm_plan_code=? WHERE pm_plan_code=?",(d["plan_code"],old_plan_code))
                        c.execute("""UPDATE pm_plans SET plan_code=?,program_code=?,title=?,equipment_code=?,interval_days=?,last_date=?,next_date=?,assigned_to=?,approver=?,instructions=? WHERE id=?""",
                            (d["plan_code"],d["program_code"],title,d["equipment_code"],interval,last_date,next_date,d["assigned_to"],d["approver"],d["instructions"],r["id"]))
                    else:
                        c.execute("""INSERT INTO pm_plans(plan_code,program_code,title,equipment_code,interval_days,last_date,next_date,assigned_to,approver,instructions) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                            (d["plan_code"],d["program_code"],title,d["equipment_code"],interval,last_date,next_date,d["assigned_to"],d["approver"],d["instructions"]))
                self.refresh_all()
                return True
            except sqlite3.IntegrityError:
                messagebox.showerror("کد تکراری","شناسه این ثبت برای تجهیز قبلاً استفاده شده است.",parent=form_win)
                return False
            except Exception as exc:
                messagebox.showerror("خطا در ثبت برنامه",persian_error_message(exc),parent=form_win)
                return False
        self.dialog("برنامه پیشگیرانه",[
            ("plan_code","شناسه","entry"),
            ("assigned_to","کد پرسنل مسئول","entry"),
            ("equipment_code","انتخاب کد تجهیز *","entry"),
            ("program_code","کد شرح برنامه *","entry"),
            ("title","نام برنامه","entry"),
            ("last_date","آخرین تاریخ انجام","entry"),
            ("next_date","موعد بعدی *","entry"),
            ("interval_days","دوره تکرار به روز *","entry"),
            ("approver","تأییدکننده","entry"),
            ("instructions","شرح برنامه *","text")],
            initial,readonly=("plan_code","title"),columns=5,text_height=3,on_submit=save_plan)
    def delete_plan(self):
        v=self.selected(self.plan_tree)
        if v and messagebox.askyesno("حذف","برنامه پیشگیرانه حذف شود؟"):
            with db() as c:c.execute("DELETE FROM pm_plans WHERE plan_code=?",(v[0],))
            self.refresh_all()

    def next_order_no(self,c):
        return "WO-"+jalali_today().replace("/","")+"-"+str(c.execute("SELECT COUNT(*) FROM orders").fetchone()[0]+1).zfill(3)
    def order_dialog(self, title, fields, initial=None, on_submit=None):
        """فرم ثبت درخواست و دستورکار؛ سه‌ستونه و کم‌عرض."""
        win=tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.grab_set()
        sw,sh=win.winfo_screenwidth(),win.winfo_screenheight()
        center_window(win, min(1060,sw-80), min(770,sh-130))
        win.minsize(min(780,sw-40),min(510,sh-60))
        win.configure(bg="#edf2f7")
        win.columnconfigure(0,weight=1)
        win.rowconfigure(0,weight=1)
        outer=tk.Frame(win,bg="#edf2f7",padx=5,pady=5)
        outer.grid(row=0,column=0,sticky="nsew")
        outer.columnconfigure(0,weight=1)
        outer.rowconfigure(0,weight=1)
        canvas=tk.Canvas(outer,bg="#edf2f7",highlightthickness=0,bd=0)
        sb=ttk.Scrollbar(outer,orient="vertical",command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        canvas.grid(row=0,column=0,sticky="nsew")
        sb.grid(row=0,column=1,sticky="ns")
        form=tk.Frame(canvas,bg="#edf2f7",padx=7,pady=4)
        wid=canvas.create_window((0,0),window=form,anchor="nw")
        for c in range(6):
            form.columnconfigure(c,weight=1 if c in (0,2,4) else 0,
                                 minsize=135 if c in (0,2,4) else 100)
        form.bind("<Configure>",lambda e:canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",lambda e:canvas.itemconfigure(wid,width=e.width))
        widgets={}
        row=0
        col=0

        def section(txt):
            nonlocal row,col
            tk.Label(form,text=txt,bg="#dce8f2",fg="#17365d",font=("Tahoma",9,"bold"),
                     anchor="e",padx=8,pady=4).grid(row=row,column=0,columnspan=6,sticky="ew",pady=(7,2))
            row+=1
            col=0

        section("مشخصات اصلی دستورکار")
        for key,label,kind in fields:
            if kind=="text":
                if col:
                    row+=1
                col=0
                tk.Label(form,text=label,bg="#edf2f7",fg="#17365d",font=("Tahoma",9),
                         anchor="e",justify="right",wraplength=560).grid(
                             row=row,column=0,columnspan=4,sticky="e",padx=6,pady=(3,1))
                w=tk.Text(form,height=3,font=("Tahoma",9),wrap="word",bg="white",fg="#172b4d",relief="solid",bd=1)
                w.tag_configure("rtl",justify="right")
                w.grid(row=row+1,column=0,columnspan=4,sticky="ew",padx=6,pady=(0,3))
                if initial and initial.get(key):w.insert("1.0",str(initial[key]),"rtl")
                widgets[key]=w
                row+=2
                col=0
                if key=="request_description":section("شرح و ارجاع درخواست")
                elif key=="failure_cause":section("شرح فنی و خرابی")
            else:
                pair=col*2
                tk.Label(form,text=label,bg="#edf2f7",fg="#17365d",font=("Tahoma",9),
                         anchor="e",justify="right",wraplength=145).grid(
                             row=row,column=pair+1,sticky="w",padx=(1,2),pady=3)
                lookup_kind = linked_lookup_kind(key)
                if lookup_kind:
                    value = initial.get(key, "") if initial else ""
                    w=LinkedCodeEntry(form,lookup_kind,value=value,width=10)
                    w.set_picker(lambda target=w, kind=lookup_kind: self.choose_linked_code(kind, target))
                elif kind.startswith("choice:"):
                    vals=kind.split(":",1)[1].split("|")
                    w=ttk.Combobox(form,values=vals,font=("Tahoma",9),state="readonly",justify="right",width=13)
                    if initial and initial.get(key) is not None:w.set(str(initial[key]))
                    elif vals:w.set(vals[0])
                elif is_jalali_date_field(key):
                    value=format_jalali(initial[key]) if initial and initial.get(key) else ""
                    w=JalaliDateEntry(form,value=value,width=11)
                elif is_time_field(key):
                    value=format_time(initial[key]) if initial and initial.get(key) else ""
                    w=TimeEntry(form,value=value,width=11)
                else:
                    w=ttk.Entry(form,font=("Tahoma",9),justify="right",width=17)
                    if initial and initial.get(key) is not None:w.insert(0,str(initial[key]))
                w.grid(row=row,column=pair,sticky="ew",padx=(2,1),pady=3)
                widgets[key]=w
                col+=1
                if col>=3:
                    row+=1
                    col=0
        if col:row+=1
        if isinstance(widgets.get("pm_plan_code"), LinkedCodeEntry):
            def fill_from_plan(plan):
                def put(key, value):
                    target=widgets.get(key)
                    if target is None or value is None:
                        return
                    if isinstance(target,(LinkedCodeEntry,JalaliDateEntry,TimeEntry)):
                        target.set(value)
                    elif isinstance(target,tk.Text):
                        target.delete("1.0","end"); target.insert("1.0",str(value))
                    elif isinstance(target,ttk.Combobox):
                        target.set(str(value))
                    else:
                        target.delete(0,"end"); target.insert(0,str(value))
                put("order_type","پیشگیرانه")
                put("title",plan.get("title",""))
                put("equipment_code",plan.get("equipment_code",""))
                put("assigned_to",plan.get("assigned_to", ""))
                put("description",plan.get("instructions", ""))
                put("due_date",plan.get("next_date", ""))
            widgets["pm_plan_code"].set_on_match(fill_from_plan)
        buttons=tk.Frame(win,bg="#edf2f7",padx=8,pady=5)
        buttons.grid(row=1,column=0,sticky="ew")
        result={}
        def finish_form(print_after_save=False):
            # تا زمانی که اعتبارسنجی و ذخیره موفق نشده، پنجره و تمام ورودی‌ها حفظ می‌شوند.
            data={key:(w.get("1.0","end-1c").strip() if isinstance(w,tk.Text) else w.get().strip())
                  for key,w in widgets.items()}
            data["__print_after_save__"] = bool(print_after_save)
            if on_submit is not None:
                try:
                    accepted=on_submit(data,win)
                except Exception as exc:
                    messagebox.showerror("خطا در ثبت دستورکار",persian_error_message(exc),parent=win)
                    return
                if accepted is False:
                    return
                result["saved"]=True
            else:
                result.update(data)
            win.destroy()
        ttk.Button(buttons,text="چاپ و ذخیره",command=lambda:finish_form(True)).pack(side="right",padx=4)
        ttk.Button(buttons,text="ذخیره دستورکار",command=lambda:finish_form(False)).pack(side="right",padx=4)
        ttk.Button(buttons,text="انصراف",command=win.destroy).pack(side="right",padx=4)
        win.wait_window()
        return result if result else None

    def add_order(self):
        if not self.equipment_codes():
            messagebox.showwarning("تجهیزات","ابتدا تجهیزات را ثبت کنید.")
            return
        def save_order(d,form_win):
            print_after_save=bool(d.pop("__print_after_save__",False))
            if not d.get("title"):
                messagebox.showerror("اطلاعات ناقص","عنوان درخواست الزامی است.",parent=form_win)
                return False
            try:
                created_date=parse_jalali(d["created_date"])
                due_date=parse_jalali(d["due_date"],allow_empty=True)
                received_date=parse_jalali(d["received_date"],allow_empty=True)
                referral_date=parse_jalali(d["referral_date"],allow_empty=True)
            except Exception:
                messagebox.showerror("تاریخ نامعتبر","تاریخ را به شکل شمسی ۱۴۰۵/۰۹/۱۸ وارد کنید.",parent=form_win)
                return False
            plan_code=(d.get("pm_plan_code") or "").strip()
            if plan_code:
                with db() as c:
                    plan=c.execute("SELECT * FROM pm_plans WHERE plan_code=?",(plan_code,)).fetchone()
                if not plan:
                    messagebox.showerror("برنامه پیشگیرانه","کد برنامه واردشده در سیستم ثبت نشده است.",parent=form_win)
                    return False
                plan=dict(plan)
                d["order_type"]="پیشگیرانه"
                d["equipment_code"]=plan["equipment_code"]
                d["title"]=plan["title"]
                d["assigned_to"]=plan.get("assigned_to") or ""
                d["description"]=plan.get("instructions") or d.get("description","")
                due_date=plan.get("next_date") or due_date
            if d["equipment_code"] not in self.equipment_codes():
                messagebox.showerror("کد تجهیز نامعتبر","کد تجهیز در شناسنامه تجهیزات ثبت نشده است.",parent=form_win)
                return False
            if d.get("assigned_to") and d["assigned_to"] not in self.person_codes():
                messagebox.showerror("کد پرسنل نامعتبر","کد پرسنل مسئول در فهرست پرسنل ثبت نشده است.",parent=form_win)
                return False
            try:
                with db() as c:
                    no=self.next_order_no(c)
                    request_no=(d.get("request_no") or "").strip() or no
                    c.execute("""INSERT INTO orders(
                        order_no,order_type,equipment_code,title,created_date,due_date,priority,assigned_to,
                        description,failure_cause,requester,approver,pm_plan_code,unit_name,request_no,request_description,
                        requester_signature,unit_manager,unit_manager_signature,received_date,received_time,
                        work_type,team_members,referral_date,maintenance_supervisor,maintenance_supervisor_signature)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (no,{"اضطراری":"EM","پیشگیرانه":"PM","PM":"PM","EM":"EM"}.get(d["order_type"],d["order_type"]),
                         d["equipment_code"],d["title"],created_date,due_date,d["priority"],d["assigned_to"],
                         d["description"],d["failure_cause"],d["requester"],d["unit_manager"],plan_code,
                         d["unit_name"],request_no,d["request_description"],"",d["unit_manager"],"",
                         received_date,d["received_time"],d["work_type"],d["team_members"],referral_date,
                         d["maintenance_supervisor"],""))
                    saved_order=c.execute("SELECT * FROM orders WHERE order_no=?",(no,)).fetchone()
                self.refresh_all()
            except Exception as exc:
                messagebox.showerror("خطا در ثبت درخواست",persian_error_message(exc),parent=form_win)
                return False
            if print_after_save and saved_order:
                try:
                    self._print_order_record(dict(saved_order),completed=False)
                except Exception as exc:
                    # درخواست ثبت شده است؛ خطای چاپ نباید باعث ثبت دوباره همان درخواست شود.
                    messagebox.showerror("خطا در چاپ",persian_error_message(exc),parent=form_win)
            return True
        self.order_dialog("ثبت درخواست و ارجاع دستورکار",[
            ("unit_name","نام واحد","entry"),
            ("equipment_code","کد دستگاه *","entry"),
            ("pm_plan_code","شناسه ثبت برنامه برای تجهیز (برای دستورکار)","entry"),
            ("request_no","شماره درخواست (در صورت نیاز دستی وارد کنید)","entry"),
            ("order_type","نوع اقدام","choice:اضطراری|پیشگیرانه"),
            ("title","عنوان درخواست *","entry"),
            ("request_description","شرح درخواست","text"),
            ("created_date","تاریخ درخواست شمسی","entry"),
            ("requester","نام درخواست‌کننده","entry"),
            ("unit_manager","نام مدیر واحد","entry"),
            ("received_date","تاریخ دریافت دستورکار شمسی","entry"),
            ("received_time","ساعت دریافت دستورکار","entry"),
            ("work_type","نوع کار","choice:برق|مکانیک|تأسیسات"),
            ("team_members","اعضای تیم اجرایی","text"),
            ("referral_date","تاریخ ارجاع شمسی","entry"),
            ("maintenance_supervisor","نام سرپرست / مدیر نت","entry"),
            ("due_date","تاریخ سررسید شمسی","entry"),
            ("priority","اولویت","choice:عادی|مهم|فوری"),
            ("assigned_to","کد پرسنل مسئول","entry"),
            ("failure_cause","علت خرابی","text"),
            ("description","شرح خرابی / دستورالعمل","text")],
            {"created_date":jalali_today(),"received_date":jalali_today(),
             "referral_date":jalali_today(),"due_date":jalali_today(),
             "order_type":"اضطراری","work_type":"برق","priority":"عادی"},
            on_submit=save_order)
    def complete_order(self):
        v=self.selected(self.order_tree)
        if not v:return
        with db() as c:
            row=c.execute("SELECT * FROM orders WHERE id=?",(v[0],)).fetchone()
        if not row:return
        r=dict(row)
        default_person=r.get("assigned_to") or ""
        def save_completion(d,form_win):
            people=self.person_codes()
            try:
                completed_date=parse_jalali(d["completed_date"])
                work_start_date=parse_jalali(d["work_start_date"],allow_empty=True)
                work_end_date=parse_jalali(d["work_end_date"],allow_empty=True)
                downtime=float(d["downtime_hours"] or 0);cost=float(d["maintenance_cost"] or 0)
                work_hours=float(d["work_hours"] or 0);overtime=float(d["overtime_hours"] or 0)
                if any(not math.isfinite(x) or x<0 for x in (downtime,cost,work_hours,overtime)):
                    raise ValueError()
            except Exception:
                messagebox.showerror("اطلاعات نامعتبر","تاریخ شمسی نامعتبر است؛ مدت توقف، هزینه و ساعت‌های کار باید عدد صفر یا بیشتر باشند.",parent=form_win)
                return False
            if not (d.get("personnel_code") or "").strip() or d.get("personnel_code") not in people:
                messagebox.showerror("اطلاعات ناقص","انتخاب پرسنل انجام‌دهنده کار الزامی است. دستورکار هنوز باز می‌ماند.",parent=form_win)
                return False
            if not (d.get("work_done") or "").strip():
                messagebox.showerror("اطلاعات ناقص","شرح اقدامات انجام‌شده را وارد کنید. دستورکار هنوز باز می‌ماند.",parent=form_win)
                return False
            if not (d.get("activity") or "").strip():
                messagebox.showerror("اطلاعات ناقص","شرح فعالیت پرسنل الزامی است. دستورکار هنوز باز می‌ماند.",parent=form_win)
                return False
            if work_hours+overtime<=0:
                messagebox.showerror("ساعت کار نامعتبر","جمع ساعت کار عادی و اضافه‌کاری باید بیشتر از صفر باشد.",parent=form_win)
                return False
            try:
                with db() as c:
                    daily=c.execute("SELECT COALESCE(SUM(work_hours+overtime_hours),0) FROM personnel_work WHERE work_date=? AND personnel_code=?",
                                    (completed_date,d["personnel_code"])).fetchone()[0]
                    if float(daily or 0)+work_hours+overtime>24.0000001:
                        messagebox.showerror("محدودیت ساعت کارکرد",
                            f"جمع ساعت کارکرد نباید بیشتر از ۲۴ ساعت باشد.\nکارکرد قبلی: {float(daily or 0):g} ساعت\nکارکرد جدید: {work_hours+overtime:g} ساعت",parent=form_win)
                        return False
                    cols=["order_no","order_type","equipment_code","title","created_date","completed_date","assigned_to","description","failure_cause","work_done","requester","approver","action_result","downtime_hours","maintenance_cost","pm_plan_code",
                          "unit_name","request_no","request_description","requester_signature","unit_manager","unit_manager_signature","received_date","received_time","work_type","team_members","referral_date","maintenance_supervisor","maintenance_supervisor_signature",
                          "work_start_date","work_start_time","work_end_date","work_responsible","handover_manager","handover_manager_signature","handover_receiver","handover_receiver_signature","handover_unit"]
                    # فیلدهای اختیاری فرم با get خوانده می‌شوند تا KeyError رخ ندهد
                    work_start_time = ""
                    try:
                        work_start_time = parse_time(d.get("work_start_time", ""), allow_empty=True)
                    except ValueError as time_exc:
                        messagebox.showerror("ساعت نامعتبر", str(time_exc), parent=form_win)
                        return False
                    vals=[r.get("order_no"),r.get("order_type"),r.get("equipment_code"),r.get("title"),r.get("created_date"),completed_date,r.get("assigned_to"),r.get("description"),r.get("failure_cause"),d.get("work_done",""),r.get("requester"),r.get("unit_manager") or r.get("approver"),d.get("action_result",""),downtime,cost,r.get("pm_plan_code"),
                          r.get("unit_name"),r.get("request_no"),r.get("request_description"),r.get("requester_signature"),r.get("unit_manager"),r.get("unit_manager_signature"),r.get("received_date"),r.get("received_time"),r.get("work_type"),r.get("team_members"),r.get("referral_date"),r.get("maintenance_supervisor"),r.get("maintenance_supervisor_signature"),
                          work_start_date,work_start_time,work_end_date,d.get("work_responsible",""),d.get("handover_manager",""),d.get("handover_manager_signature",""),d.get("handover_receiver",""),d.get("handover_receiver_signature",""),d.get("handover_unit","")]
                    c.execute(f"INSERT INTO history({','.join(cols)}) VALUES({','.join(['?']*len(cols))})",vals)
                    c.execute("INSERT INTO personnel_work(work_date,personnel_code,equipment_code,order_no,activity,work_hours,overtime_hours,notes) VALUES(?,?,?,?,?,?,?,?)",
                        (completed_date,d.get("personnel_code"),r.get("equipment_code"),r.get("order_no"),d.get("activity"),work_hours,overtime,"ثبت از فرم تکمیل دستورکار"))
                    c.execute("DELETE FROM orders WHERE id=?",(r["id"],))
                    if r["order_type"]=="PM":
                        if r.get("pm_plan_code"):
                            plan=c.execute("SELECT * FROM pm_plans WHERE plan_code=?",(r["pm_plan_code"],)).fetchone()
                        else:
                            plan=c.execute("SELECT * FROM pm_plans WHERE equipment_code=? AND title=?",(r["equipment_code"],r["title"])).fetchone()
                        if plan:
                            nxt=(date.fromisoformat(completed_date)+timedelta(days=plan["interval_days"])).isoformat()
                            c.execute("UPDATE pm_plans SET last_date=?,next_date=? WHERE id=?",(completed_date,nxt,plan["id"]))
                self.refresh_all()
                messagebox.showinfo("ثبت شد","گزارش تعمیرات و اطلاعات تحویل ثبت شد و دستورکار به سوابق تعمیرات منتقل شد.",parent=form_win)
                return True
            except Exception as exc:
                messagebox.showerror("خطا در ثبت گزارش تعمیرات",persian_error_message(exc),parent=form_win)
                return False
        self.dialog("گزارش تعمیرات و تحویل دستگاه "+r["order_no"],[
            ("work_start_date","تاریخ شروع کار شمسی","entry"),
            ("work_start_time","ساعت شروع کار","entry"),
            ("work_done","شرح کار انجام‌شده","text"),
            ("work_end_date","تاریخ پایان کار شمسی","entry"),
            ("work_responsible","مسئول انجام / سرپرست نت","entry"),
            ("handover_manager","نام مدیر نت / سرپرست نت","entry"),
            ("handover_receiver","نام تحویل‌گیرنده","entry"),
            ("handover_unit","نام واحد تحویل‌گیرنده","entry"),
            ("completed_date","تاریخ ثبت پایان / تکمیل شمسی","entry"),
            ("action_result","نتیجه اقدامات","text"),
            ("downtime_hours","مدت توقف دستگاه (ساعت)","entry"),
            ("maintenance_cost","هزینه تعمیرات","entry"),
            ("personnel_code","کد پرسنل انجام‌دهنده کار","entry"),
            ("activity","شرح فعالیت پرسنل","entry"),
            ("work_hours","ساعات کار عادی پرسنل","entry"),
            ("overtime_hours","ساعات اضافه‌کاری پرسنل","entry")],
            {"work_start_date":jalali_today(),"work_end_date":jalali_today(),
             "completed_date":jalali_today(),"downtime_hours":"0","maintenance_cost":"0",
             "personnel_code":default_person,"work_hours":"0","overtime_hours":"0"},on_submit=save_completion)
    def delete_order(self):
        v=self.selected(self.order_tree)
        if v and messagebox.askyesno("حذف","دستورکار حذف شود؟"):
            with db() as c:c.execute("DELETE FROM orders WHERE id=?",(v[0],))
            self.refresh_all()

    def generate_pm(self):
        today=date.today().isoformat(); made=0
        with db() as c:
            plans=c.execute("SELECT * FROM pm_plans WHERE next_date<=?",(today,)).fetchall()
            for p in plans:
                exists=c.execute("""SELECT 1 FROM orders WHERE order_type='PM' AND status='باز'
                    AND (pm_plan_code=? OR ((pm_plan_code IS NULL OR pm_plan_code='') AND equipment_code=? AND title=?))""",
                                 (p["plan_code"],p["equipment_code"],p["title"])).fetchone()
                if not exists:
                    no=self.next_order_no(c)
                    c.execute("""INSERT INTO orders(order_no,order_type,equipment_code,title,created_date,due_date,priority,assigned_to,description,pm_plan_code)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",(no,"PM",p["equipment_code"],p["title"],today,p["next_date"],"عادی",p["assigned_to"],p["instructions"],p["plan_code"]))
                    made+=1
        self.refresh_all()
        messagebox.showinfo("تولید برنامه پیشگیرانه",f"{made} دستورکار پیشگیرانه ایجاد شد." if made else "دستورکار جدیدی لازم نبود. برنامه‌های سررسیدشده بررسی شدند.")

    def add_worklog(self):
        people=self.person_codes()
        equipments=self.equipment_codes()
        if not people:
            messagebox.showwarning("پرسنل","ابتدا در بخش پرسنل، حداقل یک نفر ثبت کنید.")
            return
        def save_worklog(d,form_win):
            try:
                work_date=parse_jalali(d["work_date"])
                hours=float(d["work_hours"] or 0);overtime=float(d["overtime_hours"] or 0)
                if (not math.isfinite(hours) or not math.isfinite(overtime) or hours<0 or overtime<0):
                    raise ValueError()
            except Exception:
                messagebox.showerror("اطلاعات نامعتبر","تاریخ شمسی نامعتبر است و ساعت‌ها باید عدد صفر یا بیشتر باشند.",parent=form_win)
                return False
            if not d["activity"]:
                messagebox.showerror("اطلاعات ناقص","شرح فعالیت الزامی است.",parent=form_win)
                return False
            if d["personnel_code"] not in self.person_codes():
                messagebox.showerror("کد پرسنل نامعتبر","کد پرسنل در فهرست پرسنل ثبت نشده است.",parent=form_win)
                return False
            if d["equipment_code"] and d["equipment_code"] not in self.equipment_codes():
                messagebox.showerror("کد تجهیز نامعتبر","کد تجهیز در شناسنامه تجهیزات ثبت نشده است.",parent=form_win)
                return False
            try:
                with db() as c:
                    daily=c.execute("SELECT COALESCE(SUM(work_hours+overtime_hours),0) FROM personnel_work WHERE work_date=? AND personnel_code=?",
                                    (work_date,d["personnel_code"])).fetchone()[0]
                    if float(daily or 0)+hours+overtime>24.0000001:
                        messagebox.showerror("محدودیت ساعت کارکرد",
                            "ثبت کارکرد انجام نشد.\nمجموع ساعت کار این پرسنل در این روز از ۲۴ ساعت بیشتر می‌شود.\n"
                            f"کارکرد قبلی: {float(daily or 0):g} ساعت\nکارکرد جدید: {hours+overtime:g} ساعت",parent=form_win)
                        return False
                    c.execute("""INSERT INTO personnel_work(work_date,personnel_code,equipment_code,order_no,activity,work_hours,overtime_hours,notes)
                        VALUES(?,?,?,?,?,?,?,?)""",(work_date,d["personnel_code"],d["equipment_code"] or None,
                        d["order_no"],d["activity"],hours,overtime,d["notes"]))
                self.refresh_worklog()
                return True
            except Exception as exc:
                messagebox.showerror("خطا در ثبت کارکرد",persian_error_message(exc),parent=form_win)
                return False
        self.dialog("ثبت کارکرد پرسنل",[
            ("work_date","تاریخ فعالیت شمسی *","entry"),
            ("personnel_code","کد پرسنل *","entry"),
            ("equipment_code","کد تجهیز","entry"),
            ("order_no","شماره دستورکار (اختیاری)","entry"),
            ("activity","شرح فعالیت انجام‌شده *","entry"),
            ("work_hours","ساعات کار عادی","entry"),
            ("overtime_hours","ساعات اضافه‌کاری","entry"),
            ("notes","توضیحات","text")],
            {"work_date":jalali_today(),"work_hours":"0","overtime_hours":"0"},on_submit=save_worklog)
    def delete_worklog(self):
        v=self.selected(self.work_tree)
        if v and messagebox.askyesno("حذف رکورد","رکورد کارکرد انتخاب‌شده حذف شود؟"):
            with db() as c:c.execute("DELETE FROM personnel_work WHERE id=?",(v[0],))
            self.refresh_worklog()

    def refresh_worklog(self):
        with db() as c:
            rows=c.execute("""SELECT w.id,w.work_date,w.personnel_code,COALESCE(p.name,''),
                COALESCE(w.equipment_code,''),COALESCE(e.name,''),COALESCE(w.order_no,''),
                w.activity,w.work_hours,w.overtime_hours,(w.work_hours+w.overtime_hours)
                FROM personnel_work w LEFT JOIN personnel p ON p.code=w.personnel_code
                LEFT JOIN equipment e ON e.code=w.equipment_code
                ORDER BY w.work_date DESC,w.id DESC""").fetchall()
        self.fill(self.work_tree,rows)

    def show_work_summary(self):
        """گزارش ماهانه پرسنل: یک ماه کامل شمسی را انتخاب و به صورت اکسل خروجی بگیرید."""
        win = tk.Toplevel(self)
        win.title("گزارش ماهانه پرسنل")
        center_window(win, 1120, 520)
        win.transient(self)

        bar = ttk.Frame(win, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="ماه گزارش:").pack(side="right", padx=5)
        # پیش‌فرض: ماه جاری شمسی
        today_j = format_jalali(date.today().isoformat())[:7]
        month = JalaliMonthEntry(bar, value=today_j, width=12)
        month.pack(side="right", padx=2)
        ttk.Label(
            bar, text="یک ماه کامل شمسی را انتخاب کنید (نمونه: ۱۴۰۵/۰۹)",
            font=("Tahoma", 8), foreground="#526575"
        ).pack(side="right", padx=(12, 4))

        tree = self.make_tree(
            win,
            ("code", "name", "records", "pm", "em", "hours", "overtime", "total"),
            ("کد پرسنل", "نام پرسنل", "تعداد فعالیت", "تعداد پیشگیرانه", "تعداد اضطراری",
             "ساعت عادی", "اضافه‌کاری", "جمع کل ساعت"),
            (100, 190, 105, 95, 95, 110, 110, 120)
        )

        def summary_rows(month_start):
            """آمار کارکرد همه پرسنل در بازه یک ماه کامل شمسی."""
            end_iso = jalali_month_end_exclusive(month_start)
            query = """
                WITH all_orders AS (
                    SELECT order_no, order_type FROM orders
                    UNION ALL
                    SELECT order_no, order_type FROM history
                )
                SELECT p.code, p.name, COUNT(w.id),
                    COUNT(DISTINCT CASE WHEN ao.order_type='PM' THEN w.order_no END),
                    COUNT(DISTINCT CASE WHEN ao.order_type='EM' THEN w.order_no END),
                    COALESCE(SUM(w.work_hours), 0),
                    COALESCE(SUM(w.overtime_hours), 0),
                    COALESCE(SUM(w.work_hours + w.overtime_hours), 0)
                FROM personnel p
                LEFT JOIN personnel_work w
                    ON p.code = w.personnel_code
                   AND w.work_date >= ? AND w.work_date < ?
                LEFT JOIN all_orders ao ON ao.order_no = w.order_no
                GROUP BY p.code, p.name
                ORDER BY p.code
            """
            with db() as c:
                return c.execute(query, (month_start, end_iso)).fetchall()

        def valid_month():
            raw = month.get().strip()
            if not raw:
                messagebox.showerror(
                    "ماه گزارش",
                    "لطفاً یک ماه کامل شمسی را انتخاب کنید؛ نمونه: ۱۴۰۵/۰۹",
                    parent=win
                )
                return None
            try:
                return parse_jalali_month(raw)
            except ValueError:
                messagebox.showerror(
                    "ماه نامعتبر",
                    "ماه را به شکل شمسی وارد کنید؛ نمونه: ۱۴۰۵/۰۹",
                    parent=win
                )
                return None

        def month_label(month_start):
            """برچسب فارسی ماه برای عنوان و نام فایل."""
            try:
                gy, gm, gd = map(int, month_start.split("-"))
                jy, jm, _ = gregorian_to_jalali(gy, gm, gd)
                return f"{JALALI_MONTH_NAMES[jm - 1]} {jy}"
            except Exception:
                return format_jalali(month_start)[:7]

        def load():
            m = valid_month()
            if m is None:
                return
            self.fill(tree, summary_rows(m))

        def export_summary():
            m = valid_month()
            if m is None:
                return
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, PatternFill, Alignment
                from openpyxl.utils import get_column_letter
            except ImportError:
                messagebox.showerror(
                    "نیاز به نصب کتابخانه",
                    "برای خروجی اکسل دستور زیر را وارد کنید:\npy -m pip install openpyxl",
                    parent=win
                )
                return
            label = month_label(m)
            file_stamp = format_jalali(m).replace("/", "-")[:7]
            target = filedialog.asksaveasfilename(
                parent=win,
                title="ذخیره گزارش ماهانه پرسنل",
                defaultextension=".xlsx",
                initialfile=f"گزارش_ماهانه_پرسنل_{file_stamp}.xlsx",
                filetypes=[("فایل اکسل", "*.xlsx")]
            )
            if not target:
                return
            try:
                rows = summary_rows(m)
                if not rows:
                    messagebox.showinfo(
                        "بدون داده",
                        f"برای {label} پرسنلی در سامانه ثبت نشده است.",
                        parent=win
                    )
                    return
                wb = Workbook()
                ws = wb.active
                ws.title = "گزارش ماهانه پرسنل"
                ws.sheet_view.rightToLeft = True
                # عنوان گزارش
                ws.merge_cells("A1:H1")
                ws["A1"] = f"گزارش ماهانه پرسنل — {label}"
                ws["A1"].font = Font(name="Tahoma", size=13, bold=True, color="FFFFFF")
                ws["A1"].fill = PatternFill("solid", fgColor="1F4E78")
                ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
                ws.row_dimensions[1].height = 24
                headers = [
                    "کد پرسنل", "نام پرسنل", "تعداد فعالیت", "تعداد پیشگیرانه",
                    "تعداد اضطراری", "ساعت عادی", "اضافه‌کاری", "جمع کل ساعت"
                ]
                ws.append(headers)
                for row in rows:
                    ws.append(list(row))
                # ردیف جمع کل
                total_row = ws.max_row + 1
                ws.cell(total_row, 1, "جمع کل")
                ws.cell(total_row, 3, f"=SUM(C3:C{total_row - 1})")
                ws.cell(total_row, 4, f"=SUM(D3:D{total_row - 1})")
                ws.cell(total_row, 5, f"=SUM(E3:E{total_row - 1})")
                ws.cell(total_row, 6, f"=SUM(F3:F{total_row - 1})")
                ws.cell(total_row, 7, f"=SUM(G3:G{total_row - 1})")
                ws.cell(total_row, 8, f"=SUM(H3:H{total_row - 1})")
                header_fill = PatternFill("solid", fgColor="4472C4")
                header_font = Font(name="Tahoma", bold=True, color="FFFFFF")
                for cell in ws[2]:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                for row_cells in ws.iter_rows(min_row=3, max_row=total_row):
                    for cell in row_cells:
                        cell.font = Font(name="Tahoma", size=10, bold=(cell.row == total_row))
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                widths = [14, 22, 14, 14, 14, 12, 12, 14]
                for i, w in enumerate(widths, 1):
                    ws.column_dimensions[get_column_letter(i)].width = w
                ws.freeze_panes = "A3"
                if total_row > 3:
                    ws.auto_filter.ref = f"A2:H{total_row - 1}"
                wb.save(target)
                messagebox.showinfo(
                    "خروجی اکسل",
                    f"گزارش ماهانه پرسنل برای {label} ذخیره شد.",
                    parent=win
                )
            except Exception as e:
                messagebox.showerror("خطا", persian_error_message(e), parent=win)

        ttk.Button(bar, text="نمایش گزارش", command=load).pack(side="right", padx=6)
        ttk.Button(bar, text="خروجی اکسل", command=export_summary).pack(side="right", padx=6)
        load()

    def export_single_person_day(self):
        """Export one employee worklog within an inclusive Jalali date range."""
        with db() as c:
            people=c.execute("SELECT code,name FROM personnel ORDER BY code").fetchall()
        if not people:
            messagebox.showwarning("پرسنل","ابتدا اطلاعات پرسنل را ثبت کنید.")
            return
        win=tk.Toplevel(self); win.title("کارکرد پرسنل")
        win.transient(self); win.grab_set(); win.resizable(False,False)
        center_window(win, 540, 245)
        ttk.Label(win,text="پرسنل موردنظر:").grid(row=0,column=1,padx=12,pady=10,sticky="e")
        choices=[f"{code} - {name}" for code,name in people]
        person=ttk.Combobox(win,values=choices,state="readonly",width=38)
        person.grid(row=0,column=0,padx=12,pady=10)
        person.current(0)
        ttk.Label(win,text="از تاریخ:").grid(row=1,column=1,padx=12,pady=6,sticky="e")
        date_from=JalaliDateEntry(win,value=jalali_today(),width=14)
        date_from.grid(row=1,column=0,padx=12,pady=6,sticky="ew")
        ttk.Label(win,text="تا تاریخ:").grid(row=2,column=1,padx=12,pady=6,sticky="e")
        date_to=JalaliDateEntry(win,value=jalali_today(),width=14)
        date_to.grid(row=2,column=0,padx=12,pady=6,sticky="ew")

        def export():
            try:
                selected=person.get().split(" - ",1)[0].strip()
                if not selected: raise ValueError("یک پرسنل انتخاب کنید.")
                gregorian_from=parse_jalali(date_from.get())
                gregorian_to=parse_jalali(date_to.get())
                if gregorian_from > gregorian_to:
                    raise ValueError("تاریخ شروع نباید بعد از تاریخ پایان باشد.")
            except Exception as e:
                messagebox.showerror("اطلاعات نامعتبر",persian_error_message(e),parent=win)
                return
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, PatternFill, Alignment
                from openpyxl.utils import get_column_letter
            except ImportError:
                messagebox.showerror("نیاز به نصب کتابخانه","برای خروجی اکسل دستور زیر را در خط فرمان ویندوز وارد کنید:\npy -m pip install openpyxl",parent=win)
                return
            with db() as c:
                person_row=c.execute("SELECT code,name FROM personnel WHERE code=?",(selected,)).fetchone()
                rows=c.execute("""SELECT w.work_date,COALESCE(w.equipment_code,''),COALESCE(e.name,''),COALESCE(w.order_no,''),
                    w.activity,w.work_hours,w.overtime_hours,(w.work_hours+w.overtime_hours),COALESCE(w.notes,'')
                    FROM personnel_work w LEFT JOIN equipment e ON e.code=w.equipment_code
                    WHERE w.personnel_code=? AND w.work_date>=? AND w.work_date<=? ORDER BY w.work_date,w.id""",
                    (selected,gregorian_from,gregorian_to)).fetchall()
            if not rows:
                messagebox.showinfo("بدون رکورد",f"برای {person_row[1]} در بازه {format_jalali(gregorian_from)} تا {format_jalali(gregorian_to)} کارکردی ثبت نشده است.",parent=win)
                return
            jfrom=format_jalali(gregorian_from); jto=format_jalali(gregorian_to)
            target=filedialog.asksaveasfilename(parent=win,title="ذخیره گزارش کارکرد پرسنل",defaultextension=".xlsx",
                initialfile=f"کارکرد_{selected}_{jfrom.replace('/', '-')}_تا_{jto.replace('/', '-')}.xlsx",
                filetypes=[("فایل اکسل","*.xlsx")])
            if not target:return
            try:
                wb=Workbook(); ws=wb.active; ws.title="کارکرد"
                ws.sheet_view.rightToLeft=True
                ws.merge_cells("A1:I1"); ws["A1"]="کارکرد"
                ws["A1"].font=Font(name="Tahoma",size=14,bold=True,color="FFFFFF")
                ws["A1"].fill=PatternFill("solid",fgColor="1F4E78")
                ws["A1"].alignment=Alignment(horizontal="center")
                ws.append(["کد پرسنل",person_row[0],"نام پرسنل",person_row[1],"از تاریخ",jfrom,"تا تاریخ",jto])
                ws.append([])
                headers=["تاریخ","کد تجهیز","نام تجهیز","شماره دستورکار","شرح فعالیت","ساعت عادی","اضافه‌کاری","جمع ساعت","توضیحات"]
                ws.append(headers)
                for row in rows:
                    values=list(row); values[0]=format_jalali(values[0]); ws.append(values)
                total_row=ws.max_row+1
                ws.cell(total_row,5,"جمع کل")
                ws.cell(total_row,6,f"=SUM(F5:F{total_row-1})")
                ws.cell(total_row,7,f"=SUM(G5:G{total_row-1})")
                ws.cell(total_row,8,f"=SUM(H5:H{total_row-1})")
                for cell in ws[4]:
                    cell.font=Font(name="Tahoma",bold=True,color="FFFFFF")
                    cell.fill=PatternFill("solid",fgColor="4472C4")
                    cell.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
                for row_cells in ws.iter_rows(min_row=5,max_row=total_row):
                    for cell in row_cells:
                        cell.font=Font(name="Tahoma",size=10,bold=(cell.row==total_row))
                        cell.alignment=Alignment(horizontal="right",vertical="center",wrap_text=True)
                widths=[16,16,24,22,42,14,14,14,35]
                for i,width in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=width
                ws.freeze_panes="A5"; ws.auto_filter.ref=f"A4:I{total_row-1}"
                wb.save(target)
                messagebox.showinfo("خروجی موفق",f"گزارش کارکرد {person_row[1]} از {jfrom} تا {jto} ذخیره شد.",parent=win)
            except Exception as e:
                messagebox.showerror("خطا در ذخیره فایل",persian_error_message(e),parent=win)

        ttk.Button(win,text="تهیه فایل اکسل",command=export).grid(row=3,column=0,columnspan=2,pady=16)

    def export_worklog(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror("نیاز به نصب کتابخانه","برای خروجی اکسل دستور زیر را وارد کنید:\npy -m pip install openpyxl")
            return
        target=filedialog.asksaveasfilename(title="خروجی گزارش کارکرد",defaultextension=".xlsx",
            initialfile="گزارش_کارکرد_پرسنل.xlsx",filetypes=[("فایل اکسل","*.xlsx")])
        if not target:return
        with db() as c:
            rows=c.execute("""SELECT w.work_date,w.personnel_code,COALESCE(p.name,''),COALESCE(w.equipment_code,''),
                COALESCE(e.name,''),COALESCE(w.order_no,''),w.activity,w.work_hours,w.overtime_hours,
                (w.work_hours+w.overtime_hours),COALESCE(w.notes,'')
                FROM personnel_work w LEFT JOIN personnel p ON p.code=w.personnel_code
                LEFT JOIN equipment e ON e.code=w.equipment_code ORDER BY w.work_date,w.personnel_code""").fetchall()
        try:
            wb=Workbook(); ws=wb.active; ws.title="کارکرد پرسنل"
            ws.sheet_view.rightToLeft=True
            headers=["تاریخ","کد پرسنل","نام پرسنل","کد تجهیز","نام تجهیز","شماره دستورکار","شرح فعالیت","ساعت عادی","اضافه‌کاری","جمع ساعت","توضیحات"]
            ws.append(headers)
            for row in rows:
                out=list(row); out[0]=format_jalali(out[0]); ws.append(out)
            header_fill=PatternFill("solid",fgColor="1F4E78")
            header_font=Font(name="Tahoma",bold=True,color="FFFFFF")
            for cell in ws[1]:
                cell.fill=header_fill; cell.font=header_font
                cell.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
            for row_cells in ws.iter_rows(min_row=2,max_row=max(2,ws.max_row)):
                for cell in row_cells:
                    cell.font=Font(name="Tahoma",size=10)
                    cell.alignment=Alignment(horizontal="right",vertical="center",wrap_text=True)
            widths=[14,12,20,14,22,16,36,12,12,12,28]
            for i,w in enumerate(widths,1):
                ws.column_dimensions[get_column_letter(i)].width=w
            ws.freeze_panes="A2"
            if ws.max_row>1:
                ws.auto_filter.ref=f"A1:K{ws.max_row}"
            wb.save(target)
            messagebox.showinfo("خروجی گرفته شد","گزارش کارکرد پرسنل با موفقیت در فایل اکسل ذخیره شد.")
        except Exception as e:
            messagebox.showerror("خطا",persian_error_message(e))

    def _print_order_record(self, r, completed=False):
        """چاپ فرم دستورکار در یک صفحه اندازه آ۵."""
        with db() as c:
            eq = c.execute(
                "SELECT name,location FROM equipment WHERE code=?",
                (r.get("equipment_code"),)
            ).fetchone()
            equipment_name = eq[0] if eq else ""
            equipment_location = eq[1] if eq else ""
            personnel = c.execute(
                "SELECT name FROM personnel WHERE code=?",
                (r.get("assigned_to"),)
            ).fetchone()
            personnel_name = personnel[0] if personnel else ""

        def esc(v):
            return html.escape(str(v if v not in (None, "") else "")).replace("\n", "<br>")

        def d(v):
            return format_jalali(v) if v else ""

        order_type = str(r.get("order_type", "")).upper()
        em_mark = "■" if order_type == "EM" else "□"
        pm_mark = "■" if order_type == "PM" else "□"

        work_type = str(r.get("work_type") or "")
        wt_bargh = "■" if "برق" in work_type else "□"
        wt_mek = "■" if "مکانیک" in work_type else "□"
        wt_tas = "■" if "تأسیسات" in work_type or "تاسیسات" in work_type else "□"
        wt_khad = "■" if "خدمات" in work_type else "□"

        unit_name = esc(r.get("unit_name"))
        eq_name = esc(equipment_name)
        req_no = esc(r.get("request_no") or r.get("order_no"))
        eq_loc = esc(equipment_location)
        eq_code = esc(r.get("equipment_code"))
        req_date = esc(d(r.get("created_date")))
        req_time = esc(r.get("request_time") or r.get("received_time") or "")
        req_desc = esc(r.get("request_description") or r.get("description") or r.get("title"))
        requester = esc(r.get("requester"))
        unit_mgr = esc(r.get("unit_manager") or r.get("approver"))
        team = esc(r.get("team_members") or personnel_name)
        recv_date = esc(d(r.get("received_date")))
        recv_time = esc(r.get("received_time"))
        ref_date = esc(d(r.get("referral_date")))
        maint_sup = esc(r.get("maintenance_supervisor"))
        order_no = esc(r.get("order_no"))
        work_done = esc(r.get("work_done") or r.get("action_result"))
        work_start = esc(d(r.get("work_start_date")))
        work_start_t = esc(r.get("work_start_time"))
        work_end = esc(d(r.get("work_end_date") or r.get("completed_date")))
        work_end_t = esc(r.get("work_end_time") or "")
        work_resp = esc(r.get("work_responsible") or personnel_name)
        delay = esc(r.get("failure_cause") or "")
        ho_mgr = esc(r.get("handover_manager"))
        ho_recv = esc(r.get("handover_receiver"))
        ho_unit = esc(r.get("handover_unit") or r.get("unit_name"))

        document = f'''<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<title>فرم دستورکار {order_no}</title>
<style>
@page {{
  size: A5 portrait;
  margin: 1mm;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 100%; height: 100%;
  direction: rtl; text-align: right;
  font-family: Tahoma, "B Nazanin", Arial, sans-serif;
  color: #111; font-size: 7.5pt; line-height: 1.3;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}}
.sheet {{
  width: 100%; height: 208mm;
  margin: 0 auto; overflow: hidden;
}}
table.f1 {{
  width: 100%; height: 100%;
  border-collapse: collapse;
  table-layout: fixed; direction: rtl;
}}
table.f1 col.c1 {{ width: 7.5%; }}
table.f1 col.c2 {{ width: 7.5%; }}
table.f1 col.c3 {{ width: 13%; }}
table.f1 col.c4 {{ width: 5%; }}
table.f1 col.c5 {{ width: 9.5%; }}
table.f1 col.c6 {{ width: 14%; }}
table.f1 col.c7 {{ width: 17%; }}
table.f1 col.c8 {{ width: 15%; }}
table.f1 col.c9 {{ width: 4%; }}
table.f1 col.c10 {{ width: 2.5%; }}
table.f1 col.c11 {{ width: 5%; }}

table.f1 td, table.f1 th {{
  border: 1px solid #222;
  vertical-align: top;
  padding: 0.8mm 1mm;
  overflow: hidden;
}}
.title {{
  height: 7.5mm;
  text-align: center !important;
  vertical-align: middle !important;
  font-size: 11pt; font-weight: bold;
  background: #f4f6f8;
}}
.side {{
  text-align: center !important;
  vertical-align: middle !important;
  writing-mode: vertical-rl;
  text-orientation: mixed;
  font-weight: bold; font-size: 8pt;
  letter-spacing: 0.8px;
  background: #eef1f4;
  padding: 1mm !important;
}}

/* ارتفاع ردیف‌ها مطابق نسبت‌های F1.xlsx (جمع ≈ 203mm) */
.r2 {{ height: 13mm; }}
.r3 {{ height: 20mm; }}
.r4 {{ height: 24mm; }}
.r5 {{ height: 32mm; }}
.r6 {{ height: 6.5mm; }}
.r7, .r8, .r9, .r10 {{ height: 5.8mm; }}
.r11 {{ height: 12mm; }}
.r12 {{ height: 8mm; }}
.r13 {{ height: 14mm; }}

.fields {{
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 1mm 2mm;
  width: 100%;
}}
.fld {{
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}
.fld b {{ font-weight: bold; }}
.line {{ margin-top: 0.6mm; }}
.signs {{
  display: flex; justify-content: space-between; gap: 2mm;
  margin-top: 1.5mm; padding-top: 0.8mm;
  border-top: 1px dotted #666; font-size: 6.8pt;
}}
.signs span {{ flex: 1; min-width: 0; overflow: hidden; }}
.write {{
  min-height: 6mm; white-space: pre-wrap; word-wrap: break-word;
  overflow: hidden; line-height: 1.35;
}}
.write.big {{ min-height: 18mm; }}
.checks {{ margin: 0.5mm 0; }}
.checks span {{ margin-left: 3mm; white-space: nowrap; }}
.parts-h {{
  text-align: center !important; vertical-align: middle !important;
  font-weight: bold; font-size: 6.8pt; background: #eef1f4;
  padding: 0.5mm !important;
}}
.parts-c {{
  text-align: center !important; vertical-align: middle !important;
  font-size: 7pt; padding: 0.4mm !important;
}}

@media screen {{
  body {{ background: #c5cad0; padding: 6mm; }}
  .sheet {{
    background: #fff;
    box-shadow: 0 2px 10px rgba(0,0,0,.28);
  }}
}}
@media print {{
  html, body {{ width: 100%; height: 100%; margin: 0; padding: 0; background: none; }}
  .sheet {{ width: 100%; height: 208mm; border: none; box-shadow: none; margin: 0; }}
  table.f1 {{ width: 100%; height: 100%; }}
  tr {{ page-break-inside: avoid; }}
}}
</style>
</head>
<body>
<main class="sheet">
<table class="f1">
<colgroup>
  <col class="c1"><col class="c2"><col class="c3"><col class="c4"><col class="c5">
  <col class="c6"><col class="c7"><col class="c8"><col class="c9"><col class="c10"><col class="c11">
</colgroup>

<!-- ردیف ۱: عنوان -->
<tr>
  <td colspan="11" class="title">فرم درخواست کار تعمیرات</td>
</tr>

<!-- ردیف ۲: درخواست‌کننده – اطلاعات -->
<tr class="r2">
  <td class="side" rowspan="2">درخواست‌کننده</td>
  <td colspan="10">
    <div class="fields">
      <div class="fld"><b>نام واحد: {unit_name}</b></div>
      <div class="fld"><b>نام دستگاه:</b> {eq_name}</div>
      <div class="fld"><b>شماره درخواست:</b> {req_no}</div>
      <div class="fld"><b>محل استقرار:</b> {eq_loc}</div>
      <div class="fld"><b>کد دستگاه:</b> {eq_code}</div>
      <div class="fld"><b>تاریخ درخواست:</b> {req_date}</div>
      <div class="fld"><b>ساعت درخواست:</b> {req_time}</div>
    </div>
  </td>
</tr>

<!-- ردیف ۳: شرح درخواست و نام افراد -->
<tr class="r3">
  <td colspan="10">
    <div><b>شرح درخواست:</b></div>
    <div class="write">{req_desc}</div>
    <div class="line">
      <b>نام درخواست‌کننده:</b> {requester}
     　<b>نام مدیر واحد:</b> {unit_mgr}
    </div>
  </td>
</tr>

<!-- ردیف ۴: واحد تعمیرات -->
<tr class="r4">
  <td class="side">واحد تعمیرات</td>
  <td colspan="10">
    <div class="line">
      <b>نوع اقدام:</b>
     　{em_mark} تعمیر اضطراری
     　{pm_mark} تعمیر پیشگیرانه
     　　<b>نوع کار:</b>
     　{wt_bargh} برق
     　{wt_mek} مکانیک
     　{wt_tas} تأسیسات
     　{wt_khad} خدمات
    </div>
    <div class="line"><b>نام تعمیرکار / اعضای تیم: {team}</b></div>
    <div class="line">
      <b>واحد انجام‌دهنده:</b> {unit_name}
     　<b>تاریخ دریافت:</b> {recv_date}
     　<b>ساعت دریافت:</b> {recv_time}
    </div>
    <div class="line">
      <b>شماره دستورکار:</b> {order_no}
     　<b>تاریخ ارجاع:</b> {ref_date}
    </div>
    <div class="line"><b>نام سرپرست / مدیر نت:</b> {maint_sup}</div>
  </td>
</tr>

<!-- ردیف ۵: گزارش تعمیرات -->
<tr class="r5">
  <td class="side">گزارش تعمیرات انجام‌شده</td>
  <td colspan="10" style="padding: 2mm 0;">
    <div class="fields" style="display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; margin-bottom: 2mm;">
      <div class="fld"><b>تاریخ شروع کار:</b> {work_start}</div>
      <div class="fld"><b>ساعت شروع:</b> {work_start_t}</div>
    </div>
    <div class="fields" style="display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; margin-bottom: 2mm;">
      <div class="fld"><b>تاریخ پایان کار:</b> {work_end}</div>
      <div class="fld"><b>مسئول انجام / سرپرست نت: {work_resp}</b></div>
    </div>
    <div class="fields" style="display: grid; grid-template-columns: 1fr 1fr; gap: 5mm;">
      <div class="fld" style="grid-column: 1 / -1;"><b>شرح تعمیرات انجام‌شده:</b></div>
      <div class="write big" style="grid-column: 1 / -1; min-height: 15mm;">{work_done}</div>
    </div>
  </td>
</tr>

<!-- ردیف ۶: سرستون قطعات -->
<tr class="r6">
  <td class="side" rowspan="5">قطعات یدکی</td>
  <td class="parts-h">ردیف</td>
  <td class="parts-h">تعداد</td>
  <td class="parts-h" colspan="2">شماره درخواست</td>
  <td class="parts-h">تاریخ درخواست</td>
  <td class="parts-h">کد قطعه / مشخصات</td>
  <td class="parts-h" colspan="4">نام قطعه</td>
</tr>

<!-- ردیف‌های ۷–۱۰: ۴ ردیف خالی قطعات (همان ادغام‌های Excel) -->
<tr class="r7">
  <td class="parts-c">1</td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="2"></td>
  <td class="parts-c"></td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="4"></td>
</tr>
<tr class="r8">
  <td class="parts-c">2</td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="2"></td>
  <td class="parts-c"></td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="4"></td>
</tr>
<tr class="r9">
  <td class="parts-c">3</td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="2"></td>
  <td class="parts-c"></td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="4"></td>
</tr>
<tr class="r10">
  <td class="parts-c">4</td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="2"></td>
  <td class="parts-c"></td>
  <td class="parts-c"></td>
  <td class="parts-c" colspan="4"></td>
</tr>

<!-- ردیف ۱۱: تحویل – علت تأخیر -->
<tr class="r11">
  <td class="side" rowspan="3">تحویل دستگاه</td>
  <td colspan="10">
    <div><b>علت تأخیر انجام کار:</b></div>
    <div class="checks">
      <span>□ کمبود نیرو به مدت .........</span>
      <span>□ برنامه‌ریزی تولید به مدت .........</span>
      <span>□ نبود قطعه یدکی به مدت .........</span>
      <span>□ سایر: {delay}　مدت .........</span>
    </div>
  </td>
</tr>

<!-- ردیف ۱۲: تاریخ پایان و ساعت در یک ردیف، مسئول انجام در ردیف بعد -->
<tr class="r12">
  <td colspan="10">
    <div class="line" style="margin-bottom:2mm;">
      <span style="display:inline-block; min-width:48mm; margin-left:12mm;">
        <b>تاریخ پایان کار:</b> {work_end}
      </span>
      <span style="display:inline-block; min-width:28mm; margin-left:8mm;">
        <b>ساعت:</b> {work_end_t}
      </span>
    </div>
    <div class="line">
      <b>مسئول انجام / سرپرست نت: {work_resp}</b>
    </div>
  </td>
</tr>

<!-- ردیف ۱۳: مشخصات تحویل -->
<tr class="r13">
  <td colspan="10">
    <div class="line">
      <b>نام مدیر / سرپرست نت:</b> {ho_mgr}
      　<b>نام تحویل‌گیرنده:</b> {ho_recv}
      　<b>نام واحد:</b> {ho_unit}
    </div>
  </td>
</tr>

</table>
</main>
<script>
window.onload = function () {{
  setTimeout(function () {{ window.print(); }}, 400);
}};
</script>
</body>
</html>'''

        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", suffix=".html",
                prefix="cmms_order_", delete=False
            ) as f:
                f.write(document)
                path = Path(f.name)
            webbrowser.open(path.as_uri())
            messagebox.showinfo(
                "چاپ فرم",
                "فرم دستورکار برای چاپ در اندازه A5 و پر کردن کل صفحه تنظیم شده است.\n"
                "کاغذ A5، جهت عمودی، مقیاس ۱۰۰٪ و حاشیه خیلی کم (یا صفر) را انتخاب کنید."
            )
        except Exception as e:
            messagebox.showerror("خطا در چاپ", persian_error_message(e))

    def print_pm_plan(self):
        """چاپ برگه برنامه پیشگیرانه انتخاب‌شده از فهرست برنامه‌های پیشگیرانه."""
        v = self.selected(self.plan_tree)
        if not v:
            return
        with db() as c:
            row = c.execute("SELECT * FROM pm_plans WHERE plan_code=?", (v[0],)).fetchone()
        if not row:
            return
        plan = dict(row)
        record = {
            "order_no": plan.get("plan_code") or f"PM-{plan.get('id')}",
            "order_type": "PM",
            "equipment_code": plan.get("equipment_code"),
            "title": plan.get("title"),
            "created_date": plan.get("last_date"),
            "due_date": plan.get("next_date"),
            "priority": "عادی",
            "assigned_to": plan.get("assigned_to"),
            "requester": "",
            "approver": plan.get("approver", ""),
            "is_pm_plan": True,
            "failure_cause": "",
            "description": plan.get("instructions"),
        }
        self._print_order_record(record, completed=False)

    def print_open_order(self):
        v = self.selected(self.order_tree)
        if not v:
            return
        with db() as c:
            row = c.execute("SELECT * FROM orders WHERE id=?", (v[0],)).fetchone()
        if row:
            self._print_order_record(dict(row), completed=False)

    def print_history_order(self):
        v = self.selected(self.hist_tree)
        if not v:
            return
        with db() as c:
            row = c.execute("SELECT * FROM history WHERE id=?", (v[0],)).fetchone()
        if row:
            self._print_order_record(dict(row), completed=True)

    def view_history(self):
        v=self.selected(self.hist_tree)
        if not v:return
        with db() as c:
            r=dict(c.execute("SELECT * FROM history WHERE id=?",(v[0],)).fetchone())
            person=c.execute("SELECT name FROM personnel WHERE code=?",(r.get("assigned_to"),)).fetchone()
            equipment=c.execute("SELECT name FROM equipment WHERE code=?",(r.get("equipment_code"),)).fetchone()
        person_name=person[0] if person else ""
        equipment_name=equipment[0] if equipment else ""
        messagebox.showinfo("جزئیات سوابق",f"شماره: {r['order_no']}\nنوع: {'پیشگیرانه' if r['order_type'] == 'PM' else 'اضطراری' if r['order_type'] == 'EM' else r['order_type']}\nتجهیز: {r['equipment_code']} - {equipment_name}\nشرح: {r['title']}\nتاریخ تکمیل: {format_jalali(r['completed_date'])}\nمسئول: {r['assigned_to']} - {person_name}\nمدت توقف: {r['downtime_hours']} ساعت\n\nعلت خرابی:\n{r['failure_cause'] or 'ثبت نشده'}\n\nشرح خرابی/دستورالعمل:\n{r['description']}\n\nاقدامات انجام‌شده:\n{r['work_done']}")

    def fill(self,tree,rows):
        tree.delete(*tree.get_children())
        for row in rows:
            values=[]
            for value in row:
                if isinstance(value, str) and len(value) in (7,10) and value[:4].isdigit() and value[4:5]=="-":
                    values.append(format_jalali(value))
                elif value == "PM":
                    values.append("پیشگیرانه")
                elif value == "EM":
                    values.append("اضطراری")
                else: values.append(value)
            tree.insert("","end",values=tuple(values))
    def refresh_equipment(self):
        with db() as c:
            rows = c.execute("SELECT code,name,location,category,maker,model,serial FROM equipment ORDER BY code").fetchall()
        self.fill(self.eq_tree, rows)
    def refresh_personnel(self):
        with db() as c:rows=c.execute("SELECT code,name,phone,COALESCE(mobile,''),specialty,notes FROM personnel ORDER BY code").fetchall()
        self.fill(self.person_tree,rows)
    def refresh_programs(self):
        with db() as c:
            rows=c.execute("""SELECT program_code,title FROM pm_programs
                ORDER BY CAST(program_code AS INTEGER),program_code""").fetchall()
        self.fill(self.program_tree,rows)

    def refresh_plans(self):
        with db() as c:
            rows=c.execute("""SELECT p.plan_code,COALESCE(p.program_code,''),p.title,p.equipment_code,COALESCE(e.name,''),p.interval_days,
                COALESCE(p.last_date,''),p.next_date,COALESCE(p.assigned_to,''),COALESCE(per.name,'')
                FROM pm_plans p LEFT JOIN equipment e ON e.code=p.equipment_code
                LEFT JOIN personnel per ON per.code=p.assigned_to ORDER BY p.next_date,p.plan_code""").fetchall()
        self.fill(self.plan_tree,rows)
    def refresh_orders(self):
        with db() as c:
            rows=c.execute("""SELECT o.id,o.order_no,o.order_type,COALESCE(o.pm_plan_code,''),o.equipment_code,COALESCE(e.name,''),o.title,
                o.created_date,o.due_date,o.priority,COALESCE(o.assigned_to,''),COALESCE(p.name,''),o.status
                FROM orders o LEFT JOIN equipment e ON e.code=o.equipment_code
                LEFT JOIN personnel p ON p.code=o.assigned_to ORDER BY o.due_date""").fetchall()
        self.fill(self.order_tree,rows)
    def refresh_history(self):
        with db() as c:
            rows=c.execute("""SELECT h.id,h.order_no,h.order_type,COALESCE(h.pm_plan_code,''),h.equipment_code,COALESCE(e.name,''),h.title,
                h.created_date,h.completed_date,COALESCE(h.assigned_to,''),COALESCE(p.name,''),h.downtime_hours
                FROM history h LEFT JOIN equipment e ON e.code=h.equipment_code
                LEFT JOIN personnel p ON p.code=h.assigned_to ORDER BY h.completed_date DESC""").fetchall()
        self.fill(self.hist_tree,rows)
    def redraw_one_dashboard_chart(self, key):
        if key not in self.dashboard_charts:
            return
        item = self.dashboard_charts[key]
        canvas = item["canvas"]
        values = item["values"]
        width = max(canvas.winfo_width(), 180)
        height = max(canvas.winfo_height(), 150)
        canvas.delete("all")
        left, right, top, bottom = 38, width - 12, 14, height - 38
        plot_h = max(bottom - top, 40)
        max_value = max([float(v[1] or 0) for v in values] or [0])
        if max_value <= 0:
            max_value = 1
        # خطوط راهنما و مقیاس محور عمودی
        for i in range(4):
            y = bottom - (plot_h * i / 3)
            canvas.create_line(left, y, right, y, fill="#e5eaf0")
            tick = max_value * i / 3
            if key == "cost":
                tick_text = f"{tick:,.0f}"
            elif key == "downtime":
                tick_text = f"{tick:.1f}"
            else:
                tick_text = f"{tick:.0f}"
            canvas.create_text(left - 5, y, text=tick_text, anchor="e", fill="#526575", font=("Tahoma", 7))
        if not values:
            canvas.create_text(width / 2, height / 2, text="هنوز سابقه‌ای ثبت نشده است", fill="#718096", font=("Tahoma", 9))
            return
        slot = (right - left) / len(values)
        bar_width = max(min(slot * 0.52, 34), 8)
        for index, (month, raw_value) in enumerate(values):
            value = float(raw_value or 0)
            x_center = left + slot * (index + 0.5)
            bar_h = (value / max_value) * (plot_h - 8)
            y_top = bottom - bar_h
            color = {"repairs": "#2878b5", "downtime": "#e39a32", "cost": "#31936b"}[key]
            canvas.create_rectangle(x_center - bar_width / 2, y_top, x_center + bar_width / 2, bottom,
                                    fill=color, outline="")
            if key == "cost":
                label = f"{value:,.0f}" if value else "0"
            elif key == "downtime":
                label = f"{value:.1f}"
            else:
                label = f"{value:.0f}"
            canvas.create_text(x_center, max(y_top - 8, top + 5), text=label, fill="#34495e", font=("Tahoma", 7))
            canvas.create_text(x_center, bottom + 16, text=month, fill="#526575", font=("Tahoma", 7))

    def redraw_dashboard_charts(self):
        for key in self.dashboard_charts:
            self.redraw_one_dashboard_chart(key)

    def refresh_dashboard(self):
        with db() as c:
            vals={"equipment":c.execute("SELECT COUNT(*) FROM equipment WHERE active=1").fetchone()[0],
                  "open":c.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
                  "pm":c.execute("SELECT COUNT(*) FROM pm_plans").fetchone()[0],
                  "history":c.execute("SELECT COUNT(*) FROM history").fetchone()[0]}
            due_pm_count = c.execute(
                "SELECT COUNT(*) FROM pm_plans WHERE next_date<=?", (date.today().isoformat(),)
            ).fetchone()[0]
            overdue_limit = (date.today() - timedelta(days=OVERDUE_ORDER_DAYS)).isoformat()
            overdue_order_count = c.execute("""
                SELECT COUNT(*) FROM orders
                WHERE date(COALESCE(NULLIF(due_date,''), created_date)) <= date(?)
            """, (overdue_limit,)).fetchone()[0]
            rows=c.execute("""SELECT o.order_no,o.order_type,o.equipment_code,COALESCE(e.name,''),
                o.title,o.due_date,o.status FROM orders o LEFT JOIN equipment e ON e.code=o.equipment_code
                ORDER BY o.due_date""").fetchall()
            # خرابی‌ها فقط از دستورکارهای اضطراری (EM) تکمیل‌شده شمرده می‌شوند؛ PM جزو خرابی نیست.
            failures=c.execute("""
                SELECT h.equipment_code, COALESCE(e.name,''), COUNT(*) AS failure_count
                FROM history h
                LEFT JOIN equipment e ON e.code=h.equipment_code
                WHERE h.order_type='EM'
                GROUP BY h.equipment_code, e.name
                ORDER BY failure_count DESC, h.equipment_code
                LIMIT 10
            """).fetchall()
            causes = c.execute("""
                SELECT cause, COUNT(*) AS cause_count
                FROM (
                    SELECT TRIM(failure_cause) AS cause
                    FROM orders
                    WHERE order_type='EM'
                      AND failure_cause IS NOT NULL
                      AND TRIM(failure_cause)<>''
                    UNION ALL
                    SELECT TRIM(failure_cause) AS cause
                    FROM history
                    WHERE order_type='EM'
                      AND failure_cause IS NOT NULL
                      AND TRIM(failure_cause)<>''
                )
                GROUP BY cause
                ORDER BY cause_count DESC, cause
                LIMIT 10
            """).fetchall()
            # تاریخ‌های ثبت‌شده در بانک اطلاعاتی میلادی هستند؛ برای نمودار، ماه شمسی هر رکورد محاسبه می‌شود.
            chart_history = c.execute("SELECT completed_date, COALESCE(downtime_hours,0) FROM history WHERE completed_date IS NOT NULL AND completed_date<>''").fetchall()
        for k,v in vals.items():self.card_vars[k].set(str(v))
        self.due_pm_count = due_pm_count
        self.overdue_order_count = overdue_order_count
        blink_labels = []
        show_any_alert = False

        # هشدار برنامه پیشگیرانه: فقط وقتی سررسیدشده باشد نمایش داده می‌شود
        if due_pm_count:
            self.pm_alert_var.set(rtl_text(
                to_persian_digits(f"هشدار: تعداد {due_pm_count} برنامه پیشگیرانه سررسیدشده یا عقب‌افتاده وجود دارد. برای بررسی کلیک کنید.")
            ))
            self.pm_alert_label.configure(bg="#fff0f0", fg="#b42318")
            self.pm_alert_label.pack(fill="x", pady=(0, 4))
            blink_labels.append(("pm", self.pm_alert_label, "#ff4d4d", "#ffffff", "#fff0f0", "#b42318"))
            show_any_alert = True
        else:
            self.pm_alert_var.set("")
            self.pm_alert_label.pack_forget()

        # هشدار دستورکار باز بیش از یک ماه: فقط وقتی وجود داشته باشد و snooze نباشد
        if self.is_overdue_order_alert_snoozed():
            self.order_alert_var.set("")
            self.order_alert_label.pack_forget()
        elif overdue_order_count:
            self.order_alert_var.set(rtl_text(
                to_persian_digits(f"هشدار: تعداد {overdue_order_count} دستورکار باز بیش از یک ماه است. کلیک: مشاهده | راست‌کلیک: غیرفعال‌سازی یک‌ماهه")
            ))
            self.order_alert_label.configure(bg="#fff5e6", fg="#9a4d00")
            self.order_alert_label.pack(fill="x", pady=(0, 4))
            blink_labels.append(("order", self.order_alert_label, "#ff9800", "#ffffff", "#fff5e6", "#9a4d00"))
            show_any_alert = True
        else:
            self.order_alert_var.set("")
            self.order_alert_label.pack_forget()

        if show_any_alert:
            self.alert_box.pack(fill="x", pady=(0, 8), before=self.dash_cards)
        else:
            self.alert_box.pack_forget()

        self._set_alert_blink_labels(blink_labels)
        self.fill(self.dash_tree,rows)
        self.fill(self.failure_tree,failures)
        self.fill(self.cause_tree,causes)
        # نمایش شش ماه اخیر بر اساس تقویم شمسی؛ حتی ماه‌های بدون تعمیر نیز نمایش داده می‌شوند.
        today_jy, today_jm, _ = gregorian_to_jalali(date.today().year, date.today().month, date.today().day)
        jalali_months = []
        for offset in range(5, -1, -1):
            jy = today_jy
            jm = today_jm - offset
            while jm <= 0:
                jm += 12
                jy -= 1
            key = f"{jy:04d}-{jm:02d}"
            label = f"{jy:04d}/{jm:02d}"
            jalali_months.append((key, label))
        monthly_map = {key: [0, 0.0] for key, _ in jalali_months}
        for completed_date, downtime in chart_history:
            try:
                gy, gm, gd = map(int, str(completed_date)[:10].split("-"))
                jy, jm, _ = gregorian_to_jalali(gy, gm, gd)
                key = f"{jy:04d}-{jm:02d}"
                if key in monthly_map:
                    monthly_map[key][0] += 1
                    monthly_map[key][1] += float(downtime or 0)
            except (ValueError, TypeError):
                continue
        self.dashboard_charts["repairs"]["values"] = [(label, monthly_map[key][0]) for key, label in jalali_months]
        self.dashboard_charts["downtime"]["values"] = [(label, monthly_map[key][1]) for key, label in jalali_months]
        self.after_idle(self.redraw_dashboard_charts)

    def get_overdue_order_snooze_until(self):
        raw = (getattr(self, "app_settings", {}) or {}).get("overdue_order_alert_snooze_until", "")
        if not raw:
            return None
        try:
            return date.fromisoformat(str(raw)[:10])
        except ValueError:
            return None

    def is_overdue_order_alert_snoozed(self):
        until = self.get_overdue_order_snooze_until()
        return bool(until and until >= date.today())

    def refresh_overdue_snooze_status(self):
        if not hasattr(self, "overdue_snooze_status"):
            return
        until = self.get_overdue_order_snooze_until()
        if until and until >= date.today():
            self.overdue_snooze_status.set(
                f"وضعیت فعلی: هشدار دستورکار تا {format_jalali(until.isoformat())} غیرفعال است."
            )
        else:
            self.overdue_snooze_status.set("وضعیت فعلی: هشدار دستورکار فعال است.")

    def snooze_overdue_order_alert(self):
        """غیرفعال کردن هشدار دستورکارهای قدیمی برای یک ماه."""
        if not messagebox.askyesno(
            "غیرفعال‌سازی هشدار",
            "هشدار دستورکارهای بازِ بیش از یک ماه برای ۳۰ روز آینده غیرفعال شود؟"
        ):
            return
        settings = getattr(self, "app_settings", None) or load_app_settings()
        until = date.today() + timedelta(days=30)
        settings["overdue_order_alert_snooze_until"] = until.isoformat()
        if not save_app_settings(settings):
            messagebox.showerror("خطا", "ذخیره تنظیمات هشدار انجام نشد.")
            return
        self.app_settings = settings
        self.refresh_overdue_snooze_status()
        self.refresh_dashboard()
        messagebox.showinfo(
            "هشدار غیرفعال شد",
            f"هشدار دستورکارهای بازِ بیش از یک ماه تا تاریخ {format_jalali(until.isoformat())} نمایش داده نمی‌شود."
        )

    def clear_overdue_order_alert_snooze(self):
        """فعال‌سازی مجدد فوری هشدار دستورکارهای قدیمی."""
        settings = getattr(self, "app_settings", None) or load_app_settings()
        settings["overdue_order_alert_snooze_until"] = ""
        if not save_app_settings(settings):
            messagebox.showerror("خطا", "ذخیره تنظیمات هشدار انجام نشد.")
            return
        self.app_settings = settings
        self.refresh_overdue_snooze_status()
        self.refresh_dashboard()
        messagebox.showinfo("فعال‌سازی هشدار", "هشدار دستورکارهای بازِ بیش از یک ماه دوباره فعال شد.")

    def _set_alert_blink_labels(self, labels):
        self._alert_blink_labels = labels or []
        if self._alert_blink_labels:
            self._start_alert_blink()
        else:
            self._stop_alert_blink()

    def _start_alert_blink(self):
        if getattr(self, "_alert_blink_active", False):
            return
        self._alert_blink_active = True
        self._alert_blink_on = False
        self._toggle_alert_blink()

    def _stop_alert_blink(self):
        self._alert_blink_active = False
        job = getattr(self, "_alert_blink_job", None)
        if job is not None:
            try:
                self.after_cancel(job)
            except Exception:
                pass
            self._alert_blink_job = None
        self._alert_blink_on = False

    def _toggle_alert_blink(self):
        if not getattr(self, "_alert_blink_active", False):
            return
        labels = getattr(self, "_alert_blink_labels", []) or []
        if not labels:
            self._stop_alert_blink()
            return
        self._alert_blink_on = not self._alert_blink_on
        for item in labels:
            try:
                _key, widget, on_bg, on_fg, off_bg, off_fg = item
                if not widget.winfo_exists():
                    continue
                if self._alert_blink_on:
                    widget.configure(bg=on_bg, fg=on_fg)
                else:
                    widget.configure(bg=off_bg, fg=off_fg)
            except Exception:
                continue
        self._alert_blink_job = self.after(500, self._toggle_alert_blink)

    def notify_startup_alerts(self):
        """فقط وقتی مورد سررسیدشده وجود داشته باشد پیام شروع نمایش داده می‌شود."""
        messages = []
        due_pm = getattr(self, "due_pm_count", 0)
        overdue_orders = getattr(self, "overdue_order_count", 0)
        if due_pm:
            messages.append(
                f"تعداد {due_pm} برنامه پیشگیرانه به موعد انجام رسیده یا از موعد آن گذشته است."
            )
        if overdue_orders and not self.is_overdue_order_alert_snoozed():
            messages.append(
                f"تعداد {overdue_orders} دستورکار باز بیش از یک ماه است."
            )
        if messages:
            messagebox.showwarning(
                "هشدارهای نگهداری و تعمیرات",
                "\n".join(messages) + "\n\nجزئیات را در داشبورد ببینید."
            )

    def refresh_all(self):
        self.refresh_equipment();self.refresh_personnel();self.refresh_programs();self.refresh_plans()
        self.refresh_orders();self.refresh_history();self.refresh_worklog();self.refresh_dashboard()
        # فهرست انتخاب تجهیز در گزارشات نیز پس از افزودن یا حذف تجهیز تازه شود.
        self.refresh_report_equipment_options()
    def create_backup_file(self, target_path):
        """ایجاد نسخه پشتیبان سازگار با پایگاه داده، بدون کپی خام فایل در حال استفاده."""
        target_path = Path(target_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        source = sqlite3.connect(str(DB_PATH))
        destination = sqlite3.connect(str(target_path))
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()
        return target_path

    def auto_backup(self):
        """در شروع برنامه، اگر امروز پشتیبان نداریم یک نسخه بساز و قدیمی‌ها را پاک کن."""
        try:
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            today = jalali_today().replace("/", "-")
            daily_file = BACKUP_DIR / ("cmms_backup_" + today + ".db")
            if not daily_file.exists():
                self.create_backup_file(daily_file)
            # نگهداری ۳۰ روز اخیر؛ فایل‌های قدیمی‌تر حذف می‌شوند.
            cutoff = datetime.now() - timedelta(days=BACKUP_RETENTION_DAYS)
            for old_file in BACKUP_DIR.glob("cmms_backup_*.db"):
                try:
                    modified = datetime.fromtimestamp(old_file.stat().st_mtime)
                    if modified < cutoff:
                        old_file.unlink()
                except OSError:
                    pass
        except Exception as e:
            messagebox.showwarning("پشتیبان‌گیری خودکار", "پشتیبان‌گیری خودکار انجام نشد:\n" + persian_error_message(e))

    def backup(self):
        target=filedialog.asksaveasfilename(title="ذخیره نسخه پشتیبان",defaultextension=".db",
            initialfile="نسخه_پشتیبان.db",filetypes=[("پایگاه داده برنامه","*.db")])
        if target:
            try:
                self.create_backup_file(target)
                messagebox.showinfo("پشتیبان‌گیری","نسخه پشتیبان با موفقیت ذخیره شد.")
            except Exception as e:messagebox.showerror("خطا",persian_error_message(e))

    def manage_backups(self):
        """نمایش، مرتب‌سازی و حذف امن فایل‌های پشتیبان داخل پوشه پشتیبان‌گیری برنامه."""
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        win = tk.Toplevel(self)
        win.title("مدیریت نسخه‌های پشتیبان")
        center_window(win, 850, 480)
        win.minsize(680, 360)
        win.transient(self)

        header = ttk.Frame(win, padding=(12, 10))
        header.pack(fill="x")
        ttk.Label(header, text="نسخه‌های پشتیبان ذخیره‌شده", font=("Tahoma", 12, "bold")).pack(side="right")
        ttk.Label(header, text="محل ذخیره: پوشه پشتیبان‌گیری برنامه", font=("Tahoma", 8)).pack(side="left")

        body = ttk.Frame(win, padding=(12, 0, 12, 8))
        body.pack(fill="both", expand=True)
        columns = ("name", "date", "size", "kind")
        tree = ttk.Treeview(body, columns=columns, show="headings", height=12)
        tree.heading("name", text="نام فایل")
        tree.heading("date", text="تاریخ و ساعت")
        tree.heading("size", text="حجم فایل")
        tree.heading("kind", text="نوع نسخه")
        tree.column("name", width=330, anchor="w")
        tree.column("date", width=160, anchor="center")
        tree.column("size", width=110, anchor="center")
        tree.column("kind", width=150, anchor="center")
        scroll = ttk.Scrollbar(body, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        def refresh_list():
            for item in tree.get_children():
                tree.delete(item)
            files = sorted(BACKUP_DIR.glob("*.db"), key=lambda f: f.stat().st_mtime, reverse=True)
            for file in files:
                try:
                    stat = file.stat()
                    size = stat.st_size
                    if size >= 1024 * 1024:
                        size_text = f"{size / (1024 * 1024):.2f} مگابایت"
                    else:
                        size_text = f"{size / 1024:.1f} کیلوبایت"
                    modified_dt = datetime.fromtimestamp(stat.st_mtime)
                    modified = format_jalali(modified_dt.strftime("%Y-%m-%d")) + modified_dt.strftime(" %H:%M:%S")
                    if "before_restore" in file.name:
                        kind = "نسخه اضطراری"
                    elif file.name.startswith("cmms_backup_"):
                        kind = "پشتیبان خودکار"
                    else:
                        kind = "پشتیبان دستی / سایر موارد"
                    tree.insert("", "end", iid=str(file.resolve()), values=(display_backup_filename(file.name), modified, size_text, kind))
                except OSError:
                    continue
            count = len(tree.get_children())
            count_label.config(text=f"تعداد نسخه‌های موجود: {count}")

        def delete_selected():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("انتخاب نسخه", "لطفاً ابتدا یک نسخه پشتیبان را انتخاب کنید.", parent=win)
                return
            path = Path(selected[0]).resolve()
            if path.parent != BACKUP_DIR.resolve() or path.suffix.lower() != ".db":
                messagebox.showerror("خطا", "فقط فایل‌های پشتیبان داخل پوشه پشتیبان‌گیری برنامه قابل حذف هستند.", parent=win)
                return
            if not messagebox.askyesno("تأیید حذف", f"آیا این نسخه پشتیبان حذف شود؟\n{path.name}\n\nاین عمل قابل برگشت نیست.", parent=win):
                return
            try:
                path.unlink()
                refresh_list()
                messagebox.showinfo("حذف نسخه", "نسخه پشتیبان حذف شد.", parent=win)
            except Exception as e:
                messagebox.showerror("خطا در حذف", persian_error_message(e), parent=win)

        count_label = ttk.Label(win, text="", padding=(12, 0))
        count_label.pack(anchor="e")
        controls = ttk.Frame(win, padding=12)
        controls.pack(fill="x")
        ttk.Button(controls, text="به‌روزرسانی فهرست", command=refresh_list).pack(side="right", padx=4)
        ttk.Button(controls, text="حذف نسخه انتخاب‌شده", command=delete_selected).pack(side="right", padx=4)
        ttk.Button(controls, text="بستن", command=win.destroy).pack(side="left", padx=4)
        refresh_list()

    def restore_backup(self):
        """بازیابی امن دیتابیس از فایل پشتیبان؛ ابتدا از دیتابیس فعلی نسخه می‌گیرد."""
        selected = filedialog.askopenfilename(
            title="انتخاب نسخه پشتیبان برای بازیابی",
            filetypes=[("پایگاه داده برنامه", "*.db"), ("همه فایل‌ها", "*.*")]
        )
        if not selected:
            return

        selected_path = Path(selected).resolve()
        if selected_path == DB_PATH.resolve():
            messagebox.showerror("خطا", "نمی‌توان فایل پایگاه داده در حال استفاده را به‌عنوان نسخه پشتیبان انتخاب کرد.")
            return

        answer = messagebox.askyesno(
            "تأیید بازیابی",
            "با بازیابی، اطلاعات فعلی با اطلاعات داخل نسخه پشتیبان جایگزین می‌شود.\n"
            "ابتدا از اطلاعات فعلی یک نسخه اضطراری ساخته خواهد شد.\n\n"
            "آیا ادامه می‌دهید؟"
        )
        if not answer:
            return

        temp_path = APP_DIR / "cmms_restore_temp.db"
        try:
            # بررسی سلامت فایل انتخاب‌شده و وجود جدول‌های اصلی CMMS
            source = sqlite3.connect(str(selected_path))
            try:
                integrity = source.execute("PRAGMA integrity_check").fetchone()
                if not integrity or integrity[0] != "ok":
                    raise ValueError("فایل انتخاب‌شده سالم نیست یا پایگاه داده معتبری نیست.")
                tables = {
                    row[0] for row in source.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
                required = {
                    "equipment", "personnel", "pm_plans",
                    "orders", "history", "personnel_work"
                }
                missing = required - tables
                if missing:
                    raise ValueError("این فایل، نسخه پشتیبان معتبر برنامه نیست.")
                destination = sqlite3.connect(str(temp_path))
                try:
                    source.backup(destination)
                finally:
                    destination.close()
            finally:
                source.close()

            # بررسی مجدد فایل موقت قبل از جایگزینی دیتابیس
            check = sqlite3.connect(str(temp_path))
            try:
                integrity = check.execute("PRAGMA integrity_check").fetchone()
                if not integrity or integrity[0] != "ok":
                    raise ValueError("در آماده‌سازی نسخه بازیابی خطا رخ داده است.")
            finally:
                check.close()

            # ثبت نسخه اضطراری از دیتابیس فعلی
            BACKUP_DIR.mkdir(parents=True, exist_ok=True)
            stamp = jalali_today().replace("/", "") + "_" + datetime.now().strftime("%H%M%S")
            emergency = BACKUP_DIR / ("cmms_before_restore_" + stamp + ".db")
            self.create_backup_file(emergency)

            # پاک‌سازی فایل‌های جانبی پایگاه داده و جایگزینی اتمی دیتابیس
            current = sqlite3.connect(str(DB_PATH))
            try:
                current.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            finally:
                current.close()
            for suffix in ("-wal", "-shm"):
                sidecar = Path(str(DB_PATH) + suffix)
                if sidecar.exists():
                    sidecar.unlink()

            os.replace(str(temp_path), str(DB_PATH))

            # اعمال مهاجرت‌های لازم برای سازگاری با نسخه فعلی برنامه
            init_db()
            self.refresh_all()
            messagebox.showinfo(
                "بازیابی موفق",
                "اطلاعات با موفقیت بازیابی شد.\n"
                "نسخه اضطراری اطلاعات قبلی نیز در پوشه پشتیبان‌گیری برنامه ذخیره شده است."
            )
        except Exception as e:
            try:
                if temp_path.exists():
                    temp_path.unlink()
            except OSError:
                pass
            messagebox.showerror("خطا در بازیابی", persian_error_message(e))

# کنترل موقت درخواست مجوز
# تا زمان آماده‌شدن نسخه نهایی، درخواست مجوز غیرفعال است.
# برای فعال‌سازی مجدد در نسخه نهایی، مقدار را به True تغییر دهید.
REQUIRE_PERMANENT_LICENSE = True

if __name__=="__main__":
    if not REQUIRE_PERMANENT_LICENSE or ensure_permanent_license():
        init_db()
        app=CMMSApp()
        app.mainloop()
