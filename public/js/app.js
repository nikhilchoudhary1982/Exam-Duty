// ========================================
//  Exam Invigilation Management System
//  Client-side Application Logic (v2)
// ========================================

// ── Utilities ──

async function api(url, options = {}) {
  const config = {
    headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
    ...options
  };
  if (options.body && typeof options.body === 'object') {
    config.body = JSON.stringify(options.body);
  }
  
  const res = await fetch(url, config);
  const data = await res.json();
  
  if (!res.ok) {
    throw new Error(data.error || 'Something went wrong');
  }
  return data;
}

function showToast(message, type = 'success') {
  const container = document.getElementById('toastContainer');
  const icons = { success: '✓', error: '✕', info: 'ℹ' };
  
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${icons[type] || icons.info}</span>
    <span class="toast-message">${message}</span>
    <button class="toast-close" onclick="this.parentElement.remove()">×</button>
  `;
  container.appendChild(toast);
  
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(60px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// ── Modal Management ──

function openModal(id) {
  document.getElementById(id).classList.add('active');
}

function closeModal(id) {
  document.getElementById(id).classList.remove('active');
}

document.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.remove('active');
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    document.querySelectorAll('.modal-overlay.active').forEach(m => m.classList.remove('active'));
  }
});

// ── Tab Navigation ──

document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
    
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
    
    loadTabData(btn.dataset.tab);
  });
});

function loadTabData(tab) {
  switch (tab) {
    case 'faculty': loadFaculty(); loadFacultySessionDropdown(); break;
    case 'setup': loadRooms(); loadSessions(); break;
    case 'availability': loadAvailability(); loadAvailabilityDropdowns(); break;
  }
}

// ── Logout ──

document.getElementById('logoutBtn').addEventListener('click', async () => {
  try {
    await api('/logout', { method: 'POST' });
    window.location.href = '/login';
  } catch (err) {
    showToast('Logout failed: ' + err.message, 'error');
  }
});

// ── Theme Support ──

const themeToggle = document.getElementById('themeToggle');
const currentTheme = localStorage.getItem('theme') || 'dark';

if (currentTheme === 'light') {
  document.body.classList.add('light-theme');
  themeToggle.textContent = '🌙';
}

themeToggle.addEventListener('click', () => {
  document.body.classList.toggle('light-theme');
  const isLight = document.body.classList.contains('light-theme');
  localStorage.setItem('theme', isLight ? 'light' : 'dark');
  themeToggle.textContent = isLight ? '🌙' : '☀️';
  showToast(`${isLight ? 'Light' : 'Dark'} theme activated`, 'info');
});

// ── In-memory data caches for event delegation ──
let _facultyCache = [];
let _roomsCache = [];

// ═══════════════════════════════════════
//  FACULTY MODULE
// ═══════════════════════════════════════

async function loadFacultySessionDropdown() {
  try {
    const sessions = await api('/api/sessions');
    const select = document.getElementById('facultyShiftSession');
    select.innerHTML = '<option value="">All faculty (no session filter)</option>' +
      sessions.map(s => `<option value="${s.id}">${s.date} — ${s.shift}</option>`).join('');
  } catch (err) {
    // silent — dropdown is optional
  }
}

document.getElementById('facultyShiftSession').addEventListener('change', () => {
  loadFaculty();
});

async function loadFaculty() {
  try {
    const faculty = await api('/api/faculty');
    _facultyCache = faculty;
    document.getElementById('facultyCount').textContent = faculty.length;
    
    const sessionId = document.getElementById('facultyShiftSession').value;
    
    // If a session is selected, fetch assignments and availability for that session
    let assignments = [];
    let unavailability = [];
    if (sessionId) {
      [assignments, unavailability] = await Promise.all([
        api(`/api/assignments?session_id=${sessionId}`),
        api(`/api/availability?session_id=${sessionId}`)
      ]);
    }
    
    const tbody = document.getElementById('facultyTableBody');
    if (faculty.length === 0) {
      tbody.innerHTML = '<tr><td colspan="4"><div class="empty-state"><div class="empty-icon">👤</div><p>No faculty members yet. Add one to get started.</p></div></td></tr>';
      return;
    }
    
      tbody.innerHTML = faculty.map(f => {
      let statusHtml = '<span class="badge badge-empty">—</span>';
      let hasDuty = false;
      
      if (sessionId) {
        const assignment = assignments.find(a => a.faculty_id === f.id);
        const isUnavailable = unavailability.some(u => u.faculty_id === f.id);
        
        if (assignment) {
          hasDuty = true;
          const sessionObj = document.getElementById('facultyShiftSession').options[document.getElementById('facultyShiftSession').selectedIndex].text;
          const shift = sessionObj.split(' — ')[1] || '';
          statusHtml = `<span class="badge badge-assigned">✓ Assigned → ${escapeHtml(assignment.room_number)} (${shift})</span>`;
        } else if (isUnavailable) {
          statusHtml = `<span class="badge" style="background: var(--danger-bg); color: var(--danger);">✕ Unavailable</span>`;
        } else {
          statusHtml = `<span class="badge" style="background: var(--success-bg); color: var(--success);">● Available</span>`;
        }
      } else {
        if (f.duties && f.duties.length > 0) {
          hasDuty = true;
          statusHtml = '<div style="display:flex; flex-wrap:wrap; gap:4px;">' + f.duties.map(d => 
            `<span class="badge" style="background: var(--primary-bg); color: var(--primary);">${d.date} (${d.shift}) → ${escapeHtml(d.room_number)}</span>`
          ).join('') + '</div>';
        } else {
          statusHtml = '<span class="badge badge-empty">— No duties assigned —</span>';
        }
      }
      
      return `
        <tr>
          <td style="font-weight: 600; color: var(--text-primary);">${escapeHtml(f.name)}</td>
          <td><span class="badge badge-${f.role.toLowerCase()}">${f.role}</span></td>
          <td>${statusHtml}</td>
          <td class="actions">
            ${hasDuty ? `<button class="btn btn-primary btn-sm" data-action="send-faculty-email" data-id="${f.id}">✉️ Send Email</button>` : ''}
            <button class="btn btn-secondary btn-sm" data-action="edit-faculty" data-id="${f.id}">✏️ Edit</button>
            <button class="btn btn-danger btn-sm" data-action="delete-faculty" data-id="${f.id}">🗑️</button>
          </td>
        </tr>
      `;
    }).join('');

    // Update Statistics
    updateStats(faculty, assignments, unavailability, sessionId);
  } catch (err) {
    showToast('Failed to load faculty: ' + err.message, 'error');
  }
}

function updateStats(faculty, assignments, unavailability, sessionId) {
  const total = faculty.length;
  document.getElementById('statsTotal').textContent = total;
  
  if (sessionId) {
    const assigned = assignments.length;
    const unavailable = unavailability.length;
    // Available = Total who are NOT assigned and NOT marked unavailable
    const available = total - assigned - unavailable;
    
    document.getElementById('statsAvailable').textContent = available;
    document.getElementById('statsAssigned').textContent = assigned;
  } else {
    // If no session filtered, show unique faculty counts
    const assignedCount = faculty.filter(f => f.duties && f.duties.length > 0).length;
    const availableCount = total - assignedCount;
    document.getElementById('statsAvailable').textContent = availableCount;
    document.getElementById('statsAssigned').textContent = assignedCount;
  }
}

// Event delegation for faculty actions
document.getElementById('facultyTableBody').addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action]');
  if (!btn) return;
  
  const action = btn.dataset.action;
  const id = parseInt(btn.dataset.id);
  const faculty = _facultyCache.find(f => f.id === id);
  if (!faculty) return;
  
  if (action === 'edit-faculty') {
    document.getElementById('facultyModalTitle').textContent = 'Edit Faculty';
    document.getElementById('facultyId').value = faculty.id;
    document.getElementById('facultyName').value = faculty.name;
    document.getElementById('facultyRole').value = faculty.role;
    document.getElementById('facultyEmail').value = faculty.email;
    openModal('facultyModal');
  } else if (action === 'delete-faculty') {
    api(`/api/faculty/${id}`, { method: 'DELETE' })
      .then(() => { showToast(`"${faculty.name}" deleted`); loadFaculty(); })
      .catch(err => showToast(err.message, 'error'));
  } else if (action === 'send-faculty-email') {
    const btnSend = e.target.closest('button');
    btnSend.disabled = true;
    btnSend.textContent = '⏳...';
    api('/api/email/send-faculty', { method: 'POST', body: { faculty_id: id } })
      .then(res => { showToast(res.message); })
      .catch(err => { showToast(err.message, 'error'); })
      .finally(() => { btnSend.disabled = false; btnSend.textContent = '✉️ Send Email'; });
  }
});

document.getElementById('addFacultyBtn').addEventListener('click', () => {
  document.getElementById('facultyModalTitle').textContent = 'Add Faculty';
  document.getElementById('facultyId').value = '';
  document.getElementById('facultyForm').reset();
  openModal('facultyModal');
});

document.getElementById('facultyForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const id = document.getElementById('facultyId').value;
  const data = {
    name: document.getElementById('facultyName').value,
    role: document.getElementById('facultyRole').value,
    email: document.getElementById('facultyEmail').value
  };

  try {
    if (id) {
      await api(`/api/faculty/${id}`, { method: 'PUT', body: data });
      showToast('Faculty updated successfully');
    } else {
      await api('/api/faculty', { method: 'POST', body: data });
      showToast('Faculty added successfully');
    }
    closeModal('facultyModal');
    loadFaculty();
  } catch (err) {
    showToast(err.message, 'error');
  }
});

// ═══════════════════════════════════════
//  ROOMS MODULE
// ═══════════════════════════════════════

async function loadRooms() {
  try {
    const rooms = await api('/api/rooms');
    _roomsCache = rooms;
    document.getElementById('roomCount').textContent = rooms.length;
    
    const tbody = document.getElementById('roomsTableBody');
    if (rooms.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3"><div class="empty-state"><div class="empty-icon">🏛️</div><p>No rooms configured yet.</p></div></td></tr>';
      return;
    }
    
    tbody.innerHTML = rooms.map(r => `
      <tr>
        <td style="font-weight: 600; color: var(--text-primary);">${escapeHtml(r.room_number)}</td>
        <td>${r.capacity} seats</td>
        <td class="actions">
          <button class="btn btn-secondary btn-sm" data-action="edit-room" data-id="${r.id}">✏️ Edit</button>
          <button class="btn btn-danger btn-sm" data-action="delete-room" data-id="${r.id}">🗑️</button>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    showToast('Failed to load rooms: ' + err.message, 'error');
  }
}

// Event delegation for room actions
document.getElementById('roomsTableBody').addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action]');
  if (!btn) return;
  
  const action = btn.dataset.action;
  const id = parseInt(btn.dataset.id);
  const room = _roomsCache.find(r => r.id === id);
  if (!room) return;
  
  if (action === 'edit-room') {
    document.getElementById('roomModalTitle').textContent = 'Edit Room';
    document.getElementById('roomId').value = room.id;
    document.getElementById('roomNumber').value = room.room_number;
    document.getElementById('roomCapacity').value = room.capacity;
    openModal('roomModal');
  } else if (action === 'delete-room') {
    api(`/api/rooms/${id}`, { method: 'DELETE' })
      .then(() => { showToast(`Room "${room.room_number}" deleted`); loadRooms(); })
      .catch(err => showToast(err.message, 'error'));
  }
});

document.getElementById('addRoomBtn').addEventListener('click', () => {
  document.getElementById('roomModalTitle').textContent = 'Add Room';
  document.getElementById('roomId').value = '';
  document.getElementById('roomForm').reset();
  openModal('roomModal');
});

document.getElementById('roomForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const id = document.getElementById('roomId').value;
  const data = {
    room_number: document.getElementById('roomNumber').value,
    capacity: document.getElementById('roomCapacity').value
  };

  try {
    if (id) {
      await api(`/api/rooms/${id}`, { method: 'PUT', body: data });
      showToast('Room updated successfully');
    } else {
      await api('/api/rooms', { method: 'POST', body: data });
      showToast('Room added successfully');
    }
    closeModal('roomModal');
    loadRooms();
  } catch (err) {
    showToast(err.message, 'error');
  }
});

// ═══════════════════════════════════════
//  SESSIONS MODULE
// ═══════════════════════════════════════

async function loadSessions() {
  try {
    const sessions = await api('/api/sessions');
    document.getElementById('sessionCount').textContent = sessions.length;
    
    const tbody = document.getElementById('sessionsTableBody');
    if (sessions.length === 0) {
      tbody.innerHTML = '<tr><td colspan="3"><div class="empty-state"><div class="empty-icon">📅</div><p>No sessions generated yet. Select a date above to create shifts.</p></div></td></tr>';
      return;
    }
    
    tbody.innerHTML = sessions.map(s => `
      <tr>
        <td style="font-weight: 500; color: var(--text-primary);">${s.date}</td>
        <td><span class="badge badge-${s.shift.toLowerCase()}">${s.shift}</span></td>
        <td class="actions">
          <button class="btn btn-danger btn-sm" data-action="delete-session" data-id="${s.id}" data-date="${s.date}" data-shift="${s.shift}">🗑️</button>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    showToast('Failed to load sessions: ' + err.message, 'error');
  }
}

// Event delegation for session actions
document.getElementById('sessionsTableBody').addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action="delete-session"]');
  if (!btn) return;
  
  const id = btn.dataset.id;
  const date = btn.dataset.date;
  const shift = btn.dataset.shift;
  
  api(`/api/sessions/${id}`, { method: 'DELETE' })
    .then(() => { showToast(`Session deleted (${date} - ${shift})`); loadSessions(); })
    .catch(err => showToast(err.message, 'error'));
});

document.getElementById('generateSessionsBtn').addEventListener('click', async () => {
  const date = document.getElementById('sessionDate').value;
  
  // Read selected shifts from checkboxes
  const checkboxes = document.querySelectorAll('input[name="shiftSelection"]:checked');
  const shifts = Array.from(checkboxes).map(cb => cb.value);
  
  if (!date) {
    showToast('Please select a date', 'error');
    return;
  }
  if (shifts.length === 0) {
    showToast('Please select at least one shift', 'error');
    return;
  }
  
  try {
    await api('/api/sessions', { method: 'POST', body: { date, shiftsCount: shifts.length, shifts } });
    showToast(`${shifts.length} shift(s) created for ${date}`);
    document.getElementById('sessionDate').value = '';
    // Uncheck them after success
    document.querySelectorAll('input[name="shiftSelection"]').forEach(cb => cb.checked = false);
    loadSessions();
  } catch (err) {
    showToast(err.message, 'error');
  }
});

// ═══════════════════════════════════════
//  DUTY ASSIGNMENTS MODULE
// ═══════════════════════════════════════

async function loadAvailabilityDropdowns() {
  try {
    const [faculty, sessions, rooms] = await Promise.all([
      api('/api/faculty'),
      api('/api/sessions'),
      api('/api/rooms')
    ]);
    
    document.getElementById('availFaculty').innerHTML = '<option value="">Select Faculty...</option>' +
      faculty.map(f => `<option value="${f.id}">${escapeHtml(f.name)} (${f.role})</option>`).join('');
    
    document.getElementById('availSession').innerHTML = '<option value="">Select Session...</option>' +
      sessions.map(s => `<option value="${s.id}">${s.date} — ${s.shift}</option>`).join('');

    document.getElementById('availRoom').innerHTML = '<option value="">Select Room...</option>' +
      rooms.map(r => `<option value="${r.id}">${escapeHtml(r.room_number)} (Cap: ${r.capacity})</option>`).join('');
  } catch (err) {
    showToast('Failed to load dropdowns: ' + err.message, 'error');
  }
}

async function loadAvailability() {
  try {
    const records = await api('/api/assignments');
    document.getElementById('availabilityCount').textContent = records.length;
    
    const tbody = document.getElementById('availabilityTableBody');
    if (records.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6"><div class="empty-state"><div class="empty-icon">📌</div><p>No duty assignments yet.</p></div></td></tr>';
      return;
    }
    
    tbody.innerHTML = records.map(r => `
      <tr>
        <td style="font-weight: 500; color: var(--text-primary);">${escapeHtml(r.faculty_name)}</td>
        <td><span class="badge badge-${r.faculty_role.toLowerCase()}">${r.faculty_role}</span></td>
        <td>${r.date}</td>
        <td><span class="badge badge-${r.shift.toLowerCase()}">${r.shift}</span></td>
        <td><span class="badge" style="background: var(--secondary-bg); color: var(--text-primary);">🏛️ ${escapeHtml(r.room_number)}</span></td>
        <td class="actions">
          <button class="btn btn-danger btn-sm" data-action="delete-assignment" data-id="${r.id}">🗑️ Remove</button>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    showToast('Failed to load assignments: ' + err.message, 'error');
  }
}

document.getElementById('availabilityTableBody').addEventListener('click', (e) => {
  const btn = e.target.closest('[data-action="delete-assignment"]');
  if (!btn) return;
  
  api(`/api/assignments/${btn.dataset.id}`, { method: 'DELETE' })
    .then(() => { showToast('Assignment removed'); loadAvailability(); })
    .catch(err => showToast(err.message, 'error'));
});

document.getElementById('markUnavailableBtn').addEventListener('click', async () => {
  const faculty_id = document.getElementById('availFaculty').value;
  const session_id = document.getElementById('availSession').value;
  const room_id = document.getElementById('availRoom').value;
  const sendEmail = document.getElementById('assignSendEmailQuick').checked;
  
  if (!faculty_id || !session_id || !room_id) {
    showToast('Please select faculty, session, and room', 'error');
    return;
  }
  
  try {
    const assignment = await api('/api/assignments', { method: 'POST', body: { faculty_id, session_id, room_id } });
    showToast('Duty assigned successfully');
    
    if (sendEmail) {
      api('/api/email/send-one', { method: 'POST', body: { assignment_id: assignment.id } })
        .then(() => showToast('Schedule email sent to faculty'))
        .catch(err => showToast('Failed to send email: ' + err.message, 'error'));
    }

    loadAvailability();
    // Reset selects
    document.getElementById('availFaculty').value = '';
    document.getElementById('availSession').value = '';
    document.getElementById('availRoom').value = '';
  } catch (err) {
    showToast(err.message, 'error');
  }
});

// ═══════════════════════════════════════
//  INITIAL LOAD
// ═══════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
  loadFaculty();
  loadFacultySessionDropdown();
  loadAvailability();
  loadAvailabilityDropdowns();
});
