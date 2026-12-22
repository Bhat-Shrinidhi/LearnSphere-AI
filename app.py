from flask import Flask, request, redirect, url_for, render_template_string
import json
import os
import sqlite3
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

app = Flask(__name__)
DB = "learnsphere_demo.db"
PASS_MARK = 70
SLM_MODEL = os.environ.get("LEARNSPHERE_SLM_MODEL", "qwen2.5:0.5b")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
LEVELS = ["Beginner", "Intermediate", "Advanced"]
LEVEL_GUIDES = {
    "Beginner": "Python foundations: variables, strings, numbers, input/output, operators, conditions, loops, functions, and lists.",
    "Intermediate": "Practical Python: dictionaries and sets, comprehensions, files, exceptions, modular functions, and basic algorithmic reasoning.",
    "Advanced": "Applied Python: object-oriented design, iterators, algorithm complexity, testing, data structures, and writing maintainable programs.",
}

# Used only when the local model is unavailable or returns invalid data.
FALLBACK_QUIZZES = {
    "Beginner": [
        {"type":"mcq","topic":"Variables","q":"Which statement assigns 8 to x?","opts":["x == 8","x = 8","8 = x","x: 8"],"ans":"x = 8","why":"A single equals sign assigns a value."},
        {"type":"mcq","topic":"Strings","q":"Which value is a string?","opts":["42","3.2","'hello'","False"],"ans":"'hello'","why":"Text surrounded by quotes is a string."},
        {"type":"mcq","topic":"Operators","q":"What is 4 + 3 * 2?","opts":["14","10","11","18"],"ans":"10","why":"Multiplication happens before addition."},
        {"type":"mcq","topic":"Conditions","q":"Which keyword begins a conditional block?","opts":["for","if","def","loop"],"ans":"if","why":"if begins a conditional block."},
        {"type":"mcq","topic":"Loops","q":"How many values are in range(4)?","opts":["3","4","5","1"],"ans":"4","why":"range(4) produces 0, 1, 2, and 3."},
        {"type":"mcq","topic":"Functions","q":"Which keyword defines a function?","opts":["func","def","make","return"],"ans":"def","why":"Python functions are defined with def."},
    ],
    "Intermediate": [
        {"type":"mcq","topic":"Dictionaries","q":"How do you get the value for key 'age' from d?","opts":["d.age","d('age')","d['age']","d->age"],"ans":"d['age']","why":"Dictionary values are accessed by key in square brackets."},
        {"type":"mcq","topic":"Comprehensions","q":"What does [n*n for n in range(3)] produce?","opts":["[0, 1, 4]","[1, 4, 9]","[0, 1, 2]","[3]"],"ans":"[0, 1, 4]","why":"The expression squares each value 0, 1, and 2."},
        {"type":"mcq","topic":"Exceptions","q":"Which block handles an exception?","opts":["catch","except","error","final"],"ans":"except","why":"Python uses except to handle errors raised in try."},
        {"type":"mcq","topic":"Files","q":"Why is 'with open(...) as f' useful?","opts":["It sorts the file","It closes the file automatically","It makes a copy","It encrypts text"],"ans":"It closes the file automatically","why":"A with block manages and closes the file resource."},
        {"type":"mcq","topic":"Sets","q":"What is a key property of a set?","opts":["It allows only strings","It stores unique items","It keeps items sorted","It uses numeric keys"],"ans":"It stores unique items","why":"Sets remove duplicate values."},
        {"type":"mcq","topic":"Functions","q":"What does a default parameter provide?","opts":["A value used if an argument is omitted","A global variable","A return type","A loop"],"ans":"A value used if an argument is omitted","why":"Default parameters make arguments optional."},
    ],
    "Advanced": [
        {"type":"mcq","topic":"Complexity","q":"What is the usual time complexity of binary search on a sorted list?","opts":["O(1)","O(log n)","O(n)","O(n²)"],"ans":"O(log n)","why":"Each step halves the remaining search space."},
        {"type":"mcq","topic":"Classes","q":"What does self refer to in an instance method?","opts":["The current object","The parent class","The module","The return value"],"ans":"The current object","why":"self refers to the instance whose method is running."},
        {"type":"mcq","topic":"Iterators","q":"Which built-in function requests the next value from an iterator?","opts":["step","next","iterate","advance"],"ans":"next","why":"next(iterator) retrieves the next item."},
        {"type":"mcq","topic":"Testing","q":"What should a unit test mainly check?","opts":["One small unit of behavior","The whole internet connection","Code formatting only","Every possible input"],"ans":"One small unit of behavior","why":"Unit tests focus on a small, isolated behavior."},
        {"type":"coding","topic":"Algorithms","q":"Write a Python function named unique_items(values) that returns a list containing the values in their original order with duplicates removed.","why":"Track seen values while preserving input order."},
        {"type":"coding","topic":"Problem solving","q":"Write a Python function named is_balanced(text) that returns True when every '(' has a matching ')' in the correct order, otherwise False.","why":"A counter can track opening and closing parentheses; it must never go below zero and must finish at zero."},
    ],
}

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, student TEXT NOT NULL, level TEXT NOT NULL,
            score INTEGER NOT NULL, total INTEGER NOT NULL, percentage REAL NOT NULL,
            passed INTEGER NOT NULL, created_at TEXT NOT NULL)""")

init_db()

def ollama(prompt, token_limit=900):
    payload = json.dumps({"model": SLM_MODEL, "prompt": prompt, "stream": False,
                          "format": "json", "options": {"temperature": 0.35, "num_predict": token_limit}}).encode("utf-8")
    req = Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=90) as response:
        return json.loads(response.read().decode("utf-8")).get("response", "")

def generate_material(level):
    prompt = ("Create a concise, accurate beginner-friendly study guide for a Python learner. "
              "Return JSON only as {\"title\": string, \"sections\": [{\"heading\": string, \"body\": string}], \"practice\": string}. "
              "Include 4-6 sections, short code examples, and no quiz answers.\nLevel: " + level + "\nSyllabus: " + LEVEL_GUIDES[level])
    try:
        data = json.loads(ollama(prompt, 1100))
        if isinstance(data.get("sections"), list) and data["sections"]:
            return data, "Generated by local SLM"
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, AttributeError, KeyError):
        pass
    return {"title": level + " Python Study Guide", "sections": [{"heading": "What to learn", "body": LEVEL_GUIDES[level]},
            {"heading": "How to study", "body": "Read each topic, run small examples in Python, change one value at a time, and explain what changed. Practise tracing code before running it."}],
            "practice": "Write a small example using each topic, then explain the output."}, "Built-in study guide (local SLM unavailable)"

def generate_quiz(level):
    count = 6
    prompt = ("Create a fresh Python quiz. Return valid JSON only: {\"questions\": [ ... ]}. "
              "Create exactly 6 questions. Each question has topic and q. Four must be multiple choice with type=mcq, opts containing exactly four short distinct strings, ans exactly matching one option, and why explaining the answer. "
              "For Advanced, make 4 multiple choice and 2 practical coding questions with type=coding and a clear function/task prompt; include why as grading criteria. "
              "For Beginner and Intermediate, all 6 are multiple choice. Keep questions level appropriate, factually correct, varied, and self-contained. Do not include markdown.\nLevel: " + level + "\nSyllabus: " + LEVEL_GUIDES[level])
    try:
        data = json.loads(ollama(prompt, 1500))
        questions = data.get("questions")
        valid = isinstance(questions, list) and len(questions) == count
        for q in questions or []:
            valid = valid and q.get("type") in (["mcq", "coding"] if level == "Advanced" else ["mcq"])
            valid = valid and all(k in q for k in (["topic", "q", "why", "opts", "ans"] if q.get("type") == "mcq" else ["topic", "q", "why"]))
            if q.get("type") == "mcq":
                valid = valid and len(q["opts"]) == 4 and q["ans"] in q["opts"]
        if valid and (level != "Advanced" or sum(q["type"] == "coding" for q in questions) >= 1):
            return questions, "Fresh quiz generated by local SLM"
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, AttributeError, KeyError, TypeError):
        pass
    return FALLBACK_QUIZZES[level], "Built-in backup quiz (local SLM unavailable or returned invalid quiz)"

def passed_level(student, level):
    with connect() as con:
        row = con.execute("SELECT 1 FROM attempts WHERE student=? AND level=? AND passed=1 LIMIT 1", (student, level)).fetchone()
    return row is not None

STYLE = """<style>
:root{--navy:#172554;--blue:#3156a5;--ink:#202b45;--muted:#69758e;--line:#e5eaf3;--green:#168653}*{box-sizing:border-box}
body{font-family:Inter,Segoe UI,Arial,sans-serif;background:#f5f7fc;margin:0;color:var(--ink)}.wrap{max-width:1000px;margin:32px auto;padding:0 20px}.nav{display:flex;justify-content:space-between;margin-bottom:22px}.brand{font-size:20px;font-weight:800;color:var(--navy)}.brand span{color:var(--blue)}
.card{background:#fff;padding:24px;border-radius:16px;margin:16px 0;border:1px solid #edf0f6;box-shadow:0 5px 22px #1725540a}h1,h2,h3{color:var(--navy)}.muted,small{color:var(--muted)}.hero{background:linear-gradient(120deg,#172554,#3156a5);color:white;padding:30px;border-radius:18px}.hero h1{color:white;margin-top:0}.hero p{color:#e0e8ff;line-height:1.6}
input[type=text],textarea{padding:12px;width:100%;border:1px solid #ccd5e5;border-radius:9px;font:inherit}textarea{min-height:150px;font-family:Consolas,monospace}.option,.section{display:block;margin:10px 0;padding:13px;border:1px solid var(--line);border-radius:9px}.option{cursor:pointer}.pill{font-size:12px;background:#eef3ff;color:var(--blue);padding:5px 9px;border-radius:20px}.btn,button{background:var(--blue);color:white;border:0;padding:12px 18px;border-radius:9px;cursor:pointer;text-decoration:none;display:inline-block;font-weight:700}.good{color:var(--green);font-weight:bold}.bad{color:#b13b35;font-weight:bold}.topic{border-bottom:1px solid var(--line);padding:12px 0;line-height:1.6}pre{white-space:pre-wrap;background:#f5f7fc;padding:12px;border-radius:8px}.footer{text-align:center;color:#8a94a8;font-size:12px;padding:20px}
</style>"""

HOME = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'><title>LearnSphere</title>""" + STYLE + """</head><body><main class=wrap><div class=nav><div class=brand>Learn<span>Sphere</span> AI</div><a href='{{url_for("history")}}'>Progress history</a></div>
<section class=hero><h1>Learn Python one level at a time</h1><p>Study the material first, take a fresh quiz, and earn your way from Beginner to Intermediate to Advanced.</p></section>
<section class=card><h2>Start or continue learning</h2><form method=post action='{{url_for("start")}}'><label for=student>Student name</label><p><input id=student type=text name=student maxlength=60 required value='{{student or ""}}' placeholder='Enter your name'></p><button>Continue to learning path</button></form></section>
<section class=card><h2>Three progressive levels</h2><p><b>Beginner</b> foundations · <b>Intermediate</b> practical Python · <b>Advanced</b> problem solving and coding tasks.</p><p class=muted>Pass mark: {{pass_mark}}%. Each level begins with study material.</p></section><div class=footer>LearnSphere AI · Local learning prototype</div></main></body></html>"""

PATH = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'><title>Learning Path</title>""" + STYLE + """</head><body><main class=wrap><div class=nav><div class=brand>Learn<span>Sphere</span> AI</div><a href='{{url_for("home")}}'>Home</a></div><section class=card><h1>{{student}}'s learning path</h1><p>Pass mark for each level: {{pass_mark}}%</p>
{% for item in path %}<div class=section><h2>{{item.level}} {% if item.passed %}<span class=good>Passed</span>{% elif item.open %}<span class=pill>Ready</span>{% else %}<span class=muted>Locked</span>{% endif %}</h2><p>{{item.description}}</p>{% if item.open %}<a class=btn href='{{url_for("study",level=item.level,student=student)}}'>Study {{item.level}} material</a>{% endif %}</div>{% endfor %}</section></main></body></html>"""

STUDY = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'><title>{{level}} Study Material</title>""" + STYLE + """</head><body><main class=wrap><div class=nav><div class=brand>Learn<span>Sphere</span> AI</div><a href='{{url_for("learning_path",student=student)}}'>Learning path</a></div><section class=card><span class=pill>{{generation_info}}</span><h1>{{material.title}}</h1><p>Read this guide before starting your {{level}} quiz.</p>{% for section in material.sections %}<article class=section><h2>{{section.heading}}</h2><p>{{section.body}}</p></article>{% endfor %}<h2>Try this before the quiz</h2><p>{{material.practice}}</p><a class=btn href='{{url_for("assessment",level=level,student=student)}}'>I am ready — start quiz</a></section></main></body></html>"""

ASSESS = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'><title>{{level}} Quiz</title>""" + STYLE + """</head><body><main class=wrap><section class=card><h1>{{level}} Quiz</h1><p>Student: <b>{{student}}</b> · {{questions|length}} questions · pass mark {{pass_mark}}%</p><p class=muted>{{generation_info}}</p><form method=post action='{{url_for("submit")}}'><input type=hidden name=student value='{{student}}'><input type=hidden name=level value='{{level}}'><input type=hidden name=quiz value='{{quiz_id}}'>
{% for q in questions %}{% set qi = loop.index0 %}<article class=section><span class=pill>Question {{loop.index}} · {{q.topic}}</span><h3>{{q.q}}</h3>{% if q.type == 'coding' %}<label for='q{{qi}}'>Write your Python solution</label><textarea id='q{{qi}}' name='q{{qi}}' required></textarea>{% else %}{% for option in q.opts %}<label class=option><input type=radio name='q{{qi}}' value='{{option}}' required> {{option}}</label>{% endfor %}{% endif %}</article>{% endfor %}<input type=hidden name=questions value='{{questions|tojson}}'><button>Submit quiz</button></form></section></main></body></html>"""

RESULT = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'><title>Quiz Result</title>""" + STYLE + """</head><body><main class=wrap><section class=card><h1>{{level}} result</h1><h2>{{score}} / {{total}} ({{percentage|round(1)}}%)</h2>{% if passed %}<p class=good>You passed {{level}}.</p>{% if next_level %}<a class=btn href='{{url_for("learning_path",student=student)}}'>Continue to {{next_level}} study material</a>{% else %}<p>You completed all three levels. Here are project ideas to keep building:</p>{% endif %}{% else %}<p class=bad>Not passed yet. Review the feedback and study material, then try a fresh quiz.</p><a class=btn href='{{url_for("study",level=level,student=student)}}'>Review {{level}} material and retry</a>{% endif %}
{% if feedback %}<h2>Feedback</h2>{% for item in feedback %}<article class=section><b>{{item.topic}}</b><p>{{item.text}}</p>{% if item.answer %}<small>Expected answer: {{item.answer}}</small>{% endif %}</article>{% endfor %}{% endif %}
{% if projects %}<h2>Advanced project suggestions</h2>{% for p in projects %}<article class=section><h3>{{p.title}}</h3><p>{{p.description}}</p><small>Stretch goal: {{p.stretch}}</small></article>{% endfor %}{% endif %}<p><a href='{{url_for("learning_path",student=student)}}'>Learning path</a> · <a href='{{url_for("history")}}'>History</a></p></section></main></body></html>"""

HISTORY = """<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width, initial-scale=1'><title>History</title>""" + STYLE + """</head><body><main class=wrap><section class=card><h1>Progress history</h1>{% if rows %}{% for r in rows %}<div class=section><b>{{r.student}} · {{r.level}}</b><p>{{r.score}}/{{r.total}} ({{r.percentage|round(1)}}%) · {% if r.passed %}<span class=good>Passed{% else %}<span class=bad>Not passed{% endif %}</span></p><small>{{r.created_at}}</small></div>{% endfor %}{% else %}<p>No attempts recorded.</p>{% endif %}<a href='{{url_for("home")}}'>Home</a></section></main></body></html>"""

def get_project_ideas():
    prompt = "Return JSON only: {\"projects\":[{\"title\":string,\"description\":string,\"stretch\":string}]} with 3 achievable Python project ideas for a learner who completed an advanced Python quiz."
    try:
        data = json.loads(ollama(prompt, 500))
        if isinstance(data.get("projects"), list) and data["projects"]:
            return data["projects"][:3]
    except (URLError, HTTPError, TimeoutError, OSError, ValueError, AttributeError, KeyError):
        pass
    return [
        {"title":"Study tracker","description":"Build a command-line app to record topics, study sessions, and quiz scores in SQLite.","stretch":"Add reports that show weak topics over time."},
        {"title":"Expense analyzer","description":"Read expenses from a CSV file, validate entries, and summarize spending by category.","stretch":"Add charts and automated tests."},
        {"title":"Flashcard API","description":"Create a small Flask API for flashcards, spaced review, and progress tracking.","stretch":"Add user accounts and a simple web interface."},
    ]

@app.route("/")
def home():
    return render_template_string(HOME, student=request.args.get("student", ""), pass_mark=PASS_MARK)

@app.route("/start", methods=["POST"])
def start():
    student = request.form.get("student", "").strip()[:60]
    return redirect(url_for("learning_path", student=student)) if student else redirect(url_for("home"))

@app.route("/path/<student>")
def learning_path(student):
    path = []
    prior_passed = True
    for level in LEVELS:
        done = passed_level(student, level)
        path.append({"level": level, "passed": done, "open": prior_passed, "description": LEVEL_GUIDES[level]})
        prior_passed = done
    return render_template_string(PATH, student=student, path=path, pass_mark=PASS_MARK)

@app.route("/study/<level>/<student>")
def study(level, student):
    if level not in LEVELS:
        return "Unknown level", 404
    index = LEVELS.index(level)
    if index and not passed_level(student, LEVELS[index - 1]):
        return redirect(url_for("learning_path", student=student))
    material, source = generate_material(level)
    return render_template_string(STUDY, level=level, student=student, material=material, generation_info=source)

@app.route("/quiz/<level>/<student>")
def assessment(level, student):
    if level not in LEVELS:
        return "Unknown level", 404
    index = LEVELS.index(level)
    if index and not passed_level(student, LEVELS[index - 1]):
        return redirect(url_for("learning_path", student=student))
    questions, source = generate_quiz(level)
    quiz_id = str(abs(hash((student, level, datetime.now().timestamp()))))
    return render_template_string(ASSESS, level=level, student=student, questions=questions, generation_info=source, quiz_id=quiz_id)

@app.route("/submit", methods=["POST"])
def submit():
    student = request.form.get("student", "Student").strip()[:60]
    level = request.form.get("level", "")
    if level not in LEVELS:
        return "Invalid level", 400
    idx = LEVELS.index(level)
    if idx and not passed_level(student, LEVELS[idx - 1]):
        return redirect(url_for("learning_path", student=student))
    # Keep the exact generated quiz with the form so grading uses the same questions.
    try:
        questions = json.loads(request.form.get("questions", "[]"))
        if not isinstance(questions, list) or not questions:
            raise ValueError("Quiz missing")
    except ValueError:
        return "Quiz expired. Please start a new quiz from the study page.", 400
    score = 0
    total = len(questions)
    feedback = []
    for i, q in enumerate(questions):
        answer = request.form.get(f"q{i}", "").strip()
        if q["type"] == "mcq":
            correct = answer == q["ans"]
            score += int(correct)
            if not correct:
                feedback.append({"topic": q["topic"], "text": q["why"], "answer": q["ans"]})
        else:
            prompt = ("Grade this student's Python solution for the task. Return JSON only as "
                      "{\"score\":0..1,\"feedback\":\"short useful feedback\"}. Award partial credit fairly. "
                      "Do not execute the code. Task: " + q["q"] + "\nCriteria: " + q["why"] + "\nStudent code:\n" + answer[:8000])
            grade = {"score": 0, "feedback": "The local model could not grade this answer. Compare your solution with the task requirements and retry."}
            try:
                candidate = json.loads(ollama(prompt, 250))
                grade["score"] = max(0, min(1, float(candidate.get("score", 0))))
                grade["feedback"] = str(candidate.get("feedback", grade["feedback"]))[:1000]
            except (URLError, HTTPError, TimeoutError, OSError, ValueError, AttributeError, KeyError, TypeError):
                pass
            score += grade["score"]
            if grade["score"] < 0.7:
                feedback.append({"topic": q["topic"], "text": grade["feedback"], "answer": "See the task and grading criteria; a model score is partial-credit based."})
    percentage = score / total * 100
    passed = percentage >= PASS_MARK
    with connect() as con:
        con.execute("INSERT INTO attempts(student,level,score,total,percentage,passed,created_at) VALUES(?,?,?,?,?,?,?)",
                    (student, level, round(score), total, percentage, int(passed), datetime.now().strftime("%Y-%m-%d %H:%M")))
    next_level = LEVELS[idx + 1] if passed and idx + 1 < len(LEVELS) else None
    projects = get_project_ideas() if level == "Advanced" and passed else []
    return render_template_string(RESULT, student=student, level=level, score=round(score), total=total,
                                  percentage=percentage, passed=passed, next_level=next_level,
                                  feedback=feedback, projects=projects)

@app.route("/history")
def history():
    with connect() as con:
        rows = con.execute("SELECT * FROM attempts ORDER BY id DESC").fetchall()
    return render_template_string(HISTORY, rows=rows)

if __name__ == "__main__":
    print("LearnSphere AI demo running at http://127.0.0.1:5000")
    app.run(debug=True)
