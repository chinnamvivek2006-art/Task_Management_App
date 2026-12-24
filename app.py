import os
import sqlite3
import tempfile
from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = 'thiranex_task_manager_acc2_secret'

DB_PATH = os.path.join(tempfile.gettempdir(), 'task_manager_acc2.db')

def init_db():
  conn = sqlite3.connect(DB_PATH)
  c = conn.cursor()
  c.execute("""CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL)""")
  c.execute("""CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    priority TEXT DEFAULT 'Medium',
                    status TEXT DEFAULT 'Pending',
                    FOREIGN KEY (user_id) REFERENCES users (id))""")
  conn.commit()
  conn.close()

init_db()

@app.route('/')
def index():
  if 'user_id' in session:
    return redirect(url_for('dashboard'))
  return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
  if request.method == 'POST':
    username = request.form['username']
    password = generate_password_hash(request.form['password'])
    try:
      conn = sqlite3.connect(DB_PATH)
      c = conn.cursor()
      c.execute(
          'INSERT INTO users (username, password) VALUES (?, ?)',
          (username, password),
      )
      conn.commit()
      conn.close()
      return redirect(url_for('login'))
    except sqlite3.IntegrityError:
      return render_template('register.html', error='Username already exists!')
  return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
  if request.method == 'POST':
    username = request.form['username']
    password = request.form['password']
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    conn.close()
    if user and check_password_hash(user[2], password):
      session['user_id'] = user[0]
      session['username'] = user[1]
      return redirect(url_for('dashboard'))
    return render_template('login.html', error='Invalid username or password!')
  return render_template('login.html')

@app.route('/dashboard')
def dashboard():
  if 'user_id' not in session:
    return redirect(url_for('login'))
  conn = sqlite3.connect(DB_PATH)
  c = conn.cursor()
  c.execute(
      'SELECT * FROM tasks WHERE user_id = ? ORDER BY id DESC',
      (session['user_id'],),
  )
  tasks = c.fetchall()
  conn.close()
  return render_template(
      'dashboard.html', tasks=tasks, username=session['username']
  )

@app.route('/add', methods=['POST'])
def add_task():
  if 'user_id' not in session:
    return redirect(url_for('login'))
  title = request.form['title']
  priority = request.form['priority']
  conn = sqlite3.connect(DB_PATH)
  c = conn.cursor()
  c.execute(
      'INSERT INTO tasks (user_id, title, priority) VALUES (?, ?, ?)',
      (session['user_id'], title, priority),
  )
  conn.commit()
  conn.close()
  return redirect(url_for('dashboard'))

@app.route('/toggle/<int:task_id>')
def toggle_task(task_id):
  if 'user_id' not in session:
    return redirect(url_for('login'))
  conn = sqlite3.connect(DB_PATH)
  c = conn.cursor()
  c.execute(
      'SELECT status FROM tasks WHERE id = ? AND user_id = ?',
      (task_id, session['user_id']),
  )
  task = c.fetchone()
  if task:
    new_status = 'Completed' if task[0] == 'Pending' else 'Pending'
    c.execute('UPDATE tasks SET status = ? WHERE id = ?', (new_status, task_id))
    conn.commit()
  conn.close()
  return redirect(url_for('dashboard'))

@app.route('/delete/<int:task_id>')
def delete_task(task_id):
  if 'user_id' not in session:
    return redirect(url_for('login'))
  conn = sqlite3.connect(DB_PATH)
  c = conn.cursor()
  c.execute(
      'DELETE FROM tasks WHERE id = ? AND user_id = ?',
      (task_id, session['user_id']),
  )
  conn.commit()
  conn.close()
  return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
  session.clear()
  return redirect(url_for('login'))

if __name__ == '__main__':
  app.run(debug=True)
