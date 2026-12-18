# CivicSense AI
### AI-Powered Citizen Grievance Triage and Management System

**Team:** KCG Vargees  
**Hackathon:** HackNorth – Polar Edition  
**Problem Statement:** 1.3 – Petition Triage Engine for Citizen Grievances  
**Domain:** Artificial Intelligence & Machine Learning

---

## 1. About the Project

CivicSense AI is an AI-powered platform designed to help government offices manage citizen complaints more efficiently.

Government offices receive thousands of complaints about problems such as water shortages, damaged roads, electricity failures, sanitation issues and public safety.

Manually reading and sorting these complaints takes time. Urgent complaints may be delayed, and multiple complaints about the same issue may go unnoticed.

CivicSense AI solves this problem by automatically analysing complaints and helping government officials organise and prioritise them.

The system can identify the responsible department, detect urgency, generate a short summary and find similar complaints.

It also provides an administrative dashboard where officials can review and manage complaints.

---

## 2. Problem We Are Solving

Traditional grievance management systems face several challenges:

- Manually reading and categorising large numbers of complaints.
- Difficulty identifying emergency situations.
- Repeated complaints about the same issue going unnoticed.
- Delays in forwarding complaints to the correct department.
- Difficulty understanding complaint patterns across different locations.
- Language barriers when citizens submit complaints in regional languages.

Our goal is to reduce this manual workload using artificial intelligence and machine learning.

---

## 3. Our Solution

CivicSense AI processes every submitted complaint through an intelligent analysis pipeline.

The system:

1. Accepts a citizen complaint.
2. Identifies the language.
3. Determines the responsible government department.
4. Detects the urgency level.
5. Generates a one-line summary.
6. Searches for similar or duplicate complaints.
7. Saves the complaint in the database.
8. Displays the results on the government dashboard.

The final decision remains with government officials. AI acts as a decision-support tool.

---

## 4. Key Features

### 4.1 Automatic Department Classification

The AI model identifies which department should handle a complaint.

Supported departments:

- Water
- Roads
- Electricity
- Sanitation
- Health
- Police

An additional `Other` category can handle complaints that do not fit these departments.

### 4.2 Urgency Detection

Every complaint receives an urgency level:

| Priority | Meaning |
|---|---|
| High | Requires immediate attention |
| Medium | Requires timely action |
| Low | Routine complaint |

The system also provides a short explanation for the assigned priority.

### 4.3 AI Complaint Summarisation

The system generates a short description of the main issue so officials can understand complaints quickly.

### 4.4 Duplicate Complaint Detection

CivicSense AI compares new complaints with previously submitted complaints.

It uses text similarity and multilingual sentence embeddings to identify complaints that describe similar problems, even when different words are used.

The system displays the most similar existing complaints.

### 4.5 Petition Register

The administrative dashboard provides:

- Total complaint count.
- Department-wise statistics.
- Complaint search and filtering.
- Individual complaint details.
- Complaint status management.
- High-priority complaint identification.

### 4.6 Geographic Complaint Hotspots

An interactive map displays complaint concentrations across configured Chennai wards, including complaint totals, high-priority counts and pending counts.

This helps officials identify areas experiencing repeated civic problems.

### 4.7 AI-Assisted Register Assistant

An optional AI assistant can answer questions about the complaint register.

For example:
- How many complaints are pending?
- Which department has the most complaints?
- What is the status of a particular complaint?

The assistant uses available project data and is designed for read-only queries.

### 4.8 Accounts and Roles

Users can register, sign in and sign out. Admin registration is protected by the server-side `CIVICSENSE_ADMIN_REGISTRATION_KEY`; admins can manage petition statuses and access administrative pages.

### 4.9 Ward Settings

Admins can add wards with map coordinates and remove unused wards. A ward cannot be removed while petitions reference it, and at least one ward must remain active.

### 4.10 Themes and Assistant Panel

Choose a light or dark theme from the sidebar. The compact assistant expands on hover or keyboard focus to keep the petition view clear.

---

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI | Backend and REST API development |
| Pydantic | Input validation |
| Uvicorn | Runs the backend server |
| SQLite | Stores complaint information |
| Scikit-learn | Machine learning and model evaluation |
| TF-IDF | Converts complaint text into numerical features |
| Logistic Regression | Classifies complaints into departments |
| Sentence Transformers | Finds semantically similar complaints |
| PyTorch | Runs multilingual embedding models |
| NumPy | Numerical operations |
| Joblib | Saves and loads trained ML models |
| HTML, CSS, JavaScript | Frontend development |
| Jinja2 | HTML templating |
| Chart.js | Dashboard charts |
| Leaflet | Interactive complaint map |
| OpenStreetMap | Map data and tiles |
| HTTPX | Connects to optional AI services |
| Ollama | Runs a local language model |
| Python unittest | Automated testing |

---

## 6. AI and Machine Learning

### Department Classification

The initial classification model uses:

- TF-IDF text vectorisation.
- Word and character-based features.
- Logistic Regression.

TF-IDF converts complaint text into numerical values that the machine learning model can understand.

Logistic Regression uses these features to predict the most likely department.

### Multilingual Processing

The system is designed to handle:

- English
- Tamil
- Hindi
- Telugu

A multilingual Sentence Transformer model can convert text from different languages into numerical embeddings.

These embeddings help identify similar complaints across languages.

### Duplicate Detection

The system uses cosine similarity to compare complaint embeddings.

A higher similarity score indicates that two complaints are more closely related.

The system can use a TF-IDF fallback when the optional Sentence Transformer model is unavailable.

### Urgency Detection

Urgency is determined using machine learning and domain-specific safety rules.

Safety-related rules help identify potentially dangerous complaints that require immediate attention.

### Language Detection

The system examines Unicode character ranges to identify the script used in a complaint.

This helps distinguish English, Tamil, Hindi and Telugu text.

---

## 7. Dataset

CivicSense AI uses a synthetic dataset created specifically for this project.

The dataset contains generated citizen complaints across six departments.

It includes:

- Different descriptions of the same issue.
- Multiple ways of expressing complaints.
- English and regional-language examples.
- Department labels.
- Urgency labels.
- Intentional duplicate complaint groups.

**Privacy:** The project uses synthetic complaint data and does not require real citizen personal information.

The dataset is divided into training, validation and testing groups.

This helps evaluate the model using complaints that were not used during training.

---

## 8. System Architecture

The application follows this workflow:

```text
       CITIZEN
          |
          v
   Submit Complaint
          |
          v
   TEXT PREPROCESSING
          |
          v
   LANGUAGE DETECTION
          |
          v
  DEPARTMENT CLASSIFICATION
          |
          v
    URGENCY DETECTION
          |
          v
   AI SUMMARISATION
          |
          v
  DUPLICATE DETECTION
          |
          v
     SQLITE DATABASE
          |
          v
   ADMIN DASHBOARD
          |
    +-----+------+
    |     |      |
    v     v      v
  Review Assign Resolve
  Cases  Cases  Cases
```

---

## 9. Project Structure

The intended project structure is:

```text
CivicSense-AI/
│
├── app.py
│
├── ml/
│   ├── dataset.py
│   ├── classifier.py
│   ├── duplicates.py
│   └── embeddings.py
│
├── data/
│   ├── synthetic_petitions.csv
│   └── splits/
│
├── models/
│   ├── department.joblib
│   ├── urgency.joblib
│   ├── multilingual_department.joblib
│   ├── multilingual_urgency.joblib
│   └── metadata.json
│
├── templates/
│   ├── base.html
│   ├── auth.html
│   ├── index.html
│   ├── register.html
│   ├── map.html
│   ├── evaluation.html
│   └── wards.html
│
├── static/
│   ├── app.js
│   └── app.css
│
├── tests/
│   ├── test_app.py
│   └── test_ml.py
│
├── requirements.txt
└── requirements-embeddings-gpu.txt
```

---

## 10. Installation and Setup

### Requirements

- Python 3.10 or later.
- Visual Studio Code.
- Internet connection for installing dependencies and downloading optional models.

### Step 1: Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 2: Activate the Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 4: Start the Application

Admin registration is optional. To enable it, set a private key in the server environment before starting the application. Do not commit the key to source control:

```powershell
$env:CIVICSENSE_ADMIN_REGISTRATION_KEY = "<your-long-random-key>"
```

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

### Step 5: Open the Application

Visit:

http://127.0.0.1:8000

---

## 11. API Endpoints

The backend provides REST APIs for application functionality.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Open the main application |
| GET | `/register` | Open the complaint register |
| GET | `/map` | Open the hotspot map |
| GET | `/evaluation` | Open model evaluation |
| GET | `/settings/wards` | Open admin ward settings |
| GET | `/login`, `/signup` | Open sign-in and account registration |
| POST | `/api/auth/register`, `/api/auth/login`, `/api/auth/logout` | Register, sign in and sign out |
| GET | `/api/wards` | List configured wards and petition counts |
| POST | `/api/wards` | Add a ward (admin only) |
| DELETE | `/api/wards/{ward_code}` | Remove an unused ward (admin only) |
| POST | `/api/triage` | Analyse a complaint |
| POST | `/api/petitions` | Save a complaint |
| GET | `/api/petitions` | Retrieve complaints |
| GET | `/api/petitions/{id}` | View complaint details |
| PATCH | `/api/petitions/{id}` | Update complaint status |
| GET | `/api/dashboard` | Retrieve dashboard statistics |
| POST | `/api/chat` | Ask the AI assistant |
| POST | `/api/evaluation` | Run model evaluation |
| GET | `/api/evaluation/latest` | Retrieve the latest evaluation |

---

## 12. Model Evaluation

CivicSense AI evaluates its machine learning models using an independent test dataset.

The evaluation includes:

- Accuracy
- Precision
- Recall
- F1-score
- Duplicate detection performance
- Processing time
- Multilingual classification performance

The project also identifies incorrectly classified complaints to understand where the models need improvement.

### Reported Benchmark Snapshot

The supplied benchmark report contains the following results:

| Evaluation | Result |
|---|---:|
| English department accuracy (raw model) | 79.2% |
| English department accuracy (with domain rules) | 87.5% |
| English urgency accuracy | 66.7% |
| English urgency macro F1 | 67.7% |
| Multilingual department accuracy | 44.4% |
| Multilingual urgency accuracy | 61.1% |

These are reported results from the grouped held-out test split, not guarantees of future performance.

---

## 13. Future Improvements

The following features can further improve CivicSense AI.

### Voice-Based Complaints
Allow citizens to speak their complaints instead of typing.

### Photo Evidence
Allow citizens to upload photographs of civic problems such as potholes, overflowing garbage and damaged electrical infrastructure.

### Complaint Tracking
Allow citizens to check the status of their complaints using a unique reference ID.

### Multilingual Improvements
Improve classification and urgency detection for Tamil, Hindi and Telugu.

### Complaint Hotspot Analysis
Identify locations with repeated complaints and help government officials prioritise areas.

### SLA Monitoring
Introduce resolution deadlines based on complaint urgency and highlight overdue cases.

---

## 14. Privacy and Responsible AI

- Use synthetic data for development and demonstration.
- Avoid collecting unnecessary personal information.
- Keep complaint management accessible to authorised officials.
- Use AI as decision support rather than an automatic replacement for human judgement.
- Allow officials to review and correct AI-generated classifications.

---

## 15. Expected Impact

CivicSense AI aims to:

- Reduce manual complaint categorisation.
- Improve identification of urgent civic issues.
- Detect repeated grievances.
- Help route complaints to the correct departments.
- Improve visibility into local civic problems.
- Support faster and more organised grievance management.

---

## 16. Team

**KCG Vargees**

Developed for HackNorth – Polar Edition.

**Project:** CivicSense AI  
**Problem Statement:** 1.3 – Petition Triage Engine for Citizen Grievances

---

## 17. Conclusion

CivicSense AI transforms traditional citizen grievance handling into an intelligent, data-driven process.

By combining machine learning, natural language processing, semantic duplicate detection and geographic visualisation, the platform helps government officials understand, prioritise and manage citizen complaints more effectively.
