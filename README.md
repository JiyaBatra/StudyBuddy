# StudyBuddy

> **Learn smarter, one concept at a time.**
>
> StudyBuddy is a personalized learning companion that helps students identify knowledge gaps, get focused study plans, learn with an AI tutor, practice at the right difficulty, and track their progress.

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Built with Streamlit](https://img.shields.io/badge/Built%20with-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Database](https://img.shields.io/badge/Database-MongoDB-47A248?logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![AI and Web Research](https://img.shields.io/badge/AI%20%26%20Web%20Research-Olostep-6C63FF)](https://olostep.com/)
[![Automation](https://img.shields.io/badge/Workflow%20Automation-n8n-EA4B71)](https://n8n.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)

## The idea

Students often know *what* they need to study, but not *where to start*. StudyBuddy turns a learner's goals, preferences, and assessment results into a practical next step—then helps them learn, practice, and track their progress.

## What you can do

- **Set up a learning profile** with a subject, goal, level, explanation style, and daily target.
- **Take a diagnostic assessment** to identify strong concepts and topics that need improvement.
- **Get a personalized learning plan** based on assessment results, including revision and extension topics.
- **Learn with an AI tutor** powered by Olostep, using the learner's level, preferred explanation style, and previous mistakes as context.
- **Explore topics with web-grounded answers** and access relevant sources.
- **Practice with adaptive quizzes** featuring AI-generated multiple-choice questions at different difficulty levels.
- **Validate generated questions** to ensure questions have four distinct options and a matching correct answer.
- **Track learning progress** through quiz results, topic mastery, and learning history.
- **Automate workflows with n8n** through webhook-based integrations.
- **Manage an account** with sign-in, persistent sessions, and password reset by email.

## How it works

```mermaid
flowchart TD
    A[Create account] --> B[Set learning preferences]
    B --> C[Take diagnostic assessment]
    C --> D{Review results}
    D --> E[Identify strong and weak concepts]
    E --> F[Build personalized learning plan]
    F --> G[Learn with Olostep AI Tutor]
    F --> H[Practice with Adaptive Quiz]
    G --> I[Save learning activity]
    H --> I
    I --> J[Update progress and learning history]
    J --> K[n8n workflow automation]
    K --> G
```

## Built with

| Area | Technology |
| --- | --- |
| App and interface | Python, Streamlit |
| Data storage | MongoDB with PyMongo |
| AI tutor and web-grounded answers | Olostep API |
| Adaptive quiz generation | Olostep API |
| Workflow automation | n8n |
| Progress visualizations | Plotly, pandas |
| Authentication | bcrypt, Streamlit cookies |
| Password reset email | Resend API (optional) |

## Get started

### Requirements

- Python 3.11 (also pinned for Render deployments)
- A MongoDB connection string (for example, a MongoDB Atlas cluster)
- An Olostep API key for AI-powered tutor responses, web research, and generated questions
- An n8n webhook URL if you want to enable workflow automation

### 1. Clone and enter the project

```bash
git clone https://github.com/JiyaBatra/StudyBuddy.git
cd StudyBuddy
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell):**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS / Linux:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env`, then configure your MongoDB connection and Olostep API key:

```dotenv
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>/?retryWrites=true&w=majority
DATABASE_NAME=learnwise_ai

# Olostep API
OLOSTEP_API_KEY=<your-olostep-api-key>
```

To enable n8n workflow automation, configure your webhook URL and call limit:

```dotenv
N8N_WEBHOOK_URL=<your-n8n-webhook-url>
N8N_MAX_CALLS=80
```

Password-reset email is optional. To enable it, configure a Resend API key, a verified sender, and the URL where the app is reachable:

```dotenv
RESEND_API_KEY=<your-resend-api-key>
RESEND_FROM_EMAIL=StudyBuddy <noreply@example.com>
APP_BASE_URL=http://localhost:8501
```

Never commit `.env` or paste API keys into source code. For MongoDB Atlas, make sure your cluster is running and your current IP address is allowed in **Network Access**.

### 4. Run StudyBuddy

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, create an account, and complete the student setup to begin.

## Olostep and n8n integration

### Olostep – AI and web research

StudyBuddy uses Olostep to support its AI-powered learning features:

- **AI Tutor:** Generates contextual explanations based on the learner's topic, learning level, preferred explanation style, previous difficulties, and conversation history.
- **Web Research:** Retrieves web-grounded answers and source links to help students explore topics.
- **Diagnostic Assessments:** Supports the generation of assessment questions.
- **Adaptive Quizzes:** Generates topic-specific multiple-choice questions at the requested difficulty.
- **Question Validation:** Checks generated questions for four distinct options and a valid matching answer before they are used.

Configure `OLOSTEP_API_KEY` in your environment or deployment secrets to enable live Olostep requests.

### n8n – Workflow automation

StudyBuddy integrates with n8n through webhooks to connect learning activities with automated workflows.

The integration can be configured using:

- `N8N_WEBHOOK_URL` – the n8n webhook endpoint.
- `N8N_MAX_CALLS` – the configured maximum number of workflow calls.

This provides a way to connect StudyBuddy events with external automation workflows without placing all automation logic inside the Streamlit application.

## Project structure

```text
StudyBuddy/
├── app.py                    # App entry point, sign-in, sign-up, onboarding
├── pages/                    # Dashboard, tutor, assessments, plans, quizzes, progress
├── core/                     # Tutor, assessment, adaptive learning, and mastery logic
├── auth/                     # Authentication, sessions, password management
├── database/                 # MongoDB connection and persistence operations
├── utils/                    # Olostep client, shared layout, styling, and validation
├── tests/                    # Authentication and password-reset tests
├── assets/                   # App media assets
├── .env.example              # Environment variable template
└── requirements.txt          # Python dependencies
```

## Run tests

```bash
python -m unittest discover -s tests
```

## License

This project is licensed under the [MIT License](./LICENSE).

## Hackathon demo path

1. Sign up and set a learning goal and preferred explanation style.
2. Take a diagnostic assessment for a subject and topic.
3. Show the generated learning plan and its strong and revision topics.
4. Open the AI Tutor and ask a topic-related question.
5. Try the Adaptive Quiz and answer the generated questions.
6. Review the final score, accuracy, and concepts that need revision.
7. Demonstrate the n8n workflow integration.
8. Finish on Results or Progress to show the learning history.

---

Made for learners who want a clearer next step.
