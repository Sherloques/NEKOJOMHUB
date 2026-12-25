# 🐱 NEKOJOMHUB

**Roblox account manager & multi-instance launcher สำหรับ Windows** — ชุดนี้สร้างจากต้นฉบับ
[โปรเจกต์ต้นฉบับ](https://github.com/Roblox-MultiHub/Roblox-MultiHub) (v1.4.8) **ครบทุกไฟล์**
แล้วเปลี่ยนชื่อแบรนด์เป็น **NEKOJOMHUB** ทั้งโปรแกรม (ชื่อโปรแกรม, ไฟล์ `.exe`, ตัวติดตั้ง, โฟลเดอร์ข้อมูล,
ข้อความในหน้าจอ) ภายใต้สัญญาอนุญาต **GPL-3.0** เดิมของต้นฉบับ — ไฟล์ `LICENSE` แนบมา verbatim และเครดิตต้นฉบับไว้ด้านล่าง

> ใช้ได้จริงบน Windows เหมือนต้นฉบับทุกอย่าง: ล็อกอินด้วยเบราว์เซอร์ในตัวโปรแกรม, เปิดหลายหน้าต่าง Roblox พร้อมกัน,
> จัดหน้าต่างเป็นกริด, FPS/Graphics presets, RAM cleaner, Presets, Anti-AFK, Macro recorder, Discord Rich Presence/Bot, Webhook ฯลฯ
> (รายละเอียดทุกปุ่มอยู่ในหน้า **Help** ของโปรแกรมเอง)
>
> หน้านี้คือคู่มือภาษาไทย — หน้าแรกของ repo แบบสากลดูที่ [README.md](README.md)

## 🚀 ใช้งานเลย (Windows 10/11)

| วิธี | ทำอย่างไร |
|---|---|
| **โหลด exe สำเร็จรูป** | ดาวน์โหลด `NEKOJOMHUB.exe` (หรือไฟล์ zip เต็มชุด) จากหน้า **Releases** ของ repo นี้บน GitHub แล้วดับเบิลคลิกเปิดได้เลย ไม่ต้องลงอะไรเพิ่ม (.NET Framework มีใน Windows อยู่แล้ว) |
| **Build + Run** | ดับเบิลคลิก **`START HERE - Build and Run.bat`** — คอมไพล์ด้วย csc ในตัว Windows (~10 วินาที) แล้วเปิดโปรแกรม |
| **ติดตั้งถาวร** | ดับเบิลคลิก **`Install NEKOJOMHUB.bat`** — ติดตั้งแบบผู้ใช้ทั่วไป (ไม่ต้อง Admin) ได้ไอคอน Desktop/Start Menu + รายการใน Add/remove programs |
| **ไฟล์ zip สำเร็จรูป** | จากหน้า **Releases** ของ repo นี้ — ชุดเดียวกับที่แจกผู้เล่นทั่วไป (exe + bat + src) ไฟล์ exe/zip ไม่ได้เก็บไว้ในตัว repo เพื่อให้ผู้ใช้โหลดเวอร์ชันล่าสุดจาก Releases เสมอ |

ถ้า Windows เตือน "protected your PC": คลิกขวาไฟล์ ZIP → Properties → ติ๊ก **Unblock** → OK แล้วแตกไฟล์

## 📁 โครงสร้างไฟล์ (เหมือนต้นฉบับทุกไฟล์ + โฟลเดอร์ python)

```
NEKOJOMHUB/
├── (NEKOJOMHUB.exe)                    # ไม่ได้เก็บใน repo — โหลดจาก Releases หรือ Build เอง
├── START HERE - Build and Run.bat      # Build (ถ้ายังไม่มี exe) แล้วเปิดโปรแกรม
├── Build.bat                           # คอมไพล์อย่างเดียวด้วย csc ของ Windows
├── Rebuild (only needed after editing the source).bat
├── Install NEKOJOMHUB.bat              # ตัวติดตั้งแบบไม่ต้อง Admin
├── app.ico / app.manifest              # ไอคอน + manifest ของ exe
├── LICENSE                             # GPL-3.0 (ต้นฉบับ verbatim)
├── VERSION / CHANGELOG.md / README.txt
├── installer/
│   ├── install.ps1 / uninstall.ps1     # ตัวติดตั้ง/ถอนการติดตั้ง
│   └── NEKOJOMHUB.iss                  # Inno Setup script (สร้าง Setup.exe)
├── site/index.html                     # หน้าเว็บแนะนำโปรแกรม
├── .github/workflows/build.yml         # CI: build บน GitHub Actions (Windows)
└── src/                                # ซอร์ส C# ครบ 50 ไฟล์เหมือนต้นฉบับ
    ├── Program.cs                      # จุดเริ่ม, single-instance, ปลดล็อกบัญชี
    ├── MainForm.cs (+ .Launch/.Layout/.Servers/.Monitor/.Perf/.Presets/
    │              .Settings/.Help/.Beta/.Memory/.Logins)   # หน้าจอทุกหน้า
    ├── Launcher.cs                     # เปิดเกมแบบ RAM (auth ticket), multi-instance
    ├── BrowserLogin.cs                 # ล็อกอินด้วยเบราว์เซอร์ ดึง cookie ให้อัตโนมัติ
    ├── Store.cs / Models.cs            # บัญชีเข้ารหัส DPAPI/รหัสผ่านของเรา, การตั้งค่า
    ├── Api.cs / Avatars.cs             # สถานะสด/Robux/Premium/รูปโปรไฟล์ จาก Roblox API
    ├── WindowLayout.cs                 # กริดหน้าต่าง, pin, rename หน้าต่าง
    ├── Gfx.cs / MemClean.cs / Monitor.cs / GpuMeter.cs     # กราฟิก, RAM cleaner, สถิติ
    ├── AntiAfk.cs / Macro.cs / MacroForm.cs                # กันหลุด + บันทึก/เล่น macro
    ├── DiscordRpc.cs / DiscordBot.cs / Webhook*.cs         # Discord + Webhook แจ้งเตือน
    ├── Theme.cs / Widgets.cs / Dialogs.cs / Lang.cs        # ธีม, UI components, ภาษา
    └── ที่เหลือ: AccountCard, AccountShot, Anim, CapProber, MaxAlts,
        Pickers, RobloxVersions, ScrollFix, SupportBundle, Updater, Usage, Util, Native
```

## 🐍 โฟลเดอร์ `python\` — เวอร์ชัน Python เดิม (เก็บไว้คู่กัน)

โปรแกรม Python + Tkinter ธีม **แดง-ดำ มุมโค้ง** ที่พัฒนาก่อนหน้านี้ ยังอยู่ในโฟลเดอร์ `python\`
ครบทั้งซอร์ส (`NEKOJOMHUB.py`, โมดูล `neko\`, หน้าจอ `ui\`) และภาพหน้าจอใน `python\screenshots\`
รันได้ด้วย `python NEKOJOMHUB.py` (หรือดับเบิลคลิก `START HERE - Run NEKOJOMHUB.bat` ในโฟลเดอร์นั้น) —
ส่วนตัวหลักที่แนะนำให้ใช้จริงคือ exe C# ด้านบน เพราะฟีเจอร์เฉพาะ Windows ครบเหมือนต้นฉบับครับ

## 🔄 อะไรต่างจากต้นฉบับ (เฉพาะการเปลี่ยนแบรนด์)

- ชื่อที่แสดงทุกที่: โปรแกรม/หน้าต่าง/ชื่อไฟล์ exe/ตัวติดตั้ง/ทางลัด → **NEKOJOMHUB**,
  โฟลเดอร์ข้อมูลในเครื่องเป็น `%APPDATA%\NEKOJOMHUB\` (บัญชีของโปรแกรมต้นฉบับ**ไม่ถูกย้ายมาให้อัตโนมัติ**
  เพราะรูปแบบเข้ารหัสผูกกับชื่อโปรแกรม — เพิ่มบัญชีใหม่ด้วย Browser Login หรือ Import cookie ได้เลย)
- ธีมสี **แดง-ดำ** ทั้งโปรแกรม (ธีมสว่างเป็นแดง-ขาว) และใส่โลโก้ NEKOJOM ไว้ที่แถบบนซ้ายของหน้าต่าง, หน้าแรก และไอคอนของไฟล์ exe (โลโก้ฝังในตัว exe ไฟล์ `logo.png` อยู่ข้าง ๆ โปรแกรมด้วย)
- ตัวเช็คอัปเดตอัตโนมัติถูกปิดไว้ (ไม่มี release feed ของ NEKOJOMHUB) เพื่อไม่ให้โปรแกรมทับตัวเองด้วยรุ่นของต้นฉบับ
- ลิงก์ Discord ในโปรแกรมเปลี่ยนเป็น Discord ของร้าน NEKOJOMHUB แล้ว: https://discord.gg/nexplaygamestore99 (ปุ่ม “ร้านเติมโร” หน้าแรก และไอคอน Discord มุมซ้ายบน เปิดลิงก์นี้) ลิงก์ค่ากาแฟ/โดเนทเปลี่ยนเป็น Ko-fi ของเราแล้ว: https://ko-fi.com/nekojom (ปุ่ม “ค่ากาแฟผู้พัฒนา” ใน Settings)
- คำอธิบายทุกปุ่ม (tooltip ⓘ) และเนื้อหาในหน้า Help แปลเป็นภาษาไทยครบแล้วเมื่อตั้งภาษาไทย
- ปุ่ม "Get NEKOJOMHUB" ใน Discord Rich Presence ชี้ไป repo ต้นฉบับ (ต้นทางของซอร์สชุดนี้ เป็นเครดิต)

## 🔐 ความปลอดภัย & ⚠️ คำเตือน

- บัญชีถูกเข้ารหัสเก็บเฉพาะบนเครื่องของคุณ (DPAPI ของ Windows หรือรหัสผ่านที่คุณตั้งเอง) ไม่มีการอัปโหลดไปที่ไหน
  โปรแกรมคุยกับเซิร์ฟเวอร์ของ Roblox เท่านั้น (+ Discord/Webhook ที่คุณตั้งเอง)
- **Cookie คือรหัสผ่าน** — ห้ามแชร์ไฟล์ `accounts.dat` หรือค่าคุกกี้กับใคร
- การเปิด Roblox หลายหน้าต่างและการควบคุมอินพุตอัตโนมัติ **ผิดกฎของ Roblox** และอาจทำให้บัญชีโดนลงโทษได้
  ใช้เฉพาะบัญชีของตัวเอง ยอมรับความเสี่ยงเอง และแนะนำทุกบัญชีมีอีเมลยืนยันแล้ว + เปิด 2-Step Verification เสมอ
- โปรแกรมนี้ไม่ได้มีความเกี่ยวข้องกับ Roblox Corporation

## 🙏 เครดิตต้นฉบับ

ต้นฉบับ: [GitHub ต้นฉบับ](https://github.com/Roblox-MultiHub/Roblox-MultiHub) —
ซอร์ส C# ทั้งชุด (50 ไฟล์ใน `src\`) เป็นงานของผู้พัฒนาต้นฉบับ เผยแพร่ภายใต้ **GNU GPL-3.0**
(ดูไฟล์ `LICENSE`) ชุด NEKOJOMHUB นี้คือการนำซอร์สดังกล่าวมาเปลี่ยนชื่อแบรนด์และแพ็กใหม่
เพื่อให้ใช้งานเป็นโปรแกรมชื่อ NEKOJOMHUB ได้ทันที — ขอบคุณผู้พัฒนาต้นฉบับไว้ ณ ที่นี้
