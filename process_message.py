import re, sys, smtplib, io, google.generativeai as genai
from urllib import response
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import os
from dotenv import load_dotenv
from logfil import log_event
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ---------------------------------------------------
#  CONFIGURATION
# ---------------------------------------------------
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")  # 🔑 Load Gemini API key from .env file
genai.configure(api_key=GEMINI_API_KEY)

FROM_EMAIL = os.getenv("Sender_Email")   
PASSWORD = os.getenv("App_Password")
RESUME_FILE = os.getenv("DEFAULT_RESUME_FILE")
sub_message = ""
# ---------------------------------------------------
#  DETECTION HELPERS
# ---------------------------------------------------
def is_job_description(text):
    keywords = ["Job Title", "Location", "Experience", "Employment Type", "Responsibilities",
                "Qualifications", "Skills", "Benefits", "Apply", "Job Description", "JD",
                "Java", "Full Stack", "Developer", "Golang ", "Python", "Node.js", "React", "Angular"]  # Add relevant keywords as needed as per your requirement. This is sample list.
    return any(k.lower() in text.lower() for k in keywords)

def extract_email(text):
    return re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)

def extract_job_title(text):
    match = re.search(
        r'(?i)(?:job\s*title|role|position|opening|designation|title|hiring\s*for)\s*[:\-–]?\s*([A-Za-z0-9 .+/&()#-]+)', text)
    if match:
        return match.group(1).strip().title()
    alt_match = ""#re.search(r'(?i)hiring\s+for\s+(?:a|an|the)?\s*([A-Za-z0-9 .+/&()#-]+)', text)
    return alt_match.group(1).strip().title() if alt_match else "Full Stack Developer" # Rewrite default title if not found

def extract_job_location(text):
    match = re.search(
        r'(?i)(?:location|work\s*location|job\s*location|place|onsite\s*at)\s*[:\-–]?\s*([A-Za-z0-9 ,()/-]+)', text)
    return match.group(1).strip().title() if match else ""

# ---------------------------------------------------
#  GEMINI EMAIL GENERATION
# ---------------------------------------------------
def generate_custom_email(jd_text):

    jd_text= jd_text.encode('utf-8', 'replace').decode('utf-8')
   
    model = genai.GenerativeModel("gemini-2.5-flash")
#sample prompt for Full Stack Developer(Edit as per your requirement)
    prompt = f"""

From the JD given below, extract and generate the following fields(plain text only — no Markdown, symbols,):

title The job title from the JD.
location The job location mentioned in the JD.(if available, else leave blank)
Recruiter Name  The name of the recruiter or hiring manager.(if available, else leave blank)
body A short recruiter-friendly job application email (around 200 words). 
The email must be plain text only — no Markdown, symbols, subject line, greeting, or closing. 
Exclude the candidate’s name and contact details.
The email should include:
- write as 2 to 3 paragraphs
- showing interest in the role
- Tailor the email body to the JD by highlighting matching skills and achievements
- Naturally include important keywords and technologies from both the JD and the candidate summary.
- Keep tone professional, confident, and recruiter-friendly.


Candidate Summary:
Full Stack Developer with 3+ years of experience designing and delivering enterprise-grade applications. Strong expertise in Java, Spring Boot, Golang, Node.js, React, Python, SQL, REST APIs, microservices, and cloud platforms (AWS, Azure, GCP). Skilled in CI/CD, Docker, Kubernetes, Terraform, Kafka, and event-driven systems. Proven ability to build secure, scalable, and high-performance solutions, with experience across banking, insurance, and financial domains.


JD:
{jd_text}

"""

    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"[AI Error: {e}]"

# ---------------------------------------------------
#  SEND EMAIL WITH RESUME
# ---------------------------------------------------
def send_resume(to_email, job_title, job_location, jd_text):
    response = generate_custom_email(jd_text)
   

  
    # Extract job title and location from AI response
    extracted_title = re.search(
        r'(?i)(?:job\s*title|role|title)\s*[:\-–]?\s*([A-Za-z0-9 .+/&()#-]+)', response)
    # Extract location 
    extracted_location = None
    for line in response.splitlines():
        match = re.search(
            r'(?i)(?:location|work\s*location|job\s*location|place|onsite\s*at)\s*[:\-–]?\s*([A-Za-z0-9 ,()/-]+)', line)
        if match:
            extracted_location = match
            break

    log_event(f"Generated email for {to_email} regarding {extracted_title.group(1).strip().title() if extracted_title else job_title} at {job_location}- Response: {response}")  

    job_title  = extracted_title.group(1).strip().title() if extracted_title else job_title
    job_location  = extracted_location.group(1).strip().title() if extracted_location else job_location


   

    # Extract recruiter name 
    recruiter_name = None
    for line in response.splitlines():
        match = re.search(r'(?i)recruiter name\s*[:\-–]?\s*([A-Za-z .]+)', line)
        if match:
            recruiter_name = match
            break
    body = re.search(r'(?i)body\s*[:\-–]?\s*(.+)', response, re.DOTALL)
# Construct email subject
    subject = f"Application for {job_title}"
    if job_location:
        if "remote" in job_location.lower():
            subject += " (Remote)"
        else:
            subject += f" at {job_location}"

    # Ensure subject has developer/engineer keyword for Second verify.  Add this as per your requirement
    if not any(keyword in subject.lower() for keyword in ["developer", "engineer"]):
        subject = "Application for Full Stack Developer"  #Edit default title as per your requirement

    sub_message= subject

###############################################
#sample resume mapping Adjust as per your requirement
    resume_map = {
        "full stack": os.getenv("Resume_5"),
        "java": os.getenv("Resume_2"),
        "mobile": os.getenv("Resume_3"),
        "react": os.getenv("Resume_4"),
        #Keyword: Resume file path
## Add more mappings as needed
    }

    lower_job_title = job_title.lower()

    for keyword, file_path in resume_map.items():
        if keyword in lower_job_title:
            RESUME_FILE = file_path
            break
    else:
        RESUME_FILE = os.getenv("DEFAULT_RESUME_FILE")  # Default resume if no keywords match


####################################################  
    msg = MIMEMultipart()
    msg['From'] = FROM_EMAIL
    msg['To'] = to_email
    msg['Subject'] = subject
    if body:
        msg.attach(MIMEText(f'''Hello {recruiter_name.group(1).strip() if recruiter_name else ''},
                            
{body.group(1).strip()}

I am open to relocate if required.


Thank you for your time and consideration. I look forward to the opportunity to speak with you.

Best regards,

Name: Sai Raj 
Email: sample@gmail.com
Phone: +1 1234 567 890
LinkedIn: https://www.linkedin.com/in/sairaj''', 'plain'))  # rewrite with your details AND remove placeholders
    else:                                                  # Fallback email body as PER YOUR requirement if AI didn't provide one or failed
        msg.attach(MIMEText(f'''Hello,

I hope this email finds you well. I am writing to express my interest in the {job_title} position{f' in {job_location}' if job_location else ''}. With over 3+ years of experience in Java development and a strong background in building scalable, high-performance applications, I am confident in my ability to contribute effectively to your team.

My expertise includes:

Core Java (Java 8/11/17+), Spring Boot, Spring Data JPA, and Hibernate
Frontend technologies such as React/Angular for full-stack development
Experience with Microservices architecture, REST APIs, and Cloud platforms (GCP/AWS)
Strong understanding of Agile methodologies, Kafka, CI/CD pipelines, Docker, Kubernetes, and unit/integration testing.

I have attached my resume for your review. I would be glad to discuss how my skills and experience align with your teams needs.

I am open to relocate if required.


Thank you for your time and consideration. I look forward to the opportunity to speak with you.

Best regards,

Name: Sai Raj 
Email: sample@gmail.com
Phone: +1 1234 567 890
LinkedIn: https://www.linkedin.com/in/sairaj''', 'plain'))  #rewrite with your details AND remove placeholders

    try:
        with open(RESUME_FILE, "rb") as f:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(f.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f'attachment; filename= Sai_Raj_Aggani_Resume.pdf')  # Rewrite with your name
            msg.attach(part)
    except FileNotFoundError:
        print("⚠️ Resume file not found!")

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(FROM_EMAIL, PASSWORD)
        server.send_message(msg)
        server.quit()

        return f"✅ Mail sent successfully to {to_email} to {recruiter_name.group(1).strip() if recruiter_name else ''} for {sub_message} of resume {RESUME_FILE.split('/')[-1]}  \n Body\n {body.group(1).strip() if body else 'No body '}"

    except Exception as e:
        return f"⚠️ Email send failed: {e}" 

# ---------------------------------------------------
# 🔹 MAIN EXECUTION
# ---------------------------------------------------
def main1(message):
    message = message.strip()

    if is_job_description(message):
        emails = extract_email(message)
        job_title = extract_job_title(message)
        job_location = extract_job_location(message)

        if emails:
            result_message = send_resume(emails[0], job_title, job_location, message)
        else:
            result_message = "⚠️ No mail found in JD"
    else:
        result_message = "🚫 Not a job description"

    print(result_message)
