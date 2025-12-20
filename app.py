from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime

app = Flask(__name__)

# 1. 날짜별 페이지 (달력 행렬 로직 추가)
@app.route("/", methods=["GET", "POST"])
def day_page():
    selected_date = request.args.get("date") or datetime.now().strftime('%Y-%m-%d')

    if request.method == "POST":
        task_content = request.form.get("task")
        target_date = request.form.get("date") or selected_date
        
        if task_content:
            with sqlite3.connect("todo.db") as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO todos (task, dates, is_done) VALUES (?, ?, 0)", (task_content, target_date))
                conn.commit()
        
        return redirect(f"/?date={target_date}")

    # --- 데이터베이스 연결 및 행렬 통계 추출 ---
    with sqlite3.connect("todo.db") as conn:
        cursor = conn.cursor()
        
        # [A] 현재 선택된 날짜의 상세 일정을 가져옵니다.
        cursor.execute("SELECT * FROM todos WHERE dates = ?", (selected_date,))
        tasks = cursor.fetchall()

        # [B] 달력 행렬 구성을 위한 날짜별 통계를 가져옵니다.
        # dates별로 (전체 개수)와 (완료된 개수)를 그룹화하여 계산합니다.
        cursor.execute("""
            SELECT dates, COUNT(*), SUM(is_done) 
            FROM todos 
            GROUP BY dates
        """)
        stats_raw = cursor.fetchall()

    # --- 행렬 데이터를 FullCalendar 이벤트 형식으로 변환 ---
    calendar_events = []
    for date_str, total, done in stats_raw:
        # SUM(is_done)이 None인 경우 0으로 처리 (일정이 하나도 없을 때를 대비)
        done_count = done if done is not None else 0
        remaining = total - done_count
        
        if total > 0:
            if remaining == 0:
                # 모든 일행(Row)의 is_done이 1인 경우 -> 완료 행렬 원소
                calendar_events.append({
                    'start': date_str,
                    'title': '✅ 완료',
                    'backgroundColor': '#e8f5e9', # 연한 초록색 배경
                    'borderColor': '#28a745',
                    'textColor': '#28a745',
                    'allDay': True
                })
            else:
                # 미완료된 원소가 남아있는 경우 -> 미완료 N개 표시
                calendar_events.append({
                    'start': date_str,
                    'title': f'📝 미완료 {remaining}',
                    'backgroundColor': '#fff3e0', # 연한 주황색 배경
                    'borderColor': '#ff9800',
                    'textColor': '#e65100',
                    'allDay': True
                })

    return render_template("day_page.html", tasks=tasks, date=selected_date, events=calendar_events)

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