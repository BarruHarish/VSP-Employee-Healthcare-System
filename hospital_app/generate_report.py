import pandas as pd
import sqlite3

def generate_report():
    print("=== Validation Report ===")
    
    # Excel Records Loaded
    emp_df = pd.read_excel('data/employees.xlsx', engine='openpyxl')
    dep_df = pd.read_excel('data/dependents.xlsx', engine='openpyxl')
    doc_df = pd.read_excel('data/doctors.xlsx', engine='openpyxl')
    print("Excel records loaded:")
    print(f"- Employees: {len(emp_df)}")
    print(f"- Dependents: {len(dep_df)}")
    print(f"- Doctors: {len(doc_df)}")

    # DB Records Loaded
    conn = sqlite3.connect('hospital.db')
    emp_db = conn.execute('SELECT COUNT(*) FROM employees').fetchone()[0]
    dep_db = conn.execute('SELECT COUNT(*) FROM dependents').fetchone()[0]
    doc_db = conn.execute('SELECT COUNT(*) FROM doctors').fetchone()[0]
    print("\nDatabase records loaded:")
    print(f"- Employees: {emp_db}")
    print(f"- Dependents: {dep_db}")
    print(f"- Doctors: {doc_db}")

    # Sample Names Loaded
    print("\nSample names loaded (first 3):")
    emps = conn.execute('SELECT employee_name FROM employees LIMIT 3').fetchall()
    print("- Employees: " + ", ".join([e[0] for e in emps]))
    deps = conn.execute('SELECT dependent_name FROM dependents LIMIT 3').fetchall()
    print("- Dependents: " + ", ".join([d[0] for d in deps]))
    docs = conn.execute('SELECT name FROM doctors LIMIT 3').fetchall()
    print("- Doctors: " + ", ".join([d[0] for d in docs]))

    conn.close()

if __name__ == '__main__':
    generate_report()
