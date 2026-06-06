"""Generate mock mortgage PDFs for Lendable testing — 3 borrower profiles."""
import subprocess, shutil, textwrap
from pathlib import Path

ROOT = Path("testing_resources")
TMP  = ROOT / "_tmp"
TMP.mkdir(parents=True, exist_ok=True)

# ── LaTeX helpers ──────────────────────────────────────────────────────────────

def esc(s):
    for ch, rep in [("\\","\\textbackslash{}"),("&","\\&"),("%","\\%"),
                    ("#","\\#"),("_","\\_"),("{","\\{"),("}","\\}"),
                    ("~","\\textasciitilde{}"),("^","\\^{}"),("$","\\$")]:
        s = str(s).replace(ch, rep)
    return s

def usd(n):
    if n == "" or n is None: return ""
    return f"\\${abs(n):,.2f}" if isinstance(n, float) else f"\\${abs(n):,}"

def compile_pdf(tex_src: str, out_path: Path):
    tex_file = TMP / "doc.tex"
    tex_file.write_text(tex_src, encoding="utf-8")
    result = subprocess.run(
        ["pdflatex", "-interaction=nonstopmode", "-output-directory", str(TMP), str(tex_file)],
        capture_output=True, text=True
    )
    pdf = TMP / "doc.pdf"
    if pdf.exists():
        shutil.move(str(pdf), str(out_path))
        print(f"  OK  {out_path.relative_to(ROOT)}")
    else:
        print(f"  FAIL {out_path.name}\n{result.stdout[-600:]}")

def doc_wrapper(title, subtitle, borrower, color_rgb, body):
    return textwrap.dedent(rf"""
        \documentclass[11pt,a4paper]{{article}}
        \usepackage[margin=2cm]{{geometry}}
        \usepackage{{booktabs,array,xcolor,parskip,inputenc}}
        \definecolor{{brand}}{{rgb}}{{{color_rgb}}}
        \newcolumntype{{L}}[1]{{>{{\\raggedright\arraybackslash}}p{{#1}}}}
        \begin{{document}}\pagestyle{{empty}}
        {{\color{{brand}}\rule{{\linewidth}}{{4pt}}}}\\[4pt]
        {{\Large\bfseries {esc(title)}}}\\[2pt]
        {{\small\color{{gray}}{esc(subtitle)}}}\\[2pt]
        {{\small\color{{gray}}Borrower:\ \textbf{{{esc(borrower)}}}}}\\[4pt]
        {{\color{{brand}}\rule{{\linewidth}}{{1pt}}}}
        \vspace{{6pt}}
        {body}
        \end{{document}}
    """).strip()

def two_col(rows):
    out = ["\\begin{tabular}{L{6.5cm} L{8cm}}","\\toprule",
           "\\textbf{Field} & \\textbf{Value}\\\\","\\midrule"]
    for label, value in rows:
        if label == "":
            out.append("\\\\[-4pt]")
        else:
            v = str(value)
            cell = v if v.startswith("\\$") else esc(v)
            out.append(f"{esc(label)} & {cell}\\\\")
    out += ["\\bottomrule","\\end{tabular}"]
    return "\n".join(out)

def ledger(rows):
    out = ["\\begin{tabular}{l L{6cm} r r}","\\toprule",
           "\\textbf{Date} & \\textbf{Description} & \\textbf{Amount} & \\textbf{Balance}\\\\",
           "\\midrule"]
    for date, desc, amount, balance in rows:
        if amount == "":
            amt = ""
        elif isinstance(amount, (int, float)) and amount < 0:
            amt = f"({usd(amount)})"
        else:
            amt = usd(amount)
        out.append(f"{date} & {esc(desc)} & {amt} & {usd(balance)}\\\\")
    out += ["\\bottomrule","\\end{tabular}"]
    return "\n".join(out)


# ── Borrower profiles ──────────────────────────────────────────────────────────
# Expected outcomes baked into data:
#   Alex Green  -> APPROVE FOR REVIEW   (DTI 18.5%, LTV 75.3%, clean, stable)
#   Sam Amber   -> REQUEST ADDITIONAL DOCS (DTI 38.9%, LTV 88.4%, job change, mystery deposit)
#   Jordan Red  -> DECLINE              (DTI 52.1%, LTV 97%, self-employed, NSF fees)

BORROWERS = {

"Alex_Green": {
    "name": "Alex Green", "ssn": "***-**-4821",
    "outcome": "APPROVE FOR REVIEW", "color": "0.13,0.55,0.13",
    "folder": "Alex_Green",
    "docs": [

        # 1 — Form 1003
        ("1_Form1003", "Form 1003 -- Uniform Residential Loan Application", "Fannie Mae / Freddie Mac URLA",
         two_col([
            ("Loan Purpose",                    "Purchase"),
            ("Loan Amount",                     usd(320000)),
            ("Purchase Price",                  usd(425000)),
            ("Property Address",                "412 Maple Drive, Austin, TX 78701"),
            ("LTV Ratio",                       "75.3%  (below 80% -- no PMI required)"),
            ("",""),
            ("Current Employer",                "TechCorp Inc."),
            ("Employment Start",                "March 2019  (7+ years continuous)"),
            ("Monthly Gross Income",            usd(10000)),
            ("",""),
            ("Proposed Monthly Housing (PITI)", usd(2800)),
            ("  - Principal & Interest",        usd(2129)),
            ("  - Property Taxes (est.)",       usd(521)),
            ("  - Homeowners Insurance",        usd(150)),
            ("Monthly Non-Housing Debts",       usd(1200)),
            ("  - Auto Loan",                   usd(420)),
            ("  - Credit Card (Chase)",         usd(780)),
            ("Total Monthly Obligations",       usd(4000)),
            ("Back-End DTI (with PITI)",        "40.0%  (acceptable -- under 43% guideline)"),
            ("Front-End DTI (housing only)",    "28.0%  (excellent -- under 31% guideline)"),
            ("",""),
            ("Total Verified Assets",           usd(162000)),
            ("  - Checking (****9234)",         usd(112000)),
            ("  - Brokerage (****7810)",        usd(50000)),
            ("Down Payment",                    usd(105000)),
            ("Est. Closing Costs",              usd(8500)),
            ("Post-Closing Reserves",           usd(48500)),
            ("Reserve Months (PITI basis)",     "17+ months -- well above 2-month minimum"),
            ("",""),
            ("Outstanding Judgments",           "No"),
            ("Prior Bankruptcy (7 yr)",         "No"),
            ("Property Foreclosed",             "No"),
            ("US Citizen",                      "Yes"),
         ])),

        # 2a — W-2 2024
        ("2a_W2_2024", "W-2 Wage and Tax Statement -- 2024", "IRS Form W-2",
         two_col([
            ("Tax Year",                  "2024"),
            ("Employer",                  "TechCorp Inc."),
            ("Employer EIN",              "82-4491023"),
            ("Employee Name",             "Alex Green"),
            ("Employee SSN",              "***-**-4821"),
            ("",""),
            ("Box 1 -- Wages",            usd(120000)),
            ("Box 2 -- Federal Tax",      usd(22800)),
            ("Box 3 -- SS Wages",         usd(120000)),
            ("Box 4 -- SS Tax",           usd(7440)),
            ("Box 5 -- Medicare Wages",   usd(120000)),
            ("Box 6 -- Medicare Tax",     usd(1740)),
            ("State",                     "TX  (no state income tax)"),
         ])),

        # 2b — W-2 2023
        ("2b_W2_2023", "W-2 Wage and Tax Statement -- 2023", "IRS Form W-2",
         two_col([
            ("Tax Year",                  "2023"),
            ("Employer",                  "TechCorp Inc."),
            ("Employer EIN",              "82-4491023"),
            ("Employee Name",             "Alex Green"),
            ("Employee SSN",              "***-**-4821"),
            ("",""),
            ("Box 1 -- Wages",            usd(110000)),
            ("Box 2 -- Federal Tax",      usd(20900)),
            ("Box 3 -- SS Wages",         usd(110000)),
            ("Box 4 -- SS Tax",           usd(6820)),
            ("Box 5 -- Medicare Wages",   usd(110000)),
            ("Box 6 -- Medicare Tax",     usd(1595)),
            ("State",                     "TX  (no state income tax)"),
         ])),

        # 3 — Pay Stub
        ("3_PayStub", "Pay Stub -- 05/01/2026 to 05/15/2026", "TechCorp Inc. | Payroll Services",
         two_col([
            ("Employee",                  "Alex Green"),
            ("Job Title",                 "Staff Software Engineer"),
            ("Department",                "Engineering"),
            ("Employment Start",          "March 2019"),
            ("Pay Period",                "05/01/2026 - 05/15/2026"),
            ("Pay Date",                  "05/20/2026"),
            ("Pay Frequency",             "Semi-monthly (24x per year)"),
            ("",""),
            ("Gross Pay (this period)",   usd(5000.00)),
            ("Federal Income Tax",        usd(1100.00)),
            ("State Income Tax",          usd(0.00)),
            ("Social Security (6.2%)",    usd(310.00)),
            ("Medicare (1.45%)",          usd(72.50)),
            ("Total Deductions",          usd(1482.50)),
            ("NET PAY",                   usd(3517.50)),
            ("",""),
            ("YTD Gross Earnings",        usd(50000.00)),
            ("YTD Federal Tax",           usd(11000.00)),
            ("Annualized Gross Income",   usd(120000)),
            ("Monthly Gross Income",      usd(10000.00)),
         ])),

        # 4 — Tax Return 2024
        ("4_TaxReturn_2024", "Form 1040 -- U.S. Individual Income Tax Return (2024)", "IRS Form 1040",
         two_col([
            ("Tax Year",                  "2024"),
            ("Filing Status",             "Single"),
            ("Taxpayer",                  "Alex Green   SSN: ***-**-4821"),
            ("",""),
            ("Line 1a -- Wages",          usd(120000)),
            ("Line 2b -- Interest Income",usd(620)),
            ("Total Income",              usd(120620)),
            ("Adjustments",               usd(2000)),
            ("Adjusted Gross Income",     usd(118620)),
            ("Standard Deduction",        usd(14600)),
            ("Taxable Income",            usd(104020)),
            ("",""),
            ("Total Tax",                 usd(21004)),
            ("Federal Tax Withheld",      usd(22800)),
            ("Refund Amount",             usd(1796)),
            ("",""),
            ("NOTE -- 2023 return available separately.",
             "AGI: $108,400  |  Wages: $110,000  |  Same employer. Income trending up (+9% YoY)."),
         ])),

        # 0 — Credit Report
        ("0_CreditReport", "Credit Report -- Tri-Merge", "Equifax / Experian / TransUnion",
         two_col([
            ("Report Date",               "May 15, 2026"),
            ("Borrower",                  "Alex Green"),
            ("SSN",                       "***-**-4821"),
            ("",""),
            ("FICO Score (Equifax)",       "762"),
            ("FICO Score (Experian)",      "758"),
            ("FICO Score (TransUnion)",    "771"),
            ("Representative Score",      "762  (Very Good)"),
            ("",""),
            ("Payment History",           "Clean -- zero late payments, no collections, no derogatory marks"),
            ("Public Records",            "None"),
            ("Bankruptcies",              "None"),
            ("",""),
            ("Revolving Utilization",     "21%  (low -- below 30% guideline)"),
            ("Total Revolving Limit",     usd(28000)),
            ("Total Revolving Balance",   usd(5880)),
            ("",""),
            ("Active Tradelines:",        ""),
            ("  Auto Loan -- Toyota Fin.",  "$420/mo  |  $14,200 balance  |  0x30 lates"),
            ("  Credit Card -- Chase Visa","$780/mo  |  $5,880 balance  |  0x30 lates"),
            ("  Student Loan (paid off)", "Closed in good standing -- 2021"),
            ("",""),
            ("Total Monthly Obligations", usd(1200)),
            ("Months Since Oldest Trade", "84 months  (7 years credit history)"),
            ("Inquiries (12 months)",     "1  (mortgage pre-qualification only)"),
         ])),

        # 5 — Bank Statement (checking — high balance to reconcile with 1003)
        ("5_BankStatement", "Bank Statement -- April 1 to April 30, 2026",
         "First National Bank | Checking Account ****9234",
         "\n".join([
            two_col([
                ("Bank",             "First National Bank"),
                ("Account",          "Checking  ****9234"),
                ("Period",           "April 1 - April 30, 2026"),
                ("Opening Balance",  usd(109600.00)),
                ("Closing Balance",  usd(112150.00)),
                ("Average Balance",  usd(110800.00)),
            ]),
            "\\vspace{8pt}\\subsection*{Transaction History}",
            ledger([
                ("04/01","Opening Balance",                          "",       109600.00),
                ("04/03","Direct Deposit -- TechCorp Inc. Payroll",  3250.00,  112850.00),
                ("04/05","Auto Loan Payment -- Toyota Financial",    -420.00,  112430.00),
                ("04/08","Credit Card Payment -- Chase",             -780.00,  111650.00),
                ("04/12","Groceries",                                -320.00,  111330.00),
                ("04/14","Utilities -- AT&T / Electric",             -215.00,  111115.00),
                ("04/17","Direct Deposit -- TechCorp Inc. Payroll",  3250.00,  114365.00),
                ("04/22","Dining / Entertainment",                   -180.00,  114185.00),
                ("04/26","Insurance Premium",                        -310.00,  113875.00),
                ("04/28","Miscellaneous",                            -125.00,  113750.00),
                ("04/29","Transfer to Brokerage ****7810",          -1600.00,  112150.00),
                ("04/30","Closing Balance",                               "",  112150.00),
            ]),
            "\\vspace{4pt}{\\small\\textit{Notes: Two payroll deposits per month from TechCorp Inc. confirmed. No unexplained deposits. Current rent is being paid separately and will be replaced by proposed mortgage payment. Account balance fully reconciles with Form 1003 asset declaration.}}",
         ])),

        # 5b — Bank Statement March (second month for asset verification)
        ("5b_BankStatement_March", "Bank Statement -- March 1 to March 31, 2026",
         "First National Bank | Checking Account ****9234",
         "\n".join([
            two_col([
                ("Bank",             "First National Bank"),
                ("Account",          "Checking  ****9234"),
                ("Period",           "March 1 - March 31, 2026"),
                ("Opening Balance",  usd(107100.00)),
                ("Closing Balance",  usd(109600.00)),
                ("Average Balance",  usd(108300.00)),
            ]),
            "\\vspace{8pt}\\subsection*{Transaction History}",
            ledger([
                ("03/01","Opening Balance",                          "",       107100.00),
                ("03/03","Direct Deposit -- TechCorp Inc. Payroll",  3250.00,  110350.00),
                ("03/05","Auto Loan Payment -- Toyota Financial",    -420.00,  109930.00),
                ("03/08","Credit Card Payment -- Chase",             -780.00,  109150.00),
                ("03/12","Groceries",                                -310.00,  108840.00),
                ("03/14","Utilities -- AT&T / Electric",             -220.00,  108620.00),
                ("03/17","Direct Deposit -- TechCorp Inc. Payroll",  3250.00,  111870.00),
                ("03/22","Dining / Entertainment",                   -160.00,  111710.00),
                ("03/26","Insurance Premium",                        -310.00,  111400.00),
                ("03/29","Transfer to Brokerage ****7810",          -1800.00,  109600.00),
                ("03/31","Closing Balance",                               "",  109600.00),
            ]),
            "\\vspace{4pt}{\\small\\textit{March closing balance of \\$109,600 carries forward as April opening balance. Two payroll deposits per month consistently from TechCorp Inc.}}",
         ])),

        # 6 — Tax Return 2023 (standalone)
        ("6_TaxReturn_2023", "Form 1040 -- U.S. Individual Income Tax Return (2023)", "IRS Form 1040",
         two_col([
            ("Tax Year",                  "2023"),
            ("Filing Status",             "Single"),
            ("Taxpayer",                  "Alex Green   SSN: ***-**-4821"),
            ("",""),
            ("Line 1a -- Wages",          usd(110000)),
            ("Total Income",              usd(110000)),
            ("Adjustments",               usd(1600)),
            ("Adjusted Gross Income",     usd(108400)),
            ("Standard Deduction",        usd(13850)),
            ("Taxable Income",            usd(94550)),
            ("",""),
            ("Total Tax",                 usd(18650)),
            ("Federal Tax Withheld",      usd(20900)),
            ("Refund Amount",             usd(2250)),
            ("",""),
            ("Employer (same as 2024):",  "TechCorp Inc.  EIN: 82-4491023"),
            ("Income Trend:",             "2023: $110,000  ->  2024: $120,000  (+9.1% YoY increase)"),
         ])),

        # 7 — Brokerage Statement
        ("7_BrokerageStatement", "Brokerage Account Statement -- April 1 to April 30, 2026",
         "Fidelity Investments | Taxable Brokerage Account ****7810",
         "\n".join([
            two_col([
                ("Institution",      "Fidelity Investments"),
                ("Account Type",     "Individual Taxable Brokerage"),
                ("Account Number",   "****7810"),
                ("Account Holder",   "Alex Green"),
                ("Period",           "April 1 - April 30, 2026"),
                ("",""),
                ("Opening Value",    usd(48200.00)),
                ("Contributions",    usd(1600.00)),
                ("Market Gain/Loss", usd(380.00)),
                ("Closing Value",    usd(50180.00)),
                ("",""),
                ("Holdings:",        ""),
                ("  S&P 500 Index Fund (FXAIX)",  "34 shares @ $612.40 = $20,821.60"),
                ("  Total Market ETF (FSKAX)",    "18 shares @ $144.20 = $2,595.60"),
                ("  Money Market (SPAXX)",        "$26,762.80  (liquid, same-day access)"),
                ("",""),
                ("Liquidation Notice:", "Assets are in standard taxable account. Available for withdrawal within 2-3 business days. No surrender charges or penalties."),
            ]),
         ])),
    ],
},  # end Alex Green


"Sam_Amber": {
    "name": "Sam Amber", "ssn": "***-**-7743",
    "outcome": "REQUEST ADDITIONAL DOCS", "color": "0.80,0.50,0.00",
    "folder": "Sam_Amber",
    "docs": [

        # 1 — Form 1003
        ("1_Form1003", "Form 1003 -- Uniform Residential Loan Application", "Fannie Mae / Freddie Mac URLA",
         two_col([
            ("Loan Purpose",              "Purchase"),
            ("Loan Amount",               usd(380000)),
            ("Purchase Price",            usd(430000)),
            ("Property Address",          "88 Riverside Blvd, Nashville, TN 37201"),
            ("LTV Ratio",                 "88.4%  (above 80% -- PMI required)"),
            ("",""),
            ("Current Employer",          "NewJob LLC"),
            ("Employment Start",          "November 2024  (18 months)"),
            ("Previous Employer",         "OldCo Solutions  (left Oct 2024)"),
            ("Monthly Gross Income",      usd(5416)),
            ("",""),
            ("Monthly Debt Obligations",  usd(2100)),
            ("  - Auto Loan",             usd(580)),
            ("  - Student Loans",         usd(420)),
            ("  - Credit Card",           usd(1100)),
            ("Debt-to-Income (DTI)",      "38.9%  (acceptable but elevated)"),
            ("",""),
            ("Total Liquid Assets",       usd(28000)),
            ("Down Payment Required",     usd(50000)),
            ("Est. Closing Costs",        usd(8600)),
            ("Asset Shortfall",           "Borrower states gift funds of $30,600 pending"),
            ("",""),
            ("Outstanding Judgments",     "No"),
            ("Prior Bankruptcy (7 yr)",   "No"),
            ("US Citizen",                "Yes"),
         ])),

        # 2 — W-2 2024
        ("2_W2_2024", "W-2 Wage and Tax Statement -- 2024", "IRS Form W-2",
         two_col([
            ("Tax Year",                  "2024"),
            ("Employer",                  "NewJob LLC"),
            ("Employer EIN",              "55-1823004"),
            ("Employee Name",             "Sam Amber"),
            ("Employee SSN",              "***-**-7743"),
            ("",""),
            ("Box 1 -- Wages",            usd(65000)),
            ("Box 2 -- Federal Tax",      usd(9750)),
            ("Box 3 -- SS Wages",         usd(65000)),
            ("Box 4 -- SS Tax",           usd(4030)),
            ("Box 5 -- Medicare Wages",   usd(65000)),
            ("Box 6 -- Medicare Tax",     usd(942)),
            ("State (TN)",                "No income tax"),
            ("",""),
            ("NOTE:",                     "Prior year W-2 (2023) issued by OldCo Solutions -- wages $48,000. Employer change in Nov 2024."),
         ])),

        # 3 — Pay Stub
        ("3_PayStub", "Pay Stub -- 05/01/2026 to 05/15/2026", "NewJob LLC | Payroll",
         two_col([
            ("Employee",                  "Sam Amber"),
            ("Job Title",                 "Account Manager"),
            ("Employment Start",          "November 2024"),
            ("Pay Period",                "05/01/2026 - 05/15/2026"),
            ("Pay Date",                  "05/20/2026"),
            ("Pay Frequency",             "Semi-monthly (24x per year)"),
            ("",""),
            ("Gross Pay (this period)",   usd(2708.33)),
            ("Federal Income Tax",        usd(406.25)),
            ("State Income Tax",          usd(0.00)),
            ("Social Security (6.2%)",    usd(167.92)),
            ("Medicare (1.45%)",          usd(39.27)),
            ("Total Deductions",          usd(613.44)),
            ("NET PAY",                   usd(2094.89)),
            ("",""),
            ("YTD Gross Earnings",        usd(27083.33)),
            ("Annualized Gross Income",   usd(65000)),
            ("Monthly Gross Income",      usd(5416.67)),
         ])),

        # 4 — Tax Return 2024
        ("4_TaxReturn_2024", "Form 1040 -- U.S. Individual Income Tax Return (2024)", "IRS Form 1040",
         two_col([
            ("Tax Year",                  "2024"),
            ("Filing Status",             "Single"),
            ("Taxpayer",                  "Sam Amber   SSN: ***-**-7743"),
            ("",""),
            ("Line 1a -- Wages",          usd(65000)),
            ("Total Income",              usd(65000)),
            ("Adjustments",               usd(1800)),
            ("Adjusted Gross Income",     usd(63200)),
            ("Standard Deduction",        usd(14600)),
            ("Taxable Income",            usd(48600)),
            ("",""),
            ("Total Tax",                 usd(8450)),
            ("Federal Tax Withheld",      usd(9100)),
            ("Refund Amount",             usd(650)),
            ("",""),
            ("NOTE -- 2023 return (partial year at OldCo):",
             "Wages: $48,000  |  AGI: $46,500  |  Significant income drop from employer change."),
         ])),

        # 5 — Bank Statement
        ("5_BankStatement", "Bank Statement -- April 1 to April 30, 2026",
         "Regional Trust Bank | Checking Account ****5517",
         "\n".join([
            two_col([
                ("Bank",             "Regional Trust Bank"),
                ("Account",          "Checking  ****5517"),
                ("Period",           "April 1 - April 30, 2026"),
                ("Opening Balance",  usd(9200.00)),
                ("Closing Balance",  usd(11400.00)),
                ("Average Balance",  usd(11800.00)),
            ]),
            "\\vspace{8pt}\\subsection*{Transaction History}",
            ledger([
                ("04/01","Opening Balance",                          "",        9200.00),
                ("04/03","Direct Deposit -- NewJob LLC",             2708.33,  11908.33),
                ("04/06","Auto Loan Payment",                        -580.00,  11328.33),
                ("04/08","Student Loan Payment",                     -420.00,  10908.33),
                ("04/10","Credit Card Payment",                     -1100.00,   9808.33),
                ("04/14","Groceries / Utilities",                    -710.00,   9098.33),
                ("04/17","Direct Deposit -- NewJob LLC",             2708.33,  11806.66),
                ("04/19","DEPOSIT -- SOURCE UNVERIFIED",             8000.00,  19806.66),
                ("04/22","Rent Payment",                            -1500.00,  18306.66),
                ("04/28","ATM Withdrawal",                           -800.00,  17506.66),
                ("04/29","Various Expenses",                        -6106.66,  11400.00),
                ("04/30","Closing Balance",                               "",  11400.00),
            ]),
            "\\vspace{4pt}{\\small\\textit{Flag: Unverified \\$8,000 deposit on 04/19 -- source not documented. Gift funds letter not yet provided.}}",
         ])),

        # 0 — Credit Report
        ("0_CreditReport", "Credit Report -- Tri-Merge", "Equifax / Experian / TransUnion",
         two_col([
            ("Report Date",               "May 15, 2026"),
            ("Borrower",                  "Sam Amber"),
            ("SSN",                       "***-**-7743"),
            ("",""),
            ("FICO Score (Equifax)",       "698"),
            ("FICO Score (Experian)",      "691"),
            ("FICO Score (TransUnion)",    "703"),
            ("Representative Score",      "698  (Fair / borderline Good)"),
            ("",""),
            ("Payment History",           "1x 30-day late on credit card (18 months ago) -- no collections"),
            ("Public Records",            "None"),
            ("Bankruptcies",              "None"),
            ("",""),
            ("Revolving Utilization",     "54%  (elevated -- above 30% guideline)"),
            ("Total Revolving Limit",     usd(12000)),
            ("Total Revolving Balance",   usd(6480)),
            ("",""),
            ("Active Tradelines:",        ""),
            ("  Auto Loan",               "$580/mo  |  $18,400 balance  |  0x30 lates"),
            ("  Student Loan",            "$420/mo  |  $22,100 balance  |  0x30 lates"),
            ("  Credit Card",             "$1,100/mo  |  $6,480 balance  |  1x30 late (18 mo ago)"),
            ("",""),
            ("Total Monthly Obligations", usd(2100)),
            ("Months Since Oldest Trade", "54 months  (4.5 years credit history)"),
            ("Inquiries (12 months)",     "3  (2 auto, 1 mortgage -- recent credit-seeking activity)"),
         ])),
    ],
},  # end Sam Amber


"Jordan_Red": {
    "name": "Jordan Red", "ssn": "***-**-3358",
    "outcome": "DECLINE", "color": "0.75,0.10,0.10",
    "folder": "Jordan_Red",
    "docs": [

        # 1 — Form 1003
        ("1_Form1003", "Form 1003 -- Uniform Residential Loan Application", "Fannie Mae / Freddie Mac URLA",
         two_col([
            ("Loan Purpose",              "Purchase"),
            ("Loan Amount",               usd(415000)),
            ("Purchase Price",            usd(428000)),
            ("Property Address",          "5 Crescent Way, Las Vegas, NV 89101"),
            ("LTV Ratio",                 "97.0%  (at conventional eligibility limit)"),
            ("",""),
            ("Current Employer",          "JR Consulting (Self-Employed)"),
            ("Employment Type",           "Self-employed since January 2022"),
            ("Claimed Monthly Income",    usd(7300)),
            ("",""),
            ("Monthly Debt Obligations",  usd(3800)),
            ("  - Auto Loan",             usd(680)),
            ("  - Personal Loan",         usd(950)),
            ("  - Credit Card (Amex)",    usd(2170)),
            ("Debt-to-Income (DTI)",      "52.1%  (exceeds 43% max -- high risk)"),
            ("",""),
            ("Total Liquid Assets",       usd(8500)),
            ("Down Payment Required",     usd(13000)),
            ("Est. Closing Costs",        usd(8560)),
            ("Asset Shortfall",           "Insufficient reserves after down payment and closing"),
            ("",""),
            ("Outstanding Judgments",     "No"),
            ("Prior Bankruptcy (7 yr)",   "No"),
            ("US Citizen",                "Yes"),
         ])),

        # 2 — W-2 2024
        ("2_W2_2024", "W-2 Wage and Tax Statement -- 2024", "IRS Form W-2",
         two_col([
            ("Tax Year",                  "2024"),
            ("Employer",                  "PartTime Co.  (part-time W-2 position)"),
            ("Employer EIN",              "91-3302187"),
            ("Employee Name",             "Jordan Red"),
            ("Employee SSN",              "***-**-3358"),
            ("",""),
            ("Box 1 -- Wages",            usd(24000)),
            ("Box 2 -- Federal Tax",      usd(2880)),
            ("Box 3 -- SS Wages",         usd(24000)),
            ("Box 4 -- SS Tax",           usd(1488)),
            ("Box 5 -- Medicare Wages",   usd(24000)),
            ("Box 6 -- Medicare Tax",     usd(348)),
            ("",""),
            ("CRITICAL NOTE:",
             "Part-time W-2 income only $24,000/yr ($2,000/mo). Remaining claimed income is self-employment -- verified separately via Schedule C. Self-employment net is significantly lower than claimed."),
         ])),

        # 3 — Pay Stub / Invoice (self-employed)
        ("3_PayStub", "Self-Employment Income Summary -- May 2026", "JR Consulting",
         two_col([
            ("Business Name",             "JR Consulting"),
            ("Owner",                     "Jordan Red"),
            ("Business Type",             "Sole Proprietor / Self-Employed"),
            ("Operating Since",           "January 2022"),
            ("Period",                    "05/01/2026 - 05/15/2026"),
            ("",""),
            ("Client Invoice -- Period",  usd(5800.00)),
            ("Federal Tax Withheld",      usd(0.00)),
            ("State Tax Withheld",        usd(0.00)),
            ("Self-Employment Tax",       "To be paid quarterly (estimated)"),
            ("NET (gross client payment)",usd(5800.00)),
            ("",""),
            ("YTD Client Billings",       usd(29000.00)),
            ("YTD Expenses (est.)",       usd(18700.00)),
            ("YTD Net Profit (est.)",     usd(10300.00)),
            ("Annualized Net Profit",     usd(24720)),
            ("Monthly Net (verifiable)",  usd(2060)),
            ("",""),
            ("NOTE:",                     "Gross billings are NOT equivalent to income. Tax returns show Schedule C net after expenses. Verifiable monthly income is approximately $2,060 -- not $5,800 claimed."),
         ])),

        # 4 — Tax Return 2024
        ("4_TaxReturn_2024", "Form 1040 -- U.S. Individual Income Tax Return (2024)", "IRS Form 1040",
         two_col([
            ("Tax Year",                  "2024"),
            ("Filing Status",             "Single"),
            ("Taxpayer",                  "Jordan Red   SSN: ***-**-3358"),
            ("",""),
            ("Line 1a -- W-2 Wages",      usd(24000)),
            ("Schedule C -- Gross Income",usd(18400)),
            ("Schedule C -- Expenses",    usd(11600)),
            ("Schedule C -- Net Profit",  usd(6800)),
            ("Total Income",              usd(30800)),
            ("Adjustments",               usd(0)),
            ("Adjusted Gross Income",     usd(30800)),
            ("Standard Deduction",        usd(14600)),
            ("Taxable Income",            usd(16200)),
            ("",""),
            ("Total Tax",                 usd(4200)),
            ("Federal Tax Withheld",      usd(2880)),
            ("Amount Owed",               usd(1320)),
            ("",""),
            ("2023 NOTE:",
             "AGI $29,800 | W-2 $22,000 | Sch C Net $1,700. Net income declining."),
            ("Monthly Verifiable Income:",
             "($30,800 AGI) / 12 = $2,567/mo  -- far below $7,300 claimed on 1003."),
         ])),

        # 5 — Bank Statement
        ("5_BankStatement", "Bank Statement -- April 1 to April 30, 2026",
         "Desert Community Bank | Checking Account ****1190",
         "\n".join([
            two_col([
                ("Bank",             "Desert Community Bank"),
                ("Account",          "Checking  ****1190"),
                ("Period",           "April 1 - April 30, 2026"),
                ("Opening Balance",  usd(3100.00)),
                ("Closing Balance",  usd(1850.00)),
                ("Average Balance",  usd(3200.00)),
            ]),
            "\\vspace{8pt}\\subsection*{Transaction History}",
            ledger([
                ("04/01","Opening Balance",                          "",        3100.00),
                ("04/03","Client Payment -- JR Consulting",          5800.00,   8900.00),
                ("04/04","Credit Card Payment -- Amex",             -2200.00,   6700.00),
                ("04/05","NSF FEE -- Insufficient Funds",             -35.00,   6665.00),
                ("04/07","Auto Loan Payment",                        -680.00,   5985.00),
                ("04/09","Personal Loan Payment",                    -950.00,   5035.00),
                ("04/11","Cash Advance Repayment",                  -1200.00,   3835.00),
                ("04/15","Utilities / Groceries",                    -820.00,   3015.00),
                ("04/20","RETURNED CHECK FEE",                        -35.00,   2980.00),
                ("04/22","Rent -- Late Fee Included",                -980.00,   2000.00),
                ("04/28","ATM Withdrawal",                           -150.00,   1850.00),
                ("04/30","Closing Balance",                               "",   1850.00),
            ]),
            "\\vspace{4pt}{\\small\\textit{Flags: NSF fee (04/05), returned check fee (04/20), late rent payment, cash advance repayment. Account balance declining. Insufficient reserves for proposed transaction.}}",
         ])),

        # 0 — Credit Report
        ("0_CreditReport", "Credit Report -- Tri-Merge", "Equifax / Experian / TransUnion",
         two_col([
            ("Report Date",               "May 15, 2026"),
            ("Borrower",                  "Jordan Red"),
            ("SSN",                       "***-**-3358"),
            ("",""),
            ("FICO Score (Equifax)",       "571"),
            ("FICO Score (Experian)",      "558"),
            ("FICO Score (TransUnion)",    "581"),
            ("Representative Score",      "571  (Poor -- below 580 minimum for conventional)"),
            ("",""),
            ("Payment History",           "3x 30-day late, 1x 60-day late, 1 collection account ($840 medical)"),
            ("Public Records",            "None"),
            ("Bankruptcies",              "None"),
            ("",""),
            ("Revolving Utilization",     "89%  (critical -- severely over 30% guideline)"),
            ("Total Revolving Limit",     usd(8500)),
            ("Total Revolving Balance",   usd(7565)),
            ("",""),
            ("Active Tradelines:",        ""),
            ("  Auto Loan",               "$680/mo  |  $22,800 balance  |  1x30 late"),
            ("  Personal Loan",           "$950/mo  |  $18,500 balance  |  2x30 late"),
            ("  Credit Card (Amex)",      "$2,170/mo  |  $7,565 balance  |  1x60 late"),
            ("  Medical Collection",      "$840 outstanding -- sent to collections 2024"),
            ("",""),
            ("Total Monthly Obligations", usd(3800)),
            ("Months Since Oldest Trade", "48 months  (4 years)"),
            ("Inquiries (12 months)",     "6  (multiple credit applications -- indicates financial stress)"),
         ])),
    ],
},  # end Jordan Red

}  # end BORROWERS


# ── Generate all files ─────────────────────────────────────────────────────────

total = 0
for key, b in BORROWERS.items():
    folder = ROOT / b["folder"]
    folder.mkdir(exist_ok=True)
    # Clear old PDFs
    for old in folder.glob("*.pdf"):
        old.unlink()
    print(f"\n{b['name']}  ({b['outcome']})")
    for fname, title, subtitle, body in b["docs"]:
        src = doc_wrapper(title, subtitle, b["name"], b["color"], body)
        compile_pdf(src, folder / f"{fname}.pdf")
        total += 1

shutil.rmtree(TMP)
print(f"\nDone -- {total} PDFs in testing_resources/")
