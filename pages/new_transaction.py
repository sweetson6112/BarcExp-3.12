"""
pages/new_transaction.py — Header entry and document creation
"""
import streamlit as st
from datetime import date, datetime
from utils.supabase_client import get_supabase, require_auth


def render():
    user = require_auth()
    supabase = get_supabase()

    st.markdown("## 📋 New Transaction")
    st.caption("Enter the header details for this consignment.")
    st.divider()

    with st.form("header_form", clear_on_submit=False):
        st.markdown("### 🧾 Invoice & Consignment Details")
        col1, col2 = st.columns(2)

        with col1:
            invoice_no    = st.text_input("Invoice Number *", placeholder="e.g., INV-2024-001")
            boe_number    = st.text_input("Bill of Entry Number *", placeholder="e.g., BOE-2024-555")
            boe_date      = st.date_input("Bill of Entry Date *", value=date.today())
            file_number   = st.text_input("File Number *", placeholder="e.g., DF-2024-099")

        with col2:
            inward_date   = st.date_input("Inward Date at Port *", value=date.today())
            receipt_date  = st.date_input("Date of Goods Receipt at Warehouse *", value=date.today())
            container_no  = st.text_input("Container Number", placeholder="e.g., MSKU1234567")

        st.divider()
        st.markdown("### 📦 Item Line Details")
        col3, col4 = st.columns(2)

        with col3:
            invoice_lines  = st.number_input(
                "Number of Item Lines in Invoice *", min_value=1, value=1, step=1
            )
            actual_lines   = st.number_input(
                "Actual Number of Item Lines Received *", min_value=1, value=1, step=1
            )

        with col4:
            expiry_req = st.selectbox(
                "Expiry Required *",
                ["No", "Yes"],
                help="Whether expiry/manufacturing dates must be captured per item"
            )
            expiry_threshold = st.number_input(
                "Expiry Threshold % *",
                min_value=0.0, max_value=100.0, value=70.0, step=0.5,
                disabled=(expiry_req == "No"),
                help="Minimum acceptable shelf life percentage"
            )

        st.divider()
        submitted = st.form_submit_button(
            "✅ Create Document & Start Scanning",
            type="primary", use_container_width=True
        )

    if submitted:
        # Validation
        errors = []
        if not invoice_no.strip():
            errors.append("Invoice Number is required")
        if not boe_number.strip():
            errors.append("Bill of Entry Number is required")
        if not file_number.strip():
            errors.append("File Number is required")
        if actual_lines > invoice_lines:
            errors.append("Actual lines received cannot exceed invoice line count")

        if errors:
            for e in errors:
                st.error(f"• {e}")
            return

        # Generate document number via Supabase function
        try:
            fn_res = supabase.rpc("generate_document_number").execute()
            doc_number = fn_res.data
        except Exception as e:
            st.error(f"Could not generate document number: {e}")
            return

        doc_payload = {
            "document_number":       doc_number,
            "created_by":            user["id"],
            "invoice_number":        invoice_no.strip(),
            "bill_of_entry_number":  boe_number.strip(),
            "bill_of_entry_date":    boe_date.isoformat(),
            "inward_date_port":      inward_date.isoformat(),
            "goods_receipt_date":    receipt_date.isoformat(),
            "file_number":           file_number.strip(),
            "container_number":      container_no.strip() or None,
            "invoice_line_count":    int(invoice_lines),
            "actual_line_count":     int(actual_lines),
            "expiry_required":       expiry_req == "Yes",
            "expiry_threshold_pct":  float(expiry_threshold) if expiry_req == "Yes" else 0,
            "status":                "open",
        }

        try:
            res = supabase.table("documents").insert(doc_payload).execute()
            if res.data:
                st.session_state.current_doc = res.data[0]
                st.success(
                    f"✅ Document **{doc_number}** created successfully! "
                    "Proceed to **🔍 Scan Items**."
                )
                st.balloons()
                # Show summary
                st.markdown("#### Document Summary")
                c1, c2, c3 = st.columns(3)
                c1.metric("Document Number", doc_number)
                c2.metric("Total Lines Expected", actual_lines)
                c3.metric("Expiry Required", expiry_req)
            else:
                st.error("Document creation failed. Please try again.")
        except Exception as e:
            st.error(f"Database error: {e}")

    # ── Show current open document ──────────────────────────────────────────
    if st.session_state.current_doc:
        doc = st.session_state.current_doc
        st.divider()
        st.info(
            f"📌 **Active Document:** {doc.get('document_number')} | "
            f"Invoice: {doc.get('invoice_number')} | "
            f"File: {doc.get('file_number')}"
        )
        if st.button("🔍 Go to Scanning", type="primary"):
            st.rerun()
