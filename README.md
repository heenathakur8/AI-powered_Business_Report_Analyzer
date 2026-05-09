📊 Business Report Analyzer

AI-powered business document analysis tool built with Streamlit and Groq APIs.
Upload CSV, PDF, or TXT reports and instantly generate executive summaries, KPI insights, recommendations, and interactive follow-up Q&A.



 ✨ Features

* 📄 Upload and analyze:

  * CSV business datasets
  * PDF reports
  * TXT files

* 🤖 AI-powered analysis using Groq LLMs

* 📈 Automatic KPI extraction

* 🧠 Executive summary generation

* 🔍 Business insights & trend detection

* ✅ Strategic recommendations

* 💬 Interactive follow-up Q&A chat

* 🎨 Modern dashboard UI built with Streamlit

* ⚡ Fast inference using Groq API



 🖼️ Preview

# Dashboard Overview

* Executive summary section
* KPI metric cards
* Insight panels
* Recommendation engine
* AI chat assistant for report questions



 🛠️ Tech Stack

| Technology | Purpose                         |
| - | - |
| Python     | Core development                |
| Streamlit  | Web application UI              |
| Groq API   | LLM inference                   |
| OpenAI SDK | API client integration          |
| Pandas     | CSV processing                  |
| PyPDF2     | PDF text extraction             |
| dotenv     | Environment variable management |



 📂 Supported File Types

| Format | Use Case                       |
|  |  |
| CSV    | Sales, HR, operations datasets |
| PDF    | Financial reports, statements  |
| TXT    | Raw exported reports           |



 ⚙️ Installation

Clone the repository:

bash
git clone https://github.com/heenathakur8/AI-powered_Business_Report_Analyzer.git
cd business-report-analyzer


Install dependencies:

bash
pip install streamlit openai pandas PyPDF2 python-dotenv




 🔑 Environment Setup

Create a `.env` file in the project root:

env
GROQ_API_KEY=your_api_key_here


Get your API key from:

[Groq Console](https://console.groq.com?utm_source=chatgpt.com)



 ▶️ Run the Application

bash
streamlit run business_report_analyzer.py


The app will open in your browser automatically.



 🧠 How It Works

1. User uploads a report/document
2. File content is extracted and cleaned
3. Data is sent to Groq LLM API
4. AI generates:

   * Executive summary
   * KPIs
   * Insights
   * Recommendations
5. User can ask follow-up business questions interactively




