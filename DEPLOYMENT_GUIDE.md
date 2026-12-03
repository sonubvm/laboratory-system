# Dynamic Laboratory Information System (LIS) — Deployment & Machine Connection Guide

## 1. Software Overview
Yeh software **Option A (Python FastAPI + SQLite + Machine Listener + React UI)** par bana hai. Isme:
- **100% Offline & Local** kaam karta hai (data aapke computer ke `data/lab_system.db` file me safe rehta hai).
- **Direct Machine Connect** (HL7 over LAN TCP/IP, ASTM E1381/E1394 over LAN & RS-232 COM Serial Port).
- **Dynamic Reports:** Age aur Sex (Male/Female) ke hisab se automatic Normal Range pick hota hai, abnormal values automatically **Bold** hoti hain, aur MCV/MCH/MCHC/LDL/Globulin/Indirect Bilirubin auto-calculate hote hain.
- **Exact Print & PDF:** Pre-printed letterhead pad ya plain A4 paper dono par print + Code 128 Barcode + PDF Download.

---

## 2. Installation & Deployment (Kisi bhi Windows PC par)
1. Poora `Laboratory system` folder apne Lab PC me copy karein.
2. `setup.bat` par double-click karein (yeh Python `.venv`, packages aur UI setup karega).
3. Desktop shortcut banane ke liye PowerShell me run karein:
   ```powershell
   powershell -ExecutionPolicy Bypass -File create_desktop_shortcut.ps1
   ```
4. Rozana software chalane ke liye **`start_lab.bat`** (ya Desktop shortcut) par double-click karein.
   - Software dedicated app window me `http://127.0.0.1:8000` par khulega.
   - Agar aapko kisi **doosre PC / Reception counter** par bhi kholna ho (same Wi-Fi/LAN par), toh us PC ke browser me `http://<SERVER-PC-IP>:8000` kholein.

---

## 3. Blood Machine (Analyzer) ko Software se Kaise Connect Karein?

### Method A: LAN / Ethernet Cable se (Mindray, Sysmex, Erba, Horiba, Meril, etc.)
1. Lab PC aur Blood Machine ko ek hi router/switch se LAN cable se connect karein.
2. Machine ki **LIS / Host Communication Settings** me jayein:
   - **Host IP:** Apne Lab PC ka IPv4 address dalein (check karne ke liye CMD me `ipconfig` likhein).
   - **Host Port:**
     - Agar machine **HL7** bhejti hai → Port **`5100`** dalein.
     - Agar machine **ASTM** bhejti hai → Port **`5200`** dalein.
   - **Transmission Mode:** Auto-send / Real-time ON rakhein.
3. Windows Firewall me Port `5100`, `5200`, aur `8000` allow kar dein.
4. Jab aap machine me sample run karein toh **Sample ID = Lab No.** (jaise `17`, `18`, `19`) dalein — report apne aap patient ke record me fill ho jayegi!

### Method B: RS-232 Serial Cable / USB-to-Serial se
1. Machine ka RS-232 cable Lab PC me lagayein.
2. Software me **Machine Connect & Logs** tab kholein — wahan upar **Detected Windows Serial COM Ports** (jaise `COM3`) dikh jayega.
3. Machine list me **Serial Analyzer (RS-232 COM)** edit/enable karein, apna COM port aur Baud Rate (usually `9600`) set karein.

### Parameter Mapping Customize Karna
Agar aapki machine koi alag code bhejti hai (jaise `HGB` ki jagah `HB` ya `WBC` ki jagah `LEUK`), toh **Machine Connect & Logs → Machine Code Mapping** me jakar ek baar map kar dein.

---

## 4. Database Backup (Sabse Zaroori)
Saare patients, reports, doctors, aur custom tests ek hi file me save hote hain:
- `data/lab_system.db`

Roz shaam ko is file ki copy Google Drive ya Pendrive me backup rakh lein.
