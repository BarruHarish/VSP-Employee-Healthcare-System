import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

# Define the new doctor_dashboard logic
new_dash = '''@app.route('/doctor/dashboard')
def doctor_dashboard():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    doctor = conn.execute('SELECT * FROM doctors WHERE id = ?', (session['doctor_ref_id'],)).fetchone()
    if not doctor:
        conn.close()
        return "Doctor profile not found"
        
    today = datetime.now().strftime('%Y-%m-%d')
    
    pending_requests = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND status = 'PENDING' 
        ORDER BY booking_timestamp DESC
    \'\'\', (session['doctor_ref_id'],)).fetchall()
    
    today_appointments = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND appointment_date = ? AND status IN ('APPROVED', 'Waiting', 'Called', 'In Consultation', 'Completed')
        ORDER BY queue_number ASC, booking_timestamp ASC
    \'\'\', (session['doctor_ref_id'], today)).fetchall()
    
    upcoming_appointments = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND appointment_date > ? AND status IN ("APPROVED", "Waiting")
        ORDER BY appointment_date ASC, appointment_time ASC LIMIT 10
    \'\'\', (session['doctor_ref_id'], today)).fetchall()
    
    rejected_today = conn.execute('SELECT COUNT(*) FROM appointments WHERE doctor_id = ? AND status = "REJECTED" AND appointment_date = ?', (session['doctor_ref_id'], today)).fetchone()[0]
    approved_today = sum(1 for a in today_appointments if a['status'] in ('APPROVED', 'Waiting', 'Called', 'In Consultation'))
    completed_today = sum(1 for a in today_appointments if a['status'] == 'Completed')
    
    stats = {
        'pending': len(pending_requests),
        'approved_today': approved_today,
        'rejected_today': rejected_today,
        'completed_today': completed_today,
        'upcoming': len(upcoming_appointments)
    }
    
    conn.close()
    return render_template('doctor_dashboard.html', doctor=doctor, pending_requests=pending_requests, today_appointments=today_appointments, upcoming_appointments=upcoming_appointments, stats=stats)
'''

# Find the start and end of the current doctor_dashboard
start_idx = content.find('@app.route(\'/doctor/dashboard\')')
if start_idx != -1:
    end_idx = content.find('@app.route(\'/api/doctor/approve_appointment\')')
    if end_idx != -1:
        content = content[:start_idx] + new_dash + "\\n" + content[end_idx:]

with open(filepath, 'w') as f:
    f.write(content)
print("Dashboard route updated successfully!")
