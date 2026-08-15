"""Generate sample PDF files for development and demo purposes."""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
except ImportError:
    print("reportlab not installed. Using simple PDF generation.")
    print("Install with: pip install reportlab")
    # Fallback: create minimal valid PDF files
    import struct

    def create_minimal_pdf(filename: str, text: str):
        """Create a minimal valid PDF with embedded text."""
        # This creates a bare-minimum valid PDF
        content = f"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj

2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj

3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj

4 0 obj
<< /Length {len(text) + 44} >>
stream
BT
/F1 10 Tf
72 720 Td
({text}) Tj
ET
endstream
endobj

5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj

xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
0
%%EOF"""
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, "w") as f:
            f.write(content)
        print(f"Created: {filename}")

    sample_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_data")
    os.makedirs(sample_dir, exist_ok=True)

    # Job Description
    jd_text = "Senior QA Automation Engineer - Required Skills Playwright TypeScript API Testing CI/CD Docker"
    create_minimal_pdf(os.path.join(sample_dir, "job_description.pdf"), jd_text)

    # Resume
    resume_text = "Alex Rodriguez - Senior QA Automation Engineer - 7 years experience - Playwright Selenium TypeScript Python"
    create_minimal_pdf(os.path.join(sample_dir, "candidate_resume.pdf"), resume_text)

    print("\nSample PDFs created in backend/sample_data/")
    sys.exit(0)


def generate_pdfs():
    """Generate sample PDFs using reportlab."""
    sample_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sample_data")
    os.makedirs(sample_dir, exist_ok=True)

    styles = getSampleStyleSheet()

    # --- Job Description PDF ---
    jd_path = os.path.join(sample_dir, "job_description.pdf")
    doc = SimpleDocTemplate(jd_path, pagesize=letter)
    elements = []

    elements.append(Paragraph("Senior QA Automation Engineer", styles["Title"]))
    elements.append(Spacer(1, 20))
    elements.append(Paragraph("About the Role", styles["Heading2"]))
    elements.append(Paragraph(
        "We are looking for a Senior QA Automation Engineer to join our engineering team. "
        "You will lead our test automation strategy and work closely with developers to "
        "ensure high-quality software delivery.",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Requirements", styles["Heading2"]))
    requirements = [
        "5+ years of experience in test automation",
        "Strong proficiency in Playwright and TypeScript",
        "Experience with API testing and contract testing",
        "CI/CD pipeline management (GitHub Actions, Jenkins)",
        "Docker and container-based test environments",
        "Test architecture and framework design",
        "Experience mentoring junior team members",
    ]
    for req in requirements:
        elements.append(Paragraph(f"• {req}", styles["Normal"]))

    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Nice to Have", styles["Heading2"]))
    preferred = [
        "Kubernetes experience",
        "Cloud architecture (AWS/GCP)",
        "Performance and load testing",
        "Security testing",
        "Mobile testing experience",
    ]
    for pref in preferred:
        elements.append(Paragraph(f"• {pref}", styles["Normal"]))

    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Responsibilities", styles["Heading2"]))
    responsibilities = [
        "Design and implement test automation frameworks",
        "Lead automation strategy for web and API testing",
        "Mentor junior team members on testing best practices",
        "Collaborate with development teams on quality initiatives",
        "Maintain CI/CD pipelines for automated testing",
        "Establish testing standards and best practices",
        "Drive test coverage and quality metrics",
    ]
    for resp in responsibilities:
        elements.append(Paragraph(f"• {resp}", styles["Normal"]))

    doc.build(elements)
    print(f"Created: {jd_path}")

    # --- Candidate Resume PDF ---
    resume_path = os.path.join(sample_dir, "candidate_resume.pdf")
    doc = SimpleDocTemplate(resume_path, pagesize=letter)
    elements = []

    elements.append(Paragraph("Alex Rodriguez", styles["Title"]))
    elements.append(Paragraph("Senior QA Automation Engineer", styles["Heading2"]))
    elements.append(Paragraph("alex.rodriguez@email.com | San Francisco, CA", styles["Normal"]))
    elements.append(Spacer(1, 20))

    elements.append(Paragraph("Professional Experience", styles["Heading2"]))
    elements.append(Spacer(1, 8))

    elements.append(Paragraph("Senior QA Automation Engineer | TechCorp | 2021 - Present", styles["Heading3"]))
    exp1 = [
        "Led migration from Selenium to Playwright, reducing test execution time by 60%",
        "Designed Page Object Model architecture for 500+ automated test cases",
        "Implemented CI/CD pipeline with GitHub Actions for automated test execution",
        "Mentored team of 3 junior QA engineers",
        "Established testing standards adopted across 4 engineering teams",
    ]
    for item in exp1:
        elements.append(Paragraph(f"• {item}", styles["Normal"]))

    elements.append(Spacer(1, 8))
    elements.append(Paragraph("QA Engineer | StartupXYZ | 2018 - 2021", styles["Heading3"]))
    exp2 = [
        "Built API test automation framework using Python and Pytest",
        "Implemented performance testing using JMeter, identifying 3 critical bottlenecks",
        "Developed Selenium WebDriver test suites for 12 web applications",
        "Integrated automated tests into Jenkins CI pipeline",
    ]
    for item in exp2:
        elements.append(Paragraph(f"• {item}", styles["Normal"]))

    elements.append(Spacer(1, 8))
    elements.append(Paragraph("Junior Test Engineer | SoftSolutions | 2016 - 2018", styles["Heading3"]))
    exp3 = [
        "Manual and automated testing of web applications",
        "Created test plans and test cases for 5 product releases",
        "Bug tracking and reporting using Jira",
    ]
    for item in exp3:
        elements.append(Paragraph(f"• {item}", styles["Normal"]))

    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Technical Skills", styles["Heading2"]))
    elements.append(Paragraph("Languages: TypeScript, Python, JavaScript, Java", styles["Normal"]))
    elements.append(Paragraph("Frameworks: Playwright, Selenium WebDriver, Pytest, Jest, Mocha", styles["Normal"]))
    elements.append(Paragraph("Tools: Jenkins, GitHub Actions, Docker, Postman, JMeter, Grafana", styles["Normal"]))
    elements.append(Paragraph("Practices: CI/CD, Agile/Scrum, Test Architecture, Code Review", styles["Normal"]))

    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Certifications", styles["Heading2"]))
    elements.append(Paragraph("• ISTQB Foundation Level (2017)", styles["Normal"]))
    elements.append(Paragraph("• AWS Cloud Practitioner (2022)", styles["Normal"]))

    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Education", styles["Heading2"]))
    elements.append(Paragraph("B.S. Computer Science | University of California, Berkeley | 2016", styles["Normal"]))

    doc.build(elements)
    print(f"Created: {resume_path}")

    print("\nSample PDFs created in backend/sample_data/")


if __name__ == "__main__":
    generate_pdfs()
