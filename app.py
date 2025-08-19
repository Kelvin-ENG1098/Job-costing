from flask import Flask, render_template, request, redirect, url_for, flash, Response
import sqlite3
import csv
import io

app = Flask(__name__)
app.secret_key = "change-this-secret-key"  # Needed for flash messages

# Create database if not exists
def init_db():
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_name TEXT,
                    client_name TEXT,
                    labor_hours REAL,
                    hourly_rate REAL,
                    materials_cost REAL,
                    other_expenses REAL,
                    total_cost REAL
                )''')
    conn.commit()
    conn.close()

init_db()

@app.template_filter('currency')
def currency(value):
    try:
        number = float(value) if value is not None else 0.0
    except (TypeError, ValueError):
        number = 0.0
    return f"${number:,.2f}"

@app.route('/')
def index():
    return render_template('index.html', title="Home")

@app.route('/add', methods=['GET', 'POST'])
def add_job():
    if request.method == 'POST':
        job_name = request.form['job_name']
        client_name = request.form['client_name']
        labor_hours = float(request.form['labor_hours'])
        hourly_rate = float(request.form['hourly_rate'])
        materials_cost = float(request.form['materials_cost'])
        other_expenses = float(request.form['other_expenses'])

        total_cost = (labor_hours * hourly_rate) + materials_cost + other_expenses

        conn = sqlite3.connect('jobs.db')
        c = conn.cursor()
        c.execute("""INSERT INTO jobs 
                     (job_name, client_name, labor_hours, hourly_rate, materials_cost, other_expenses, total_cost) 
                     VALUES (?, ?, ?, ?, ?, ?, ?)""",
                  (job_name, client_name, labor_hours, hourly_rate, materials_cost, other_expenses, total_cost))
        conn.commit()
        conn.close()
        flash('Job added successfully.', 'success')
        return redirect(url_for('list_jobs'))

    return render_template('add_job.html', title="Add Job")

@app.route('/jobs')
def list_jobs():
    q = request.args.get('q', '').strip()

    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()

    base_sql = "SELECT * FROM jobs"
    stats_sql = "SELECT COUNT(*), COALESCE(SUM(total_cost), 0) FROM jobs"
    params = []
    if q:
        where_clause = " WHERE job_name LIKE ? OR client_name LIKE ?"
        base_sql += where_clause
        stats_sql += where_clause
        like_q = f"%{q}%"
        params = [like_q, like_q]

    base_sql += " ORDER BY id DESC"

    c.execute(base_sql, params)
    jobs = c.fetchall()

    c.execute(stats_sql, params)
    count_total, sum_total = c.fetchone()

    conn.close()

    stats = {"count": count_total, "sum": sum_total}
    return render_template('jobs.html', jobs=jobs, stats=stats, q=q, title="All Jobs")

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_job(id):
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()

    if request.method == 'POST':
        job_name = request.form['job_name']
        client_name = request.form['client_name']
        labor_hours = float(request.form['labor_hours'])
        hourly_rate = float(request.form['hourly_rate'])
        materials_cost = float(request.form['materials_cost'])
        other_expenses = float(request.form['other_expenses'])

        total_cost = (labor_hours * hourly_rate) + materials_cost + other_expenses

        c.execute("""UPDATE jobs 
                     SET job_name=?, client_name=?, labor_hours=?, hourly_rate=?, 
                         materials_cost=?, other_expenses=?, total_cost=? 
                     WHERE id=?""",
                  (job_name, client_name, labor_hours, hourly_rate, materials_cost, other_expenses, total_cost, id))
        conn.commit()
        conn.close()
        flash('Job updated successfully.', 'success')
        return redirect(url_for('list_jobs'))
    else:
        c.execute("SELECT * FROM jobs WHERE id=?", (id,))
        job = c.fetchone()
        conn.close()
        return render_template('edit_job.html', job=job, title="Edit Job")

@app.route('/delete/<int:id>')
def delete_job(id):
    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()
    c.execute("DELETE FROM jobs WHERE id=?", (id,))
    conn.commit()
    conn.close()
    flash('Job deleted.', 'info')
    return redirect(url_for('list_jobs'))

@app.route('/export')
def export_jobs():
    q = request.args.get('q', '').strip()

    conn = sqlite3.connect('jobs.db')
    c = conn.cursor()

    sql = "SELECT id, job_name, client_name, labor_hours, hourly_rate, materials_cost, other_expenses, total_cost FROM jobs"
    params = []
    if q:
        sql += " WHERE job_name LIKE ? OR client_name LIKE ?"
        like_q = f"%{q}%"
        params = [like_q, like_q]
    sql += " ORDER BY id DESC"

    c.execute(sql, params)
    rows = c.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Job Name", "Client Name", "Labor Hours", "Hourly Rate", "Materials Cost", "Other Expenses", "Total Cost"])
    for row in rows:
        writer.writerow(row)

    csv_data = output.getvalue()
    output.close()

    return Response(
        csv_data,
        mimetype='text/csv',
        headers={
            'Content-Disposition': 'attachment; filename=jobs_export.csv'
        }
    )

if __name__ == '__main__':
    app.run(debug=True)
