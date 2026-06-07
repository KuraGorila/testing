import os
import json
import logging
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# =============================================
# KONFIGURASI - isi via environment variable
# =============================================
TOKEN    = os.environ.get("BOT_TOKEN")
SHEET_ID = os.environ.get("SHEET_ID")

# =============================================
# LOGGING
# =============================================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =============================================
# KONEKSI GOOGLE SHEET
# =============================================
def get_sheet():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    # Coba baca dari environment variable dulu (Railway)
    # kalau tidak ada, baca dari file lokal (testing)
    creds_json = os.environ.get("GOOGLE_CREDENTIALS")
    if creds_json:
        info  = json.loads(creds_json)
        creds = Credentials.from_service_account_info(info, scopes=scopes)
    else:
        creds = Credentials.from_service_account_file("credentials.json", scopes=scopes)

    client = gspread.authorize(creds)
    sh = client.open_by_key(SHEET_ID)

    try:
        sheet = sh.worksheet("Keuangan")
    except:
        sheet = sh.add_worksheet("Keuangan", rows=1000, cols=7)
        sheet.append_row(["Tanggal", "Hari", "Nama", "Username", "Tipe", "Nominal", "Keterangan"])
        sheet.format("A1:G1", {
            "backgroundColor": {"red": 0.11, "green": 0.62, "blue": 0.46},
            "textFormat": {"foregroundColor": {"red": 1, "green": 1, "blue": 1}, "bold": True}
        })
    return sheet

# =============================================
# PARSE NOMINAL: 25000 / 25k / 25rb / 1.5jt
# =============================================
def parse_nominal(s):
    s = s.lower().replace(",", "").replace(".", "")
    multiplier = 1
    if s.endswith("juta") or s.endswith("jt"):
        multiplier = 1_000_000
        s = s.replace("juta", "").replace("jt", "")
    elif s.endswith("ribu") or s.endswith("rb"):
        multiplier = 1_000
        s = s.replace("ribu", "").replace("rb", "")
    elif s.endswith("k"):
        multiplier = 1_000
        s = s.replace("k", "")
    try:
        return int(float(s) * multiplier)
    except:
        return None

# =============================================
# PARSE TRANSAKSI
# =============================================
def parse_transaksi(teks):
    t = teks.strip()
    tipe = None
    sisa = None

    if t.startswith("+ "):
        tipe, sisa = "masuk", t[2:]
    elif t.startswith("- "):
        tipe, sisa = "keluar", t[2:]
    else:
        kata = t.split(" ", 1)
        if kata[0].lower() in ["masuk", "in", "pemasukan"]:
            tipe = "masuk"
            sisa = kata[1] if len(kata) > 1 else ""
        elif kata[0].lower() in ["keluar", "out", "pengeluaran", "bayar"]:
            tipe = "keluar"
            sisa = kata[1] if len(kata) > 1 else ""

    if not tipe or not sisa:
        return None

    bagian  = sisa.strip().split(" ", 1)
    nominal = parse_nominal(bagian[0])
    if not nominal:
        return None

    ket = bagian[1] if len(bagian) > 1 else "-"
    return {"tipe": tipe, "nominal": nominal, "ket": ket}

# =============================================
# SIMPAN KE SHEET
# =============================================
def simpan(nama, uname, tipe, nominal, ket):
    sheet    = get_sheet()
    hari_map = {0:"Senin",1:"Selasa",2:"Rabu",3:"Kamis",4:"Jumat",5:"Sabtu",6:"Minggu"}
    now      = datetime.now()
    tgl      = now.strftime("%d/%m/%Y")
    hari     = hari_map[now.weekday()]
    label    = "Masuk" if tipe == "masuk" else "Keluar"

    sheet.append_row([tgl, hari, nama, uname, label, nominal, ket])

    baris = len(sheet.get_all_values())
    warna = {"red":0.92,"green":0.95,"blue":0.87} if tipe == "masuk" else {"red":0.99,"green":0.92,"blue":0.92}
    sheet.format(f"A{baris}:G{baris}", {"backgroundColor": warna})

# =============================================
# REKAP HARI INI
# =============================================
def rekap(nama):
    sheet    = get_sheet()
    data     = sheet.get_all_values()
    hari_ini = datetime.now().strftime("%d/%m/%Y")
    masuk = keluar = count = 0

    for row in data[1:]:
        if len(row) < 6: continue
        if row[0] == hari_ini and row[2] == nama:
            count += 1
            try:
                n = float(str(row[5]).replace(",",""))
            except:
                n = 0
            if row[4] == "Masuk": masuk += n
            else: keluar += n

    if count == 0:
        return f"📊 Belum ada transaksi hari ini, {nama} 😊"

    return (
        f"📊 Rekap {hari_ini}\n👤 {nama}\n\n"
        f"💰 Masuk : Rp {int(masuk):,}\n"
        f"💸 Keluar: Rp {int(keluar):,}\n"
        f"📈 Saldo : Rp {int(masuk-keluar):,}\n"
        f"🔢 {count} transaksi"
    ).replace(",", ".")

# =============================================
# HANDLER TELEGRAM
# =============================================
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nama = update.effective_user.first_name
    await update.message.reply_text(
        f"👋 Halo {nama}!\n\n"
        "Cara catat pengeluaran:\n"
        "keluar 25000 nasi goreng\n"
        "- 50rb bensin\n\n"
        "Cara catat pemasukan:\n"
        "masuk 5jt gaji\n"
        "+ 500k bonus\n\n"
        "Perintah:\n"
        "/rekap - ringkasan hari ini\n"
        "/start - panduan ini"
    )

async def cmd_rekap(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    nama = user.first_name + (" " + user.last_name if user.last_name else "")
    await update.message.reply_text(rekap(nama))

async def pesan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user  = update.effective_user
    nama  = user.first_name + (" " + user.last_name if user.last_name else "")
    uname = "@" + user.username if user.username else "-"
    teks  = update.message.text.strip()

    hasil = parse_transaksi(teks)
    if hasil:
        simpan(nama, uname, hasil["tipe"], hasil["nominal"], hasil["ket"])
        label = "💰 Masuk" if hasil["tipe"] == "masuk" else "💸 Keluar"
        await update.message.reply_text(
            f"✅ Tercatat!\n"
            f"{label} Rp {hasil['nominal']:,}\n"
            f"📝 {hasil['ket']}"
        )
    else:
        await update.message.reply_text(
            "❓ Format tidak dikenal.\n\n"
            "Contoh:\n"
            "keluar 25000 nasi goreng\n"
            "masuk 5jt gaji\n"
            "- 50rb bensin\n"
            "+ 200k freelance"
        )

# =============================================
# MAIN
# =============================================
def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("rekap", cmd_rekap))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, pesan))
    logger.info("Bot berjalan...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
