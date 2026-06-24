import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

restore_routes = '''def do_sync_doctors(): pass

@app.route('/admin/employees', methods=['GET'])
def admin_employees():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    employees = conn.execute('SELECT * FROM employees ORDER BY id DESC').fetchall()
    employee_departments = conn.execute('SELECT * FROM employee_departments WHERE status="Active" ORDER BY name').fetchall()
    conn.close()
    return render_template('admin_employees.html', employees=employees, employee_departments=employee_departments)

@app.route('/admin/doctors', methods=['GET', 'POST'])
def admin_doctors():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    if request.method == 'POST':
        action = request.form.get('action')
        doc_id = request.form.get('id')
        if action == 'reset_password':
            doc = conn.execute('SELECT doctor_id FROM doctors WHERE id=?', (doc_id,)).fetchone()
            if doc:
                from werkzeug.security import generate_password_hash
                hashed_pw = generate_password_hash(doc['doctor_id'])
                conn.execute('UPDATE doctors SET password=?, first_login=1 WHERE id=?', (hashed_pw, doc_id))
                conn.commit()
                flash('Doctor password reset to default.', 'success')
        return redirect(url_for('admin_doctors'))

    doctors = conn.execute(\'\'\'
        SELECT d.*, dep.name as dept_name 
        FROM doctors d LEFT JOIN departments dep ON d.department_id = dep.id ORDER BY d.id DESC
    \'\'\').fetchall()
    conn.close()
    return render_template('admin_doctors.html', doctors=doctors)

@app.route('/admin/appointments', methods=['GET'])
def admin_appointments():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    appointments = conn.execute(\'\'\'
        SELECT a.*, e.employee_id as emp_code, d.name as doctor_name, dep.name as dept_name
        FROM appointments a JOIN employees e ON a.employee_id = e.id
        JOIN doctors d ON a.doctor_id = d.id JOIN departments dep ON a.department_id = dep.id
    \'\'\').fetchall()
    doctors = conn.execute('SELECT id, name FROM doctors').fetchall()
    departments = conn.execute('SELECT id, name FROM departments').fetchall()
    conn.close()
    return render_template('admin_appointments.html', appointments=appointments, doctors=doctors, departments=departments)

@app.route('/admin/patients', methods=['GET'])
def admin_patients():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    dependents = conn.execute(\'\'\'
        SELECT d.*, e.employee_id as emp_code, e.employee_name as emp_name
        FROM dependents d JOIN employees e ON d.employee_id = e.id ORDER BY d.dependent_id DESC
    \'\'\').fetchall()
    conn.close()
    return render_template('admin_patients.html', dependents=dependents)

@app.route('/admin/employee_departments', methods=['GET'])
def admin_employee_departments():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    departments = conn.execute('SELECT * FROM employee_departments ORDER BY name ASC').fetchall()
    conn.close()
    return render_template('admin_employee_departments.html', departments=departments)

@app.route('/admin/departments', methods=['GET'])
def admin_departments():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    departments = conn.execute('SELECT * FROM departments ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('admin_departments.html', departments=departments)

@app.route('/admin/reports')
def admin_reports():
    if not check_admin(): return redirect(url_for('index'))
    chart_data = {'dept_labels':[], 'dept_data':[], 'doc_labels':[], 'doc_data':[], 'status_labels':[], 'status_data':[]}
    return render_template('admin_reports.html', chart_data=chart_data)
'''

content = content.replace("def do_sync_doctors(): pass", restore_routes)

with open(filepath, 'w') as f:
    f.write(content)

print("Restored admin routes successfully.")
