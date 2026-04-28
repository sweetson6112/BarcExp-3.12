"""
utils/email_sender.py
SMTP email sending for BarcExp shelf-life report
"""
import smtplib
import streamlit as st
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders


def send_shelf_life_email(
    to_email: str,
    file_number: str,
    invoice_number: str,
    sender_name: str,
    items: list[dict],
    attachment_bytes: bytes | None = None,
    attachment_name: str = "shelf_life_report.xlsx",
) -> tuple[bool, str]:
    """
    Send the shelf-life email template.
    items: list of dicts with keys: item_code, description, qty, mfg_date, exp_date, shelf_life_pct
    Returns (success, message)
    """
    try:
        cfg = st.secrets.get("smtp", {})
        host = cfg.get("host", "smtp.gmail.com")
        port = int(cfg.get("port", 587))
        user = cfg.get("user", "")
        password = cfg.get("password", "")

        if not user or not password:
            return False, "SMTP credentials not configured in secrets.toml"

        subject = f"{file_number} Shelf Life - Details"

        # Build table rows
        table_rows = ""
        for item in items:
            table_rows += f"""
            <tr>
                <td style="border:1px solid #ddd;padding:8px;">{item.get('item_code','')}</td>
                <td style="border:1px solid #ddd;padding:8px;">{item.get('description','')}</td>
                <td style="border:1px solid #ddd;padding:8px;text-align:center;">{item.get('qty','')}</td>
                <td style="border:1px solid #ddd;padding:8px;">{item.get('mfg_date','')}</td>
                <td style="border:1px solid #ddd;padding:8px;">{item.get('exp_date','')}</td>
                <td style="border:1px solid #ddd;padding:8px;text-align:center;">{item.get('shelf_life_pct','')}%</td>
            </tr>"""

        html_body = f"""
        <html><body style="font-family:Arial,sans-serif;font-size:14px;">
        <p>Dear Resmi,</p>
        <p>On detailed verification of items received vide your <strong>{invoice_number}</strong>,
        certain products are having minimum shelf life.</p>
        <p>Details are as follows:</p>
        <table style="border-collapse:collapse;width:100%;">
            <thead>
                <tr style="background:#1a56db;color:white;">
                    <th style="border:1px solid #ddd;padding:8px;">Item Code</th>
                    <th style="border:1px solid #ddd;padding:8px;">Item Description</th>
                    <th style="border:1px solid #ddd;padding:8px;">Qty in Nos</th>
                    <th style="border:1px solid #ddd;padding:8px;">Manufacturing Date</th>
                    <th style="border:1px solid #ddd;padding:8px;">Expiry Date</th>
                    <th style="border:1px solid #ddd;padding:8px;">Shelf Life %</th>
                </tr>
            </thead>
            <tbody>{table_rows}</tbody>
        </table>
        <br>
        <p>Please check and do the needful.</p>
        <p>Regards,<br><strong>{sender_name}</strong></p>
        </body></html>
        """

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        if attachment_bytes:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment_bytes)
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{attachment_name}"')
            msg.attach(part)

        with smtplib.SMTP(host, port) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.sendmail(user, [to_email], msg.as_string())

        return True, "Email sent successfully!"

    except Exception as e:
        return False, f"Email failed: {str(e)}"
