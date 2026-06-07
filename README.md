# Bot Keuangan Telegram

## Setup

### 1. Google Service Account
1. Buka https://console.cloud.google.com
2. Buat project baru
3. Enable Google Sheets API dan Google Drive API
4. IAM & Admin → Service Accounts → Create Service Account
5. Buat key → JSON → download → rename jadi `credentials.json`
6. Buka Google Sheet → Share → tambahkan email service account (ada di credentials.json, field "client_email")

### 2. Deploy ke Railway
1. Buka https://railway.app → login dengan GitHub
2. New Project → Deploy from GitHub repo
3. Upload semua file ini ke GitHub repo baru
4. Di Railway → Variables → tambahkan:
   - BOT_TOKEN = token bot Telegram kamu
   - SHEET_ID  = ID Google Sheet kamu
5. Tambahkan file credentials.json via Railway → Settings → jangan di-commit ke GitHub!

### 3. Cara pakai bot
- /start  → panduan
- /rekap  → ringkasan hari ini
- keluar 25000 nasi goreng
- masuk 5jt gaji
- - 50rb bensin
- + 200k bonus
