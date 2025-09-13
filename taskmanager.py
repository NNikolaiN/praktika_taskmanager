from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime
import bcrypt
from flask_session import Session

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'  # Замените на безопасный ключ
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Инициализация базы данных
def init_db():
    with sqlite3.connect('tasks.db') as conn:
        cursor = conn.cursor()
        # Создание таблицы пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
        ''')
        # Создание таблицы задач с привязкой к пользователю
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                status TEXT NOT NULL,
                created_at TIMESTAMP,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        conn.commit()

# Проверка авторизации
def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# Регистрация
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if not username or not password:
            flash('Имя пользователя и пароль обязательны', 'error')
            return redirect(url_for('register'))
        
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        try:
            with sqlite3.connect('tasks.db') as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                             (username, password_hash))
                conn.commit()
            flash('Регистрация успешна! Войдите в систему.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Имя пользователя уже занято', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')

# Вход
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        with sqlite3.connect('tasks.db') as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, password_hash FROM users WHERE username = ?', (username,))
            user = cursor.fetchone()
            if user and bcrypt.checkpw(password.encode('utf-8'), user[1]):
                session['user_id'] = user[0]
                session['username'] = username
                flash('Вход выполнен успешно!', 'success')
                return redirect(url_for('index'))
            else:
                flash('Неверное имя пользователя или пароль', 'error')
                return redirect(url_for('login'))
    
    return render_template('login.html')

# Выход
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash('Вы вышли из системы', 'success')
    return redirect(url_for('login'))

# Главная страница со списком задач
@app.route('/')
@login_required
def index():
    user_id = session['user_id']
    with sqlite3.connect('tasks.db') as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks WHERE user_id = ?', (user_id,))
        tasks = cursor.fetchall()
    return render_template('index.html', tasks=tasks, username=session['username'])

# Добавление новой задачи
@app.route('/add', methods=['POST'])
@login_required
def add_task():
    title = request.form['title']
    description = request.form['description']
    status = request.form['status']
    created_at = datetime.now()
    user_id = session['user_id']

    with sqlite3.connect('tasks.db') as conn:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO tasks (title, description, status, created_at, user_id) VALUES (?, ?, ?, ?, ?)',
                      (title, description, status, created_at, user_id))
        conn.commit()
    return redirect(url_for('index'))

# Обновление задачи
@app.route('/update/<int:id>', methods=['GET', 'POST'])
@login_required
def update_task(id):
    user_id = session['user_id']
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        status = request.form['status']

        with sqlite3.connect('tasks.db') as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE tasks SET title = ?, description = ?, status = ? WHERE id = ? AND user_id = ?',
                         (title, description, status, id, user_id))
            conn.commit()
        return redirect(url_for('index'))

    with sqlite3.connect('tasks.db') as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM tasks WHERE id = ? AND user_id = ?', (id, user_id))
        task = cursor.fetchone()
        if not task:
            flash('Задача не найдена или не принадлежит вам', 'error')
            return redirect(url_for('index'))
    return render_template('update.html', task=task)

# Удаление задачи
@app.route('/delete/<int:id>')
@login_required
def delete_task(id):
    user_id = session['user_id']
    with sqlite3.connect('tasks.db') as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM tasks WHERE id = ? AND user_id = ?', (id, user_id))
        conn.commit()
    return redirect(url_for('index'))

# Завершение задачи
@app.route('/complete/<int:id>')
@login_required
def complete_task(id):
    user_id = session['user_id']
    with sqlite3.connect('tasks.db') as conn:
        cursor = conn.cursor()
        cursor.execute('UPDATE tasks SET status = ? WHERE id = ? AND user_id = ?', ('Завершено', id, user_id))
        conn.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)