import re
import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

# 1. Update load_data_file to fallback to VSP_Employee_Master_Tables.xlsx sheets
new_load_data_file = '''def load_data_file(base_filename):
    import os
    import pandas as pd
    
    xlsx_path = f'data/{base_filename}.xlsx'
    csv_path = f'data/{base_filename}.csv'
    vsp_master = 'data/VSP_Employee_Master_Tables.xlsx'
    
    df = None
    try:
        if os.path.exists(xlsx_path):
            print(f"[IMPORT] Found {xlsx_path}, loading...")
            df = pd.read_excel(xlsx_path, engine='openpyxl')
        elif os.path.exists(csv_path):
            print(f"[IMPORT] Found {csv_path}, loading...")
            df = pd.read_csv(csv_path)
        elif os.path.exists(vsp_master):
            sheet_map = {'employees': 'Employees', 'dependents': 'Dependents', 'doctors': 'Doctors'}
            if base_filename in sheet_map:
                try:
                    df = pd.read_excel(vsp_master, sheet_name=sheet_map[base_filename], engine='openpyxl')
                    print(f"[IMPORT] Found sheet {sheet_map[base_filename]} in {vsp_master}, loading...")
                except Exception as e:
                    print(f"[ERROR] Sheet {sheet_map[base_filename]} not found in {vsp_master}")
        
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
        
    return df'''

content = re.sub(r'def load_data_file\(base_filename\):.*?return df', new_load_data_file, content, flags=re.DOTALL)


# 2. Add route validation log
new_dependents_route = '''@app.route('/employee/dependents')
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
    return render_template('employee_dependents.html', dependents=dependents)'''

content = re.sub(r'@app.route\(\'/employee/dependents\'\).*?return render_template\(\'employee_dependents\.html\', dependents=dependents\)', new_dependents_route, content, flags=re.DOTALL)


# 3. Change "Imported" to "Loaded" in print statements
content = content.replace('print(f"Employees Imported: {inserted}")', 'print(f"Employees Loaded: {inserted + updated}")')
content = content.replace('print(f"Dependents Imported: {inserted}")', 'print(f"Dependents Loaded: {inserted + updated}")')
content = content.replace('print(f"Doctors Imported: {inserted}")', 'print(f"Doctors Loaded: {inserted + updated}")')

# Remove "Updated" print lines to keep it clean as requested by user
content = content.replace('print(f"Employees Updated: {updated}")', '')
content = content.replace('print(f"Dependents Updated: {updated}")', '')
content = content.replace('print(f"Doctors Updated: {updated}")', '')

with open(filepath, 'w') as f:
    f.write(content)
print("app.py patched for data import fixes.")
