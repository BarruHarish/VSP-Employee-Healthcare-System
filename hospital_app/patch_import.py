import re
import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

start_marker = "def do_sync_employees():"
end_marker = "@app.route('/admin/employees'"

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx == -1 or end_idx == -1:
    print("Could not find markers")
    exit(1)

new_logic = '''
def load_data_file(base_filename):
    import os
    import pandas as pd
    
    xlsx_path = f'data/{base_filename}.xlsx'
    csv_path = f'data/{base_filename}.csv'
    
    if os.path.exists(xlsx_path):
        print(f"[IMPORT] Found {xlsx_path}, loading...")
        return pd.read_excel(xlsx_path, engine='openpyxl')
    elif os.path.exists(csv_path):
        print(f"[IMPORT] Found {csv_path}, loading...")
        return pd.read_csv(csv_path)
    return None

def do_sync_employees():
    import os, pandas as pd, sqlite3, re
    from werkzeug.security import generate_password_hash
    
    df = load_data_file('employees')
    if df is None: return
    
    required_cols = ['employee_id', 'employee_name']
    for col in required_cols:
        if col not in df.columns:
            print(f"[ERROR] Missing required column '{col}' in employees data.")
            return

    conn = get_db_connection()
    inserted = 0
    updated = 0
    errors = 0
    
    for _, row in df.iterrows():
        emp_id = re.sub(r'\\D', '', str(row.get('employee_id', '')))
        if not emp_id or pd.isna(row.get('employee_id')): 
            errors += 1
            print(f"[ERROR] Invalid employee_id at row {_}")
            continue
            
        name = str(row.get('employee_name', ''))
        dept = str(row.get('department', ''))
        desig = str(row.get('designation', ''))
        mobile = str(row.get('mobile', ''))
        email = str(row.get('email', ''))
        bg = str(row.get('blood_group', ''))
        gender = str(row.get('gender', ''))
        dob = str(row.get('dob', ''))
        status = str(row.get('status', 'Active'))
        
        # We only set password and role if it's a new insert
        pw_str = str(row.get('password', '123456'))
        hashed_pw = generate_password_hash(pw_str)
        role = str(row.get('role', 'EMPLOYEE')).upper()
        
        try:
            conn.execute('INSERT OR IGNORE INTO employee_departments (name) VALUES (?)', (dept,))
            
            existing = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id,)).fetchone()
            if existing:
                conn.execute(\'\'\'
                    UPDATE employees SET employee_name=?, department=?, designation=?, mobile=?, email=?, blood_group=?, dob=?, gender=?, status=?
                    WHERE employee_id=?
                \'\'\', (name, dept, desig, mobile, email, bg, dob, gender, status, emp_id))
                updated += 1
            else:
                conn.execute(\'\'\'
                    INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, blood_group, dob, gender, address, status, profile_photo, role, password)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, '', ?, ?)
                \'\'\', (emp_id, name, dept, desig, mobile, email, bg, dob, gender, status, role, hashed_pw))
                inserted += 1
        except Exception as e:
            errors += 1
            print(f"[ERROR] Failed to import employee {emp_id}: {e}")
            
    conn.commit()
    conn.close()
    
    print(f"Employees Imported: {inserted}")
    print(f"Employees Updated: {updated}")
    if errors > 0: print(f"Employee Errors: {errors}")

def do_sync_dependents():
    import os, pandas as pd, sqlite3, re
    
    df = load_data_file('dependents')
    if df is None: return
    
    required_cols = ['employee_id', 'dependent_name', 'relationship']
    for col in required_cols:
        if col not in df.columns:
            print(f"[ERROR] Missing required column '{col}' in dependents data.")
            return

    conn = get_db_connection()
    inserted = 0
    updated = 0
    errors = 0
    
    for _, row in df.iterrows():
        emp_id_code = re.sub(r'\\D', '', str(row.get('employee_id', '')))
        if not emp_id_code or pd.isna(row.get('employee_id')):
            errors += 1
            print(f"[ERROR] Invalid employee_id at row {_}")
            continue
            
        emp = conn.execute('SELECT id FROM employees WHERE employee_id=?', (emp_id_code,)).fetchone()
        if not emp: 
            errors += 1
            print(f"[ERROR] Dependent {row.get('dependent_name')} mapped to unknown employee_id {emp_id_code}")
            continue
            
        dep_id_val = str(row.get('dependent_id', '')).strip()
        name = str(row.get('dependent_name', ''))
        rel = str(row.get('relationship', ''))
        bg = str(row.get('blood_group', ''))
        gender = str(row.get('gender', ''))
        dob = str(row.get('dob', ''))
        
        try:
            existing = None
            if dep_id_val and dep_id_val != 'nan':
                existing = conn.execute('SELECT dependent_id FROM dependents WHERE dependent_id=?', (dep_id_val,)).fetchone()
            
            if not existing:
                existing = conn.execute('SELECT dependent_id FROM dependents WHERE employee_id=? AND dependent_name=?', (emp['id'], name)).fetchone()
                
            if existing:
                conn.execute(\'\'\'
                    UPDATE dependents SET relationship=?, blood_group=?, dob=?, gender=?, dependent_name=?, employee_id=?
                    WHERE dependent_id=?
                \'\'\', (rel, bg, dob, gender, name, emp['id'], existing['dependent_id']))
                updated += 1
            else:
                if dep_id_val and dep_id_val != 'nan':
                    conn.execute(\'\'\'
                        INSERT INTO dependents (dependent_id, employee_id, dependent_name, relationship, blood_group, dob, gender, mobile, aadhaar_number)
                        VALUES (?, ?, ?, ?, ?, ?, ?, '', '')
                    \'\'\', (dep_id_val, emp['id'], name, rel, bg, dob, gender))
                else:
                    conn.execute(\'\'\'
                        INSERT INTO dependents (employee_id, dependent_name, relationship, blood_group, dob, gender, mobile, aadhaar_number)
                        VALUES (?, ?, ?, ?, ?, ?, '', '')
                    \'\'\', (emp['id'], name, rel, bg, dob, gender))
                inserted += 1
        except Exception as e:
            errors += 1
            print(f"[ERROR] Failed to import dependent {name}: {e}")
            
    conn.commit()
    conn.close()
    
    print(f"Dependents Imported: {inserted}")
    print(f"Dependents Updated: {updated}")
    if errors > 0: print(f"Dependent Errors: {errors}")

def do_sync_doctors():
    import os, pandas as pd, sqlite3, re
    from werkzeug.security import generate_password_hash
    from datetime import datetime
    
    df = load_data_file('doctors')
    if df is None: return
    
    required_cols = ['doctor_id', 'doctor_name', 'department']
    for col in required_cols:
        if col not in df.columns:
            print(f"[ERROR] Missing required column '{col}' in doctors data.")
            return

    conn = get_db_connection()
    inserted = 0
    updated = 0
    errors = 0
    current_date = datetime.now().strftime('%Y-%m-%d')
    
    # fetch max dept code
    dept_max = conn.execute("SELECT MAX(CAST(SUBSTR(department_code, 2) AS INTEGER)) FROM departments").fetchone()[0]
    dept_counter = (dept_max or 0) + 1
    
    for _, row in df.iterrows():
        doc_id = re.sub(r'\\D', '', str(row.get('doctor_id', '')))
        if not doc_id or pd.isna(row.get('doctor_id')): 
            errors += 1
            continue
            
        name = str(row.get('doctor_name', ''))
        dept_name = str(row.get('department', ''))
        spec = str(row.get('specialization', ''))
        mobile = str(row.get('mobile', ''))
        email = str(row.get('email', ''))
        status = str(row.get('status', 'Active'))
        
        try:
            dept_row = conn.execute('SELECT id FROM departments WHERE name=?', (dept_name,)).fetchone()
            if not dept_row:
                code = f"D{dept_counter:03d}"
                conn.execute('INSERT INTO departments (department_code, name, description, created_date) VALUES (?, ?, ?, ?)',
                               (code, dept_name, 'Auto-generated', current_date))
                dept_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
                dept_counter += 1
            else:
                dept_id = dept_row[0]
                
            pw_str = str(row.get('password', '123456'))
            hashed_pw = generate_password_hash(pw_str)
            
            emp_row = conn.execute('SELECT id FROM employees WHERE employee_id=?', (doc_id,)).fetchone()
            if not emp_row:
                conn.execute(\'\'\'
                    INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password)
                    VALUES (?, ?, ?, 'Doctor', ?, ?, ?, 'DOCTOR', ?)
                \'\'\', (doc_id, name, dept_name, mobile, email, status, hashed_pw))
            else:
                conn.execute(\'\'\'
                    UPDATE employees SET role='DOCTOR', department=?, designation='Doctor', mobile=?, email=?, status=?
                    WHERE employee_id=?
                \'\'\', (dept_name, mobile, email, status, doc_id))
                
            doc_row = conn.execute('SELECT id FROM doctors WHERE doctor_id=?', (doc_id,)).fetchone()
            if not doc_row:
                conn.execute(\'\'\'
                    INSERT INTO doctors (doctor_id, name, department_id, specialization, phone_number, email, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                \'\'\', (doc_id, name, dept_id, spec, mobile, email, status))
                inserted += 1
            else:
                conn.execute(\'\'\'
                    UPDATE doctors SET name=?, department_id=?, specialization=?, phone_number=?, email=?, status=?
                    WHERE doctor_id=?
                \'\'\', (name, dept_id, spec, mobile, email, status, doc_id))
                updated += 1
        except Exception as e:
            errors += 1
            print(f"[ERROR] Error syncing doctor {doc_id}: {e}")
            
    conn.commit()
    conn.close()
    
    print(f"Doctors Imported: {inserted}")
    print(f"Doctors Updated: {updated}")
    if errors > 0: print(f"Doctor Errors: {errors}")

'''

new_content = content[:start_idx] + new_logic + content[end_idx:]

with open(filepath, 'w') as f:
    f.write(new_content)
print("app.py patched successfully.")
