import re
import boto3
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from app.config import settings


def _boto(service):
    return boto3.client(
        service,
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _fmt(n):
    if n is None: return '—'
    return f'${n:,.0f}'

def _pct(n):
    if n is None: return '—'
    return f'{n:.1f}%'

def _rec_color(action):
    return {
        'approve_for_review':      '#059669',
        'request_additional_docs': '#d97706',
        'decline':                 '#dc2626',
    }.get(action, '#64748b')

def _rec_label(action):
    return {
        'approve_for_review':      'Approve for Review',
        'request_additional_docs': 'Request Additional Docs',
        'decline':                 'Decline',
    }.get(action, action or '—')


# ── HTML template ─────────────────────────────────────────────────────────────

def _build_html(
    borrower_name: str,
    analysis: dict,
    mlo_name: str = '',
    mlo_nmls: str = '',
    mlo_company: str = '',
) -> str:
    action    = analysis.get('recommended_action', '')
    rec_color = _rec_color(action)
    rec_label = _rec_label(action)

    income      = _fmt(analysis.get('verified_monthly_income'))
    consistency = (analysis.get('income_consistency') or '—').replace('_', ' ').title()
    employment  = f"{analysis['total_months_employment']} months" if analysis.get('total_months_employment') is not None else '—'
    fico        = str(analysis['fico_score']) if analysis.get('fico_score') is not None else '—'
    dti         = _pct(analysis.get('dti_ratio'))
    ltv         = _pct(analysis.get('ltv_ratio'))

    flags = analysis.get('flags') or []
    notes = analysis.get('qualification_notes') or ''
    today = date.today().strftime('%B %d, %Y')

    # MLO right-column block
    mlo_lines = []
    if mlo_name:    mlo_lines.append(f'<div style="font-size:13px;color:#1e293b;font-weight:600">{mlo_name}</div>')
    if mlo_nmls:    mlo_lines.append(f'<div style="font-size:11px;color:#64748b;margin-top:2px">NMLS# {mlo_nmls}</div>')
    if mlo_company: mlo_lines.append(f'<div style="font-size:11px;color:#64748b">{mlo_company}</div>')
    mlo_block = '\n'.join(mlo_lines)

    def metric_td(label, value):
        return (
            f'<td width="33%" style="padding:4px">'
            f'<table width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;border-radius:8px">'
            f'<tr><td style="padding:14px 16px">'
            f'<div style="font-size:9px;color:#94a3b8;text-transform:uppercase;letter-spacing:.08em;font-weight:700;margin-bottom:6px">{label}</div>'
            f'<div style="font-size:18px;font-weight:700;color:#1e293b;line-height:1">{value}</div>'
            f'</td></tr></table></td>'
        )

    metrics_rows = (
        f'<tr>{metric_td("Monthly Income", income)}{metric_td("Consistency", consistency)}{metric_td("Employment", employment)}</tr>'
        f'<tr>{metric_td("FICO Score", fico)}{metric_td("DTI Ratio", dti)}{metric_td("LTV Ratio", ltv)}</tr>'
    )

    flags_block = ''
    if flags:
        flag_rows = ''.join(
            f'<tr><td style="padding:8px 14px;font-size:12px;color:#92400e;border-bottom:1px solid #fde68a">&#9888; {f}</td></tr>'
            for f in flags[:8]
        )
        flags_block = f'''
        <tr><td style="padding:0 32px 20px">
          <div style="font-size:10px;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin-bottom:10px">
            Flags ({len(flags)})
          </div>
          <table width="100%" cellpadding="0" cellspacing="0"
            style="background:#fffbeb;border:1px solid #fde68a;border-radius:8px;overflow:hidden">
            {flag_rows}
          </table>
        </td></tr>'''

    notes_block = ''
    if notes:
        notes_block = f'''
        <tr><td style="padding:0 32px 20px">
          <div style="font-size:10px;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin-bottom:8px">
            Underwriting Summary
          </div>
          <div style="font-size:13px;color:#475569;line-height:1.7">{notes}</div>
        </td></tr>'''

    return f'''<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
</head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:Helvetica,Arial,sans-serif">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;padding:32px 16px">
<tr><td align="center">
<table width="600" cellpadding="0" cellspacing="0"
  style="background:#ffffff;border-radius:12px;border:1px solid #e2e8f0">

  <!-- Header -->
  <tr>
    <td style="padding:28px 32px 24px;border-bottom:1px solid #e2e8f0">
      <table width="100%" cellpadding="0" cellspacing="0"><tr>
        <td style="vertical-align:top">
          <div style="font-size:22px;font-weight:700;color:#1e293b;margin-bottom:4px">{borrower_name}</div>
          <div style="font-size:12px;color:#94a3b8">Generated {today}</div>
        </td>
        <td align="right" style="vertical-align:top">
          <div style="font-size:14px;font-weight:700;color:#4f46e5;margin-bottom:4px">Lendable</div>
          {mlo_block}
        </td>
      </tr></table>
    </td>
  </tr>

  <!-- Recommendation banner -->
  <tr>
    <td style="background:{rec_color};padding:16px 32px;border-radius:0">
      <table width="100%" cellpadding="0" cellspacing="0"><tr>
        <td style="color:rgba(255,255,255,.85);font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.1em">
          Recommendation
        </td>
        <td align="right" style="color:#ffffff;font-size:15px;font-weight:700">{rec_label}</td>
      </tr></table>
    </td>
  </tr>

  <!-- Metrics -->
  <tr>
    <td style="padding:24px 28px 20px">
      <div style="font-size:10px;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:.08em;margin-bottom:10px">
        Key Metrics
      </div>
      <table width="100%" cellpadding="0" cellspacing="0">
        {metrics_rows}
      </table>
    </td>
  </tr>

  {flags_block}
  {notes_block}

  <!-- Footer -->
  <tr>
    <td style="padding:18px 32px;border-top:1px solid #e2e8f0;background:#f8fafc;border-radius:0 0 12px 12px">
      <div style="font-size:11px;color:#94a3b8">
        Generated by Lendable &nbsp;·&nbsp;
        This report does not constitute a loan commitment or approval.
      </div>
    </td>
  </tr>

</table>
</td></tr>
</table>
</body>
</html>'''


# ── Public API ────────────────────────────────────────────────────────────────

def send_email_report(
    to_email: str,
    borrower_name: str,
    pdf_bytes: bytes,
    analysis: dict | None = None,
    from_email: str | None = None,
    mlo_name: str = '',
    mlo_nmls: str = '',
    mlo_company: str = '',
):
    from_email = from_email or settings.ses_from_email
    if not from_email:
        raise ValueError("SES_FROM_EMAIL is not configured in .env")

    # Sanitize to prevent email header injection
    safe_name = borrower_name.replace('\r', '').replace('\n', '').strip()

    # multipart/mixed → holds the alternative block + PDF attachment
    msg = MIMEMultipart('mixed')
    msg["Subject"] = f"Loan Application Summary — {safe_name}"
    msg["From"]    = from_email
    msg["To"]      = to_email

    # multipart/alternative → plain text + HTML (email clients pick best version)
    alt = MIMEMultipart('alternative')
    alt.attach(MIMEText(
        f"Dear {safe_name},\n\n"
        "Please find attached your loan application summary prepared by your loan officer.\n\n"
        "This report contains an AI-assisted analysis of your submitted documents. "
        "Your loan officer will follow up with next steps.\n\n"
        "Best regards,\nLendable",
        'plain',
    ))
    if analysis:
        html = _build_html(safe_name, analysis, mlo_name=mlo_name, mlo_nmls=mlo_nmls, mlo_company=mlo_company)
        alt.attach(MIMEText(html, 'html'))
    msg.attach(alt)

    # PDF attachment
    pdf_part = MIMEApplication(pdf_bytes, _subtype="pdf")
    filename_safe = re.sub(r'[^\w\- ]', '', safe_name).strip().replace(' ', '_') or 'document'
    pdf_part.add_header("Content-Disposition", "attachment", filename=f"Lendable_{filename_safe}.pdf")
    msg.attach(pdf_part)

    _boto("ses").send_raw_email(
        Source=from_email,
        Destinations=[to_email],
        RawMessage={"Data": msg.as_string()},
    )
