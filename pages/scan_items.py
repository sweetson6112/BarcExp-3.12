"""
pages/scan_items.py — Core barcode & expiry scanning workflow
"""
import streamlit as st
from datetime import date
from utils.supabase_client import get_supabase, require_auth
from utils.helpers import calculate_shelf_life, format_date, shelf_life_color


def render():
    user = require_auth()
    supabase = get_supabase()

    st.markdown("## 🔍 Scan Items")

    # ── Document selection ───────────────────────────────────────────────────
    current_doc = st.session_state.get("current_doc")

    # Let user pick from open docs if none active
    if not current_doc:
        st.info("No active document. Select an open document or create a new one.")
        try:
            open_docs = supabase.table("documents") \
                .select("id,document_number,invoice_number,file_number,actual_line_count,expiry_required,expiry_threshold_pct,inward_date_port") \
                .eq("status", "open").order("created_at", desc=True).execute()

            if not open_docs.data:
                st.warning("No open documents. Please create a new transaction first.")
                return

            doc_options = {
                f"{d['document_number']} | {d['invoice_number']}": d
                for d in open_docs.data
            }
            chosen_key = st.selectbox("Select Open Document", list(doc_options.keys()))
            if st.button("Load Document", type="primary"):
                st.session_state.current_doc = doc_options[chosen_key]
                st.rerun()
        except Exception as e:
            st.error(f"Could not load documents: {e}")
        return

    doc = current_doc
    doc_id         = doc["id"]
    expiry_req     = doc.get("expiry_required", False)
    threshold      = float(doc.get("expiry_threshold_pct", 0) or 0)
    inward_date    = date.fromisoformat(doc["inward_date_port"]) if doc.get("inward_date_port") else date.today()
    actual_lines   = int(doc.get("actual_line_count", 0))

    # ── Header info bar ───────────────────────────────────────────────────────
    st.markdown(f"""
    <div style="background:#eff6ff;border:1px solid #93c5fd;border-radius:10px;padding:0.9rem 1.2rem;margin-bottom:1rem;">
        <strong>📄 {doc['document_number']}</strong> &nbsp;|&nbsp;
        Invoice: <strong>{doc['invoice_number']}</strong> &nbsp;|&nbsp;
        File: <strong>{doc['file_number']}</strong> &nbsp;|&nbsp;
        Expiry Required: <strong>{'✅ Yes' if expiry_req else '❌ No'}</strong>
        {f"&nbsp;|&nbsp; Threshold: <strong>{threshold}%</strong>" if expiry_req else ""}
    </div>
    """, unsafe_allow_html=True)

    # ── Progress ─────────────────────────────────────────────────────────────
    try:
        scanned_res = supabase.table("line_items") \
            .select("id").eq("document_id", doc_id).execute()
        scanned_count = len(scanned_res.data) if scanned_res.data else 0
    except Exception:
        scanned_count = 0

    progress = min(scanned_count / actual_lines, 1.0) if actual_lines > 0 else 0
    col_p1, col_p2 = st.columns([3, 1])
    with col_p1:
        st.progress(progress)
    with col_p2:
        st.markdown(f"**{scanned_count} / {actual_lines}** scanned")

    if scanned_count >= actual_lines:
        st.success("🎉 All items scanned! You can now generate the report.")
        if st.button("✅ Close Document", type="primary"):
            _close_document(supabase, doc_id)
        _show_scanned_table(supabase, doc_id, expiry_req, threshold)
        return

    st.divider()

    # ── Scan form ─────────────────────────────────────────────────────────────
    col_scan, col_result = st.columns([1, 1])

    with col_scan:
        st.markdown("### 📷 Scan Barcode")
        barcode_input = st.text_input(
            "Barcode",
            placeholder="Scan or type barcode here...",
            key="barcode_field",
            help="Use a USB/Bluetooth barcode scanner or type manually"
        )

        scan_clicked = st.button("🔍 Validate Barcode", type="primary", use_container_width=True)

    # ── Barcode validation + item capture ─────────────────────────────────────
    if scan_clicked and barcode_input.strip():
        bc = barcode_input.strip()
        _process_barcode(supabase, bc, doc, user, col_result, inward_date, expiry_req, threshold)

    # ── Scanned items table ───────────────────────────────────────────────────
    st.divider()
    st.markdown("### 📋 Scanned Items")
    _show_scanned_table(supabase, doc_id, expiry_req, threshold)

    # ── Change document button ───────────────────────────────────────────────
    st.divider()
    if st.button("🔄 Switch Document"):
        st.session_state.current_doc = None
        st.rerun()


def _process_barcode(supabase, bc, doc, user, col_result, inward_date, expiry_req, threshold):
    doc_id = doc["id"]

    # Check barcode master
    try:
        master_res = supabase.table("barcode_master") \
            .select("item_number,description").eq("barcode", bc).execute()
        in_master = bool(master_res.data)
        master_item = master_res.data[0] if in_master else None
    except Exception as e:
        st.error(f"Master lookup error: {e}")
        return

    # Count existing serials
    try:
        serial_res = supabase.table("line_items") \
            .select("id").eq("document_id", doc_id).execute()
        next_serial = (len(serial_res.data) + 1) if serial_res.data else 1
    except Exception:
        next_serial = 1

    with col_result:
        if in_master:
            st.markdown(f"""
            <div class="scan-result">
                <strong>✅ Already Barcode Exists</strong><br>
                Item: <strong>{master_item['item_number']}</strong><br>
                Desc: {master_item['description']}
            </div>
            """, unsafe_allow_html=True)

            item_number = master_item["item_number"]
            description = master_item["description"]
            remark = "Already Barcode Exists"
        else:
            st.markdown("""
            <div class="scan-result-new">
                <strong>🆕 New Item — Please fill in details</strong>
            </div>
            """, unsafe_allow_html=True)
            remark = "New Item"
            item_number = st.text_input("Item Number *", key="new_item_no")
            description = st.text_input("Description *", key="new_desc")

        # Expiry fields
        mfg_date = exp_date = qty = None
        if expiry_req:
            st.markdown("**📅 Expiry Details**")
            ec1, ec2, ec3 = st.columns(3)
            with ec1:
                mfg_date = st.date_input("Manufacturing Date", value=date.today(), key="mfg")
            with ec2:
                exp_date = st.date_input("Expiry Date", value=date.today(), key="exp")
            with ec3:
                qty = st.number_input("Quantity", min_value=1, value=1, key="qty")

            if mfg_date and exp_date:
                slp = calculate_shelf_life(mfg_date, exp_date, inward_date)
                color = shelf_life_color(slp, threshold)
                st.metric("Shelf Life %", f"{color} {slp}%")

        # Save button
        if st.button("💾 Save & Next", type="primary", use_container_width=True, key="save_item"):
            if not in_master and not (item_number and description):
                st.error("Item Number and Description are required for new items.")
                return

            # Insert line item
            line_payload = {
                "document_id":  doc_id,
                "serial_number": next_serial,
                "item_number":  item_number,
                "barcode":      bc,
                "description":  description,
                "remark":       remark,
                "scanned_by":   user["id"],
            }
            try:
                li_res = supabase.table("line_items").insert(line_payload).execute()
                line_item_id = li_res.data[0]["id"]
            except Exception as e:
                st.error(f"Error saving item: {e}")
                return

            # Insert expiry if needed
            if expiry_req and mfg_date and exp_date and qty:
                slp = calculate_shelf_life(mfg_date, exp_date, inward_date)
                exp_payload = {
                    "line_item_id":      line_item_id,
                    "document_id":       doc_id,
                    "manufacturing_date": mfg_date.isoformat(),
                    "expiry_date":        exp_date.isoformat(),
                    "quantity":           int(qty),
                    "shelf_life_pct":     slp,
                }
                try:
                    supabase.table("expiry_details").insert(exp_payload).execute()
                except Exception as e:
                    st.warning(f"Expiry saved with warning: {e}")

            st.success(f"✅ Item #{next_serial} saved!")
            st.rerun()


def _show_scanned_table(supabase, doc_id, expiry_req, threshold):
    import pandas as pd
    try:
        items_res = supabase.table("line_items") \
            .select("serial_number,item_number,barcode,description,remark,scanned_at") \
            .eq("document_id", doc_id).order("serial_number").execute()

        if not items_res.data:
            st.caption("No items scanned yet.")
            return

        df = pd.DataFrame(items_res.data)
        df["scanned_at"] = pd.to_datetime(df["scanned_at"]).dt.strftime("%d-%b-%Y %H:%M")
        df.columns = ["S/N", "Item No", "Barcode", "Description", "Remark", "Scanned At"]
        st.dataframe(df, use_container_width=True, hide_index=True)

    except Exception as e:
        st.warning(f"Could not load items: {e}")


def _close_document(supabase, doc_id):
    try:
        supabase.table("documents").update({"status": "completed"}).eq("id", doc_id).execute()
        st.session_state.current_doc = None
        st.success("Document closed successfully!")
        st.rerun()
    except Exception as e:
        st.error(f"Could not close document: {e}")
