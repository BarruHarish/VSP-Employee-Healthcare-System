import sqlite3
from werkzeug.security import generate_password_hash

def reset_all_passwords():
    conn = sqlite3.connect('d:/Hospital full stack/hospital_app/hospital.db')
    cursor = conn.cursor()
    
    # Get all employees
    employees = cursor.execute('SELECT id, employee_id FROM employees').fetchall()
    
    updated_count = 0
    for emp_id_pk, employee_id in employees:
        # Default password is the employee_id itself
        hashed_pw = generate_password_hash(employee_id)
        cursor.execute('UPDATE employees SET password = ?, first_login = 1 WHERE id = ?', (hashed_pw, emp_id_pk))
        updated_count += 1
        
    conn.commit()
    conn.close()
    print(f"Successfully reset passwords for {updated_count} employees.")
    print("Default password is set to their respective Employee ID (e.g., ID 100001 -> Password 100001).")

if __name__ == '__main__':
    reset_all_passwords()
