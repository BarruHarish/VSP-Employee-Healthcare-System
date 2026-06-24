import os

filepath = 'd:/Hospital full stack/hospital_app/templates/doctor_dashboard.html'

with open(filepath, 'r') as f:
    content = f.read()

# Replace Stats
stats_start = content.find('<!-- Stats -->')
stats_end = content.find('<!-- Queue Management -->')

new_stats = '''<!-- Stats -->
<div class="dashboard-stats">
    <div class="stat-card">
        <div class="stat-icon" style="color: #ffc107; background-color: rgba(255, 193, 7, 0.1);"><i class="fas fa-hourglass-half"></i></div>
        <div class="stat-info">
            <h3>{{ stats.pending }}</h3>
            <p>Pending Requests</p>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon" style="color: #007bff; background-color: rgba(0, 123, 255, 0.1);"><i class="fas fa-check-double"></i></div>
        <div class="stat-info">
            <h3>{{ stats.approved_today }}</h3>
            <p>Approved Today</p>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon" style="color: #dc3545; background-color: rgba(220, 53, 69, 0.1);"><i class="fas fa-times-circle"></i></div>
        <div class="stat-info">
            <h3>{{ stats.rejected_today }}</h3>
            <p>Rejected Today</p>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon" style="color: #28a745; background-color: rgba(40, 167, 69, 0.1);"><i class="fas fa-check-circle"></i></div>
        <div class="stat-info">
            <h3>{{ stats.completed_today }}</h3>
            <p>Completed Today</p>
        </div>
    </div>
    <div class="stat-card">
        <div class="stat-icon" style="color: #17a2b8; background-color: rgba(23, 162, 184, 0.1);"><i class="fas fa-calendar-alt"></i></div>
        <div class="stat-info">
            <h3>{{ stats.upcoming }}</h3>
            <p>Upcoming</p>
        </div>
    </div>
</div>

<!-- Appointment Requests (PENDING) -->
<div class="table-container" style="margin-bottom: 30px; border: 2px solid #ffc107;">
    <div class="table-header" style="background-color: #fff8e5; display: flex; justify-content: space-between; align-items: center;">
        <h2 style="margin: 0; font-size: 1.2rem; color: #856404;"><i class="fas fa-inbox"></i> Appointment Requests (Needs Approval)</h2>
    </div>
    <table class="data-table">
        <thead>
            <tr>
                <th>Booking Date</th>
                <th>Patient Name</th>
                <th>Relationship</th>
                <th>Req Date</th>
                <th>Req Time</th>
                <th>Status</th>
                <th>Action</th>
            </tr>
        </thead>
        <tbody>
            {% for req in pending_requests %}
            <tr id="req-row-{{ req.appointment_id }}">
                <td><small>{{ req.booking_timestamp.split(' ')[0] if req.booking_timestamp else 'N/A' }}</small></td>
                <td><strong>{{ req.patient_name }}</strong><br><small>{{ req.appointment_number }}</small></td>
                <td>{{ req.relationship }}</td>
                <td>{{ req.appointment_date }}</td>
                <td>{{ req.appointment_time }}</td>
                <td><span class="badge" style="background-color: #ffc107; color: #000;">{{ req.status }}</span></td>
                <td>
                    <button onclick="approveAppointment({{ req.appointment_id }})" class="btn-primary" style="background-color: #28a745; padding: 5px 10px; font-size: 0.8rem; margin-right: 5px;">Approve</button>
                    <button onclick="showRejectModal({{ req.appointment_id }})" class="btn-primary" style="background-color: #dc3545; padding: 5px 10px; font-size: 0.8rem;">Reject</button>
                </td>
            </tr>
            {% else %}
            <tr>
                <td colspan="7" style="text-align: center;">No pending appointment requests.</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</div>

<!-- Queue Management -->
'''

content = content[:stats_start] + new_stats + content[stats_end + 25:]

# Fix status drops
content = content.replace(
'''<select class="status-select" onchange="updateStatus({{ apt.appointment_id }}, this.value)">
                        <option value="Waiting" {% if apt.status == 'Waiting' %}selected{% endif %}>Waiting</option>
                        <option value="Called" {% if apt.status == 'Called' %}selected{% endif %}>Called</option>
                        <option value="In Consultation" {% if apt.status == 'In Consultation' %}selected{% endif %}>In Consultation</option>
                        <option value="Completed" {% if apt.status == 'Completed' %}selected{% endif %}>Completed</option>
                        <option value="Cancelled" {% if apt.status == 'Cancelled' %}selected{% endif %}>Cancelled</option>
                        <option value="No Show" {% if apt.status == 'No Show' %}selected{% endif %}>No Show</option>
                    </select>''',
'''<select class="status-select" onchange="updateStatus({{ apt.appointment_id }}, this.value)">
                        <option value="APPROVED" {% if apt.status == 'APPROVED' %}selected{% endif %}>APPROVED</option>
                        <option value="Waiting" {% if apt.status == 'Waiting' %}selected{% endif %}>Waiting</option>
                        <option value="Called" {% if apt.status == 'Called' %}selected{% endif %}>Called</option>
                        <option value="In Consultation" {% if apt.status == 'In Consultation' %}selected{% endif %}>In Consultation</option>
                        <option value="Completed" {% if apt.status == 'Completed' %}selected{% endif %}>Completed</option>
                        <option value="Cancelled" {% if apt.status == 'Cancelled' %}selected{% endif %}>Cancelled</option>
                        <option value="No Show" {% if apt.status == 'No Show' %}selected{% endif %}>No Show</option>
                    </select>'''
)

# Inject modal and js
js_injection = '''
<!-- Reject Modal -->
<div id="rejectModal" style="display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0,0,0,0.5); z-index: 9999; justify-content: center; align-items: center;">
    <div style="background: #fff; padding: 20px; border-radius: 8px; width: 400px; max-width: 90%;">
        <h3>Reject Appointment</h3>
        <p>Please select a reason for rejection:</p>
        <select id="rejectReason" style="width: 100%; padding: 8px; margin-bottom: 15px;">
            <option value="Doctor unavailable">Doctor unavailable</option>
            <option value="Invalid request">Invalid request</option>
            <option value="Duplicate booking">Duplicate booking</option>
            <option value="Department mismatch">Department mismatch</option>
            <option value="Other">Other</option>
        </select>
        <input type="hidden" id="rejectAptId">
        <div style="display: flex; justify-content: flex-end; gap: 10px;">
            <button onclick="document.getElementById('rejectModal').style.display='none'" class="btn-primary" style="background-color: #6c757d;">Cancel</button>
            <button onclick="submitReject()" class="btn-primary" style="background-color: #dc3545;">Confirm Reject</button>
        </div>
    </div>
</div>

<script>
function approveAppointment(id) {
    if(!confirm('Approve this appointment?')) return;
    fetch('/api/doctor/approve_appointment', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({appointment_id: id})
    }).then(r => r.json()).then(d => {
        if(d.success) location.reload();
        else alert(d.message);
    });
}

function showRejectModal(id) {
    document.getElementById('rejectAptId').value = id;
    document.getElementById('rejectModal').style.display = 'flex';
}

function submitReject() {
    const id = document.getElementById('rejectAptId').value;
    const reason = document.getElementById('rejectReason').value;
    fetch('/api/doctor/reject_appointment', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({appointment_id: id, reason: reason})
    }).then(r => r.json()).then(d => {
        if(d.success) location.reload();
        else alert(d.message);
    });
}
'''

content = content.replace('<script>', js_injection + '\n<script>')

with open(filepath, 'w') as f:
    f.write(content)
print("doctor_dashboard.html patched successfully.")
