import re
import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

# 1. Login Logic
content = content.replace('''
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE user_id = ? AND status="Active"', (user_id,)).fetchone()
        conn.close()
        
        if not user:
            print(f"[DEBUG] User ID '{user_id}' not found or inactive.")
            flash('User ID not found or inactive.', 'danger')
        else:
            print(f"[DEBUG] User found. Checking password...")
            if check_password_hash(user['password'], password):
                print(f"[DEBUG] Auth success for '{user_id}'. Role: {user['role']}")
                session['user_id'] = user['id'] # users.id
                session['role'] = user['role']
                session['name'] = user['full_name']
                session['employee_ref_id'] = user['employee_id']
                session['doctor_ref_id'] = user['doctor_id']''', '''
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
                conn.close()''')

# 2. require_password_change
content = content.replace('''
        conn = get_db_connection()
        user = conn.execute('SELECT first_login FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()''', '''
        conn = get_db_connection()
        user = conn.execute('SELECT first_login FROM employees WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()''')

# 3. change_password
content = content.replace('''
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        
        if user and check_password_hash(user['password'], current_password):
            hashed_new = generate_password_hash(new_password)
            conn.execute('UPDATE users SET password = ?, first_login = 0 WHERE id = ?', (hashed_new, session['user_id']))
            conn.commit()''', '''
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM employees WHERE id = ?', (session['user_id'],)).fetchone()
        
        if user and user['password'] and check_password_hash(user['password'], current_password):
            hashed_new = generate_password_hash(new_password)
            conn.execute('UPDATE employees SET password = ?, first_login = 0 WHERE id = ?', (hashed_new, session['user_id']))
            conn.commit()''')


# 4. update_appointment_status
content = content.replace('''
    conn.execute('UPDATE appointments SET status = ? WHERE appointment_id = ? AND doctor_id = ?', (new_status, appointment_id, session['user_id']))
''', '''
    conn.execute('UPDATE appointments SET status = ? WHERE appointment_id = ? AND doctor_id = ?', (new_status, appointment_id, session['doctor_ref_id']))
''')

# 5. do_sync_employees
content = content.replace('''
        try:
            conn.execute('INSERT OR IGNORE INTO employee_departments (name) VALUES (?)', (dept,))
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, blood_group, dob, gender, address, status, profile_photo)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, '')
            \'\'\', (emp_id, name, dept, desig, mobile, email, bg, dob, gender, status))
            emp_db_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            conn.execute(\'\'\'
                INSERT INTO users (user_id, employee_id, full_name, email, phone, department, role, password, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            \'\'\', (emp_id, emp_db_id, name, email, mobile, dept, role, hashed_pw, status))
            imported += 1
        except sqlite3.IntegrityError:
            conn.execute(\'\'\'
                UPDATE employees SET employee_name=?, department=?, designation=?, mobile=?, email=?, blood_group=?, dob=?, gender=?, status=?
                WHERE employee_id=?
            \'\'\', (name, dept, desig, mobile, email, bg, dob, gender, status, emp_id))
            emp_db_id = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id,)).fetchone()[0]
            conn.execute(\'\'\'
                UPDATE users SET role=?, full_name=?, department=?, phone=?, email=?, status=?
                WHERE user_id=?
            \'\'\', (role, name, dept, mobile, email, status, emp_id))
            imported += 1''', '''
        try:
            conn.execute('INSERT OR IGNORE INTO employee_departments (name) VALUES (?)', (dept,))
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, blood_group, dob, gender, address, status, profile_photo, role, password)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, '', ?, ?)
            \'\'\', (emp_id, name, dept, desig, mobile, email, bg, dob, gender, status, role, hashed_pw))
            imported += 1
        except sqlite3.IntegrityError:
            conn.execute(\'\'\'
                UPDATE employees SET employee_name=?, department=?, designation=?, mobile=?, email=?, blood_group=?, dob=?, gender=?, status=?, role=?
                WHERE employee_id=?
            \'\'\', (name, dept, desig, mobile, email, bg, dob, gender, status, role, emp_id))
            imported += 1''')


# 6. do_sync_doctors
content = content.replace('''
        try:
            # Check for employee record
            emp_row = conn.execute('SELECT id FROM employees WHERE employee_id=?', (doc_id,)).fetchone()
            if not emp_row:
                conn.execute(\'\'\'
                    INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status)
                    VALUES (?, ?, ?, 'Doctor', ?, ?, ?)
                \'\'\', (doc_id, name, dept_name, mobile, email, status))
                emp_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            else:
                emp_id = emp_row[0]
                
            conn.execute(\'\'\'
                INSERT INTO doctors (doctor_id, name, department_id, specialization, phone_number, email, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            \'\'\', (doc_id, name, dept_id, spec, mobile, email, status))
            doc_db_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            
            conn.execute(\'\'\'
                INSERT INTO users (user_id, employee_id, doctor_id, full_name, email, phone, department, role, password, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'DOCTOR', ?, ?)
            \'\'\', (doc_id, emp_id, doc_db_id, name, email, mobile, dept_name, hashed_pw, status))
            imported += 1
        except sqlite3.IntegrityError:
            conn.execute(\'\'\'
                UPDATE doctors SET name=?, department_id=?, specialization=?, phone_number=?, email=?, status=?
                WHERE doctor_id=?
            \'\'\', (name, dept_id, spec, mobile, email, status, doc_id))
            imported += 1''', '''
        try:
            emp_row = conn.execute('SELECT id FROM employees WHERE employee_id=?', (doc_id,)).fetchone()
            if not emp_row:
                conn.execute(\'\'\'
                    INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password)
                    VALUES (?, ?, ?, 'Doctor', ?, ?, ?, 'DOCTOR', ?)
                \'\'\', (doc_id, name, dept_name, mobile, email, status, hashed_pw))
            else:
                conn.execute(\'\'\'
                    UPDATE employees SET role='DOCTOR', department=?, designation='Doctor', mobile=?, email=?
                    WHERE employee_id=?
                \'\'\', (dept_name, mobile, email, doc_id))
                
            doc_row = conn.execute('SELECT id FROM doctors WHERE doctor_id=?', (doc_id,)).fetchone()
            if not doc_row:
                conn.execute(\'\'\'
                    INSERT INTO doctors (doctor_id, name, department_id, specialization, phone_number, email, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                \'\'\', (doc_id, name, dept_id, spec, mobile, email, status))
            else:
                conn.execute(\'\'\'
                    UPDATE doctors SET name=?, department_id=?, specialization=?, phone_number=?, email=?, status=?
                    WHERE doctor_id=?
                \'\'\', (name, dept_id, spec, mobile, email, status, doc_id))
            imported += 1
        except Exception as e:
            print(f"Error syncing doctor {doc_id}: {e}")''')

# 7. Seed defaults
content = content.replace('''
        # 1. Admin
        emp_count = conn.execute('SELECT COUNT(*) FROM users WHERE user_id="100001"').fetchone()[0]
        if emp_count == 0:
            hashed_pw = generate_password_hash("100001")
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            \'\'\', ('100001', 'System Administrator', 'Administration', 'Admin', '0000000000', 'admin@hospital.com', 'Active'))
            emp_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            
            conn.execute(\'\'\'
                INSERT INTO users (user_id, employee_id, full_name, email, role, password, status)
                VALUES (?, ?, ?, ?, 'ADMIN', ?, 'Active')
            \'\'\', ('100001', emp_id, 'System Administrator', 'admin@hospital.com', hashed_pw))
            conn.commit()
            
        # 2. Doctor
        doc_count = conn.execute('SELECT COUNT(*) FROM users WHERE user_id="100002"').fetchone()[0]
        if doc_count == 0:
            hashed_pw = generate_password_hash("100002")
            dept = conn.execute('SELECT id FROM departments LIMIT 1').fetchone()
            dept_id = dept['id'] if dept else 1
            if not dept:
                conn.execute('INSERT INTO departments (department_code, name, description, created_date) VALUES (?, ?, ?, ?)', ('D001', 'General', 'Default', datetime.now().strftime('%Y-%m-%d')))
                dept_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status)
                VALUES (?, ?, ?, 'Doctor', ?, ?, ?)
            \'\'\', ('100002', 'Dr. Default', 'General Medicine', '0000000000', 'doctor@hospital.com', 'Active'))
            emp_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                
            conn.execute(\'\'\'
                INSERT INTO doctors (doctor_id, name, department_id, specialization, phone_number, email, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            \'\'\', ('100002', 'Dr. Default', dept_id, 'General Medicine', '0000000000', 'doctor@hospital.com', 'Active'))
            doc_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            
            conn.execute(\'\'\'
                INSERT INTO users (user_id, employee_id, doctor_id, full_name, email, role, password, status)
                VALUES (?, ?, ?, ?, ?, 'DOCTOR', ?, 'Active')
            \'\'\', ('100002', emp_id, doc_id, 'Dr. Default', 'doctor@hospital.com', hashed_pw))
            conn.commit()
            
        # 3. Employee
        emp2_count = conn.execute('SELECT COUNT(*) FROM users WHERE user_id="100003"').fetchone()[0]
        if emp2_count == 0:
            hashed_pw = generate_password_hash("100003")
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            \'\'\', ('100003', 'Default Employee', 'Operations', 'Staff', '0000000000', 'employee@hospital.com', 'Active'))
            emp_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
            
            conn.execute(\'\'\'
                INSERT INTO users (user_id, employee_id, full_name, email, role, password, status)
                VALUES (?, ?, ?, ?, 'EMPLOYEE', ?, 'Active')
            \'\'\', ('100003', emp_id, 'Default Employee', 'employee@hospital.com', hashed_pw))
            conn.commit()''', '''
        # 1. Admin
        emp_count = conn.execute('SELECT COUNT(*) FROM employees WHERE employee_id="100001"').fetchone()[0]
        if emp_count == 0:
            hashed_pw = generate_password_hash("100001")
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'ADMIN', ?)
            \'\'\', ('100001', 'System Administrator', 'Administration', 'Admin', '0000000000', 'admin@hospital.com', 'Active', hashed_pw))
            conn.commit()
            
        # 2. Employee (as 100002 based on user prompt, although old code was 100003)
        emp2_count = conn.execute('SELECT COUNT(*) FROM employees WHERE employee_id="100002"').fetchone()[0]
        if emp2_count == 0:
            hashed_pw = generate_password_hash("100002")
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'EMPLOYEE', ?)
            \'\'\', ('100002', 'Default Employee', 'Operations', 'Staff', '0000000000', 'employee@hospital.com', 'Active', hashed_pw))
            conn.commit()
            
        # 3. Doctor (as 100003 based on user prompt)
        doc_count = conn.execute('SELECT COUNT(*) FROM employees WHERE employee_id="100003"').fetchone()[0]
        if doc_count == 0:
            hashed_pw = generate_password_hash("100003")
            dept = conn.execute('SELECT id FROM departments LIMIT 1').fetchone()
            dept_id = dept['id'] if dept else 1
            if not dept:
                conn.execute('INSERT INTO departments (department_code, name, description, created_date) VALUES (?, ?, ?, ?)', ('D001', 'General', 'Default', datetime.now().strftime('%Y-%m-%d')))
                dept_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                
            conn.execute(\'\'\'
                INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password)
                VALUES (?, ?, ?, 'Doctor', ?, ?, ?, 'DOCTOR', ?)
            \'\'\', ('100003', 'Dr. Default', 'General Medicine', '0000000000', 'doctor@hospital.com', 'Active', hashed_pw))
                
            conn.execute(\'\'\'
                INSERT INTO doctors (doctor_id, name, department_id, specialization, phone_number, email, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            \'\'\', ('100003', 'Dr. Default', dept_id, 'General Medicine', '0000000000', 'doctor@hospital.com', 'Active'))
            conn.commit()''')


with open(filepath, 'w') as f:
    f.write(content)
