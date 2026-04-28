"""
pages/master_data.py — Barcode Master File upload and management
"""
import streamlit as st
import pandas as pd
from io import BytesIO
from utils.supabase_client import get_supabase, require_auth


REQUIRED_COLS = {"barcode", "item_number", "description"}


def render():
    user = require_auth()
    supabase = get_supabase()

    st.markdown("## ⚙️ Master Data Management")
    st.divider()

    tab_upload, tab_stats = st.tabs(["📤 Upload Barcode Master", "📈 Statistics"])

    # ── Tab 1: Upload ─────────────────────────────────────────────────────────
    with tab_upload:
        st.markdown("""
        ### Upload Barcode Master File
        Upload a CSV or Excel file containing barcode master data.

        **Required columns** (case-insensitive):
        | Column | Description |
        |--------|-------------|
        | `barcode` | Barcode value (unique per row) |
        | `item_number` | Item/product code |
        | `description` | Item description |

        > 💡 A single item can have **multiple barcodes** — each row = one barcode entry.
        """)

        # Download template
        template_df = pd.DataFrame({
            "barcode": ["BC001", "BC002", "BC003"],
            "item_number": ["ITEM-001", "ITEM-001", "ITEM-002"],
            "description": ["Widget A - Size S", "Widget A - Size M", "Widget B"],
        })
        template_bytes = BytesIO()
        template_df.to_excel(template_bytes, index=False)
        st.download_button(
            "⬇️ Download Template",
            data=template_bytes.getvalue(),
            file_name="barcode_master_template.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

        st.divider()

        uploaded = st.file_uploader(
            "Choose CSV or Excel file",
            type=["csv", "xlsx", "xls"],
            help="Maximum 50MB"
        )

        if uploaded:
            try:
                if uploaded.name.endswith(".csv"):
                    df = pd.read_csv(uploaded)
                else:
                    df = pd.read_excel(uploaded)

                # Normalize column names
                df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

                missing = REQUIRED_COLS - set(df.columns)
                if missing:
                    st.error(f"Missing required columns: {', '.join(missing)}")
                    return

                df = df[["barcode", "item_number", "description"]].dropna(subset=["barcode"])
                df = df.astype(str).applymap(str.strip)

                st.success(f"✅ File parsed: **{len(df):,}** records found")
                st.dataframe(df.head(20), use_container_width=True, hide_index=True)

                if len(df) > 20:
                    st.caption(f"Showing first 20 of {len(df)} rows.")

                # Upload options
                mode = st.radio(
                    "Upload Mode",
                    ["Append (add new records)", "Replace (clear existing and re-upload)"],
                    help="Replace will delete ALL existing barcode master data first."
                )

                if st.button("📤 Upload to Database", type="primary", use_container_width=True):
                    with st.spinner("Uploading..."):
                        if "Replace" in mode:
                            try:
                                supabase.table("barcode_master").delete().neq("id", 0).execute()
                                st.info("Existing records cleared.")
                            except Exception as e:
                                st.warning(f"Clear warning: {e}")

                        # Batch upsert in chunks of 500
                        records = df.to_dict("records")
                        for r in records:
                            r["uploaded_by"] = user["id"]

                        chunk_size = 500
                        success_count = 0
                        errors = []

                        for i in range(0, len(records), chunk_size):
                            chunk = records[i:i + chunk_size]
                            try:
                                supabase.table("barcode_master").upsert(
                                    chunk, on_conflict="barcode"
                                ).execute()
                                success_count += len(chunk)
                            except Exception as e:
                                errors.append(str(e))

                        if errors:
                            st.warning(f"Uploaded {success_count} records with {len(errors)} error(s): {errors[0]}")
                        else:
                            st.success(f"✅ {success_count:,} records uploaded successfully!")
                            st.balloons()

            except Exception as e:
                st.error(f"File parsing error: {e}")

    # ── Tab 2: Stats ─────────────────────────────────────────────────────────
    with tab_stats:
        st.markdown("### Barcode Master Statistics")
        try:
            total_res = supabase.table("barcode_master").select("id, item_number").execute()
            if not total_res.data:
                st.info("No barcode master data loaded yet.")
                return

            df_all = pd.DataFrame(total_res.data)
            total_barcodes = len(df_all)
            unique_items   = df_all["item_number"].nunique()

            c1, c2 = st.columns(2)
            c1.metric("Total Barcodes", f"{total_barcodes:,}")
            c2.metric("Unique Items", f"{unique_items:,}")

            st.divider()
            st.markdown("#### Items with Multiple Barcodes")
            counts = df_all.groupby("item_number").size().reset_index(name="barcode_count")
            multi = counts[counts["barcode_count"] > 1].sort_values("barcode_count", ascending=False)
            if not multi.empty:
                st.dataframe(multi, use_container_width=True, hide_index=True)
            else:
                st.info("All items have exactly one barcode.")

            st.divider()
            if st.button("🗑️ Clear All Master Data", type="secondary"):
                if st.session_state.get("confirm_clear"):
                    supabase.table("barcode_master").delete().neq("id", 0).execute()
                    st.success("All master data cleared.")
                    st.session_state.confirm_clear = False
                    st.rerun()
                else:
                    st.session_state.confirm_clear = True
                    st.warning("⚠️ Click again to confirm deletion of ALL barcode master data!")

        except Exception as e:
            st.error(f"Could not load statistics: {e}")
