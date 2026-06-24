from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os
from datetime import datetime
import uuid
import pandas as pd

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
app.secret_key = "super_secret_key"
Session(app)

UPLOAD_FOLDER = os.path.join('static', 'uploads', 'profiles')
DATA_UPLOAD_FOLDER = os.path.join('static', 'uploads', 'data')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['DATA_UPLOAD_FOLDER'] = DATA_UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DATA_UPLOAD_FOLDER, exist_ok=True)

def get_db_connection():
    conn = sqlite3.connect('hospital.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_id = request.form.get('user_id', '').strip()
        password = request.form.get('password', '').strip()
        
        print(f"[DEBUG] Login Attempt - User ID: '{user_id}'")
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM employees WHERE employee_id = ? AND status="Active"', (user_id,)).fetchone()
        
        if not user:
            conn.close()
            print(f"[DEBUG] User ID '{user_id}' not found or inactive.")
            flash('User ID not found or inactive.', 'danger')
        else:
            print(f"[DEBUG] User found. Checking password...")
            if user['password'] and check_password_hash(user['password'], password):
                print(f"[DEBUG] Auth success for '{user_id}'. Role: {user['role']}")
                session['user_id'] = user['id'] 
                session['role'] = user['role']
                session['name'] = user['employee_name']
                session['employee_ref_id'] = user['id']
                
                if user['role'] == 'DOCTOR':
                    doc = conn.execute('SELECT id FROM doctors WHERE doctor_id = ?', (user['employee_id'],)).fetchone()
                    session['doctor_ref_id'] = doc['id'] if doc else None
                else:
                    session['doctor_ref_id'] = None
                conn.close()
                
                if user['role'] == 'ADMIN':
                    return redirect(url_for('admin_dashboard'))
                elif user['role'] == 'DOCTOR':
                    return redirect(url_for('doctor_dashboard'))
                else:
                    return redirect(url_for('dashboard'))
            else:
                flash('Incorrect password.', 'danger')
                
    return render_template('login.html')

# --- Authentication Interceptor ---
@app.before_request
def require_password_change():
    allowed_routes = ['login', 'logout', 'change_password', 'static']
    if request.endpoint in allowed_routes or not request.endpoint:
        return
        
    if 'user_id' in session:
        conn = get_db_connection()
        user = conn.execute('SELECT first_login FROM employees WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()
        
        if user and user['first_login']:
            flash('You must change your default password before accessing the system.', 'warning')
            return redirect(url_for('change_password'))

# --- Landing & Auth Routes ---

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/change_password', methods=['GET', 'POST'])
def change_password():
    if not session.get('user_id'): return redirect(url_for('login'))
    
    if request.method == 'POST':
        current_password = request.form.get('current_password', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        if new_password != confirm_password:
            flash('New passwords do not match.', 'danger')
            return redirect(url_for('change_password'))
            
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM employees WHERE id = ?', (session['user_id'],)).fetchone()
        
        if user and user['password'] and check_password_hash(user['password'], current_password):
            hashed_new = generate_password_hash(new_password)
            conn.execute('UPDATE employees SET password = ?, first_login = 0 WHERE id = ?', (hashed_new, session['user_id']))
            conn.commit()
            conn.close()
            flash('Password changed successfully!', 'success')
            role = session.get('role')
            if role == 'ADMIN': return redirect(url_for('admin_dashboard'))
            if role == 'DOCTOR': return redirect(url_for('doctor_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            conn.close()
            flash('Incorrect current password.', 'danger')
            
    return render_template('change_password.html')

# --- API Routes ---
@app.route('/api/doctors/<int:department_id>')
def api_get_doctors(department_id):
    conn = get_db_connection()
    doctors = conn.execute('SELECT id, name, specialization FROM doctors WHERE department_id = ? AND status="Active"', (department_id,)).fetchall()
    conn.close()
    docs_list = [{'id': doc['id'], 'name': doc['name'], 'specialization': doc['specialization']} for doc in doctors]
    return jsonify(docs_list)

# --- Employee Routes ---
def check_employee():
    return session.get('user_id') and session.get('role') in ['EMPLOYEE', 'DOCTOR', 'ADMIN']

@app.route('/dashboard')
def dashboard():
    if not check_employee(): return redirect(url_for('index'))
    conn = get_db_connection()
    employee = conn.execute('SELECT * FROM employees WHERE id = ?', (session['employee_ref_id'],)).fetchone()
    dependents = conn.execute('SELECT * FROM dependents WHERE employee_id = ?', (session['employee_ref_id'],)).fetchall()
    appointments = conn.execute('''
        SELECT a.appointment_number, a.patient_name, a.relationship, a.appointment_date, a.appointment_time, a.status, d.name as doctor_name, dep.name as dept_name
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        JOIN departments dep ON a.department_id = dep.id
        WHERE a.employee_id = ?
        ORDER BY a.appointment_date DESC
    ''', (session['employee_ref_id'],)).fetchall()
    conn.close()

    fields_to_check = ['employee_name', 'department', 'designation', 'mobile', 'email', 'dob', 'gender', 'blood_group', 'address', 'profile_photo']
    filled_fields = sum(1 for field in fields_to_check if employee[field] and str(employee[field]).strip() != '')
    completion_percentage = int((filled_fields / len(fields_to_check)) * 100)

    return render_template('employee_dashboard.html', employee=employee, dependents=dependents, appointments=appointments, completion_percentage=completion_percentage)

@app.route('/profile', methods=['GET', 'POST'])
def employee_profile():
    if not check_employee(): return redirect(url_for('index'))
    conn = get_db_connection()
    employee = conn.execute('SELECT * FROM employees WHERE id = ?', (session['employee_ref_id'],)).fetchone()
    if request.method == 'POST':
        mobile = request.form['mobile']
        email = request.form['email']
        address = request.form['address']
        profile_photo = employee['profile_photo']
        if 'profile_photo' in request.files:
            file = request.files['profile_photo']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                unique_filename = f"{session['employee_ref_id']}_{uuid.uuid4().hex}_{filename}"
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                file.save(file_path)
                profile_photo = f"uploads/profiles/{unique_filename}"
        
        conn.execute('UPDATE employees SET mobile=?, email=?, address=?, profile_photo=? WHERE id=?', (mobile, email, address, profile_photo, session['employee_ref_id']))
        conn.commit()
        flash('Profile updated.', 'success')
        conn.close()
        return redirect(url_for('dashboard'))
    conn.close()
    return render_template('employee_profile.html', employee=employee)

@app.route('/employee/dependents')
def employee_dependents():
    if not check_employee(): return redirect(url_for('index'))
    conn = get_db_connection()
    # Read dependents from Master Data
    dependents = conn.execute('SELECT * FROM dependents WHERE employee_id = ? ORDER BY relationship', (session['employee_ref_id'],)).fetchall()
    
    emp = conn.execute('SELECT employee_id FROM employees WHERE id = ?', (session['employee_ref_id'],)).fetchone()
    if emp:
        print(f"[VALIDATION] Employee ID = {emp['employee_id']}")
        print(f"[VALIDATION] Dependents Found = {len(dependents)}")
        
    conn.close()
    return render_template('employee_dependents.html', dependents=dependents)


@app.route('/book', methods=['GET', 'POST'])
def book():
    if not check_employee(): return redirect(url_for('index'))
    conn = get_db_connection()
    
    if request.method == 'POST':
        patient_selection = request.form['patient_selection']
        department_id = request.form['department_id']
        doctor_id = request.form['doctor_id']
        date = request.form['appointment_date']
        time_slot = request.form['appointment_time']
        appointment_number = 'APT' + datetime.now().strftime('%Y%m%d%H%M%S')
        
        if patient_selection == 'self':
            emp = conn.execute('SELECT employee_name FROM employees WHERE id = ?', (session['employee_ref_id'],)).fetchone()
            patient_name = emp['employee_name']
            relationship = '01 - Self'
            dependent_id = None
        else:
            dep = conn.execute('SELECT dependent_name, relationship FROM dependents WHERE dependent_id = ? AND employee_id = ?', (patient_selection, session['employee_ref_id'])).fetchone()
            patient_name = dep['dependent_name']
            relationship = dep['relationship']
            dependent_id = patient_selection
            
        max_q = conn.execute('SELECT MAX(queue_number) FROM appointments WHERE doctor_id = ? AND appointment_date = ?', (doctor_id, date)).fetchone()[0]
        next_q = (max_q or 0) + 1
        
        conn.execute('''
            INSERT INTO appointments (appointment_number, employee_id, dependent_id, patient_name, relationship, doctor_id, department_id, appointment_date, appointment_time, status, queue_number) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (appointment_number, session['employee_ref_id'], dependent_id, patient_name, relationship, doctor_id, department_id, date, time_slot, 'Pending', next_q))
        conn.commit()
        flash('Appointment booked successfully!', 'success')
        conn.close()
        return redirect(url_for('dashboard'))
        
    departments = conn.execute('SELECT * FROM departments WHERE status="Active"').fetchall()
    dependents = conn.execute('SELECT * FROM dependents WHERE employee_id = ? AND status="Active"', (session['employee_ref_id'],)).fetchall()
    conn.close()
    return render_template('employee_book.html', departments=departments, dependents=dependents)

@app.route('/employee/history')
def employee_history():
    if not check_employee(): return redirect(url_for('index'))
    conn = get_db_connection()
    appointments = conn.execute('''
        SELECT a.*, d.name as doctor_name, dep.name as dept_name
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        JOIN departments dep ON a.department_id = dep.id
        WHERE a.employee_id = ?
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
    ''', (session['employee_ref_id'],)).fetchall()
    conn.close()
    return render_template('employee_history.html', appointments=appointments)

# --- Doctor Routes ---
def check_doctor():
    return session.get('user_id') and session.get('role') == 'DOCTOR'

@app.route('/doctor/dashboard')
def doctor_dashboard():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    doctor = conn.execute('SELECT d.*, dep.name as dept_name FROM doctors d LEFT JOIN departments dep ON d.department_id = dep.id WHERE d.id = ?', (session['doctor_ref_id'],)).fetchone()
    today = datetime.now().strftime('%Y-%m-%d')
    
    # Base query for joined details
    base_join = '''
        SELECT a.*, e.employee_name as emp_name, dep.name as dept_name
        FROM appointments a
        LEFT JOIN employees e ON a.employee_id = e.id
        LEFT JOIN departments dep ON a.department_id = dep.id
    '''
    
    # Today's feed (all appointments today except cancelled + any pending from past/future needing action)
    today_appointments = conn.execute(base_join + '''
        WHERE a.doctor_id = ? AND a.appointment_date = ? AND a.status NOT IN ("Cancelled", "No Show")
        ORDER BY a.appointment_time ASC
    ''', (session['doctor_ref_id'], today)).fetchall()
    
    # Explicitly fetch ALL pending requests to ensure they are visible
    pending_requests = conn.execute(base_join + '''
        WHERE a.doctor_id = ? AND a.status = "Pending"
        ORDER BY a.appointment_date ASC, a.appointment_time ASC
    ''', (session['doctor_ref_id'],)).fetchall()
    
    # Combine Today and Pending into a single main feed, removing duplicates
    main_feed_dict = {}
    for a in pending_requests: main_feed_dict[a['appointment_id']] = dict(a)
    for a in today_appointments: main_feed_dict[a['appointment_id']] = dict(a)
    main_feed = sorted(main_feed_dict.values(), key=lambda x: (x['appointment_date'], x['appointment_time']))

    # Upcoming 7 days logic
    upcoming_raw = conn.execute(base_join + '''
        WHERE a.doctor_id = ? AND a.appointment_date > ? AND a.appointment_date <= date(?, '+7 days') AND a.status NOT IN ("Cancelled", "No Show", "Pending")
        ORDER BY a.appointment_date ASC
    ''', (session['doctor_ref_id'], today, today)).fetchall()
    
    from collections import defaultdict
    from datetime import timedelta
    upcoming_grouped = defaultdict(int)
    for a in upcoming_raw:
        upcoming_grouped[a['appointment_date']] += 1
        
    upcoming_summary = []
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    for date_str, count in upcoming_grouped.items():
        if date_str == tomorrow: label = "Tomorrow"
        else: label = datetime.strptime(date_str, '%Y-%m-%d').strftime('%d %b')
        upcoming_summary.append({'date_label': label, 'count': count})
        
    # Full Week Stats for Workload
    week_start = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime('%Y-%m-%d')
    week_end = (datetime.now() + timedelta(days=6-datetime.now().weekday())).strftime('%Y-%m-%d')
    week_total = conn.execute('SELECT COUNT(*) FROM appointments WHERE doctor_id=? AND appointment_date BETWEEN ? AND ?', (session['doctor_ref_id'], week_start, week_end)).fetchone()[0]
    all_completed = conn.execute('SELECT COUNT(*) FROM appointments WHERE doctor_id=? AND status="Completed"', (session['doctor_ref_id'],)).fetchone()[0]

    stats = {
        'today': len(today_appointments),
        'pending': len(pending_requests),
        'approved_today': sum(1 for a in today_appointments if a['status'] == 'Approved'),
        'completed_today': sum(1 for a in today_appointments if a['status'] == 'Completed'),
        'week_total': week_total,
        'all_completed': all_completed,
        'total_upcoming': len(upcoming_raw)
    }
    
    conn.close()
    return render_template('doctor_dashboard.html', doctor=doctor, stats=stats, main_feed=main_feed, upcoming_summary=upcoming_summary)

@app.route('/api/doctor/approve_appointment', methods=['POST'])
def approve_appointment():
    if not check_doctor(): return jsonify({'success': False, 'message': 'Unauthorized'})
    data = request.json
    appointment_id = data.get('appointment_id')
    conn = get_db_connection()
    doc_id = session.get('doctor_ref_id')
    if doc_id:
        conn.execute('UPDATE appointments SET status="Approved", approved_by=?, approved_at=CURRENT_TIMESTAMP WHERE appointment_id=? AND doctor_id=?',
                     (doc_id, appointment_id, doc_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Appointment approved.'})

@app.route('/api/doctor/reject_appointment', methods=['POST'])
def reject_appointment():
    if not check_doctor(): return jsonify({'success': False, 'message': 'Unauthorized'})
    data = request.json
    appointment_id = data.get('appointment_id')
    reason = data.get('reason', 'Doctor unavailable')
    conn = get_db_connection()
    doc_id = session.get('doctor_ref_id')
    if doc_id:
        conn.execute('UPDATE appointments SET status="Rejected", rejected_by=?, rejected_at=CURRENT_TIMESTAMP, rejection_reason=? WHERE appointment_id=? AND doctor_id=?',
                     (doc_id, reason, appointment_id, doc_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Appointment rejected.'})

@app.route('/api/doctor/update_appointment_status', methods=['POST'])
def update_appointment_status():
    if not check_doctor(): return jsonify({'success': False, 'message': 'Unauthorized'}), 401
    
    data = request.json
    appointment_id = data.get('appointment_id')
    new_status = data.get('status')
    
    valid_statuses = ['Waiting', 'Called', 'In Consultation', 'Completed', 'Cancelled', 'No Show']
    if new_status not in valid_statuses:
        return jsonify({'success': False, 'message': 'Invalid status'}), 400
        
    conn = get_db_connection()
    conn.execute('UPDATE appointments SET status = ? WHERE appointment_id = ? AND doctor_id = ?', (new_status, appointment_id, session['doctor_ref_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Status updated successfully'})

@app.route('/doctor/appointments')
def doctor_appointments():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    appointments = conn.execute('SELECT * FROM appointments WHERE doctor_id = ? ORDER BY appointment_date DESC', (session['doctor_ref_id'],)).fetchall()
    conn.close()
    return render_template('doctor_appointments.html', appointments=appointments)

@app.route('/doctor/patients')
def doctor_patients():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    # Get unique patients seen by this doctor
    patients = conn.execute('''
        SELECT DISTINCT patient_name, relationship 
        FROM appointments 
        WHERE doctor_id = ? AND status = "Completed"
    ''', (session['doctor_ref_id'],)).fetchall()
    conn.close()
    return render_template('doctor_patients.html', patients=patients)

@app.route('/doctor/profile')
def doctor_profile():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    doctor = conn.execute('SELECT d.*, dep.name as dept_name FROM doctors d JOIN departments dep ON d.department_id = dep.id WHERE d.id = ?', (session['doctor_ref_id'],)).fetchone()
    conn.close()
    return render_template('doctor_profile.html', doctor=doctor)

# --- Admin Routes ---
def check_admin():
    return session.get('user_id') and session.get('role') == 'ADMIN'

@app.route('/admin')
@app.route('/admin/dashboard')
def admin_dashboard():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    stats = {
        'total_employees': conn.execute('SELECT COUNT(*) FROM employees').fetchone()[0],
        'total_dependents': conn.execute('SELECT COUNT(*) FROM dependents').fetchone()[0],
        'total_doctors': conn.execute('SELECT COUNT(*) FROM doctors').fetchone()[0],
        'total_departments': conn.execute('SELECT COUNT(*) FROM departments').fetchone()[0],
        'today_appointments': conn.execute('SELECT COUNT(*) FROM appointments WHERE appointment_date = ?', (datetime.now().strftime('%Y-%m-%d'),)).fetchone()[0],
        'pending_appointments': conn.execute('SELECT COUNT(*) FROM appointments WHERE status = "Pending"').fetchone()[0],
        'completed_appointments': conn.execute('SELECT COUNT(*) FROM appointments WHERE status = "Completed"').fetchone()[0]
    }
    recent_appointments = conn.execute('''
        SELECT a.appointment_number, a.patient_name, a.relationship, d.name as doctor_name, a.appointment_date, a.appointment_time, a.status
        FROM appointments a JOIN doctors d ON a.doctor_id = d.id ORDER BY a.appointment_id DESC LIMIT 5
    ''').fetchall()
    conn.close()
    return render_template('admin_dashboard.html', stats=stats, recent_appointments=recent_appointments)





def load_data_file(base_filename):
    import os
    import pandas as pd
    
    xlsx_path = f'data/{base_filename}.xlsx'
    csv_path = f'data/{base_filename}.csv'
    
    df = None
    try:
        if os.path.exists(xlsx_path):
            print(f"[IMPORT] Found {xlsx_path}, loading...")
            df = pd.read_excel(xlsx_path, engine='openpyxl')
        elif os.path.exists(csv_path):
            print(f"[IMPORT] Found {csv_path}, loading...")
            df = pd.read_csv(csv_path)
        else:
            # Dynamic fallback to scan any .xlsx file in the data folder
            data_dir = 'data'
            if os.path.exists(data_dir):
                for f in os.listdir(data_dir):
                    if f.endswith('.xlsx') and not f.startswith('~'):
                        vsp_master = os.path.join(data_dir, f)
                        sheet_map = {'employees': 'Employees', 'dependents': 'Dependents', 'doctors': 'Doctors'}
                        if base_filename in sheet_map:
                            try:
                                df = pd.read_excel(vsp_master, sheet_name=sheet_map[base_filename], engine='openpyxl')
                                print(f"[IMPORT] Found sheet {sheet_map[base_filename]} in {vsp_master}, loading...")
                                break # Stop searching once found
                            except Exception as e:
                                pass # Sheet not found in this particular file, keep searching

        if df is not None:
            # Normalize column names
            df.columns = [str(c).strip().lower() for c in df.columns]
            # Map common variations
            if 'phone' in df.columns and 'mobile' not in df.columns:
                df.rename(columns={'phone': 'mobile'}, inplace=True)
            if 'email id' in df.columns and 'email' not in df.columns:
                df.rename(columns={'email id': 'email'}, inplace=True)
    except Exception as e:
        print(f"[ERROR] Failed to load {base_filename}: {e}")
        
    return df

def format_id(val):
    import pandas as pd
    if pd.isna(val) or val == '': return ''
    # If it's a float like 100001.0, convert to int first to drop the .0
    try:
        val = int(float(val))
    except:
        pass
    import re
    return re.sub(r'\D', '', str(val))

def run_master_data_import():
    import os, pandas as pd, sqlite3
    from werkzeug.security import generate_password_hash
    from datetime import datetime
    
    conn = get_db_connection()
    stats = {
        'emp_in': 0, 'emp_up': 0,
        'dep_in': 0, 'dep_up': 0,
        'doc_found': 0, 'adm_found': 0
    }
    
    # 1. EMPLOYEES
    df_emp = load_data_file('employees')
    if df_emp is not None:
        req_cols = ['employee_id', 'employee_name', 'role', 'department', 'mobile', 'password', 'status']
        missing = [c for c in req_cols if c not in df_emp.columns and c != 'mobile'] # mobile might be phone
        if 'mobile' not in df_emp.columns and 'phone' not in df_emp.columns: missing.append('phone/mobile')
        
        if missing:
            print(f"[ERROR] Missing columns in employees data: {missing}")
        else:
            # fetch max dept code
            dept_max = conn.execute("SELECT MAX(CAST(SUBSTR(department_code, 2) AS INTEGER)) FROM departments").fetchone()[0]
            dept_counter = (dept_max or 0) + 1
            current_date = datetime.now().strftime('%Y-%m-%d')
            
            for _, row in df_emp.iterrows():
                emp_id = format_id(row.get('employee_id'))
                if not emp_id: continue
                
                name = str(row.get('employee_name', ''))
                role = str(row.get('role', 'EMPLOYEE')).upper()
                dept = str(row.get('department', ''))
                desig = str(row.get('designation', 'Staff'))
                mobile = str(row.get('mobile', row.get('phone', '')))
                email = str(row.get('email', ''))
                status = str(row.get('status', 'Active'))
                pw_str = str(row.get('password', '123456'))
                
                if role == 'ADMIN': stats['adm_found'] += 1
                if role == 'DOCTOR': stats['doc_found'] += 1
                
                existing = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id,)).fetchone()
                if existing:
                    conn.execute('''
                        UPDATE employees SET employee_name=?, department=?, designation=?, mobile=?, email=?, status=?, role=?
                        WHERE employee_id=?
                    ''', (name, dept, desig, mobile, email, status, role, emp_id))
                    stats['emp_up'] += 1
                else:
                    hashed_pw = generate_password_hash(pw_str)
                    conn.execute('''
                        INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password, first_login)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    ''', (emp_id, name, dept, desig, mobile, email, status, role, hashed_pw))
                    stats['emp_in'] += 1
                
                # If DOCTOR, sync to doctors profile table silently
                if role == 'DOCTOR':
                    dept_row = conn.execute('SELECT id FROM departments WHERE name=?', (dept,)).fetchone()
                    if not dept_row:
                        code = f"D{dept_counter:03d}"
                        conn.execute('INSERT INTO departments (department_code, name, description, created_date) VALUES (?, ?, ?, ?)',
                                       (code, dept, 'Auto-generated', current_date))
                        dept_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                        dept_counter += 1
                    else:
                        dept_id = dept_row[0]
                        
                    doc_row = conn.execute('SELECT id FROM doctors WHERE doctor_id=?', (emp_id,)).fetchone()
                    if not doc_row:
                        conn.execute('INSERT INTO doctors (doctor_id, name, department_id, status) VALUES (?, ?, ?, ?)',
                                     (emp_id, name, dept_id, status))
                    else:
                        conn.execute('UPDATE doctors SET name=?, department_id=?, status=? WHERE doctor_id=?',
                                     (name, dept_id, status, emp_id))

    # 2. DEPENDENTS
    df_dep = load_data_file('dependents')
    if df_dep is not None:
        req_cols = ['employee_id', 'dependent_name', 'relationship']
        missing = [c for c in req_cols if c not in df_dep.columns]
        if missing:
            print(f"[ERROR] Missing columns in dependents data: {missing}")
        else:
            for _, row in df_dep.iterrows():
                emp_id_code = format_id(row.get('employee_id'))
                if not emp_id_code: continue
                
                emp = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id_code,)).fetchone()
                if not emp: 
                    # Invalid employee referenced
                    continue
                    
                dep_id_val = format_id(row.get('dependent_id', ''))
                name = str(row.get('dependent_name', ''))
                rel = str(row.get('relationship', ''))
                
                existing = None
                if dep_id_val:
                    existing = conn.execute('SELECT dependent_id FROM dependents WHERE dependent_id=?', (dep_id_val,)).fetchone()
                if not existing:
                    existing = conn.execute('SELECT dependent_id FROM dependents WHERE employee_id=? AND dependent_name=?', (emp['id'], name)).fetchone()
                    
                if existing:
                    conn.execute('UPDATE dependents SET relationship=?, dependent_name=?, employee_id=? WHERE dependent_id=?', 
                                 (rel, name, emp['id'], existing['dependent_id']))
                    stats['dep_up'] += 1
                else:
                    if dep_id_val:
                        conn.execute('INSERT INTO dependents (dependent_id, employee_id, dependent_name, relationship) VALUES (?, ?, ?, ?)', 
                                     (dep_id_val, emp['id'], name, rel))
                    else:
                        conn.execute('INSERT INTO dependents (employee_id, dependent_name, relationship) VALUES (?, ?, ?)', 
                                     (emp['id'], name, rel))
                    stats['dep_in'] += 1

    conn.commit()
    conn.close()
    
    print("\n================================")
    print("MASTER DATA IMPORT")
    print("================================")
    print(f"Employees Imported: {stats['emp_in']}")
    print(f"Employees Updated: {stats['emp_up']}")
    print("")
    print(f"Dependents Imported: {stats['dep_in']}")
    print(f"Dependents Updated: {stats['dep_up']}")
    print("")
    print(f"Doctors Imported: {stats['doc_found']}")
    print(f"Admins Imported: {stats['adm_found']}")
    print("")
    print("Import Status: SUCCESS")
    print("================================\n")

def do_sync_employees(): pass
def do_sync_dependents(): pass
def do_sync_doctors(): pass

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

    doctors = conn.execute('''
        SELECT d.*, dep.name as dept_name 
        FROM doctors d LEFT JOIN departments dep ON d.department_id = dep.id ORDER BY d.id DESC
    ''').fetchall()
    conn.close()
    return render_template('admin_doctors.html', doctors=doctors)

@app.route('/admin/appointments', methods=['GET'])
def admin_appointments():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    appointments = conn.execute('''
        SELECT a.*, e.employee_id as emp_code, d.name as doctor_name, dep.name as dept_name
        FROM appointments a JOIN employees e ON a.employee_id = e.id
        JOIN doctors d ON a.doctor_id = d.id JOIN departments dep ON a.department_id = dep.id
    ''').fetchall()
    doctors = conn.execute('SELECT id, name FROM doctors').fetchall()
    departments = conn.execute('SELECT id, name FROM departments').fetchall()
    conn.close()
    return render_template('admin_appointments.html', appointments=appointments, doctors=doctors, departments=departments)

@app.route('/admin/patients', methods=['GET'])
def admin_patients():
    if not check_admin(): return redirect(url_for('index'))
    conn = get_db_connection()
    dependents = conn.execute('''
        SELECT d.*, e.employee_id as emp_code, e.employee_name as emp_name
        FROM dependents d JOIN employees e ON d.employee_id = e.id ORDER BY d.dependent_id DESC
    ''').fetchall()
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

@app.route('/admin/import_data', methods=['GET', 'POST'])
def admin_import_data():
    if not check_admin(): return redirect(url_for('index'))
    stats = None
    detected_type = None
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
            
        if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.xls') or file.filename.endswith('.csv')):
            from werkzeug.utils import secure_filename
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['DATA_UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            try:
                import pandas as pd
                if file.filename.endswith('.csv'):
                    df = pd.read_csv(filepath)
                else:
                    df = pd.read_excel(filepath, engine='openpyxl')
                    
                df.columns = [str(c).strip().lower() for c in df.columns]
                
                # Smart Detection Logic
                if 'employee_id' in df.columns and ('employee_name' in df.columns or 'name' in df.columns):
                    import_type = 'employees'
                elif 'doctor_id' in df.columns and 'specialization' in df.columns:
                    import_type = 'doctors'
                elif 'dependent_name' in df.columns and 'relationship' in df.columns:
                    import_type = 'dependents'
                elif 'department_code' in df.columns or 'department_id' in df.columns or ('name' in df.columns and 'description' in df.columns):
                    import_type = 'departments'
                else:
                    flash(f"Could not automatically detect file format. Found columns: {', '.join(df.columns)}. Please verify the headers.", "danger")
                    return redirect(request.url)
                    
                detected_type = import_type
                
                conn = get_db_connection()
                stats = {'total': len(df), 'imported': 0, 'updated': 0, 'skipped': 0, 'failed': 0}
                from werkzeug.security import generate_password_hash
                
                for _, row in df.iterrows():
                    try:
                        if import_type == 'employees':
                            emp_id = format_id(row.get('employee_id'))
                            if not emp_id:
                                stats['skipped'] += 1
                                continue
                            
                            name = str(row.get('employee_name', row.get('name', '')))
                            role = str(row.get('role', 'EMPLOYEE')).upper()
                            dept = str(row.get('department', ''))
                            desig = str(row.get('designation', 'Staff'))
                            mobile = str(row.get('mobile', row.get('phone', '')))
                            email = str(row.get('email', ''))
                            status = str(row.get('status', 'Active'))
                            
                            existing = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id,)).fetchone()
                            if existing:
                                conn.execute('UPDATE employees SET employee_name=?, department=?, designation=?, mobile=?, email=?, status=?, role=? WHERE employee_id=?',
                                             (name, dept, desig, mobile, email, status, role, emp_id))
                                stats['updated'] += 1
                            else:
                                pw_str = str(row.get('password', '123456'))
                                hashed_pw = generate_password_hash(pw_str)
                                conn.execute('INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password, first_login) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)',
                                             (emp_id, name, dept, desig, mobile, email, status, role, hashed_pw))
                                stats['imported'] += 1
                                
                        elif import_type == 'doctors':
                            doc_id = format_id(row.get('doctor_id'))
                            if not doc_id:
                                stats['skipped'] += 1
                                continue
                            
                            name = str(row.get('name', row.get('doctor_name', '')))
                            spec = str(row.get('specialization', ''))
                            phone = str(row.get('phone_number', row.get('phone', '')))
                            email = str(row.get('email', ''))
                            status = str(row.get('status', 'Active'))
                            dept_id = row.get('department_id')
                            if pd.isna(dept_id): dept_id = 1
                            else: dept_id = int(dept_id)
                            
                            existing = conn.execute('SELECT id FROM doctors WHERE doctor_id=?', (doc_id,)).fetchone()
                            if existing:
                                conn.execute('UPDATE doctors SET name=?, specialization=?, phone_number=?, email=?, status=?, department_id=? WHERE doctor_id=?',
                                             (name, spec, phone, email, status, dept_id, doc_id))
                                stats['updated'] += 1
                            else:
                                conn.execute('INSERT INTO doctors (doctor_id, name, specialization, phone_number, email, status, department_id) VALUES (?, ?, ?, ?, ?, ?, ?)',
                                             (doc_id, name, spec, phone, email, status, dept_id))
                                stats['imported'] += 1
                                
                        elif import_type == 'dependents':
                            emp_id_val = format_id(row.get('employee_id'))
                            if not emp_id_val:
                                stats['skipped'] += 1
                                continue
                            emp = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id_val,)).fetchone()
                            if not emp:
                                stats['failed'] += 1
                                continue
                            
                            name = str(row.get('dependent_name', ''))
                            rel = str(row.get('relationship', ''))
                            dep_id_val = format_id(row.get('dependent_id', ''))
                            
                            if dep_id_val:
                                existing = conn.execute('SELECT dependent_id FROM dependents WHERE dependent_id=?', (dep_id_val,)).fetchone()
                            else:
                                existing = conn.execute('SELECT dependent_id FROM dependents WHERE employee_id=? AND dependent_name=?', (emp['id'], name)).fetchone()
                                
                            if existing:
                                conn.execute('UPDATE dependents SET relationship=?, dependent_name=?, employee_id=? WHERE dependent_id=?', 
                                             (rel, name, emp['id'], existing['dependent_id']))
                                stats['updated'] += 1
                            else:
                                if dep_id_val:
                                    conn.execute('INSERT INTO dependents (dependent_id, employee_id, dependent_name, relationship) VALUES (?, ?, ?, ?)', 
                                                 (dep_id_val, emp['id'], name, rel))
                                else:
                                    conn.execute('INSERT INTO dependents (employee_id, dependent_name, relationship) VALUES (?, ?, ?)', 
                                                 (emp['id'], name, rel))
                                stats['imported'] += 1
                                
                        elif import_type == 'departments':
                            dept_code = str(row.get('department_code', row.get('department_id', '')))
                            name = str(row.get('name', row.get('department_name', '')))
                            if not name:
                                stats['skipped'] += 1
                                continue
                            desc = str(row.get('description', ''))
                            status = str(row.get('status', 'Active'))
                            
                            existing = conn.execute('SELECT id FROM departments WHERE name=? OR department_code=?', (name, dept_code)).fetchone()
                            if existing:
                                conn.execute('UPDATE departments SET name=?, description=?, status=? WHERE id=?',
                                             (name, desc, status, existing['id']))
                                stats['updated'] += 1
                            else:
                                current_date = datetime.now().strftime('%Y-%m-%d')
                                conn.execute('INSERT INTO departments (department_code, name, description, status, created_date) VALUES (?, ?, ?, ?, ?)',
                                             (dept_code, name, desc, status, current_date))
                                stats['imported'] += 1
                                
                    except Exception as e:
                        print(f"Error row: {e}")
                        stats['failed'] += 1
                        
                conn.commit()
                conn.close()
                flash(f"Successfully auto-detected as '{import_type.title()}'. Total: {stats['total']} | Imported: {stats['imported']} | Updated: {stats['updated']} | Skipped: {stats['skipped']} | Failed: {stats['failed']}", "success")
            except Exception as e:
                flash(f"Error processing file: {e}", "danger")
        else:
            flash("Invalid file format. Please upload .xlsx, .xls, or .csv", "danger")
            
    return render_template('admin_import.html', stats=stats, detected_type=detected_type)

@app.route('/admin/reports')
def admin_reports():
    if not check_admin(): return redirect(url_for('index'))
    
    conn = get_db_connection()
    # Dept Data
    dept_rows = conn.execute('SELECT dep.name, COUNT(a.appointment_id) FROM appointments a JOIN departments dep ON a.department_id = dep.id GROUP BY dep.id').fetchall()
    dept_labels = [row[0] for row in dept_rows]
    dept_data = [row[1] for row in dept_rows]

    # Doc Data
    doc_rows = conn.execute('SELECT d.name, COUNT(a.appointment_id) FROM appointments a JOIN doctors d ON a.doctor_id = d.id GROUP BY d.id').fetchall()
    doc_labels = [row[0] for row in doc_rows]
    doc_data = [row[1] for row in doc_rows]

    # Status Data
    status_rows = conn.execute('SELECT status, COUNT(appointment_id) FROM appointments GROUP BY status').fetchall()
    status_dict = {row[0]: row[1] for row in status_rows}
    status_labels = ['Pending', 'Approved', 'Completed', 'Rejected']
    status_data = [status_dict.get(s, 0) for s in status_labels]
    
    chart_data = {
        'dept_labels': dept_labels, 'dept_data': dept_data, 
        'doc_labels': doc_labels, 'doc_data': doc_data, 
        'status_labels': status_labels, 'status_data': status_data
    }
    conn.close()
    return render_template('admin_reports.html', chart_data=chart_data)

# --- Auto Startup Data Sync ---
with app.app_context():
    try:
        from database import init_db
        conn = get_db_connection()
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='employees'").fetchall()
        if not tables:
            conn.close()
            init_db()
        else:
            conn.close()
    except Exception as e:
        pass

    try:
        run_master_data_import()
    except Exception as e:
        print(f"Import Error: {e}")
        
if __name__ == '__main__':
    app.run(debug=True)

