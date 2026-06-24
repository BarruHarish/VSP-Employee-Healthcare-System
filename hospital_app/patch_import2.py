import re
import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

# 1. Update load_data_file
new_load_data_file = '''def load_data_file(base_filename):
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

content = re.sub(r'def load_data_file\(base_filename\):.*?return None', new_load_data_file, content, flags=re.DOTALL)


# 2. Add total counts logic after Import Successful
total_counts_logic = '''print("Import Successful")
        
        try:
            conn = get_db_connection()
            total_emp = conn.execute('SELECT COUNT(*) FROM employees').fetchone()[0]
            total_doc = conn.execute('SELECT COUNT(*) FROM employees WHERE role="DOCTOR"').fetchone()[0]
            total_dep = conn.execute('SELECT COUNT(*) FROM dependents').fetchone()[0]
            conn.close()
            print("\\n--- SYSTEM STARTUP COUNTS ---")
            print(f"Total Employees: {total_emp}")
            print(f"Total Doctors: {total_doc}")
            print(f"Total Dependents: {total_dep}")
            print("-----------------------------\\n")
        except Exception as e:
            print(f"[ERROR] Could not fetch total counts: {e}")'''

content = content.replace('print("Import Successful")', total_counts_logic)


# 3. Enhance missing column error
content = content.replace(
    'print(f"[ERROR] Missing required column \'{col}\' in employees data.")',
    'print(f"[ERROR] Missing required column \'{col}\' in employees data. Found columns: {df.columns.tolist()}")'
)
content = content.replace(
    'print(f"[ERROR] Missing required column \'{col}\' in dependents data.")',
    'print(f"[ERROR] Missing required column \'{col}\' in dependents data. Found columns: {df.columns.tolist()}")'
)
content = content.replace(
    'print(f"[ERROR] Missing required column \'{col}\' in doctors data.")',
    'print(f"[ERROR] Missing required column \'{col}\' in doctors data. Found columns: {df.columns.tolist()}")'
)


with open(filepath, 'w') as f:
    f.write(content)
print("app.py patched with case-insensitive column mapping and total counts.")
