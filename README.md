# Talent Market Scout AI

**An evidence-backed, human-in-the-loop AI agent for intelligent hiring decisions.**

## Overview

Talent Market Scout AI is an agentic AI application that converts hiring requests into structured talent market intelligence reports using real job advertisements.

The agent helps recruiters and hiring managers answer four important questions:

- How many relevant job advertisements are available?
- What salaries are employers offering?
- Which skills are most in demand?
- How difficult might the role be to hire for?

The application combines LangGraph-based workflow orchestration, LangChain tool calling, Groq-powered LLM analysis and real job data from the Adzuna API.

## Key Features

### Core Agent Capabilities

- Typed LangGraph StateGraph architecture.
- Human-in-the-loop clarification using interrupt and resume.
- Checkpoint-based workflow continuation.
- Intelligent search planning and conditional routing.
- Real job retrieval using LangChain tools.
- Duplicate advertisement removal.
- Automatic search broadening with a maximum of two retries.
- Demand, compensation and skills analysis.
- Pydantic-based structured market briefs.
- Evidence-backed insights with confidence ratings.

### Advanced Features

- Interactive Streamlit dashboard.
- Human approval of the search plan.
- Parallel batch analysis using LangGraph Send for more than 200 postings.
- Token-budget-aware LLM requests.
- Fallback model and malformed response recovery.
- Bounded API rate-limit recovery.
- Persistent user preferences using LangGraph Store.
- Research history and market comparison.
- Searchable job listings.
- JSON and Markdown report exports.

## Agent Workflow

1. Accept the hiring request.
2. Identify missing or ambiguous information.
3. Pause for user clarification when required.
4. Generate and optionally approve the search plan.
5. Retrieve real job advertisements.
6. Remove duplicate postings.
7. Analyse relevance, compensation and skills.
8. Broaden the search if the relevant posting target is unmet.
9. Calculate evidence-backed market statistics.
10. Generate the structured market brief.

## Agent Architecture

```mermaid
flowchart TD
    A([Start]) --> B[Streamlit User Interface]
    B --> C[Hiring Request Intake]
    C --> D{Request Clear?}

    D -->|No| E[Human-in-the-Loop Clarification]
    E -->|Resume with Answers| C

    D -->|Yes| F[Generate Search Plan]
    F --> G{Plan Approval Enabled?}
    G -->|Yes| H[User Approves or Edits Plan]
    G -->|No| I[Fetch Real Job Postings]
    H -->|Approved| I

    J[Adzuna API] --> I
    I --> K[Remove Duplicate Postings]
    K --> L{Analysis Required?}

    L -->|Up to 200 Ads| M[Normal LLM Analysis]
    L -->|More than 200 Ads| N[Parallel Analysis using Send API]
    L -->|No New Ads| P[Merge and Validate Results]

    M --> O[Groq Structured Analysis and Error Recovery]
    N --> O
    O --> P

    P --> Q{Broaden Search Needed?}
    Q -->|Yes - Maximum 2 Retries| R[Expand Search Window]
    R --> I

    Q -->|Target Met or Retry Limit or Provider Blocked| S[Calculate Market Insights]

    S --> T[Demand and Hiring Employers]
    S --> U[Salary and Compensation]
    S --> V[Skills and Competencies]

    T --> W[Generate Pydantic Market Brief]
    U --> W
    V --> W

    W --> X[Confidence Ratings and Hiring Outlook]
    X --> Y[Interactive Streamlit Dashboard]
    Y --> Z([JSON and Markdown Reports])

    AA[(MemorySaver Checkpointer)] -.-> C
    AA -.-> E
    AA -.-> H

    AB[(LangGraph Store)] -.-> C

    classDef startEnd fill:#0F766E,stroke:#115E59,color:#FFFFFF
    classDef process fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A
    classDef decision fill:#FEF3C7,stroke:#D97706,color:#78350F
    classDef human fill:#F3E8FF,stroke:#9333EA,color:#581C87
    classDef storage fill:#F1F5F9,stroke:#64748B,color:#334155
    classDef output fill:#DCFCE7,stroke:#16A34A,color:#14532D

    class A,Z startEnd
    class B,C,F,I,K,M,N,O,P,R,S process
    class D,G,L,Q decision
    class E,H human
    class J,AA,AB storage
    class T,U,V,W,X,Y output
```

The agent uses LangGraph to orchestrate conditional workflows, human-in-the-loop clarification, real job data collection, structured LLM analysis and bounded search retries. MemorySaver supports workflow resumption, while LangGraph Store retains user preferences. Validated market insights are presented through an interactive Streamlit dashboard and exported as JSON and Markdown reports.


## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| LangGraph | Agent orchestration and conditional workflows |
| LangChain | LLM integration and tool calling |
| Groq | LLM-powered analysis |
| Adzuna API | Real job advertisement collection |
| Pydantic | Typed schemas and structured validation |
| Streamlit | Interactive web application |
| Pytest | Automated testing |

## Installation and Setup

### Prerequisites

- Python 3.13.9 was used during local development.
- Git installed on your system.
- A valid Groq API key.
- Valid Adzuna API credentials.

### Clone the repository

```bash
git clone https://github.com/Aanchal-kumari22/Talent-Market-Scout-AI.git
cd Talent-Market-Scout-AI
```

### Create a virtual environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file using `.env.example` as a template.

Obtain API credentials from:

- Groq: https://console.groq.com/keys
- Adzuna: https://developer.adzuna.com/

Enter your credentials in the local `.env` file.

Never commit actual credentials to version control.

## Running the Application

```bash
python -m streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Project Demonstrations

### Technical Demo Walkthrough

A detailed walkthrough of the agent's architecture, LangGraph workflow,
typed state management, human-in-the-loop implementation, conditional
routing, parallel processing and key engineering design decisions.

[Watch Technical Demo Walkthrough](https://drive.google.com/file/d/1yPd17rwZ2ubQPzp0UDmgLjH9xvQiokLM/view?usp=drive_link)

### End-to-End Agent Execution

A practical demonstration of Talent Market Scout AI executing a complete
research workflow, from hiring request intake and search planning to
real job data collection, analysis and market brief generation.

[Watch End-to-End Agent Execution](https://drive.google.com/file/d/1UVTVGq_iSsjiGseWNfZJeQq-pvEkTakF/view?usp=sharing)

### Live Application

[Launch Talent Market Scout AI](https://talent-market-scout-ai.onrender.com)

**The demo access code is 2210 to open the deployed application.**

**Note:** The application is hosted on Render's free tier and may take
longer to load after a period of inactivity.


## Example Hiring Requests

**Clear request:**

Data Analyst, Bangalore

The agent understands the role and location and proceeds with research.

**Ambiguous request:**

Engineer, Texas

The agent pauses for clarification regarding the engineering role, location or other hiring preferences before continuing.

## Market Report

The application generates:

- Market summary.
- Relevant job advertisement count.
- Recent hiring activity.
- Top hiring employers.
- Median salary and middle 50% salary range.
- Salary disclosure percentage.
- Most requested skills.
- Hiring recommendations.
- Hiring outlook.
- Confidence ratings.
- Research notes and assumptions.

Reports can be exported in JSON and Markdown formats.

## Testing

Run the automated test suite using:

```bash
python -m pytest -v
```

Test coverage includes graph routing, human-in-the-loop workflows, structured analysis, search retries, batching, salary handling, skill normalisation, evidence quality and API reliability.

API connectivity and structured analysis can be checked using:

```bash
python check_connections.py --limit 5
```

## Known Limitations

- External API usage limits may affect large research requests.
- Job counts represent collected advertisements rather than the entire labour market.
- Adzuna may return truncated job descriptions, resulting in incomplete skill information.
- Salary recommendations depend on usable employer-disclosed salary evidence.
- Hiring outlook is indicative because candidate availability and actual time-to-hire are not measured.
- Duplicate advertisements from different sources may not always be identifiable.
- When API recovery is unsuccessful, the agent preserves validated findings and explicitly reports incomplete analysis instead of fabricating results.

## Future Improvements

- Integration with additional permitted jobs data providers.
- Improved semantic duplicate detection.
- More efficient token consumption and provider-aware scheduling.
- Enhanced compensation analysis.
- Candidate supply and labour market intelligence.
- Production-grade monitoring and evaluation.

## Author

**Aanchal Kumari**

B.Tech — Computer Science and Engineering

Developed as part of the AI Enablement Intern technical assessment.
