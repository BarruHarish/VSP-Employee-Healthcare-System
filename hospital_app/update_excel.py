import pandas as pd

# Update employees.xlsx
emp_df = pd.read_excel('data/employees.xlsx', engine='openpyxl')
emp_df['password'] = '123456'
emp_df['role'] = emp_df['employee_id'].apply(lambda x: 'ADMIN' if str(x) == '100001' else 'EMPLOYEE')
emp_df['status'] = 'Active'

# Reorder columns for employees
cols = ['employee_id', 'employee_name', 'password', 'department', 'designation', 'mobile', 'email', 'blood_group', 'role', 'status', 'gender', 'dob']
emp_df = emp_df[[c for c in cols if c in emp_df.columns] + [c for c in emp_df.columns if c not in cols]]
emp_df.to_excel('data/employees.xlsx', index=False, engine='openpyxl')
print("Updated employees.xlsx")

# Update doctors.xlsx
doc_df = pd.read_excel('data/doctors.xlsx', engine='openpyxl')
# Update doctor IDs
doc_df['doctor_id'] = ['DOC' + str(100001 + i) for i in range(len(doc_df))]
doc_df['password'] = '123456'
doc_df['status'] = 'Active'

# Reorder columns for doctors
cols_doc = ['doctor_id', 'doctor_name', 'password', 'department', 'specialization', 'mobile', 'email', 'status']
doc_df = doc_df[[c for c in cols_doc if c in doc_df.columns] + [c for c in doc_df.columns if c not in cols_doc]]
doc_df.to_excel('data/doctors.xlsx', index=False, engine='openpyxl')
print("Updated doctors.xlsx")
