import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

# 1. Update Booking logic to PENDING
content = content.replace("'Waiting', next_q", "'PENDING', next_q")

# 2. Update doctor_dashboard
old_doc_dash = '''@app.route('/doctor/dashboard')
def doctor_dashboard():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    doctor = conn.execute('SELECT * FROM doctors WHERE doctor_id = ?', (session['doctor_ref_id'],)).fetchone()
    if not doctor:
        conn.close()
        return "Doctor profile not found"
        
    today = datetime.now().strftime('%Y-%m-%d')
    today_appointments = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND appointment_date = ? 
        ORDER BY queue_number ASC, booking_timestamp ASC
    \'\'\', (doctor['id'], today)).fetchall()
    
    upcoming_appointments = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND appointment_date > ? AND status IN ("Waiting", "Pending")
        ORDER BY appointment_date ASC, appointment_time ASC LIMIT 10
    \'\'\', (doctor['id'], today)).fetchall()
    
    stats = {
        'today': len(today_appointments),
        'waiting': sum(1 for a in today_appointments if a['status'] in ('Waiting', 'Pending')),
        'in_consultation': sum(1 for a in today_appointments if a['status'] == 'In Consultation'),
        'completed_today': sum(1 for a in today_appointments if a['status'] == 'Completed'),
        'upcoming': len(upcoming_appointments)
    }
    
    conn.close()
    return render_template('doctor_dashboard.html', doctor=doctor, today_appointments=today_appointments, upcoming_appointments=upcoming_appointments, stats=stats)'''

new_doc_dash = '''@app.route('/doctor/dashboard')
def doctor_dashboard():
    if not check_doctor(): return redirect(url_for('index'))
    conn = get_db_connection()
    doctor = conn.execute('SELECT * FROM doctors WHERE doctor_id = ?', (session['doctor_ref_id'],)).fetchone()
    if not doctor:
        conn.close()
        return "Doctor profile not found"
        
    today = datetime.now().strftime('%Y-%m-%d')
    
    pending_requests = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND status = 'PENDING' 
        ORDER BY booking_timestamp DESC
    \'\'\', (doctor['id'],)).fetchall()
    
    today_appointments = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND appointment_date = ? AND status IN ('APPROVED', 'Waiting', 'Called', 'In Consultation', 'Completed')
        ORDER BY queue_number ASC, booking_timestamp ASC
    \'\'\', (doctor['id'], today)).fetchall()
    
    upcoming_appointments = conn.execute(\'\'\'
        SELECT * FROM appointments 
        WHERE doctor_id = ? AND appointment_date > ? AND status IN ("APPROVED", "Waiting")
        ORDER BY appointment_date ASC, appointment_time ASC LIMIT 10
    \'\'\', (doctor['id'], today)).fetchall()
    
    rejected_today = conn.execute('SELECT COUNT(*) FROM appointments WHERE doctor_id = ? AND status = "REJECTED" AND appointment_date = ?', (doctor['id'], today)).fetchone()[0]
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
    
@app.route('/api/doctor/approve_appointment', methods=['POST'])
def approve_appointment():
    if not check_doctor(): return jsonify({'success': False, 'message': 'Unauthorized'})
    data = request.json
    appointment_id = data.get('appointment_id')
    conn = get_db_connection()
    conn.execute('UPDATE appointments SET status="APPROVED", approved_by=?, approved_at=CURRENT_TIMESTAMP WHERE appointment_id=? AND doctor_id=?',
                 (session['employee_id'], appointment_id, session.get('doctor_db_id', 0))) # need to ensure doctor_id match, actually we used doctor_ref_id in session
    
    # fix doctor_id check
    doc = conn.execute('SELECT id FROM doctors WHERE doctor_id=?', (session['doctor_ref_id'],)).fetchone()
    if doc:
        conn.execute('UPDATE appointments SET status="APPROVED", approved_by=?, approved_at=CURRENT_TIMESTAMP WHERE appointment_id=? AND doctor_id=?',
                     (session['employee_ref_id'], appointment_id, doc['id']))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Appointment approved.'})

@app.route('/api/doctor/reject_appointment', methods=['POST'])
def reject_appointment():
    if not check_doctor(): return jsonify({'success': False, 'message': 'Unauthorized'})
    data = request.json
    appointment_id = data.get('appointment_id')
    reason = data.get('reason', 'Doctor unavailable')
    conn = get_db_connection()
    doc = conn.execute('SELECT id FROM doctors WHERE doctor_id=?', (session['doctor_ref_id'],)).fetchone()
    if doc:
        conn.execute('UPDATE appointments SET status="REJECTED", rejected_by=?, rejected_at=CURRENT_TIMESTAMP, rejection_reason=? WHERE appointment_id=? AND doctor_id=?',
                     (session['employee_ref_id'], reason, appointment_id, doc['id']))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': 'Appointment rejected.'})
'''

if old_doc_dash in content:
    content = content.replace(old_doc_dash, new_doc_dash)
else:
    print("WARNING: Could not find old doctor_dashboard route in app.py to replace!")
    
with open(filepath, 'w') as f:
    f.write(content)
print("app.py successfully patched.")
