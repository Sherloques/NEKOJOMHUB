# 🐱 NekojomHuB

**Roblox account manager & multi-instance launcher สำหรับ Windows** — เขียนโปรแกรมใหม่ตั้งแต่ต้น ภายใต้ชื่อ **NekojomHuB** โดยใช้ระบบการทำงานแบบเดียวกับโปรเจกต์ต้นแบบ (Roblox MultiHub): เพิ่มบัญชีครั้งเดียว เปิดหลายหน้าต่างพร้อมกัน จัดหน้าต่างเป็นกริด ปรับประสิทธิภาพ ตั้งค่า Anti-AFK บันทึก Macro และบันทึก Preset ทั้งชุดได้ในคลิกเดียว

> โปรแกรมนี้เขียนใหม่ทั้งหมด (Python + Tkinter) ไม่ได้คัดลอกโค้ดต้นฉบับมา — แต่ระบบ/ฟีเจอร์ถูกสร้างให้ตรงกับต้นแบบ

## 📸 ภาพหน้าจอโปรแกรม (UI แดง-ดำ มุมโค้ง)

ธีม **แดง-ดำ มุมโค้งทุกองค์ประกอบ** (ปุ่ม/การ์ด/แถบเมนูเป็น Pill ทรงมน): แถบบนสถิติสด **Running / Roblox CPU / Roblox memory**,
Sidebar เมนูตัวหนังสือ (Home / Launch / Servers / Layout / Monitor / Presets / Perf / Beta / Settings / Help / Macro),
การ์ดบัญชีมี **รูปโปรไฟล์ Roblox วงกลม** + @username · used X min ago + สถานะ, Welcome 3 ขั้นตอน, Activity log พับได้

| หน้า | ภาพ |
|---|---|
| ⌂ Home | [`screenshots/01-Home.png`](screenshots/01-Home.png) — การ์ดบัญชีรูปโปรไฟล์จริง, ปุ่ม +Add/Edit/Remove/Check/More, Welcome + Activity log |
| 🚀 Launch | [`screenshots/02-Launch.png`](screenshots/02-Launch.png) — Place ID / Job ID / วางลิงก์เกม, Delay, Max windows |
| ▤ Layout | [`screenshots/03-Layout.png`](screenshots/03-Layout.png) — กริดหน้าต่าง + Preview แบบเรียลไทม์ |
| ◉ Monitor | [`screenshots/04-Monitor.png`](screenshots/04-Monitor.png) — สถิติสด + สถานะทุกบัญชี |
| ⚙ Settings | [`screenshots/05-Settings.png`](screenshots/05-Settings.png) — ธีม, เปิดพร้อม Windows, Master Password |
| ▾ เมนู +Add | [`screenshots/06-Add-Menu.png`](screenshots/06-Add-Menu.png) — Log in with a browser / username:password / Paste cookies / Import from file |
| ➕ Add account | [`screenshots/07-Add-Account.png`](screenshots/07-Add-Account.png) — ฟอร์ม Username/Password/Cookie |

> รูปโปรไฟล์ดึงจาก Roblox Headshot API ตาม user_id ของบัญชี (บัญชีไหนยังไม่มีรูปจะแสดงวงกลมตัวอักษรแทน)
> ภาพแคปจากตัวโปรแกรมจริง ข้อมูลบัญชีเป็นตัวอย่าง บน Windows จะขึ้น "Multi-instance: ACTIVE"

## ⚡ ประสิทธิภาพ (ไม่กินแรม / ไม่แลค)

- **Lazy pages** — เปิดโปรแกรมสร้างเฉพาะหน้า Home (วัดจริง ~84 Widgets), หน้าอื่นสร้างเมื่อเปิดครั้งแรก
- **การ์ดบัญชีแบบ Virtualized Canvas** — วาดเฉพาะแถวที่มองเห็น (~7 แถว) ไม่สร้าง Widget ต่อบัญชี
  (300 บัญชีวาดทั้งลิสต์ ~5-7ms, วาดซ้ำ 1.4ms/ครั้ง, รูปโปรไฟล์โหลดเบื้องหลังแล้วแคชไว้)
- **งานหนักอยู่เบื้องหลัง** — เช็คสถานะ, เปิดเกม, ดึงเซิร์ฟเวอร์/รูปโปรไฟล์, อ่าน CPU/RAM
  ทำงานบน Background Thread ส่งผลกลับทาง Queue หน้าจอไม่ค้าง
- **Debounce** ค้นหาและ Preview กริด, อ่าน CPU แบบ Non-blocking, Activity log จำกัด 120 บรรทัด

---

## ✨ ฟีเจอร์

### 👥 บัญชี (Accounts)
- เพิ่มบัญชีด้วย `username:password` และ/หรือวาง Cookie `.ROBLOSECURITY`
- Import แบบกลุ่ม (bulk) วางหลายบรรทัดครั้งเดียว, Export เป็นไฟล์ข้อความ
- กลุ่ม (Group), ชื่อเล่น (Alias), โน้ต, เกมประจำบัญชี (Place ID)
- ค้นหา, กรองตามกลุ่ม, เรียงลำดับ, แก้ไข/ลบได้
- สถานะสด: อยู่ในเกม / ออนไลน์ / ออฟไลน์ / ถูก sign-out, Robux, Premium
- ข้อมูลบัญชีเก็บแบบ **เข้ารหัสบนเครื่องของคุณเท่านั้น** (คีย์เครื่อง หรือรหัสผ่านหลักของคุณเอง)

### 🚀 การเปิดเกม (Launching)
- เปิดเข้าเกมที่ต้องการ, เซิร์ฟเวอร์เฉพาะ (Job ID) หรือวางลิงก์เกม/เซิร์ฟเวอร์ให้โปรแกรมแยก Place ID ให้อัตโนมัติ
- เปิดหลายบัญชีเข้า**เซิร์ฟเวอร์เดียวกัน**ด้วย Job ID เดียว
- หน่วงเวลาระหว่างบัญชี (Launch delay), จำกัดจำนวนหน้าต่างสูงสุด (Max windows)
- Launch All / Stop All, จัดหน้าต่างอัตโนมัติหลังเปิด

### 🪟 หลายหน้าต่าง & จัดเลย์เอาต์
- กริดอัตโนมัติ จำนวนแถว/คอลัมน์กำหนดเอง, Scale %, ช่องว่าง (Gap), ระยะขอบ (Margin)
- Always-on-top, Borderless, Live preview ขนาดหน้าต่าง

### ⚡ ประสิทธิภาพ & เครื่องมือ
- CPU Priority ให้ Roblox, Minimise All, ดูการใช้ RAM ของ Roblox
- ค่า Graphics preference ที่บันทึกไปกับ Preset

### 💾 Preset
- บันทึกทั้งชุด (บัญชี + การตั้งค่า + เลย์เอาต์) เป็น Preset เข้ารหัส กู้คืนในคลิกเดียว หรือเปิดอัตโนมัติตอนเริ่มโปรแกรม

### 🛠️ อื่น ๆ
- Anti-AFK กันโดนเตะออกจากเกม (ขยับเมาส์นิดเดียวเป็นระยะ)
- Macro Recorder บันทึก/เล่นเมาส์+คีย์บอร์ด (สไตล์ TinyTask)
- ธีมมืด/ธีมสว่าง, เปิดพร้อม Windows

---

## 🚀 วิธีติดตั้งและใช้งาน (Windows)

### วิธีที่ 1 — รันตรง ๆ (แนะนำสำหรับเริ่มต้น)
1. ติดตั้ง **Python 3.10 ขึ้นไป** จาก https://www.python.org (ตอนติดตั้งติ๊ก **"Add python.exe to PATH"**)
2. ดับเบิลคลิก **`START HERE - Run NekojomHuB.bat`**
   - ไฟล์นี้จะติดตั้งไลบรารีที่จำเป็น (`requirements.txt`) ให้อัตโนมัติ แล้วเปิดโปรแกรม

### วิธีที่ 2 — สร้างไอคอนที่ Desktop / Start Menu
1. ดับเบิลคลิก **`Install NekojomHuB.bat`** (ไม่ต้องใช้สิทธิ์ Admin)
2. เปิด **NekojomHuB** จาก Desktop หรือ Start Menu ได้เลย

### วิธีที่ 3 — สร้างไฟล์ `NekojomHuB.exe` (แจกจ่าย/ใช้แบบโปรแกรมเดี่ยว)
1. ดับเบิลคลิก **`Build NekojomHuB.exe.bat`**
2. ไฟล์ที่ได้จะอยู่ที่โฟลเดอร์ `dist\NekojomHuB.exe` — คัดลอกไปใช้เครื่องไหนก็ได้ ไม่ต้องติดตั้ง Python

### รันด้วยคำสั่ง (ทางเลือก)
```bash
pip install -r requirements.txt
python NekojomHuB.py        # หรือดับเบิลคลิก NekojomHuB.pyw (ไม่มีหน้าต่างคอนโซล)
```

---

## 🔑 วิธีเพิ่มบัญชีด้วย Cookie

1. เปิด https://www.roblox.com ด้วยเบราว์เซอร์ แล้วล็อกอินบัญชีของคุณ
2. กด **F12** → แท็บ **Application** (Chrome/Edge) → **Cookies** → `https://www.roblox.com`
3. คัดลอกค่าของ **`.ROBLOSECURITY`** แล้วนำมาวางในช่อง Cookie ตอน "Add account"
   (หรือใช้ปุ่ม **Import** แล้ววางหลายบัญชีครั้งเดียว รูปแบบ `username:password` หรือ Cookie)

> ⚠️ **Cookie คือรหัสผ่านดี ๆ นี่เอง** — ห้ามแชร์ไฟล์ Export หรือโฟลเดอร์ข้อมูลโปรแกรมกับใครเด็ดขาด

บัญชีที่เพิ่มด้วย username/password อย่างเดียวจะถูกเก็บไว้ให้ แต่การ**เปิดเกมต้องมี Cookie** ครับ

---

## 📁 โครงสร้างโปรเจกต์

```
NekojomHuB/
├── NekojomHuB.py / .pyw        # จุดเริ่มโปรแกรม
├── START HERE - Run NekojomHuB.bat
├── Install NekojomHuB.bat      # สร้าง Shortcut Desktop/Start Menu
├── Build NekojomHuB.exe.bat    # สร้าง .exe ด้วย PyInstaller
├── requirements.txt
├── neko/                       # ส่วนแกนหลัก (โลจิกทั้งหมด)
│   ├── config.py               # ชื่อโปรแกรม, เวอร์ชัน, โฟลเดอร์ข้อมูล
│   ├── crypto.py               # เข้ารหัสบัญชี (Fernet + รหัสผ่านหลัก)
│   ├── accounts.py             # จัดการบัญชี, Import/Export, สถานะสด/Robux/Premium
│   ├── launcher.py             # ขอ Auth Ticket + เปิด roblox-player://
│   ├── windowmgr.py            # จัดหน้าต่างเป็นกริด (Win32)
│   ├── perf.py                 # CPU priority, RAM, Minimise, Stop All
│   ├── antiafk.py              # Anti-AFK
│   ├── macro.py                # บันทึก/เล่น Macro
│   ├── presets.py              # Preset ทั้งชุด (เข้ารหัส)
│   └── settings.py             # การตั้งค่าโปรแกรม
└── ui/
    └── main_app.py             # หน้าจอหลัก (5 แท็บ)
```

ข้อมูลบัญชีและการตั้งค่าจะถูกเก็บที่:
`%LOCALAPPDATA%\NekojomHuB\` (อยู่บนเครื่องของคุณเท่านั้น ไม่มีการอัปโหลดไปที่ไหน)

---

## ⚠️ คำเตือน — ใช้ด้วยความเสี่ยงของคุณเอง

การเปิด Roblox หลายหน้าต่างและการควบคุมอินพุตอัตโนมัติ **ละเมิดกฎของ Roblox** และอาจทำให้บัญชีโดนลงโทษ/แบนได้ โปรดใช้บัญชีของตัวเองเท่านั้น ยอมรับความเสี่ยงเอง และแนะนำให้ทุกบัญชีมี **อีเมลที่ยืนยันแล้ว + เปิด 2-Step Verification** ไว้เสมอ เพื่อกู้บัญชีคืนได้หากถูกล็อก

โปรแกรมนี้ไม่ได้มีความเกี่ยวข้องกับ Roblox Corporation

## 🧯 แก้ปัญหาเบื้องต้น

| อาการ | วิธีแก้ |
|---|---|
| ดับเบิลคลิกแล้วหน้าต่างหายแวบ | ติดตั้ง Python โดยติ๊ก "Add to PATH" แล้วรันไฟล์ `.bat` แทน จะเห็นข้อความ Error |
| เปิดเกมไม่ได้ / บอก signed out | Cookie หมดอายุ — ล็อกอินในเบราว์เซอร์ใหม่แล้วคัดลอก Cookie ล่าสุดมาแทน |
| ปุ่มจัดหน้าต่างไม่ทำงาน | ต้องอยู่บน Windows และเปิดเกม Roblox ไว้ก่อน |
| Anti-AFK / Macro ใช้ไม่ได้ | ติดตั้ง `pip install pynput` (ไฟล์ `.bat` ติดตั้งให้แล้ว) |
| ธีม/การตั้งค่าไม่จำ | กดปุ่ม "Apply & save settings" ในแท็บ Presets & Settings |

---

สร้างด้วย ❤️ ภายใต้ชื่อ NekojomHuB — แก้ไขและพัฒนาต่อได้ตามสบาย
