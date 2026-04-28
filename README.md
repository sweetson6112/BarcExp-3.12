# 📦 BarcExp 3.12
**Barcode & Expiry Capture Application**
Created by Sweetson Joseph

---

## Features
- 🔐 Google OAuth + Email/Password authentication (via Supabase Auth)
- 📋 Document header entry with auto-generated document numbers (`CDRSL/BAREXP/001`)
- 📷 Barcode scanning with master validation
- 📅 Expiry & shelf-life tracking with configurable threshold %
- 📊 Formatted Excel reports with color-coded shelf life
- 📧 Shelf-life email alerts (HTML + attachment)
- ⚙️ Barcode master file upload (CSV/Excel)

---

## Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/your-org/barcexp.git
cd barcexp
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up Supabase
1. Create a project at [supabase.com](https://supabase.com)
2. Go to **SQL Editor** and run the contents of `supabase_schema.sql`
3. Enable **Google OAuth** in Authentication → Providers → Google
4. Add your redirect URL: `http://localhost:8501` (or your deployed URL)

### 4. Configure secrets
```bash
cp .env.example .env
# Edit .env with your Supabase URL and anon key
```

Or for Streamlit Cloud, create `.streamlit/secrets.toml`:
```toml
[supabase]
url = "https://your-project.supabase.co"
anon_key = "your-anon-key"
redirect_url = "https://your-app.streamlit.app"

[smtp]
host = "smtp.gmail.com"
port = 587
user = "your-email@gmail.com"
password = "your-app-password"
```

### 5. Run
```bash
streamlit run app.py
```

---

## Deployment (Streamlit Cloud)

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo → set `app.py` as entry point
4. Add secrets in the Streamlit Cloud dashboard

---

## Workflow

```
Login → New Transaction (Header) → Scan Items → Reports → Email
```

### Document Number Format
Auto-generated: `CDRSL/BAREXP/001`, `CDRSL/BAREXP/002`, etc.

### Shelf Life Formula
```
Shelf Life % = (ExpiryDate - InwardDate) / (ExpiryDate - ManufacturingDate) × 100
```

### Barcode Master File Format
| Column | Required |
|--------|----------|
| barcode | ✅ |
| item_number | ✅ |
| description | ✅ |

One row per barcode. Multiple rows allowed per item (for items with multiple barcodes).

---

## Project Structure
```
barcexp/
├── app.py                    # Main entry point & navigation
├── requirements.txt
├── supabase_schema.sql       # Run once in Supabase SQL Editor
├── .streamlit/
│   ├── config.toml           # Theme configuration
│   └── secrets.toml          # ⚠️ Never commit this!
├── pages/
│   ├── login.py              # Google OAuth + Email login
│   ├── dashboard.py          # Home dashboard
│   ├── new_transaction.py    # Header entry
│   ├── scan_items.py         # Barcode scanning workflow
│   ├── reports.py            # Report + Excel export + Email
│   ├── master_data.py        # Barcode master upload
│   └── profile.py            # User profile
└── utils/
    ├── supabase_client.py    # Supabase singleton + auth helpers
    ├── helpers.py            # Shelf life calc, date formatting
    └── email_sender.py       # SMTP email
```
