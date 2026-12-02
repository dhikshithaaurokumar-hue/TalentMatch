# TalentMatch – AI Resume Screening & Recruitment Agent

An AI-powered recruitment assistant built with **Python and Streamlit** to simplify resume screening, candidate evaluation, and recruitment workflow management.

TalentMatch helps recruiters analyze job descriptions, extract candidate information from resumes, calculate job-match scores, and manage shortlisted candidates through an interactive dashboard.

---

## 🚀 Features

### 1. Smart Resume Screening
- Upload resumes in supported PDF, DOCX, and TXT formats.
- Extract relevant candidate information.
- Process multiple resumes for screening.

### 2. Job Description Analysis
- Analyze job descriptions.
- Identify required and preferred skills.
- Extract minimum experience requirements.

### 3. Intelligent Candidate Matching
- Compare candidate profiles against job requirements.
- Evaluate required skills, preferred skills, and experience.
- Use semantic similarity to improve candidate matching.
- Generate candidate match scores and rankings.

### 4. Candidate Management
- View and manage screened candidates.
- Track candidate recruitment stages.
- Save candidate pipeline information.
- Maintain recruitment notes.

### 5. AI-Powered Recruitment Assistance
- Generate interview questions.
- Draft shortlist notification emails.
- Use Google Gemini for AI-assisted recruitment tasks.

### 6. Recruitment Dashboard
- Overview of recruitment activity.
- Candidate pipeline tracking.
- Recruitment analytics.
- Fairness review tools.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Frontend & Dashboard | Streamlit |
| Data Processing | Pandas |
| Resume Parsing | PyMuPDF, python-docx |
| Machine Learning | Sentence Transformers, Scikit-learn |
| AI Integration | Google Gemini API |
| Database | SQLite |
| Vector Database Package | ChromaDB (dependency included; integration may vary) |

---

## 🏗️ Project Architecture

```text
TalentMatch/
│
├── app.py                  # Streamlit application
├── resume_parser.py        # Resume text extraction
├── job_analyzer.py         # Job description analysis
├── matching_engine.py      # Candidate matching and ranking
├── ai_helpers.py           # Gemini AI integration
│
├── requirements.txt        # Python dependencies
├── .gitignore              # Ignored files
│
├── .streamlit/
│   └── secrets.toml        # Local API configuration
│
└── README.md               # Project documentation
```

### Application Workflow

1. Recruiter uploads candidate resumes.
2. Resume parser extracts text and relevant information.
3. Job analyzer identifies job requirements.
4. Matching engine evaluates candidate profiles.
5. Candidates are ranked based on matching results.
6. Recruitment information is managed through the Streamlit dashboard.
7. AI helpers assist with interview questions and shortlist email drafts.

---

## ⚙️ Installation & Setup

### Prerequisites

- Python 3.10 or newer
- Git
- pip
- Google Gemini API key (for AI-powered features)

### Step 1: Clone the Repository

```bash
git clone https://github.com/sofeee13/TalentMatch.git
```

### Step 2: Navigate to the Project

```bash
cd TalentMatch
```

### Step 3: Switch to the Development Branch

```bash
git checkout upgrade/complete-talentmatch
```

> Use this branch if you want the latest development version. The `main` branch may not contain the latest changes.

### Step 4: Create a Virtual Environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

### Step 5: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 6: Configure the Gemini API Key

Create a file named `secrets.toml` inside the `.streamlit` folder.

```toml
GOOGLE_API_KEY = "YOUR_GEMINI_API_KEY"
```

Get your API key from:

https://aistudio.google.com/apikey

**Important:** Never upload your actual API key or `secrets.toml` file to GitHub.

### Step 7: Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your browser.

---

## 📂 Core Modules

| File | Responsibility |
|---|---|
| `app.py` | Main Streamlit interface and application workflow |
| `resume_parser.py` | Extracts text from uploaded resumes |
| `job_analyzer.py` | Analyzes job descriptions and requirements |
| `matching_engine.py` | Calculates candidate matching scores and rankings |
| `ai_helpers.py` | Handles AI-generated interview questions and email drafts |
| `requirements.txt` | Manages project dependencies |

---

## 🔐 Security & Privacy

- Keep API keys and credentials outside version control.
- Do not commit `.streamlit/secrets.toml`.
- Do not upload real candidate resumes or personal information to a public repository.
- Use appropriate access controls when handling recruitment data.

---

## ☁️ Deployment

TalentMatch can be deployed using Streamlit Community Cloud.

1. Push the project to GitHub.
2. Visit https://share.streamlit.io/
3. Connect your GitHub account.
4. Select the `TalentMatch` repository.
5. Select the `upgrade/complete-talentmatch` branch, unless you have merged the changes into `main`.
6. Set the main file path to `app.py`.
7. Add your `GOOGLE_API_KEY` in the deployment Secrets settings.
8. Deploy the application.

**Deployment note:** The current application uses SQLite. Local SQLite storage may not be persistent across cloud restarts or redeployments. A hosted database is recommended for production use.

---

## 🤝 Contributing

Contributions, suggestions, and improvements are welcome!

1. Fork the repository.
2. Create a new feature branch.
3. Make your changes.
4. Test your changes locally.
5. Submit a pull request.

---

## 🔮 Future Enhancements

Potential improvements for future versions:

- Advanced resume parsing and information extraction.
- Improved candidate ranking and explainability.
- Integration with a persistent cloud database.
- Automated recruitment workflow notifications.
- Expanded bias detection and fairness evaluation.
- Recruiter collaboration and role-based access.
- Additional document formats and OCR support.

---

## ⚠️ Disclaimer

TalentMatch is a recruitment assistance tool. Candidate match scores should support, not replace, human evaluation. Recruiters should independently verify candidate qualifications and assess candidates fairly.

---

## 👨‍💻 Project

**TalentMatch – AI Resume Screening & Recruitment Agent**

GitHub Repository: https://github.com/sofeee13/TalentMatch

Built with Python, Streamlit, Machine Learning, and Google Gemini AI.
