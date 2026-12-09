# 🎓 AI Quiz Generator

An interactive, multi-level educational quiz generator powered by **Groq AI** and **Streamlit**. Create customized quizzes for any grade level, take them with instant green/red feedback or AI-powered grading, control the interface with laptop keyboard shortcuts, and export quizzes in 6 formats including Unicode-ready PDFs (English, Urdu, Arabic, and more).

---

## 🚀 Live Demo

🔗 **Try the Live App:** [Click here to open AI Quiz Generator](https://quiz-generator-cnyaxkamyqsduoe2x5kgy7.streamlit.app/)

> _(Replace `https://YOUR-STREAMLIT-APP-LINK.streamlit.app/` above with your actual Streamlit Community Cloud URL before pushing to GitHub.)_

---

## ✨ Key Features

- **⚡ Fast & Free Groq AI Models:** Automatically loads active free-tier models from your Groq account (such as `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, and `qwen/qwen3.8-27b`).
- **🏫 Multi-Level Class Support:** Tailors questions from **Primary School (Grades 1–5)** up to **University** and **Competitive Exams** (MDCAT, ECAT, CSS, SAT, GRE).
- **🔥 Difficulty & Strictness Modes:** Choose from 4 difficulty levels (_Easy_ to _Olympiad/Expert_) and 3 strictness styles (_Practice_, _Standard Classroom_, _Strict Exam Mode_) with optional negative marking (`-0.25`).
- **📝 Multiple Question Formats:** Generate **MCQs**, **Short Q&A**, **True / False**, or **Mixed** quizzes from any topic or pasted study notes.
- **✅ Instant Feedback & AI Grading:**
  - Instant **Green / Red** feedback as you answer MCQs and True/False questions.
  - Per-question **⚡ Check Now** and full **AI Grading** for written Short Q&A answers with partial credit and explanations.
  - **👁️ Peek Answer Key** toggle for quick teacher/student review.
- **🌙 Light & Dark Themes:** Smoothly switch between Light Classroom and Dark Study modes with animated educational UI cards.
- **📥 6 Export Formats:** Download quizzes as **PDF** (_Questions + Key_ or _Student Test Only_ with full English, Urdu & Arabic support), **TXT**, **Markdown (`.md`)**, **CSV**, **HTML**, and **JSON**.
- **📊 Session History:** Tracks your attempted quiz scores and time taken during your session.

---

## ⌨️ Laptop Keyboard Shortcuts

| Shortcut             | Action                                                  |
| :------------------- | :------------------------------------------------------ |
| `Ctrl + Enter`       | Generate Quiz / Check & Grade Answers                   |
| `Delete`             | Reset Current Answers _(when not typing in a text box)_ |
| `Tab` / `Arrow Keys` | Navigate & select quiz options                          |
| `Alt + D`            | Toggle Dark / Light Mode                                |
| `Alt + K`            | Toggle Peek Answer Key                                  |

---

## 🛠️ Tech Stack

- **Frontend & Hosting:** [Streamlit](https://streamlit.io/)
- **AI Inference:** [Groq API](https://console.groq.com/)
- **PDF Generation:** `fpdf2`, `arabic-reshaper`, `python-bidi`
- **Data Handling:** `pandas`

---

## 📁 Project Structure

```text
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation
```

---

## 💻 Run Locally

1. **Clone the repository:**

   ```bash
   git clone https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git
   cd YOUR-REPO-NAME
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Set your Groq API key:**
   Create a `.streamlit/secrets.toml` file in the project root:

   ```toml
   GROQ_API_KEY = "gsk_your_actual_groq_api_key_here"
   ```

4. **Start the app:**
   ```bash
   streamlit run app.py
   ```

---

## ☁️ Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and `README.md` to your GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io/) and click **New app**.
3. Select your repository, branch (`main`), and main file (`app.py`).
4. Open **Advanced settings → Secrets** and add:
   ```toml
   GROQ_API_KEY = "gsk_your_actual_groq_api_key_here"
   ```
5. Click **Deploy!**
