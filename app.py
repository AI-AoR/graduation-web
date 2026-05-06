from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = "abc123456"

# 初始化数据库
def init_db():
    conn = sqlite3.connect('student.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT,
                 gender TEXT,
                 age INTEGER,
                 major TEXT,
                 student_id TEXT)''')

    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (username TEXT, password TEXT)''')
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO users VALUES ('admin','123456')")
    conn.commit()
    conn.close()

@app.route('/')
def root():
    return redirect('/login')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        username=request.form['username']
        password=request.form['password']
        conn=sqlite3.connect('student.db')
        c=conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?",(username,password))
        user=c.fetchone()
        conn.close()
        if user:
            session['user']=username
            return redirect('/index')
        else:
            flash("账号或密码错误")
    return render_template('login.html')

@app.route('/index')
def index():
    if 'user' not in session:
        return redirect('/login')
    conn=sqlite3.connect('student.db')
    c=conn.cursor()
    c.execute("SELECT * FROM students ORDER BY student_id ASC")
    students=c.fetchall()
    conn.close()
    return render_template('index.html',students=students)

# ===================== 【导入Excel】核心功能 =====================
@app.route('/import', methods=['POST'])
def import_excel():
    if 'user' not in session:
        return redirect('/login')

    file = request.files['file']
    if not file:
        flash("请选择文件")
        return redirect('/index')

    df = pd.read_excel(file)
    # 自动匹配表头，不区分大小写和别名
    header_map = {
        '学号': ['学号', '学生号', 'student_id', 'id'],
        '姓名': ['姓名', '名字', 'name'],
        '性别': ['性别', 'gender', 'sex'],
        '年龄': ['年龄', 'age'],
        '专业': ['专业', 'major', 'department']
    }

    # 重命名列，统一成系统字段名
    for col in df.columns:
        for key, aliases in header_map.items():
            if col in aliases or col.lower() in [a.lower() for a in aliases]:
                df.rename(columns={col: key}, inplace=True)
                break

    # 检查必填字段是否存在
    required_cols = ['学号', '姓名', '性别', '年龄', '专业']
    if not all(col in df.columns for col in required_cols):
        flash("Excel表头不匹配，请检查表头！")
        return redirect('/index')

    # ✅ 这里补上数据库连接
    conn = sqlite3.connect('student.db')
    c = conn.cursor()

    for _, row in df.iterrows():
        student_id = str(row['学号'])
        name = str(row['姓名'])
        gender = str(row['性别'])
        age = int(row['年龄'])
        major = str(row['专业'])
        
        c.execute('''INSERT INTO students
                    (student_id, name, gender, age, major)
                    VALUES (?,?,?,?,?)''',
                    (student_id, name, gender, age, major))

    conn.commit()
    conn.close()
    flash("导入成功！")
    return redirect('/index')

# 增删改 不变
@app.route('/add',methods=['GET','POST'])
def add():
    if 'user' not in session:return redirect('/login')
    if request.method=='POST':
        name=request.form['name']
        gender=request.form['gender']
        age=request.form['age']
        major=request.form['major']
        student_id=request.form['student_id']
        conn=sqlite3.connect('student.db')
        c=conn.cursor()
        c.execute("INSERT INTO students VALUES (NULL,?,?,?,?,?)",
                  (name,gender,age,major,student_id))
        conn.commit()
        conn.close()
        flash("添加成功")
        return redirect('/index')
    return render_template('add.html')

@app.route('/edit/<int:id>',methods=['GET','POST'])
def edit(id):
    if 'user' not in session:return redirect('/login')
    conn=sqlite3.connect('student.db')
    c=conn.cursor()
    if request.method=='POST':
        name=request.form['name']
        gender=request.form['gender']
        age=request.form['age']
        major=request.form['major']
        student_id=request.form['student_id']
        c.execute("UPDATE students SET name=?,gender=?,age=?,major=?,student_id=? WHERE id=?",
                  (name,gender,age,major,student_id,id))
        conn.commit()
        conn.close()
        flash("修改成功")
        return redirect('/index')
    c.execute("SELECT * FROM students WHERE id=?",(id,))
    student=c.fetchone()
    conn.close()
    return render_template('edit.html',student=student)

@app.route('/delete/<int:id>')
def delete(id):
    if 'user' not in session:return redirect('/login')
    conn=sqlite3.connect('student.db')
    c=conn.cursor()
    c.execute("DELETE FROM students WHERE id=?",(id,))
    conn.commit()
    conn.close()
    flash("删除成功")
    return redirect('/index')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    init_db()
    app.run(debug=True)