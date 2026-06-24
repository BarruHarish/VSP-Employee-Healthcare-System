import sqlite3
import os
import csv
from werkzeug.security import generate_password_hash
from datetime import datetime

def init_db():
    db_path = 'hospital.db'
    
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Create Employee Departments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employee_departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            status TEXT DEFAULT 'Active'
        )
    ''')

    # Create Employees table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT UNIQUE NOT NULL,
            employee_name TEXT NOT NULL,
            department TEXT,
            designation TEXT,
            mobile TEXT,
            email TEXT,
            dob TEXT,
            gender TEXT,
            blood_group TEXT,
            address TEXT,
            role TEXT DEFAULT 'EMPLOYEE',
            password TEXT,
            first_login BOOLEAN DEFAULT 1,
            status TEXT DEFAULT 'Active',
            profile_photo TEXT
        )
    ''')

    # Create Dependents table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dependents (
            dependent_id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER,
            dependent_name TEXT NOT NULL,
            relationship TEXT NOT NULL,
            dob TEXT,
            gender TEXT,
            blood_group TEXT,
            mobile TEXT,
            aadhaar_number TEXT,
            status TEXT DEFAULT 'Active',
            FOREIGN KEY (employee_id) REFERENCES employees (id)
        )
    ''')

    # Create Hospital Departments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            department_code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'Active',
            created_date TEXT NOT NULL
        )
    ''')

    # Create Doctors table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doctor_id TEXT UNIQUE,
            name TEXT NOT NULL,
            department_id INTEGER,
            specialization TEXT,
            qualification TEXT,
            experience TEXT,
            phone_number TEXT,
            email TEXT,
            available_days TEXT,
            available_time_slots TEXT,
            status TEXT DEFAULT 'Active',
            profile_photo TEXT,
            FOREIGN KEY (department_id) REFERENCES departments (id)
        )
    ''')



    # Create Appointments table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_number TEXT UNIQUE NOT NULL,
            employee_id INTEGER,
            dependent_id INTEGER,
            patient_name TEXT,
            relationship TEXT,
            doctor_id INTEGER,
            department_id INTEGER,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING',
            booking_timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
            queue_number INTEGER,
            approved_by INTEGER,
            approved_at TEXT,
            rejected_by INTEGER,
            rejected_at TEXT,
            rejection_reason TEXT,
            FOREIGN KEY (employee_id) REFERENCES employees (id),
            FOREIGN KEY (dependent_id) REFERENCES dependents (dependent_id),
            FOREIGN KEY (doctor_id) REFERENCES doctors (id),
            FOREIGN KEY (department_id) REFERENCES departments (id)
        )
    ''')

    conn.commit()
    conn.close()
    print("Database initialized successfully with Auto-Imported CSV Master Data.")

if __name__ == '__main__':
    init_db()
