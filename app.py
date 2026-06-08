from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from functools import wraps
import mysql.connector, hashlib, os
from utils.attainment import calculate_co_attainment, calculate_po_attainment, calculate_pso_attainment
from utils.export import export_attainment_excel, export_attainment_pdf

app = Flask(__name__)
app.secret_key = 'vtu_secret_2024'

DB = dict(host='localhost', user='root', password='', database='vtu_attainment')

def get_db():
    return mysql.connector.connect(**DB)

def query(sql, params=(), fetchone=False, commit=False):
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    if commit:
        conn.commit(); result = cur.lastrowid
    elif fetchone:
        result = cur.fetchone()
    else:
        result = cur.fetchall()
    cur.close(); conn.close()
    return result

def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

def login_required(f):
    @wraps(f)
    def dec(*a, **kw):
        if 'faculty_id' not in session: return redirect(url_for('login'))
        return f(*a, **kw)
    return dec

@app.route('/', methods=['GET','POST'])
def login():
    if 'faculty_id' in session: return redirect(url_for('dashboard'))
    if request.method == 'POST':
        fac = query("SELECT * FROM faculty WHERE email=%s AND password=%s",
                    (request.form['email'], hash_pw(request.form['password'])), fetchone=True)
        if fac:
            session.update({'faculty_id':fac['id'],'faculty_name':fac['name'],'role':fac['role']})
            return redirect(url_for('dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear(); return redirect(url_for('login'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        try:
            query("INSERT INTO faculty (name,email,password,department,role) VALUES (%s,%s,%s,%s,%s)",
                  (request.form['name'],request.form['email'],hash_pw(request.form['password']),
                   request.form['department'],request.form.get('role','faculty')), commit=True)
            flash('Registered! Please login.','success'); return redirect(url_for('login'))
        except Exception as e: flash(f'Error: {e}','danger')
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    fid     = session['faculty_id']
    courses = query("SELECT * FROM courses WHERE faculty_id=%s ORDER BY created_at DESC",(fid,))
    stats   = {
        'courses':  len(courses),
        'students': (query("SELECT COUNT(*) c FROM students WHERE course_id IN (SELECT id FROM courses WHERE faculty_id=%s)",(fid,),fetchone=True) or {'c':0})['c'],
        'mapped':   (query("SELECT COUNT(*) c FROM co_po_mapping WHERE course_id IN (SELECT id FROM courses WHERE faculty_id=%s)",(fid,),fetchone=True) or {'c':0})['c'],
    }
    return render_template('dashboard.html', courses=courses, stats=stats)

@app.route('/courses/add', methods=['GET','POST'])
@login_required
def add_course():
    if request.method == 'POST':
        cid = query("INSERT INTO courses (name,code,semester,academic_year,department,faculty_id) VALUES (%s,%s,%s,%s,%s,%s)",
            (request.form['name'],request.form['code'],request.form['semester'],
             request.form['academic_year'],request.form['department'],session['faculty_id']), commit=True)
        flash('Course added!','success'); return redirect(url_for('course_detail', cid=cid))
    return render_template('add_course.html')

@app.route('/course/<int:cid>')
@login_required
def course_detail(cid):
    course = query("SELECT * FROM courses WHERE id=%s AND faculty_id=%s",(cid,session['faculty_id']),fetchone=True)
    if not course: flash('Not found','danger'); return redirect(url_for('dashboard'))
    return render_template('course_detail.html', course=course,
        cos=query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,)),
        students=query("SELECT * FROM students WHERE course_id=%s ORDER BY usn",(cid,)),
        mapping=query("SELECT * FROM co_po_mapping WHERE course_id=%s",(cid,)))

@app.route('/course/<int:cid>/delete', methods=['POST'])
@login_required
def delete_course(cid):
    query("DELETE FROM courses WHERE id=%s AND faculty_id=%s",(cid,session['faculty_id']),commit=True)
    flash('Course deleted.','info'); return redirect(url_for('dashboard'))

@app.route('/course/<int:cid>/co/add', methods=['GET','POST'])
@login_required
def add_co(cid):
    if request.method == 'POST':
        for i in range(1,7):
            desc = request.form.get(f'co{i}','').strip()
            if desc:
                query("INSERT INTO course_outcomes (course_id,co_number,description) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE description=%s",
                      (cid,i,desc,desc),commit=True)
        flash('COs saved!','success'); return redirect(url_for('course_detail',cid=cid))
    cos     = query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,))
    co_dict = {c['co_number']:c['description'] for c in cos}
    return render_template('add_co.html', cid=cid, co_dict=co_dict)

@app.route('/course/<int:cid>/mapping', methods=['GET','POST'])
@login_required
def co_po_mapping(cid):
    cos = query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,))
    POS = ['PO1','PO2','PO3','PO4','PO5','PO6','PO7','PO8','PO9','PO10','PO11','PO12','PSO1','PSO2']
    if request.method == 'POST':
        query("DELETE FROM co_po_mapping WHERE course_id=%s",(cid,),commit=True)
        for co in cos:
            for po in POS:
                val = request.form.get(f"co{co['co_number']}_{po}",'0')
                if val and int(val)>0:
                    query("INSERT INTO co_po_mapping (course_id,co_number,po_pso,level) VALUES (%s,%s,%s,%s)",
                          (cid,co['co_number'],po,int(val)),commit=True)
        flash('Mapping saved!','success'); return redirect(url_for('course_detail',cid=cid))
    mapping  = query("SELECT * FROM co_po_mapping WHERE course_id=%s",(cid,))
    map_dict = {(m['co_number'],m['po_pso']):m['level'] for m in mapping}
    return render_template('co_po_mapping.html', cid=cid, cos=cos, pos=POS, map_dict=map_dict)

@app.route('/course/<int:cid>/students', methods=['GET','POST'])
@login_required
def manage_students(cid):
    if request.method == 'POST':
        usn  = request.form['usn'].strip().upper()
        name = request.form['name'].strip()
        query("INSERT INTO students (course_id,usn,name) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE name=%s",
              (cid,usn,name,name),commit=True)
        flash(f'Student {usn} added!','success')
    return render_template('students.html', cid=cid,
        students=query("SELECT * FROM students WHERE course_id=%s ORDER BY usn",(cid,)))

@app.route('/student/<int:sid>/delete', methods=['POST'])
@login_required
def delete_student(sid):
    s = query("SELECT course_id FROM students WHERE id=%s",(sid,),fetchone=True)
    query("DELETE FROM students WHERE id=%s",(sid,),commit=True)
    return redirect(url_for('manage_students',cid=s['course_id']))

@app.route('/course/<int:cid>/marks', methods=['GET','POST'])
@login_required
def marks_entry(cid):
    cos      = query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,))
    students = query("SELECT * FROM students WHERE course_id=%s ORDER BY usn",(cid,))
    if request.method == 'POST':
        exam_type = request.form['exam_type']
        max_marks = float(request.form['max_marks'])
        for s in students:
            for co in cos:
                key = f"marks_{s['id']}_co{co['co_number']}"
                val = request.form.get(key,'').strip()
                if val != '':
                    query("""INSERT INTO marks (student_id,course_id,co_number,exam_type,marks_obtained,max_marks)
                             VALUES (%s,%s,%s,%s,%s,%s)
                             ON DUPLICATE KEY UPDATE marks_obtained=%s,max_marks=%s""",
                          (s['id'],cid,co['co_number'],exam_type,float(val),max_marks,float(val),max_marks),commit=True)
        flash('Marks saved!','success'); return redirect(url_for('marks_entry',cid=cid))
    all_marks  = query("SELECT * FROM marks WHERE course_id=%s",(cid,))
    marks_dict = {(m['student_id'],m['co_number'],m['exam_type']):m['marks_obtained'] for m in all_marks}
    return render_template('marks_entry.html', cid=cid, cos=cos, students=students,
                           marks_dict=marks_dict, exam_types=['CIE1','CIE2','CIE3','SEE'])

@app.route('/course/<int:cid>/attainment')
@login_required
def attainment_report(cid):
    course   = query("SELECT * FROM courses WHERE id=%s",(cid,),fetchone=True)
    cos      = query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,))
    students = query("SELECT * FROM students WHERE course_id=%s",(cid,))
    marks    = query("SELECT * FROM marks WHERE course_id=%s",(cid,))
    mapping  = query("SELECT * FROM co_po_mapping WHERE course_id=%s",(cid,))
    co_att   = calculate_co_attainment(cos,students,marks)
    po_att   = calculate_po_attainment(co_att,mapping)
    pso_att  = calculate_pso_attainment(co_att,mapping)
    return render_template('attainment_report.html', course=course, cos=cos,
        co_att=co_att, po_att=po_att, pso_att=pso_att, cid=cid)

@app.route('/course/<int:cid>/export/excel')
@login_required
def export_excel(cid):
    course   = query("SELECT * FROM courses WHERE id=%s",(cid,),fetchone=True)
    cos      = query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,))
    students = query("SELECT * FROM students WHERE course_id=%s",(cid,))
    marks    = query("SELECT * FROM marks WHERE course_id=%s",(cid,))
    mapping  = query("SELECT * FROM co_po_mapping WHERE course_id=%s",(cid,))
    co_att   = calculate_co_attainment(cos,students,marks)
    po_att   = calculate_po_attainment(co_att,mapping)
    pso_att  = calculate_pso_attainment(co_att,mapping)
    buf = export_attainment_excel(course,cos,students,marks,co_att,po_att,pso_att)
    return send_file(buf, as_attachment=True,
        download_name=f"{course['code']}_attainment.xlsx",
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@app.route('/course/<int:cid>/export/pdf')
@login_required
def export_pdf(cid):
    course  = query("SELECT * FROM courses WHERE id=%s",(cid,),fetchone=True)
    cos     = query("SELECT * FROM course_outcomes WHERE course_id=%s ORDER BY co_number",(cid,))
    students= query("SELECT * FROM students WHERE course_id=%s",(cid,))
    marks   = query("SELECT * FROM marks WHERE course_id=%s",(cid,))
    mapping = query("SELECT * FROM co_po_mapping WHERE course_id=%s",(cid,))
    co_att  = calculate_co_attainment(cos,students,marks)
    po_att  = calculate_po_attainment(co_att,mapping)
    pso_att = calculate_pso_attainment(co_att,mapping)
    buf = export_attainment_pdf(course,cos,co_att,po_att,pso_att)
    return send_file(buf, as_attachment=True,
        download_name=f"{course['code']}_attainment.pdf",
        mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True)
