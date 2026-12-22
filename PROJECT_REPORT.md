# LearnSphere AI Project Report

## 1. Project overview

LearnSphere AI is a local web prototype for learning Python through study material, generated quizzes, and progressive levels. A student studies the current level, takes a quiz, receives feedback, and unlocks the next level by earning at least 70%. The project currently provides Beginner, Intermediate, and Advanced levels. Its purpose is to demonstrate a personalized learning flow; it is not yet a production learning management system.

## 2. Project objectives

- Present Python learning content in three ordered levels.
- Give students study material before each level's quiz.
- Use a small language model (SLM) to create quiz questions and learning content locally.
- Give feedback on missed multiple-choice answers and Advanced coding answers.
- Require a passing score before the next level becomes available.
- Record quiz attempts and scores for progress review.
- Offer Python project ideas after a student passes Advanced.

## 3. Technologies and components used

| Component | Technology | Use in this project |
|---|---|---|
| Programming language | Python | Application logic, quiz scoring, database access, and SLM requests |
| Web framework | Flask | Routes, form handling, and rendering the web pages |
| Page templates and styling | Jinja templates embedded in Python; HTML and CSS | Home, learning path, study material, quiz, results, and history pages |
| Database | SQLite | Stores student quiz attempts and results in `learnsphere_demo.db` |
| SLM runtime | Ollama local HTTP API | Generates study guides and quizzes, evaluates Advanced coding answers, and suggests projects when available |
| Default SLM | `qwen2.5:0.5b` | Default local model configured by the app; can be changed with `LEARNSPHERE_SLM_MODEL` |
| Python libraries | Flask and Python standard library | Flask is the only listed external dependency; `sqlite3`, `json`, `datetime`, `os`, and `urllib` are built in |

The SLM runs on the same computer through Ollama. The app does not require a cloud AI API. `OLLAMA_URL` can override the default local API endpoint.

## 4. Main learning workflow

1. The student enters a name on the home page.
2. The learning path shows Beginner as available. Intermediate and Advanced require a passing attempt at the preceding level.
3. The student opens the study page. The app asks the SLM for a level-specific guide and displays it before the quiz.
4. The student starts a quiz. The app asks the SLM to create six questions appropriate to the selected level.
5. Beginner and Intermediate use multiple-choice questions. Advanced includes multiple-choice questions and coding prompts.
6. The app grades the quiz. A score of 70% or higher records a pass and unlocks the following level.
7. If the student misses questions, the result page displays feedback. For Advanced coding prompts, the SLM provides partial-credit feedback and does not run the submitted code.
8. After passing Advanced, the result page offers Python project suggestions.
9. The Progress History page lists saved attempts.

## 5. Fallback behavior

If Ollama is unavailable or returns invalid JSON, the app uses built-in study material or backup quiz questions. This allows the main learning flow to remain available without the SLM, but backup quizzes are fixed rather than dynamically generated. Advanced coding answers cannot be model-graded without Ollama. Project suggestions also have built-in examples as a fallback.

## 6. Database design

The SQLite database file is `learnsphere_demo.db`, created in the app's working directory. The app creates an `attempts` table with these columns:

| Column | Meaning |
|---|---|
| `id` | Unique attempt identifier |
| `student` | Student name entered in the app |
| `level` | Beginner, Intermediate, or Advanced |
| `score` | Rounded score recorded for the attempt |
| `total` | Number of questions in the attempt |
| `percentage` | Calculated percentage, including partial credit for coding questions |
| `passed` | 1 for a passing attempt and 0 otherwise |
| `created_at` | Date and time of the attempt |

The database stores attempt summaries only. Generated questions, study guides, and submitted coding answers are not saved as database records. The learning path checks saved passing attempts to decide which later levels are open.

## 7. Project files

- `app.py` — Flask app, level rules, SLM prompts and calls, fallback content, grading, and page templates.
- `learnsphere_demo.db` — SQLite data file containing quiz attempts.
- `requirements.txt` — Python package requirements (`Flask`).
- `README.md` — Run instructions, Ollama setup, and a brief feature summary.
- `PROJECT_REPORT.md` — This project report.

## 8. Running the project

Install the listed Python dependency and run the Flask application from the project folder:

```powershell
py -m pip install -r requirements.txt
py app.py
```

Open `http://127.0.0.1:5000` in a browser. For local SLM features, install Ollama, download the configured model, and keep Ollama running:

```powershell
ollama pull qwen2.5:0.5b
ollama serve
```

## 9. Current scope and limitations

- This is a demonstration prototype with a simple 70% pass threshold.
- Student identity is based on a typed name; there are no accounts or authentication.
- Quiz generation and coding feedback depend on the local model and its output quality. The app checks the shape of generated quizzes, but it does not independently verify every generated fact.
- Backup quizzes are static and used only when SLM output is unavailable or invalid.
- The application does not execute student code.
- Generated learning content and student coding submissions are not retained in the database.
- The project does not currently implement Bayesian Knowledge Tracing or a complete adaptive learning engine.

## 10. Conclusion

LearnSphere AI combines a Flask interface, a local Ollama SLM, and SQLite attempt history to demonstrate a three-level Python learning pathway. Its current implementation supports pre-quiz study pages, dynamically generated quizzes when the SLM is available, score-based level progression, Advanced coding tasks, and project suggestions. The fallback content and recorded attempt history keep the demonstration usable while making clear which features depend on local model availability.
