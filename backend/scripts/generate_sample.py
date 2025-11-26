"""Generate the bundled synthetic sample PDF (fictional people and company).

Usage (from backend/):  python scripts/generate_sample.py
Requires the dev dependency `reportlab`. The output is committed to samples/.
"""

from pathlib import Path

from reportlab import rl_config
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUTPUT = Path(__file__).resolve().parents[2] / "samples" / "sample-employment-agreement.pdf"

BANNER = "SYNTHETIC SAMPLE - fictional document created for the DocuMind demo. Not legal advice."

PAGES: list[list[tuple[str, str]]] = [
    [
        ("title", "Employment Agreement"),
        ("subtitle", "Northwind Lattice Labs, Inc. and Jordan Avery"),
        (
            "p",
            'This Employment Agreement (the "Agreement") is made on 3 March 2025 between '
            "Northwind Lattice Labs, Inc., a fictional software company with its principal office "
            'at 400 Harbor Loop, Suite 12, Port Ellis (the "Company"), and Jordan Avery '
            '(the "Employee").',
        ),
        ("h", "1. Position and Duties"),
        (
            "p",
            "1.1 The Company employs the Employee in the full-time position of Senior Data "
            "Analyst, reporting to the Director of Analytics.",
        ),
        (
            "p",
            "1.2 The Employee will perform the duties reasonably assigned by the Company, "
            "including preparing quarterly business reports, maintaining analytics dashboards "
            "and mentoring junior analysts.",
        ),
        ("h", "2. Commencement and Probation"),
        ("p", '2.1 Employment begins on 1 April 2025 (the "Start Date").'),
        (
            "p",
            "2.2 The first three months of employment are a probation period. During probation "
            "the Company will review the Employee's performance at least once each month.",
        ),
        (
            "p",
            "2.3 The probation period may be extended once by up to one additional month if "
            "the Company notifies the Employee in writing before the probation period ends.",
        ),
    ],
    [
        ("h", "3. Compensation"),
        (
            "p",
            "3.1 The Company will pay the Employee an annual base salary of $120,000, paid in "
            "equal semi-monthly installments, less applicable withholdings.",
        ),
        (
            "p",
            "3.2 The Employee is eligible for an annual performance bonus of up to 10% of the "
            "base salary. Bonus awards depend on individual and Company performance and are "
            "paid by 31 March of the following year.",
        ),
        (
            "p",
            "3.3 The base salary will be reviewed every twelve months. Any increase is at the "
            "Company's discretion.",
        ),
        ("h", "4. Working Hours and Location"),
        (
            "p",
            "4.1 Normal working hours are 40 hours per week, Monday to Friday, between 9:00 and "
            "17:30 with a 30-minute lunch break.",
        ),
        (
            "p",
            "4.2 The Employee may work remotely up to three days per week. The Employee must "
            "attend the Port Ellis office at least two days per week unless the Director of "
            "Analytics approves otherwise in writing.",
        ),
        (
            "p",
            "4.3 The Company will provide a laptop and reimburse up to $50 per month for home "
            "internet costs.",
        ),
    ],
    [
        ("h", "5. Annual Leave"),
        (
            "p",
            "5.1 The Employee is entitled to 20 days of paid annual leave per calendar year, in "
            "addition to public holidays. Leave accrues monthly from the Start Date.",
        ),
        (
            "p",
            "5.2 Up to five unused leave days may be carried over to the next calendar year. "
            "Carried-over days must be used by 30 June of that year.",
        ),
        (
            "p",
            "5.3 Leave requests of more than five consecutive days require at least two weeks' "
            "advance notice.",
        ),
        ("h", "6. Sick Leave"),
        (
            "p",
            "6.1 The Employee is entitled to 10 days of paid sick leave per calendar year. A "
            "medical certificate is required for absences longer than three consecutive days.",
        ),
        ("h", "7. Benefits"),
        (
            "p",
            "7.1 The Employee may enroll in the Company's group health insurance plan from the "
            "Start Date. The Company pays 80% of the employee-only premium.",
        ),
        (
            "p",
            "7.2 The Company provides a professional development budget of $1,500 per calendar "
            "year for courses, conferences or certifications approved by the Employee's manager.",
        ),
    ],
    [
        ("h", "8. Termination"),
        (
            "p",
            "8.1 After the probation period, either party may terminate this Agreement by giving "
            "30 days of written notice to the other party.",
        ),
        (
            "p",
            "8.2 During the probation period, either party may terminate this Agreement by giving "
            "seven days of written notice.",
        ),
        (
            "p",
            "8.3 The Company may terminate this Agreement immediately, without notice, for cause, "
            "including serious misconduct, fraud or a material breach of this Agreement.",
        ),
        (
            "p",
            "8.4 The Company may choose to pay the Employee's base salary for all or part of the "
            "notice period instead of requiring the Employee to work during that period.",
        ),
        (
            "p",
            "8.5 Final pay, including any accrued but unused annual leave, will be paid within "
            "ten business days after the termination date.",
        ),
        (
            "p",
            "8.6 On termination the Employee must return all Company property, including the "
            "laptop, access cards and documents.",
        ),
    ],
    [
        ("h", "9. Confidentiality"),
        (
            "p",
            "9.1 The Employee must keep the Company's confidential information secret during "
            "employment and for two years after employment ends.",
        ),
        ("h", "10. Non-Solicitation"),
        (
            "p",
            "10.1 For 12 months after employment ends, the Employee will not solicit any Company "
            "employee or client with whom the Employee worked during the last year of employment.",
        ),
        ("h", "11. Governing Law"),
        (
            "p",
            "11.1 This Agreement is governed by the laws of the fictional State of Westmarch. "
            "Disputes will first be referred to mediation before any court proceedings.",
        ),
        ("h", "12. Entire Agreement"),
        (
            "p",
            "12.1 This Agreement is the entire agreement between the parties and replaces any "
            "earlier offers or discussions. Changes must be made in writing and signed by both "
            "parties.",
        ),
        ("h", "Signatures"),
        ("p", "Signed for Northwind Lattice Labs, Inc.: Morgan Reyes, Chief People Officer"),
        ("p", "Signed by the Employee: Jordan Avery"),
    ],
]


def _decorate(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica-Oblique", 8)
    canvas.drawString(inch, LETTER[1] - 0.6 * inch, BANNER)
    canvas.drawRightString(LETTER[0] - inch, 0.6 * inch, f"Page {doc.page} of {len(PAGES)}")
    canvas.restoreState()


def main() -> None:
    rl_config.invariant = 1  # reproducible output (fixed timestamps and IDs)
    styles = getSampleStyleSheet()
    style_map = {
        "title": styles["Title"],
        "subtitle": ParagraphStyle("subtitle", parent=styles["Heading3"], alignment=1),
        "h": styles["Heading2"],
        "p": ParagraphStyle("body", parent=styles["BodyText"], fontSize=10.5, leading=15),
    }
    story = []
    for index, page in enumerate(PAGES):
        for kind, text in page:
            story.append(Paragraph(text, style_map[kind]))
            story.append(Spacer(1, 4))
        if index < len(PAGES) - 1:
            story.append(PageBreak())

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=LETTER,
        title="Employment Agreement (Synthetic Sample)",
        author="DocuMind sample generator",
        topMargin=inch,
        bottomMargin=inch,
    )
    doc.build(story, onFirstPage=_decorate, onLaterPages=_decorate)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
