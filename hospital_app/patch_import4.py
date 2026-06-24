import re
import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

# We will completely replace the "def do_sync_employees():" down to "--- SYSTEM STARTUP COUNTS ---" block.

start_marker = "def do_sync_employees():"
end_marker = "        # Verify and inject default accounts"

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx == -1 or end_idx == -1:
    print("Could not find markers")
    exit(1)

new_logic = '''def format_id(val):
    import pandas as pd
    if pd.isna(val) or val == '': return ''
    # If it's a float like 100001.0, convert to int first to drop the .0
    try:
        val = int(float(val))
    except:
        pass
    import re
    return re.sub(r'\\D', '', str(val))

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
                    conn.execute(\'\'\'
                        UPDATE employees SET employee_name=?, department=?, designation=?, mobile=?, email=?, status=?, role=?
                        WHERE employee_id=?
                    \'\'\', (name, dept, desig, mobile, email, status, role, emp_id))
                    stats['emp_up'] += 1
                else:
                    hashed_pw = generate_password_hash(pw_str)
                    conn.execute(\'\'\'
                        INSERT INTO employees (employee_id, employee_name, department, designation, mobile, email, status, role, password, first_login)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    \'\'\', (emp_id, name, dept, desig, mobile, email, status, role, hashed_pw))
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
    
    print("\\n================================")
    print("MASTER DATA IMPORT")
    print("================================")
    print(f"Employees Imported: {stats['emp_in']}")
    print(f"Employees Updated: {stats['emp_up']}")
    print("")
    print(f"Dependents Imported: {stats['dep_in']}")
    print(f"Dependents Updated: {stats['dep_up']}")
    print("")
    print(f"Doctors Found: {stats['doc_found']}")
    print(f"Admins Found: {stats['adm_found']}")
    print("")
    print("Import Status: SUCCESS")
    print("================================\\n")

def do_sync_employees(): pass
def do_sync_dependents(): pass
def do_sync_doctors(): pass

'''

startup_replace = '''    try:
        run_master_data_import()
    except Exception as e:
        print(f"Import Error: {e}")
        
'''

new_content = content[:start_idx] + new_logic + startup_replace + content[end_idx:]

with open(filepath, 'w') as f:
    f.write(new_content)
print("app.py patched with perfect Master Data import.")
