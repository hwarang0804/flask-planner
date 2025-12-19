from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime

app = Flask(__name__)

# 1. 날짜별 페이지
@app.route("/", methods=["GET", "POST"])
def day_page():
    selected_date = request.args.get("date") or datetime.now().strftime('%Y-%m-%d')

    if request.method == "POST":
        task_content = request.form.get("task")
        target_date = request.form.get("date") or selected_date
        
        if task_content:
            with sqlite3.connect("todo.db") as conn:
                cursor = conn.cursor()
                # is_done은 기본값 0으로 들어갑니다.
                cursor.execute("INSERT INTO todos (task, dates, is_done) VALUES (?, ?, 0)", (task_content, target_date))
                conn.commit()
        
        return redirect(f"/?date={target_date}")

    with sqlite3.connect("todo.db") as conn:
        cursor = conn.cursor()
        # 해당 날짜의 모든 일정을 가져옵니다 (완료 여부 상관없음)
        cursor.execute("SELECT * FROM todos WHERE dates = ?", (selected_date,))
        tasks = cursor.fetchall()

    return render_template("day_page.html", tasks=tasks, date=selected_date)

# 2. 전체 일정 페이지
@app.route("/entire_page")
def entire_page():
    with sqlite3.connect("todo.db") as conn:
        cursor = conn.cursor()
        # 모든 일정을 날짜순으로 가져옵니다.
        cursor.execute("SELECT * FROM todos ORDER BY dates ASC")
        tasks = cursor.fetchall()
            
    return render_template("entire_page.html", tasks=tasks)

# 3. 완료 상태 토글 (핵심 수정 부분)
@app.route("/complete/<int:todo_id>")
def complete(todo_id):
    # 어디서 왔는지(날짜 혹은 전체페이지) 정보를 가져옵니다.
    return_date = request.args.get("date")
    return_from = request.args.get("from")

    with sqlite3.connect("todo.db") as conn:
        cursor = conn.cursor()
        # is_done 상태만 0 <-> 1 반전시킵니다.
        cursor.execute("UPDATE todos SET is_done = 1 - is_done WHERE id = ?", (todo_id,))
        conn.commit()

    # [리다이렉트 로직]
    if return_from == "entire":
        return redirect("/entire_page")
    if return_date:
        return redirect(f"/?date={return_date}")
    return redirect("/")

# 4. 삭제 (데이터베이스에서 영구 삭제)
@app.route("/delete/<int:todo_id>")
def delete(todo_id):
    return_date = request.args.get("date")
    return_from = request.args.get("from")

    with sqlite3.connect("todo.db") as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        conn.commit()

    if return_from == "entire":
        return redirect("/entire_page")
    elif return_date:
        return redirect(f"/?date={return_date}")
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)