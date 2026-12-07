import argparse
from io import BytesIO
from pathlib import Path
import re
import shutil

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
import pymupdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


BLACK_HEX = "#000000"
LINK_HEX = "#0000EE"
RULE_HEX = "#333333"
BLACK_RGB = RGBColor(0x00, 0x00, 0x00)
DOCX_LINK_HEX = "0000EE"
FONT_DOCX = "Times New Roman"

PAGE_SIDE_MARGIN_IN = 0.45
PAGE_TOP_MARGIN_IN = 0.38
PAGE_BOTTOM_MARGIN_IN = 0.32

# Largest-first scales tried when fitting the PDF onto exactly one page.
FIT_SCALES = [round(1.12 - step * 0.01, 2) for step in range(23)]
# Body line heights tried (tightest first) to fill leftover space once the font is fixed.
FIT_LEADINGS = [round(1.18 + step * 0.01, 2) for step in range(15)]
# Keeps the four-link contact row on a single line at every scale.
MAX_CONTACT_PT = 9.6
# Word renders Times line heights slightly taller than ReportLab.
DOCX_SCALE_FACTOR = 0.96
MIN_BODY_FONT_PT = 9.0
MIN_FILL_PCT = 90.0

CONTACTS_LINE_1 = [
    ("+91-7008683350", None),
    ("Bengaluru, India", None),
    ("mohanty.subrat.sm@gmail.com", "mailto:mohanty.subrat.sm@gmail.com"),
]
CONTACTS_LINE_2 = [
    ("linkedin.com/in/subrat-mohanty-7539aa269", "https://www.linkedin.com/in/subrat-mohanty-7539aa269"),
    ("github.com/isubratmohanty", "https://github.com/isubratmohanty"),
    ("isubratmohanty.github.io", "https://isubratmohanty.github.io"),
]
ALL_CONTACTS = [*CONTACTS_LINE_1, *CONTACTS_LINE_2]

SHARED_SKILLS = [
    (
        "Cloud & Containers",
        "AWS (Amazon EKS, ECS, ECR, EC2, VPC, ALB, S3, RDS, DynamoDB, IAM, Route 53, "
        "Lambda, AWS Batch, SageMaker, Bedrock, AgentCore, Client VPN), Kubernetes, "
        "Helm, Helmfile, Docker",
    ),
    (
        "Infrastructure as Code (IaC), CI/CD & Workflows",
        "CloudFormation, eksctl, Terraform, Ansible, Jenkins, GitHub Actions, Maven, "
        "Temporal, Git, Linux",
    ),
    (
        "Observability & SRE",
        "Grafana, Loki, OpenTelemetry, ELK Stack (Elasticsearch, Logstash, Kibana), "
        "CloudWatch, Datadog, Site24x7, SLI, SLO, SLA, Incident Response, On-Call, "
        "Root Cause Analysis (RCA), Postmortems, Runbooks, BCP, Disaster Recovery (DR)",
    ),
    (
        "Programming",
        "Python (FastAPI, Boto3, Celery, Redis, REST APIs, OOP), Shell Scripting (Bash)",
    ),
    (
        "Security & Data",
        "DevSecOps, Trivy, OSV, Vulnerability Management, Microsoft Entra ID (Azure AD), "
        "SSO, Conditional Access, Duo MFA, Least-Privilege IAM, TLS, PostgreSQL, MongoDB",
    ),
]

# **text** marks bold. Bold is reserved for metrics.
DATAPOEM_BULLETS = {
    "ownership": (
        "Own reliability for **4+ AWS environments (~60 services)** and lead **4–5 "
        "engineers** across technical planning, mentoring, and delivery; serve as primary "
        "on-call escalation (including off-hours), resolving **70+ incidents** and "
        "contributing to **~60% lower MTTR** via SLI and SLO monitoring, RCA, postmortems, "
        "and runbooks."
    ),
    "eks": (
        "Migrated a microservices platform to Amazon EKS using CloudFormation, eksctl, "
        "Kubernetes, Helmfile, and kubectl, enforcing private AWS Client VPN access and "
        "authenticated APIs."
    ),
    "cicd": (
        "Support **100+ ECS and EC2 deployments per month** using Jenkins and GitHub "
        "Actions, maintaining Lambda-based operational guardrails and secure multi-stage, "
        "non-root Docker builds."
    ),
    "observability": (
        "Set up Grafana, Loki, and OpenTelemetry for EKS alongside ELK (Elasticsearch, "
        "Logstash, Kibana), CloudWatch, and Site24x7; built a Python AI-agent log analyzer "
        "for API failures and a RAG tool for recurring incident patterns."
    ),
    "ml_platform": (
        "Operate **500+ ML training runs per month** (**~10–15 concurrent** training "
        "workloads overall; GPU training runs on Amazon SageMaker, 6-hour to 4-day runs), "
        "using Temporal orchestration and AWS Batch (**~20–30 concurrent** CPU jobs)."
    ),
    "python_devsecops": (
        "Built Python (FastAPI, Celery, Redis, Boto3) DevSecOps release gates (Trivy, OSV, "
        "secret scans) in **~50–60 repos**, plus PostgreSQL and MongoDB validation and "
        "mirroring across **5 environments**."
    ),
    "security_cost": (
        "Moved **~20 internal apps** behind AWS Client VPN with Microsoft Entra ID SSO, "
        "hardening VPC, Security Groups, DNS, IAM, and TLS; cut AWS costs by **~30–40%** "
        "via rightsizing, cleanup, and lifecycle controls, secured a **~15%** AWS discount, "
        "and support BCP and Disaster Recovery (DR)."
    ),
}

SHARED_PRIOR_ROLES = [
    {
        "title": "Independent Cloud & DevOps Consultant",
        "company": "Freelance",
        "location": "",
        "dates": "Apr 2023 - Mar 2024",
        "bullets": [
            "Delivered AWS hosting and deployments (EC2, S3, Route 53, IAM, ALB, "
            "CloudFront), Docker and Nginx setup, GitHub Actions and Jenkins CI/CD, Linux "
            "hardening, SSL and TLS, monitoring, and automated backups for confidential "
            "clients."
        ],
    },
    {
        "title": "Senior Infrastructure Developer",
        "company": "Cognizant",
        "location": "",
        "dates": "Jan 2022 - Mar 2023",
        "bullets": [
            "Standardized AMI and Docker image pipelines, reducing environment drift by "
            "**~40%**; automated vulnerability remediation and improved CI/CD reliability "
            "and deployment timelines by **~30%**.",
            "Maintained shared production infrastructure for availability, security, and "
            "compliance; twice awarded Member of Sprint.",
        ],
    },
    {
        "title": "DevOps Engineer",
        "company": "IBM",
        "location": "",
        "dates": "May 2020 - Dec 2021",
        "bullets": [
            "Automated AWS setup with Ansible (**~50% faster**) and Jenkins, Maven CI/CD "
            "(**~35% higher release frequency**).",
            "Implemented Nagios monitoring supporting **99.9% uptime** and supported "
            "Docker and Kubernetes workloads.",
        ],
    },
]

EDUCATION_LEFT = "B.Tech - Mechanical Engineering, BPUT Rourkela"
EDUCATION_RIGHT = "2018 | 70.6%"

VARIANTS = {
    "sre": {
        "stem": "Subrat_Mohanty_SRE_Platform_Resume",
        "doc_title": "Subrat Mohanty - Site Reliability Engineer Resume",
        "doc_subject": "Site Reliability Engineering and Cloud Platform Resume",
        "headline": "Site Reliability Engineer | AWS, Amazon EKS, Kubernetes, Observability, Python",
        "summary": (
            "Site Reliability Engineer with 6+ years in AWS production, owning reliability "
            "for 4+ environments (~60 services), 500+ monthly ML training runs, and 100+ "
            "monthly deployments while leading 4–5 engineers. Strong in SLI and SLO-driven "
            "reliability, incident response, Amazon EKS, observability, Temporal, AWS "
            "Batch, DevSecOps, and Python automation."
        ),
        "bullet_order": [
            "ownership",
            "ml_platform",
            "observability",
            "eks",
            "cicd",
            "python_devsecops",
            "security_cost",
        ],
    },
    "devops": {
        "stem": "Subrat_Mohanty_DevOps_Cloud_Resume",
        "doc_title": "Subrat Mohanty - Senior Cloud DevOps Engineer Resume",
        "doc_subject": "Cloud DevOps and AWS Infrastructure Engineering Resume",
        "headline": "Senior Cloud DevOps Engineer | AWS, Amazon EKS, Kubernetes, CloudFormation, CI/CD, Python",
        "summary": (
            "Senior Cloud DevOps Engineer with 6+ years building AWS platforms across 4+ "
            "environments (~60 services), Amazon EKS migration, 100+ monthly deployments, "
            "and observability while leading 4–5 engineers. Strong in Infrastructure as "
            "Code (IaC), Kubernetes, DevSecOps, Temporal, AWS Batch, incident response, "
            "and Python."
        ),
        "bullet_order": [
            "eks",
            "cicd",
            "observability",
            "python_devsecops",
            "security_cost",
            "ownership",
            "ml_platform",
        ],
    },
}

FORBIDDEN_TERMS = (
    "prometheus",
    "approximately",
    "◇",
    "cockpit",
    "intellishield",
    "datapoem.ai",
    "drove ~60%",
    "multi-service microservices",
    "devsecops security",
    "deployment repo",
    "parameterized and scheduled",
)

REQUIRED_RESUME_TERMS = (
    "SUMMARY",
    "SKILLS",
    "EXPERIENCE",
    "EDUCATION",
    "Amazon EKS",
    "Helmfile",
    "CloudFormation",
    "Infrastructure as Code (IaC)",
    "Grafana",
    "Loki",
    "OpenTelemetry",
    "Elasticsearch",
    "Logstash",
    "Kibana",
    "Shell Scripting",
    "DevSecOps",
    "microservices",
    "Python",
    "FastAPI",
    "Boto3",
    "Trivy",
    "AgentCore",
    "Conditional Access",
    "Temporal",
    "SageMaker",
    "training workloads overall",
    "Root Cause Analysis (RCA)",
    "Postmortems",
    "Disaster Recovery (DR)",
    "Vulnerability Management",
    "Lambda",
    "rightsizing",
    "mentoring",
    "SLA",
    "contributing to ~60% lower MTTR|contributed to ~60% lower MTTR",
    "~15%",
    "off-hours",
    "mirroring",
    "isubratmohanty.github.io",
)

SLASH_TOKEN_RE = re.compile(r"\b[A-Za-z0-9]+/[A-Za-z0-9]+\b")
DATAPOEM_BULLET_COUNT = 7

COVER_LETTER_PARAGRAPHS = [
    "[Date]",
    "Dear [Hiring Manager Name],",
    (
        "I am applying for the [Role Title] position at [Company Name]. Across 6+ years "
        "in site reliability and cloud DevOps engineering, I have built and operated AWS "
        "production platforms, led incident response, automated CI/CD and Infrastructure "
        "as Code workflows, and partnered with engineering teams to improve reliability, "
        "security, and cost efficiency."
    ),
    (
        "At DataPoem, I own reliability for 4+ AWS environments supporting ~60 services "
        "and lead 4–5 engineers. I migrated a microservices platform to Amazon EKS using "
        "CloudFormation, eksctl, Helmfile, and kubectl, set up Grafana, Loki, and "
        "OpenTelemetry observability, contributed to ~60% lower MTTR across 70+ incidents, "
        "reduced AWS costs by ~30–40%, and built Python DevSecOps release gates protecting "
        "~50–60 repositories."
    ),
    (
        "[Choose one role-specific focus: For SRE roles, highlight SLI and SLO ownership, "
        "incident response and RCA, EKS and ML platform reliability (SageMaker, Temporal, "
        "AWS Batch), and BCP and DR. For Cloud DevOps roles, highlight the Amazon EKS "
        "migration, CloudFormation automation, Jenkins and GitHub Actions CI/CD, Docker, "
        "Grafana, Loki, and ELK observability, and Python operational tooling.]"
    ),
    (
        "I am interested in [Company Name] because [one specific product, infrastructure, "
        "or reliability reason]. I would welcome the opportunity to discuss how my "
        "production ownership and automation background can support [team or product "
        "outcome]."
    ),
    "Sincerely,\nSubrat Mohanty",
]


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bold_markup_to_pdf(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc(text))


def plain_text(text: str) -> str:
    return text.replace("**", "")


def roles_for(variant_key: str) -> list[dict]:
    variant = VARIANTS[variant_key]
    return [
        {
            "title": "Site Reliability Engineer",
            "company": "DataPoem",
            "location": "Bengaluru, India",
            "dates": "Apr 2024 - Present",
            "bullets": [DATAPOEM_BULLETS[key] for key in variant["bullet_order"]],
        },
        *SHARED_PRIOR_ROLES,
    ]


def font_sizes(scale: float) -> dict[str, float]:
    return {
        "name": 20.0 * scale,
        "headline": 9.4 * scale,
        "contact": min(9.0 * scale, MAX_CONTACT_PT),
        "section": 10.6 * scale,
        "body": 9.0 * scale,
        "role": 9.4 * scale,
        "date": 9.1 * scale,
        "company": 9.0 * scale,
    }


def get_pdf_styles(scale: float, text_leading: float = 1.2) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()["Normal"]
    size = font_sizes(scale)
    black = colors.HexColor(BLACK_HEX)

    def style(name, font, font_size, *, align=TA_LEFT, leading=1.2, **extra):
        return ParagraphStyle(
            name,
            parent=base,
            fontName=font,
            fontSize=font_size,
            leading=font_size * leading,
            alignment=align,
            textColor=black,
            **extra,
        )

    return {
        "name": style("Name", "Times-Bold", size["name"], align=TA_CENTER, leading=1.1,
                      spaceAfter=1.5 * scale),
        "headline": style("Headline", "Times-Bold", size["headline"], align=TA_CENTER,
                          spaceAfter=1.5 * scale),
        "contact": style("Contact", "Times-Roman", size["contact"], align=TA_CENTER,
                         spaceAfter=3.5 * scale),
        "section": style("Section", "Times-Bold", size["section"], leading=1.12,
                         spaceBefore=5.5 * scale, spaceAfter=1.0),
        "body": style("Body", "Times-Roman", size["body"], leading=text_leading,
                      spaceAfter=1.5 * scale),
        "skill": style("Skill", "Times-Roman", size["body"], leading=text_leading,
                       spaceAfter=1.4 * scale),
        "role_left": style("RoleLeft", "Times-Bold", size["role"], leading=1.15),
        "role_right": style("RoleRight", "Times-Roman", size["date"], align=TA_RIGHT,
                            leading=1.15),
        "company_left": style("CompanyLeft", "Times-Roman", size["company"], leading=1.12),
        "location_right": style("LocationRight", "Times-Italic", size["company"],
                                align=TA_RIGHT, leading=1.12),
        "bullet": style("Bullet", "Times-Roman", size["body"], leading=text_leading,
                        leftIndent=10, firstLineIndent=-7, spaceAfter=1.7 * scale),
        "letter": style("Letter", "Times-Roman", 10.5, leading=1.33, spaceAfter=9.0),
    }


def format_contact_row(entries) -> str:
    parts = []
    for label, url in entries:
        safe = esc(label)
        parts.append(f'<link href="{url}" color="{LINK_HEX}">{safe}</link>' if url else safe)
    return " &nbsp;|&nbsp; ".join(parts)


def contact_markup() -> str:
    return f"{format_contact_row(CONTACTS_LINE_1)}<br/>{format_contact_row(CONTACTS_LINE_2)}"


def add_pdf_section(story: list, styles: dict, title: str, scale: float) -> None:
    story.append(Paragraph(esc(title), styles["section"]))
    story.append(
        HRFlowable(
            width="100%",
            thickness=0.65,
            color=colors.HexColor(RULE_HEX),
            spaceBefore=0,
            spaceAfter=3.0 * scale,
        )
    )


def make_two_col_row(left_p: Paragraph, right_p: Paragraph, content_width: float) -> Table:
    table = Table([[left_p, right_p]], colWidths=[content_width * 0.74, content_width * 0.26])
    table.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def render_resume_pdf(variant_key: str, scale: float, leading: float, target) -> None:
    variant = VARIANTS[variant_key]
    styles = get_pdf_styles(scale, leading)
    side_margin = PAGE_SIDE_MARGIN_IN * inch
    content_width = A4[0] - (2 * side_margin)

    story = [
        Paragraph("Subrat Mohanty", styles["name"]),
        Paragraph(esc(variant["headline"]), styles["headline"]),
        Paragraph(contact_markup(), styles["contact"]),
    ]
    add_pdf_section(story, styles, "SUMMARY", scale)
    story.append(Paragraph(esc(variant["summary"]), styles["body"]))

    add_pdf_section(story, styles, "SKILLS", scale)
    story.extend(
        Paragraph(f"<b>{esc(label)}:</b> {esc(value)}", styles["skill"])
        for label, value in SHARED_SKILLS
    )

    add_pdf_section(story, styles, "EXPERIENCE", scale)
    for index, role in enumerate(roles_for(variant_key)):
        items = [Spacer(1, 2.5 * scale)] if index else []
        items.append(
            make_two_col_row(
                Paragraph(esc(role["title"]), styles["role_left"]),
                Paragraph(esc(role["dates"]), styles["role_right"]),
                content_width,
            )
        )
        items.append(
            make_two_col_row(
                Paragraph(esc(role["company"]), styles["company_left"]),
                Paragraph(esc(role["location"]), styles["location_right"]),
                content_width,
            )
        )
        items.append(Spacer(1, 1.5 * scale))
        items.extend(
            Paragraph(f"&bull; {bold_markup_to_pdf(bullet)}", styles["bullet"])
            for bullet in role["bullets"]
        )
        story.append(KeepTogether(items))

    add_pdf_section(story, styles, "EDUCATION", scale)
    story.append(
        make_two_col_row(
            Paragraph(esc(EDUCATION_LEFT), styles["role_left"]),
            Paragraph(esc(EDUCATION_RIGHT), styles["role_right"]),
            content_width,
        )
    )

    SimpleDocTemplate(
        target,
        pagesize=A4,
        rightMargin=side_margin,
        leftMargin=side_margin,
        topMargin=PAGE_TOP_MARGIN_IN * inch,
        bottomMargin=PAGE_BOTTOM_MARGIN_IN * inch,
        title=variant["doc_title"],
        author="Subrat Mohanty",
        subject=variant["doc_subject"],
    ).build(story)


def render_single_page(variant_key: str, scale: float, leading: float) -> bytes | None:
    buffer = BytesIO()
    render_resume_pdf(variant_key, scale, leading, buffer)
    data = buffer.getvalue()
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        return data if len(pdf) == 1 else None


def fit_resume_pdf(variant_key: str, path: Path) -> tuple[float, float]:
    tightest = FIT_LEADINGS[0]
    scale = next(
        (s for s in FIT_SCALES if render_single_page(variant_key, s, tightest)), None
    )
    if scale is None:
        raise RuntimeError(f"{variant_key}: content does not fit on one page at any scale")
    for leading in reversed(FIT_LEADINGS):
        data = render_single_page(variant_key, scale, leading)
        if data:
            path.write_bytes(data)
            return scale, leading
    raise RuntimeError(f"{variant_key}: fit search failed")


def add_docx_right_tab(paragraph, pos_twips: int) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "right")
    tab.set(qn("w:pos"), str(pos_twips))
    tabs.append(tab)
    p_pr.append(tabs)


def add_docx_run(paragraph, text: str, size_pt: float, *, bold=False, italic=False):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.name = FONT_DOCX
    run.font.size = Pt(size_pt)
    run.font.color.rgb = BLACK_RGB
    return run


def add_docx_formatted(paragraph, text: str, size_pt: float) -> None:
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if part:
            is_bold = part.startswith("**") and part.endswith("**")
            add_docx_run(paragraph, part[2:-2] if is_bold else part, size_pt, bold=is_bold)


def add_docx_hyperlink(paragraph, text: str, url: str, size_pt: float) -> None:
    relation_id = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relation_id)
    run = OxmlElement("w:r")
    run_props = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), FONT_DOCX)
    fonts.set(qn("w:hAnsi"), FONT_DOCX)
    run_props.append(fonts)
    size = OxmlElement("w:sz")
    size.set(qn("w:val"), str(round(size_pt * 2)))
    run_props.append(size)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), DOCX_LINK_HEX)
    run_props.append(color)
    run.append(run_props)
    text_elem = OxmlElement("w:t")
    text_elem.text = text
    run.append(text_elem)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def configure_docx_page(document: Document, *, top: float, bottom: float, side: float,
                        body_pt: float) -> None:
    section = document.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(top)
    section.bottom_margin = Inches(bottom)
    section.left_margin = Inches(side)
    section.right_margin = Inches(side)
    normal = document.styles["Normal"]
    normal.font.name = FONT_DOCX
    normal.font.size = Pt(body_pt)
    normal.font.color.rgb = BLACK_RGB
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0


def add_docx_contact_lines(document: Document, size_pt: float) -> None:
    for row_index, entries in enumerate((CONTACTS_LINE_1, CONTACTS_LINE_2)):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0 if row_index == 0 else 3)
        for index, (label, url) in enumerate(entries):
            if index:
                add_docx_run(paragraph, " | ", size_pt)
            if url:
                add_docx_hyperlink(paragraph, label, url, size_pt)
            else:
                add_docx_run(paragraph, label, size_pt)


def add_docx_section(document: Document, title: str, size_pt: float, scale: float) -> None:
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(5 * scale)
    paragraph.paragraph_format.space_after = Pt(2 * scale)
    add_docx_run(paragraph, title.upper(), size_pt, bold=True)
    p_pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "333333")
    borders.append(bottom)
    p_pr.append(borders)


def build_resume_docx(variant_key: str, path: Path, pdf_scale: float) -> None:
    variant = VARIANTS[variant_key]
    scale = pdf_scale * DOCX_SCALE_FACTOR
    size = font_sizes(scale)
    tab_pos = round((8.27 - 2 * PAGE_SIDE_MARGIN_IN) * 1440)

    document = Document()
    configure_docx_page(
        document,
        top=PAGE_TOP_MARGIN_IN,
        bottom=PAGE_BOTTOM_MARGIN_IN,
        side=PAGE_SIDE_MARGIN_IN,
        body_pt=size["body"],
    )

    name = document.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_docx_run(name, "Subrat Mohanty", size["name"], bold=True)

    headline = document.add_paragraph()
    headline.alignment = WD_ALIGN_PARAGRAPH.CENTER
    headline.paragraph_format.space_after = Pt(1)
    add_docx_run(headline, variant["headline"], size["headline"], bold=True)

    add_docx_contact_lines(document, size["contact"])

    add_docx_section(document, "Summary", size["section"], scale)
    add_docx_run(document.add_paragraph(), variant["summary"], size["body"])

    add_docx_section(document, "Skills", size["section"], scale)
    for label, value in SHARED_SKILLS:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(1.2 * scale)
        add_docx_run(paragraph, f"{label}: ", size["body"], bold=True)
        add_docx_run(paragraph, value, size["body"])

    add_docx_section(document, "Experience", size["section"], scale)
    for index, role in enumerate(roles_for(variant_key)):
        title = document.add_paragraph()
        title.paragraph_format.space_before = Pt(0 if index == 0 else 2.5 * scale)
        add_docx_right_tab(title, tab_pos)
        add_docx_run(title, role["title"], size["role"], bold=True)
        add_docx_run(title, f"\t{role['dates']}", size["date"])

        company = document.add_paragraph()
        company.paragraph_format.space_after = Pt(1.2 * scale)
        add_docx_right_tab(company, tab_pos)
        add_docx_run(company, role["company"], size["company"])
        if role["location"]:
            add_docx_run(company, f"\t{role['location']}", size["company"], italic=True)

        for bullet in role["bullets"]:
            paragraph = document.add_paragraph(style="List Bullet")
            paragraph.paragraph_format.left_indent = Inches(0.14)
            paragraph.paragraph_format.first_line_indent = Inches(-0.10)
            paragraph.paragraph_format.space_after = Pt(1.5 * scale)
            add_docx_formatted(paragraph, bullet, size["body"])

    add_docx_section(document, "Education", size["section"], scale)
    education = document.add_paragraph()
    add_docx_right_tab(education, tab_pos)
    add_docx_run(education, EDUCATION_LEFT, size["role"], bold=True)
    add_docx_run(education, f"\t{EDUCATION_RIGHT}", size["date"])

    core = document.core_properties
    core.title = variant["doc_title"]
    core.subject = variant["doc_subject"]
    core.author = "Subrat Mohanty"
    document.save(str(path))


def build_cover_letter_pdf(path: Path) -> None:
    styles = get_pdf_styles(1.0)
    story = [
        Paragraph("Subrat Mohanty", styles["name"]),
        Paragraph(contact_markup(), styles["contact"]),
        Spacer(1, 10),
    ]
    story.extend(
        Paragraph(esc(paragraph).replace("\n", "<br/>"), styles["letter"])
        for paragraph in COVER_LETTER_PARAGRAPHS
    )
    SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Subrat Mohanty - Cover Letter Template",
        author="Subrat Mohanty",
    ).build(story)


def build_cover_letter_docx(path: Path) -> None:
    document = Document()
    configure_docx_page(document, top=0.65, bottom=0.65, side=0.75, body_pt=10.5)
    name = document.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_docx_run(name, "Subrat Mohanty", 18, bold=True)
    add_docx_contact_lines(document, 9.5)
    for text in COVER_LETTER_PARAGRAPHS:
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(8)
        paragraph.paragraph_format.line_spacing = 1.15
        for index, line in enumerate(text.split("\n")):
            if index:
                paragraph.add_run().add_break()
            add_docx_run(paragraph, line, 10.5)
    document.core_properties.title = "Subrat Mohanty - Cover Letter Template"
    document.core_properties.author = "Subrat Mohanty"
    document.save(str(path))


def check_text_rules(text: str, *, source: str, is_resume: bool) -> None:
    normalized = re.sub(r"\s+", " ", text).strip()
    lowered = normalized.lower()

    found = [term for term in FORBIDDEN_TERMS if term in lowered]
    if found:
        raise RuntimeError(f"{source}: forbidden terms found: {found}")

    if not is_resume:
        if "6+ years" not in normalized or "5+ years" in normalized:
            raise RuntimeError(f"{source}: cover letter must say '6+ years'")
        return

    missing = [
        term for term in REQUIRED_RESUME_TERMS
        if not any(option in normalized for option in term.split("|"))
    ]
    if missing:
        raise RuntimeError(f"{source}: missing required terms: {missing}")

    ats_text = normalized
    for label, url in ALL_CONTACTS:
        if url:
            ats_text = ats_text.replace(label, "")
    bad_slashes = [token for token in SLASH_TOKEN_RE.findall(ats_text) if token != "CI/CD"]
    if bad_slashes:
        raise RuntimeError(f"{source}: slash-joined ATS tokens found: {bad_slashes}")

    experience = normalized.split("EXPERIENCE", 1)[1].split("EDUCATION", 1)[0]
    if "terraform" in experience.lower():
        raise RuntimeError(f"{source}: Terraform must not appear in Experience")

    skills = normalized.split("SKILLS", 1)[1].split("EXPERIENCE", 1)[0]
    if len(re.findall(r"\bECS\b", skills)) != 1:
        raise RuntimeError(f"{source}: ECS must appear exactly once in Skills")


def validate_pdf(path: Path, *, is_resume: bool, preview_path: Path | None = None) -> None:
    with pymupdf.open(str(path)) as pdf:
        if len(pdf) != 1:
            raise RuntimeError(f"{path.name}: expected 1 page, found {len(pdf)}")
        page = pdf[0]
        text = page.get_text()
        check_text_rules(text, source=path.name, is_resume=is_resume)

        if not is_resume:
            print(f"PASS PDF  {path.name}: pages=1")
            return

        spans = [
            span
            for block in page.get_text("dict")["blocks"]
            if block.get("type") == 0
            for line in block["lines"]
            for span in line["spans"]
            if span["text"].strip()
        ]
        min_font = min(span["size"] for span in spans)
        fill_pct = max(span["bbox"][3] for span in spans) / page.rect.height * 100
        off_palette = {hex(s["color"]) for s in spans if s["color"] not in (0x000000, 0x0000EE)}
        links = {link["uri"] for link in page.get_links() if link.get("uri")}
        missing_links = {url for _, url in ALL_CONTACTS if url} - links

        if min_font < MIN_BODY_FONT_PT - 0.05:
            raise RuntimeError(f"{path.name}: min font {min_font:.2f}pt < {MIN_BODY_FONT_PT}pt")
        if fill_pct < MIN_FILL_PCT:
            raise RuntimeError(f"{path.name}: page only {fill_pct:.1f}% filled")
        if off_palette:
            raise RuntimeError(f"{path.name}: unexpected colors {off_palette}")
        if missing_links:
            raise RuntimeError(f"{path.name}: missing links {missing_links}")

        print(
            f"PASS PDF  {path.name}: pages=1, min_font={min_font:.2f}pt, "
            f"fill={fill_pct:.1f}%, links={len(links)}"
        )
        if preview_path is not None:
            preview_path.parent.mkdir(parents=True, exist_ok=True)
            page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False).save(str(preview_path))


def validate_docx(path: Path, *, is_resume: bool) -> None:
    document = Document(str(path))
    text = "\n".join(
        "".join(node.text or "" for node in p._p.iter() if node.tag.endswith("}t"))
        for p in document.paragraphs
    )
    check_text_rules(text, source=path.name, is_resume=is_resume)
    print(f"PASS DOCX {path.name}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate and validate tailored one-page SRE and DevOps resumes."
    )
    parser.add_argument("--out-dir", type=Path, required=True,
                        help="Directory for generated PDF and DOCX outputs.")
    parser.add_argument("--variant", choices=("sre", "devops", "all"), default="all",
                        help="Resume variant(s) to generate.")
    parser.add_argument("--site-pdf", type=Path, action="append", default=[],
                        help="Copy the validated SRE PDF to this path (repeatable).")
    parser.add_argument("--include-cover-letter", action="store_true",
                        help="Also generate the cover letter template (PDF and DOCX).")
    parser.add_argument("--preview-dir", type=Path, default=None,
                        help="Write PNG previews of the resume PDFs here.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    selected = ("sre", "devops") if args.variant == "all" else (args.variant,)

    for key, variant in VARIANTS.items():
        if len(variant["bullet_order"]) != DATAPOEM_BULLET_COUNT:
            raise RuntimeError(f"{key}: expected {DATAPOEM_BULLET_COUNT} DataPoem bullets")

    sre_pdf_path: Path | None = None
    for key in selected:
        stem = VARIANTS[key]["stem"]
        pdf_path = args.out_dir / f"{stem}.pdf"
        docx_path = args.out_dir / f"{stem}.docx"
        scale, leading = fit_resume_pdf(key, pdf_path)
        build_resume_docx(key, docx_path, scale)
        print(
            f"FIT       {stem}: scale={scale:.2f}, "
            f"body={font_sizes(scale)['body']:.2f}pt, leading={leading:.2f}"
        )
        validate_pdf(
            pdf_path,
            is_resume=True,
            preview_path=args.preview_dir / f"{stem}.png" if args.preview_dir else None,
        )
        validate_docx(docx_path, is_resume=True)
        if key == "sre":
            sre_pdf_path = pdf_path

    if args.include_cover_letter:
        cover_pdf = args.out_dir / "Subrat_Mohanty_Cover_Letter_Template.pdf"
        cover_docx = args.out_dir / "Subrat_Mohanty_Cover_Letter_Template.docx"
        build_cover_letter_pdf(cover_pdf)
        build_cover_letter_docx(cover_docx)
        validate_pdf(cover_pdf, is_resume=False)
        validate_docx(cover_docx, is_resume=False)

    if args.site_pdf:
        if sre_pdf_path is None:
            raise RuntimeError("--site-pdf requires generating the 'sre' variant")
        for target in args.site_pdf:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sre_pdf_path, target)
            print(f"SYNC PDF  -> {target}")


if __name__ == "__main__":
    main()
