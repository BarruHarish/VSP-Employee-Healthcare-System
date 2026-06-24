import pandas as pd
import random
import re

def update_dependent_names():
    file_path = 'data/VSP_Employee_Master_Tables.xlsx'
    
    # Read both sheets
    df_emp = pd.read_excel(file_path, sheet_name='Employees', engine='openpyxl')
    df_dep = pd.read_excel(file_path, sheet_name='Dependents', engine='openpyxl')
    
    # Create an employee name dictionary
    emp_names = {}
    for _, row in df_emp.iterrows():
        emp_names[str(row['Employee_ID']).strip()] = str(row['Employee_Name']).strip()
        
    male_names = ['Rahul', 'Arjun', 'Karthik', 'Manoj', 'Anil', 'Sunil', 'Vijay', 'Prakash']
    female_names = ['Anitha', 'Priya', 'Kavya', 'Niharika', 'Pooja', 'Sneha', 'Divya', 'Swathi']
    elder_male = ['Narayana', 'Srinivas', 'Rama', 'Venkatesh', 'Subba Rao', 'Rao']
    elder_female = ['Lakshmi', 'Savitri', 'Saraswati', 'Parvati', 'Radha', 'Devi']
    surnames = ['Kumar', 'Raju', 'Reddy', 'Sharma', 'Naidu', 'Rao', 'Yadav']
    
    # To ensure uniqueness per run if needed, but random choice from a decent list is usually fine for 100 rows
    
    for idx, row in df_dep.iterrows():
        dep_name = str(row['Dependent_Name']).strip()
        
        # Check if placeholder (e.g. Spouse_100002)
        if '_' in dep_name or any(str(i) in dep_name for i in range(10)):
            emp_id = str(row['Employee_ID']).strip()
            rel = str(row['Relationship']).strip().lower()
            
            # Derive surname from employee if possible
            emp_name = emp_names.get(emp_id, '')
            parts = emp_name.split()
            surname = parts[-1] if len(parts) > 1 else random.choice(surnames)
            
            # Fix Dr. prefix
            if surname.lower() == 'dr.':
                surname = parts[-1] if len(parts) > 1 else random.choice(surnames)
                
            new_name = dep_name
            if 'spouse' in rel or 'wife' in rel or 'husband' in rel:
                new_name = f"{random.choice(female_names)} {surname}" # Assuming mostly male employees, so spouse is female
            elif 'son' in rel:
                new_name = f"{random.choice(male_names)} {surname}"
            elif 'daughter' in rel:
                new_name = f"{random.choice(female_names)} {surname}"
            elif 'father' in rel:
                # Often fathers have different surnames or traditional names
                new_name = f"{random.choice(elder_male)} {random.choice(['Rao', 'Naidu', 'Reddy'])}"
            elif 'mother' in rel:
                new_name = f"{random.choice(elder_female)} {random.choice(['Devi', 'Amma'])}"
            else:
                new_name = f"{random.choice(male_names)} {surname}"
                
            df_dep.at[idx, 'Dependent_Name'] = new_name
            
    # Write back to Excel while preserving other sheets
    with pd.ExcelWriter(file_path, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
        df_dep.to_excel(writer, sheet_name='Dependents', index=False)
        
    print("Successfully replaced placeholder dependent names with realistic Indian names.")

if __name__ == '__main__':
    update_dependent_names()
