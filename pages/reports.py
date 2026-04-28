"""
pages/reports.py — Barcode & Expiry Report with Excel export and email
"""
import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import date
from utils.supabase_client import get_supabase, require_auth
from utils.helpers import calculate_shelf_life, format_date, shelf_life_color
from utils.email_sender import send_shelf_life_email


def render():
    user = require_auth()
    supabase = get_supabase()

    st.markdown("## 📊 Reports")
    st.divider()

    # ── Document selector ─────────────────────────────────────────────────────
    try:
        docs_res = supabase.table("documents") \
            .select("id,document_number,invoice_number,file_number,status,created_at") \
            .order("created_at", desc=True).execute()

        if not docs_res.data:
            st.info("No documents found.")
            return

        doc_map = {
            f"{d['document_number']} | {d['invoice_number']} | {d['status'].upper()}": d
            for d in docs_res.data
        }
        selected_key = st.selectbox("Select Document", list(doc_map.keys()))
        doc = doc_map[selected_key]
        doc_id = doc["id"]
    except Exception as e:
        st.error(f"Could not load documents: {e}")
        return

    st.divider()

    # ── Fetch full document detail ────────────────────────────────────────────
    try:
        full_doc = supabase.table("documents").select("*").eq("id", doc_id).single().execute().data
        items    = supabase.table("line_items").select("*").eq("document_id", doc_id).order("serial_number").execute().data or []
        expiries = supabase.table("expiry_details").select("*").eq("document_id", doc_id).execute().data or []
    except Exception as e:
        st.error(f"Data fetch error: {e}")
        return

    # Map expiry by line_item_id (may be multiple per item)
    exp_by_line = {}
    for ex in expiries:
        lid = ex["line_item_id"]
        exp_by_line.setdefault(lid, []).append(ex)

    inward_date_str = full_doc.get("inward_date_port", "")
    inward_date = date.fromisoformat(inward_date_str) if inward_date_str else date.today()
    threshold = float(full_doc.get("expiry_threshold_pct") or 0)
    expiry_req = full_doc.get("expiry_required", False)

    # ── Report header ──────────────────────────────────────────────────────────
    col_h1, col_h2 = st.columns(2)
    with col_h1:
        st.markdown(f"**Document Number:** {full_doc['document_number']}")
        st.markdown(f"**Invoice Number:** {full_doc['invoice_number']}")
        st.markdown(f"**Bill of Entry No:** {full_doc['bill_of_entry_number']}")
        st.markdown(f"**BOE Date:** {format_date(full_doc.get('bill_of_entry_date'))}")
    with col_h2:
        st.markdown(f"**File Number:** {full_doc['file_number']}")
        st.markdown(f"**Inward Date:** {format_date(full_doc.get('inward_date_port'))}")
        st.markdown(f"**Expiry Threshold:** {threshold}%")
        st.markdown(f"**Container:** {full_doc.get('container_number') or '-'}")

    st.divider()

    # ── Build report rows ─────────────────────────────────────────────────────
    rows = []
    for item in items:
        exps = exp_by_line.get(item["id"], [None])
        for ex in exps:
            mfg_date = exp_date = slp = qty = None
            if ex:
                mfg_date = ex.get("manufacturing_date")
                exp_date  = ex.get("expiry_date")
                slp       = ex.get("shelf_life_pct")
                qty       = ex.get("quantity")

            rows.append({
                "S/N":             item["serial_number"],
                "Item Number":     item["item_number"],
                "Description":     item["description"],
                "Barcode":         item["barcode"],
                "Remark":          item["remark"],
                "Manufacturing Date": format_date(mfg_date) if mfg_date else "",
                "Expiry Date":     format_date(exp_date) if exp_date else "",
                "Shelf Life %":    f"{slp}%" if slp is not None else "",
                "Quantity":        qty if qty else "",
            })

    if rows:
        df_report = pd.DataFrame(rows)

        # Colorize shelf life column
        def hl_shelf(val):
            if not val or val == "":
                return ""
            try:
                pct = float(str(val).replace("%", ""))
                if pct >= threshold:
                    return "background-color: #dcfce7"
                elif pct >= threshold * 0.5:
                    return "background-color: #fef9c3"
                else:
                    return "background-color: #fee2e2"
            except Exception:
                return ""

        styled = df_report.style.applymap(hl_shelf, subset=["Shelf Life %"])
        st.dataframe(styled, use_container_width=True, hide_index=True)
    else:
        st.info("No line items found for this document.")
        return

    st.divider()

    # ── Export & Email ─────────────────────────────────────────────────────────
    col_ex, col_em = st.columns(2)

    with col_ex:
        st.markdown("### 📥 Export Report")
        xlsx_bytes = _build_excel(full_doc, df_report, threshold)
        st.download_button(
            label="⬇️ Download Excel Report",
            data=xlsx_bytes,
            file_name=f"{full_doc['document_number'].replace('/', '-')}_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            type="primary",
        )

    with col_em:
        st.markdown("### 📧 Email Shelf Life Report")

        # Filter items below threshold for email
        below_threshold = [
            r for r in rows
            if r.get("Shelf Life %") and float(str(r["Shelf Life %"]).replace("%","") or 0) < threshold
        ]

        if not below_threshold:
            st.success("✅ All items meet the shelf life threshold — no email needed.")
        else:
            st.warning(f"⚠️ {len(below_threshold)} item(s) below threshold {threshold}%")

        with st.form("email_form"):
            to_email = st.text_input("Send To (Email)", placeholder="resmi@example.com")
            send_all = st.checkbox("Include ALL items (not just below-threshold)", value=False)
            send_clicked = st.form_submit_button("📤 Send Email", use_container_width=True)

        if send_clicked:
            items_for_email = rows if send_all else below_threshold
            if not to_email.strip():
                st.error("Please enter recipient email.")
            elif not items_for_email:
                st.info("No items to send.")
            else:
                email_items = [
                    {
                        "item_code":      r["Item Number"],
                        "description":    r["Description"],
                        "qty":            r.get("Quantity", ""),
                        "mfg_date":       r.get("Manufacturing Date", ""),
                        "exp_date":       r.get("Expiry Date", ""),
                        "shelf_life_pct": r.get("Shelf Life %", "").replace("%", ""),
                    }
                    for r in items_for_email
                ]
                sender_name = user.get("full_name") or user.get("email", "BarcExp User")
                with st.spinner("Sending email..."):
                    ok, msg = send_shelf_life_email(
                        to_email=to_email.strip(),
                        file_number=full_doc["file_number"],
                        invoice_number=full_doc["invoice_number"],
                        sender_name=sender_name,
                        items=email_items,
                        attachment_bytes=xlsx_bytes,
                        attachment_name=f"{full_doc['file_number']}_shelf_life.xlsx",
                    )
                if ok:
                    st.success(f"✅ {msg}")
                else:
                    st.error(f"❌ {msg}")


def _build_excel(doc, df: pd.DataFrame, threshold: float) -> bytes:
    """Build a formatted Excel workbook and return as bytes."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # ── Header sheet ──────────────────────────────────────────────────
        header_data = {
            "Field": [
                "Document Number", "Invoice Number", "Bill of Entry Number",
                "BOE Date", "Inward Date at Port", "Goods Receipt Date",
                "File Number", "Container Number", "Expiry Required",
                "Expiry Threshold %", "Created At"
            ],
            "Value": [
                doc.get("document_number", ""),
                doc.get("invoice_number", ""),
                doc.get("bill_of_entry_number", ""),
                format_date(doc.get("bill_of_entry_date")),
                format_date(doc.get("inward_date_port")),
                format_date(doc.get("goods_receipt_date")),
                doc.get("file_number", ""),
                doc.get("container_number", ""),
                "Yes" if doc.get("expiry_required") else "No",
                str(doc.get("expiry_threshold_pct", "")),
                format_date(doc.get("created_at", "")[:10] if doc.get("created_at") else ""),
            ]
        }
        pd.DataFrame(header_data).to_excel(writer, sheet_name="Header", index=False)

        # ── Line items sheet ──────────────────────────────────────────────
        df.to_excel(writer, sheet_name="Line Items", index=False)

        # Auto-size columns (openpyxl)
        from openpyxl.styles import PatternFill, Font, Alignment
        wb = writer.book

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            # Header row styling
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="1A56DB")
                cell.alignment = Alignment(horizontal="center")

            # Auto-size
            for col in ws.columns:
                max_len = max((len(str(c.value or "")) for c in col), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

            # Shelf life coloring on Line Items sheet
            if sheet_name == "Line Items":
                headers = [cell.value for cell in ws[1]]
                if "Shelf Life %" in headers:
                    sl_col_idx = headers.index("Shelf Life %") + 1
                    for row in ws.iter_rows(min_row=2, min_col=sl_col_idx, max_col=sl_col_idx):
                        for cell in row:
                            val = str(cell.value or "").replace("%", "")
                            try:
                                pct = float(val)
                                if pct >= threshold:
                                    cell.fill = PatternFill("solid", fgColor="DCFCE7")
                                elif pct >= threshold * 0.5:
                                    cell.fill = PatternFill("solid", fgColor="FEF9C3")
                                else:
                                    cell.fill = PatternFill("solid", fgColor="FEE2E2")
                            except Exception:
                                pass

    output.seek(0)
    return output.getvalue()
