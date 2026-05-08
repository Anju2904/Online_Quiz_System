# app.py
# Online Quiz System using Flask + SQLite
# Features:
# User Login
# MCQ Test
# Timer
# Score Calculation
# Admin Question Management

from flask import Flask, render_template_string, request, redirect, session, url_for
import sqlite3

app = Flask(__name__)
app.secret_key = "quiz_secret_key"

# ---------------- DATABASE ---------------- #

def connect_db():
    conn = sqlite3.connect("quiz.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT,
        role TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS questions(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT,
        option1 TEXT,
        option2 TEXT,
        option3 TEXT,
        option4 TEXT,
        answer TEXT
    )
    """)

    conn.commit()

    # Default Admin
    cur.execute("SELECT * FROM users WHERE username='admin'")
    admin = cur.fetchone()

    if not admin:
        cur.execute("INSERT INTO users(username,password,role) VALUES(?,?,?)",
                    ("admin", "admin123", "admin"))

    # Sample Questions
    cur.execute("SELECT * FROM questions")
    q = cur.fetchall()

    if len(q) == 0:
        questions = [
            ("Python is ?", "Programming Language", "Game", "Browser", "OS", "Programming Language"),
            ("HTML stands for ?", "Hyper Text Markup Language", "High Text", "Hyper Tool", "Home Tool", "Hyper Text Markup Language"),
            ("2 + 2 = ?", "3", "4", "5", "6", "4")
        ]

        cur.executemany("""
        INSERT INTO questions(question,option1,option2,option3,option4,answer)
        VALUES(?,?,?,?,?,?)
        """, questions)

    conn.commit()
    conn.close()

create_tables()

# ---------------- LOGIN PAGE ---------------- #

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = connect_db()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=? AND password=?",
                    (username, password))

        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = username
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/admin")
            else:
                return redirect("/quiz")

        return "Invalid Username or Password"

    return render_template_string("""
    <html>
    <head>
        <title>Online Quiz System</title>
        <style>
            body{
                font-family:Arial;
                background:#f0f2f5;
            }
            .box{
                width:350px;
                margin:100px auto;
                background:white;
                padding:30px;
                border-radius:10px;
                box-shadow:0px 0px 10px gray;
            }
            input{
                width:100%;
                padding:10px;
                margin-top:10px;
            }
            button{
                width:100%;
                padding:10px;
                background:blue;
                color:white;
                border:none;
                margin-top:15px;
            }
        </style>
    </head>
    <body>

    <div class="box">
        <h2 align="center">Online Quiz Login</h2>

        <form method="POST">
            <input type="text" name="username" placeholder="Enter Username" required>

            <input type="password" name="password" placeholder="Enter Password" required>

            <button type="submit">Login</button>
        </form>

        <br>
        <p><b>Admin Login:</b> admin / admin123</p>
    </div>

    </body>
    </html>
    """)

# ---------------- QUIZ PAGE ---------------- #

@app.route("/quiz", methods=["GET", "POST"])
def quiz():

    if "user" not in session:
        return redirect("/")

    conn = connect_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM questions")
    questions = cur.fetchall()

    if request.method == "POST":

        score = 0

        for q in questions:
            selected = request.form.get(str(q["id"]))

            if selected == q["answer"]:
                score += 1

        return render_template_string("""
        <html>
        <head>
            <style>
                body{
                    font-family:Arial;
                    text-align:center;
                    margin-top:100px;
                }
            </style>
        </head>
        <body>

            <h1>Quiz Completed</h1>

            <h2>Your Score: {{score}} / {{total}}</h2>

            <a href="/quiz">Try Again</a>

        </body>
        </html>
        """, score=score, total=len(questions))

    return render_template_string("""
    <html>
    <head>
        <title>Quiz</title>

        <style>
            body{
                font-family:Arial;
                margin:30px;
            }

            .question{
                background:#f5f5f5;
                padding:20px;
                margin-bottom:20px;
                border-radius:10px;
            }

            button{
                padding:10px 20px;
                background:green;
                color:white;
                border:none;
            }

            #timer{
                position:fixed;
                top:10px;
                right:20px;
                background:red;
                color:white;
                padding:10px;
                border-radius:10px;
            }
        </style>

        <script>
            let time = 60;

            function startTimer(){

                let timer = document.getElementById("timer");

                let x = setInterval(function(){

                    time--;

                    timer.innerHTML = "Time Left: " + time + " sec";

                    if(time <= 0){
                        clearInterval(x);
                        document.getElementById("quizForm").submit();
                    }

                },1000);
            }

            window.onload = startTimer;
        </script>

    </head>

    <body>

    <div id="timer">Time Left: 60 sec</div>

    <h1>Welcome {{user}}</h1>

    <form method="POST" id="quizForm">

    {% for q in questions %}

    <div class="question">

        <h3>{{loop.index}}. {{q['question']}}</h3>

        <input type="radio" name="{{q['id']}}" value="{{q['option1']}}">
        {{q['option1']}} <br><br>

        <input type="radio" name="{{q['id']}}" value="{{q['option2']}}">
        {{q['option2']}} <br><br>

        <input type="radio" name="{{q['id']}}" value="{{q['option3']}}">
        {{q['option3']}} <br><br>

        <input type="radio" name="{{q['id']}}" value="{{q['option4']}}">
        {{q['option4']}} <br><br>

    </div>

    {% endfor %}

    <button type="submit">Submit Quiz</button>

    </form>

    </body>
    </html>
    """, questions=questions, user=session["user"])

# ---------------- ADMIN PANEL ---------------- #

@app.route("/admin", methods=["GET", "POST"])
def admin():

    if "role" not in session or session["role"] != "admin":
        return redirect("/")

    conn = connect_db()
    cur = conn.cursor()

    if request.method == "POST":

        question = request.form["question"]
        o1 = request.form["o1"]
        o2 = request.form["o2"]
        o3 = request.form["o3"]
        o4 = request.form["o4"]
        answer = request.form["answer"]

        cur.execute("""
        INSERT INTO questions(question,option1,option2,option3,option4,answer)
        VALUES(?,?,?,?,?,?)
        """, (question, o1, o2, o3, o4, answer))

        conn.commit()

    cur.execute("SELECT * FROM questions")
    questions = cur.fetchall()

    return render_template_string("""
    <html>
    <head>
        <style>
            body{
                font-family:Arial;
                margin:40px;
            }

            input{
                width:100%;
                padding:10px;
                margin-top:10px;
            }

            button{
                padding:10px 20px;
                background:blue;
                color:white;
                border:none;
                margin-top:15px;
            }

            table{
                width:100%;
                margin-top:30px;
                border-collapse:collapse;
            }

            th,td{
                border:1px solid gray;
                padding:10px;
            }
        </style>
    </head>

    <body>

    <h1>Admin Panel</h1>

    <form method="POST">

        <input type="text" name="question" placeholder="Question" required>

        <input type="text" name="o1" placeholder="Option 1" required>

        <input type="text" name="o2" placeholder="Option 2" required>

        <input type="text" name="o3" placeholder="Option 3" required>

        <input type="text" name="o4" placeholder="Option 4" required>

        <input type="text" name="answer" placeholder="Correct Answer" required>

        <button type="submit">Add Question</button>

    </form>

    <h2>All Questions</h2>

    <table>
        <tr>
            <th>ID</th>
            <th>Question</th>
            <th>Answer</th>
        </tr>

        {% for q in questions %}

        <tr>
            <td>{{q['id']}}</td>
            <td>{{q['question']}}</td>
            <td>{{q['answer']}}</td>
        </tr>

        {% endfor %}
    </table>

    </body>
    </html>
    """, questions=questions)

# ---------------- LOGOUT ---------------- #

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- RUN ---------------- #

if __name__ == "__main__":
    app.run(debug=True)