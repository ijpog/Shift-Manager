const API = '/api';
const DAYS_RU = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
const MONTHS_RU = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'];
let currentDate = getMonthStart(new Date());

function getMonthStart(d) {
  return new Date(d.getFullYear(), d.getMonth(), 1);
}

function getMonday(d) {
  const date = new Date(d);
  const day = date.getDay();
  const diff = date.getDate() - day + (day === 0 ? -6 : 1);
  date.setDate(diff);
  return date;
}

function formatDate(d) {
  return d.toISOString().split('T')[0];
}

function formatDateShort(d) {
  return d.getDate().toString();
}

function getDaysInMonth(year, month) {
  return new Date(year, month + 1, 0).getDate();
}

function getFirstDayOfMonth(year, month) {
  const day = new Date(year, month, 1).getDay();
  return day === 0 ? 6 : day - 1;
}

function showAlert(msg, type = 'error') {
  const box = document.getElementById('alertBox');
  box.innerHTML = `<div class="alert alert-${type}">${msg}</div>`;
  setTimeout(() => box.innerHTML = '', 5000);
}

function closeModal(e) {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.style.display = 'none';
  }
}

// ==================== EMPLOYEES ====================

let roleCounter = 0;

function addRoleField(name = '', rate = 0) {
  const container = document.getElementById('rolesContainer');
  const div = document.createElement('div');
  div.className = 'role-field';
  div.style.cssText = 'display:flex;gap:8px;margin-bottom:8px;align-items:center';
  div.innerHTML = `
    <input type="text" placeholder="Название роли" value="${name}" class="role-name-input" style="flex:1">
    <input type="number" placeholder="₽/ч" value="${rate}" class="role-rate-input" style="width:100px" min="0">
    <button type="button" class="btn btn-danger btn-sm" onclick="this.parentElement.remove()">×</button>
  `;
  container.appendChild(div);
  roleCounter++;
}

function openEmployeeModal() {
  if (window._userRole !== 'admin') { showAlert('Доступ запрещён. Только для администратора.'); return; }
  document.getElementById('employeeModalTitle').textContent = 'Новый сотрудник';
  document.getElementById('employeeForm').reset();
  document.getElementById('empId').value = '';
  document.getElementById('empActive').checked = true;
  document.getElementById('rolesContainer').innerHTML = '';
  roleCounter = 0;
  document.getElementById('employeeModal').style.display = 'flex';
}

function editEmployeeById(empId) {
  if (window._userRole !== 'admin') { showAlert('Доступ запрещён. Только для администратора.'); return; }
  console.log('editEmployeeById called with empId:', empId);
  const emp = window._employeesData.find(e => e.id === empId);
  console.log('Found employee:', emp);
  if (emp) {
    editEmployee(emp);
  } else {
    console.error('Employee not found with id:', empId);
    showAlert('Ошибка: сотрудник не найден');
  }
}

function editEmployee(emp) {
  try {
    console.log('editEmployee called with:', emp);
    if (!emp || !emp.id) {
      console.error('editEmployee: emp is undefined or missing id', emp);
      showAlert('Ошибка: данные сотрудника не найдены');
      return;
    }
    document.getElementById('employeeModalTitle').textContent = 'Редактировать';
    document.getElementById('empId').value = emp.id;
    document.getElementById('empName').value = emp.name || '';
    document.getElementById('empPhone').value = emp.phone || '';
    document.getElementById('empSkills').value = (emp.skills || '');
    document.getElementById('empActive').checked = emp.active !== false;
    document.getElementById('rolesContainer').innerHTML = '';
    roleCounter = 0;
    
    const roles = emp.roles || [];
    if (roles.length > 0) {
      roles.forEach(r => addRoleField(r.role_name || '', r.rate || 0));
    } else {
      addRoleField();
    }
    
    document.getElementById('employeeModal').style.display = 'flex';
  } catch (err) {
    console.error('editEmployee error:', err);
    showAlert('Ошибка при открытии редактора: ' + err.message);
  }
}

function closeEmployeeModal() {
  document.getElementById('employeeModal').style.display = 'none';
}

async function saveEmployee(e) {
  e.preventDefault();
  const id = document.getElementById('empId').value;
  
  // Collect roles
  const roles = [];
  document.querySelectorAll('.role-field').forEach(field => {
    const name = field.querySelector('.role-name-input').value.trim();
    const rate = parseFloat(field.querySelector('.role-rate-input').value) || 0;
    if (name) {
      roles.push({ name, rate });
    }
  });

  const data = {
    name: document.getElementById('empName').value,
    phone: document.getElementById('empPhone').value,
    skills: document.getElementById('empSkills').value,
    active: document.getElementById('empActive').checked,
    roles: roles
  };

  const url = id ? `${API}/employees/${id}` : `${API}/employees`;
  const method = id ? 'PUT' : 'POST';

  try {
    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (res.ok) {
      closeEmployeeModal();
      location.reload();
    } else {
      const err = await res.json();
      showAlert(err.error || 'Ошибка');
    }
  } catch {
    showAlert('Не удалось подключиться к серверу');
  }
}

async function deleteEmployee(id) {
  if (window._userRole !== 'admin') { showAlert('Доступ запрещён. Только для администратора.'); return; }
  if (!confirm('Удалить сотрудника?')) return;
  await fetch(`${API}/employees/${id}`, { method: 'DELETE' });
  location.reload();
}

// ==================== SCHEDULE ====================

let draggedShiftId = null;

function renderSchedule(shifts) {
  const grid = document.getElementById('scheduleGrid');
  const label = document.getElementById('weekLabel');

  const dates = [];
  for (let i = 0; i < 7; i++) {
    const d = new Date(currentWeekStart);
    d.setDate(d.getDate() + i);
    dates.push(d);
  }

  const todayStr = formatDate(new Date());
  label.textContent = `${formatDateShort(dates[0])} — ${formatDateShort(dates[6])} ${dates[6].toLocaleString('ru', { month: 'long' })}`;

  let html = DAYS_RU.map(d => `<div class="schedule-header">${d}</div>`).join('');

  dates.forEach((date, i) => {
    const dateStr = formatDate(date);
    const isToday = dateStr === todayStr;
    const dayShifts = shifts.filter(s => s.date === dateStr);

    html += `<div class="schedule-cell ${isToday ? 'today' : ''}" 
              onclick="openShiftModal('${dateStr}')"
              ondragover="event.preventDefault(); this.classList.add('drag-over')"
              ondragleave="this.classList.remove('drag-over')"
              ondrop="handleDrop(event, '${dateStr}'); this.classList.remove('drag-over')">`;
    html += `<div class="day-number">${formatDateShort(date)}</div>`;

    dayShifts.forEach(s => {
      const name = s.employee_name || '???';
      const role = s.role_name ? ` (${s.role_name})` : '';
      const start = s.start_time ? s.start_time.substring(0, 5) : '--:--';
      const end = s.end_time ? s.end_time.substring(0, 5) : '--:--';
      const hours = s.hours || 0;
      const status = s.status || 'scheduled';
      html += `<div class="shift-chip ${status}" 
                draggable="true"
                ondragstart="handleDragStart(event, ${s.id})"
                ondragend="handleDragEnd(event)"
                oncontextmenu="event.preventDefault(); openEditShiftModal(${JSON.stringify(s).replace(/"/g, '&quot;')})"
                title="ЛКМ — удалить, ПКМ — редактировать, перетащить — сменить день">
        <strong>${name}${role}</strong><br>${start} — ${end} (${hours}ч)
      </div>`;
    });

    if (dayShifts.length === 0) {
      html += `<div style="color:#ccc;font-size:0.8rem;text-align:center;margin-top:20px">+ Добавить</div>`;
    }

    html += '</div>';
  });

  grid.innerHTML = html;
}

function handleDragStart(e, shiftId) {
  draggedShiftId = shiftId;
  e.dataTransfer.effectAllowed = 'move';
  e.dataTransfer.setData('text/plain', shiftId);
  e.target.classList.add('dragging');
}

function handleDragEnd(e) {
  e.target.classList.remove('dragging');
  draggedShiftId = null;
  document.querySelectorAll('.schedule-cell').forEach(cell => {
    cell.classList.remove('drag-over');
    cell.style.background = '';
  });
}

function handleDrop(e, newDate) {
  e.preventDefault();
  const cell = e.target.closest('.schedule-cell');
  if (cell) cell.style.background = '';
  
  // Employee drop - open quick shift modal
  if (draggedEmployeeId) {
    const emp = window._employeesData.find(e => e.id === draggedEmployeeId);
    openQuickShiftModal(newDate, draggedEmployeeId, draggedEmployeeName, emp);
    draggedEmployeeId = null;
    draggedEmployeeName = '';
    return;
  }
  
  // Shift drop - move shift
  if (!draggedShiftId) return;
  
  const data = { date: newDate };
  fetch(`${API}/shifts/${draggedShiftId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  .then(res => {
    if (res.ok) {
      loadSchedule();
    } else {
      res.json().then(err => showAlert(err.error || 'Ошибка перемещения'));
    }
  })
  .catch(() => showAlert('Не удалось переместить смену'));
  
  draggedShiftId = null;
}

function openShiftModal(date) {
  document.getElementById('shiftForm').reset();
  document.getElementById('shiftDate').value = date || formatDate(new Date());
  document.getElementById('shiftRole').innerHTML = '<option value="">Без роли</option>';
  document.getElementById('shiftModal').style.display = 'flex';
}

function closeShiftModal() {
  document.getElementById('shiftModal').style.display = 'none';
}

function updateRoleOptions() {
  const empSelect = document.getElementById('shiftEmployee');
  const roleSelect = document.getElementById('shiftRole');
  const selectedOption = empSelect.options[empSelect.selectedIndex];
  const roles = selectedOption.getAttribute('data-roles');
  
  roleSelect.innerHTML = '<option value="">Без роли</option>';
  if (roles) {
    const parsedRoles = JSON.parse(roles);
    if (parsedRoles && parsedRoles.length > 0) {
      parsedRoles.forEach(r => {
        const opt = document.createElement('option');
        opt.value = r.role_id;
        opt.textContent = `${r.role_name} (${r.rate} ₽/ч)`;
        roleSelect.appendChild(opt);
      });
    }
  }
}

async function saveShift(e) {
  e.preventDefault();
  const data = {
    project_id: parseInt(document.getElementById('shiftProject').value),
    employee_id: parseInt(document.getElementById('shiftEmployee').value),
    role_id: document.getElementById('shiftRole').value || null,
    date: document.getElementById('shiftDate').value,
    start_time: document.getElementById('shiftStart').value,
    end_time: document.getElementById('shiftEnd').value,
    status: document.getElementById('shiftStatus').value,
    notes: document.getElementById('shiftNotes').value
  };

  try {
    const res = await fetch(`${API}/shifts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (res.ok) {
      closeShiftModal();
      loadSchedule();
    } else {
      const err = await res.json();
      if (err.conflicts) {
        const names = err.conflicts.map(c => `${c.employee_name} ${c.start_time?.substring(0,5)}-${c.end_time?.substring(0,5)}`).join(', ');
        showAlert(`Конфликт: ${names}`);
      } else {
        showAlert(err.error || 'Ошибка');
      }
    }
  } catch {
    showAlert('Не удалось подключиться к серверу');
  }
}

async function updateShift(e) {
  e.preventDefault();
  const id = document.getElementById('editShiftId').value;
  const approvedCheckbox = document.getElementById('editShiftApproved');
  const data = {
    project_id: parseInt(document.getElementById('editShiftProject').value),
    employee_id: parseInt(document.getElementById('editShiftEmployee').value),
    role_id: document.getElementById('editShiftRole').value || null,
    date: document.getElementById('editShiftDate').value,
    start_time: document.getElementById('editShiftStart').value,
    end_time: document.getElementById('editShiftEnd').value,
    status: document.getElementById('editShiftStatus').value,
    notes: document.getElementById('editShiftNotes').value,
    approved: approvedCheckbox ? approvedCheckbox.checked : false
  };

  try {
    const res = await fetch(`${API}/shifts/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (res.ok) {
      closeEditShiftModal();
      loadSchedule();
    } else {
      const err = await res.json();
      if (err.conflicts) {
        showAlert(`Конфликт смен`);
      } else {
        showAlert(err.error || 'Ошибка');
      }
    }
  } catch {
    showAlert('Не удалось подключиться к серверу');
  }
}

async function approveShift(id) {
  try {
    const res = await fetch(`${API}/shifts/${id}/approve`, { method: 'POST' });
    if (res.ok) {
      loadSchedule();
    } else {
      const err = await res.json();
      showAlert(err.error || 'Ошибка одобрения');
    }
  } catch {
    showAlert('Не удалось подключиться к серверу');
  }
}

function updateEditRoleOptions() {
  const empSelect = document.getElementById('editShiftEmployee');
  const roleSelect = document.getElementById('editShiftRole');
  const selectedOption = empSelect.options[empSelect.selectedIndex];
  const roles = selectedOption.getAttribute('data-roles');
  
  roleSelect.innerHTML = '<option value="">Без роли</option>';
  if (roles) {
    const parsedRoles = JSON.parse(roles);
    if (parsedRoles && parsedRoles.length > 0) {
      parsedRoles.forEach(r => {
        const opt = document.createElement('option');
        opt.value = r.role_id;
        opt.textContent = `${r.role_name} (${r.rate} ₽/ч)`;
        roleSelect.appendChild(opt);
      });
    }
  }
}

function openEditShiftModal(shift) {
  document.getElementById('editShiftId').value = shift.id;
  document.getElementById('editShiftProject').value = shift.project_id || '';
  document.getElementById('editShiftEmployee').value = shift.employee_id;
  updateEditRoleOptions();
  document.getElementById('editShiftRole').value = shift.role_id || '';
  document.getElementById('editShiftDate').value = shift.date;
  document.getElementById('editShiftStart').value = shift.start_time ? shift.start_time.substring(0, 5) : '09:00';
  document.getElementById('editShiftEnd').value = shift.end_time ? shift.end_time.substring(0, 5) : '18:00';
  document.getElementById('editShiftStatus').value = shift.status || 'scheduled';
  document.getElementById('editShiftNotes').value = shift.notes || '';
  const approvedCheckbox = document.getElementById('editShiftApproved');
  if (approvedCheckbox) approvedCheckbox.checked = shift.approved === true;
  document.getElementById('editShiftModal').style.display = 'flex';
}

function closeEditShiftModal() {
  document.getElementById('editShiftModal').style.display = 'none';
}

async function deleteShift(id) {
  if (!confirm('Удалить смену?')) return;
  await fetch(`${API}/shifts/${id}`, { method: 'DELETE' });
  closeEditShiftModal();
  loadSchedule();
}

function changeView(delta) {
  const d = new Date(currentDate);
  d.setMonth(d.getMonth() + delta);
  currentDate = d;
  loadSchedule();
}

function goToToday() {
  currentDate = getMonthStart(new Date());
  loadSchedule();
}

function renderMonthGrid(shifts) {
  const grid = document.getElementById('scheduleGrid');
  const label = document.getElementById('viewLabel');
  
  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();
  const daysInMonth = getDaysInMonth(year, month);
  const firstDay = getFirstDayOfMonth(year, month);
  
  label.textContent = `${MONTHS_RU[month]} ${year}`;
  
  let html = '<div class="schedule-header">Пн</div><div class="schedule-header">Вт</div><div class="schedule-header">Ср</div><div class="schedule-header">Чт</div><div class="schedule-header">Пт</div><div class="schedule-header">Сб</div><div class="schedule-header">Вс</div>';
  
  const todayStr = formatDate(new Date());
  
  // Empty cells before first day
  for (let i = 0; i < firstDay; i++) {
    html += '<div class="schedule-cell" style="background:#f5f5f5;cursor:default"></div>';
  }
  
  // Days of month
  for (let day = 1; day <= daysInMonth; day++) {
    const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
    const isToday = dateStr === todayStr;
    const dayShifts = shifts.filter(s => s.date === dateStr);
    
    html += `<div class="schedule-cell ${isToday ? 'today' : ''}" 
              onclick="openShiftModal('${dateStr}')"
              ondragover="event.preventDefault(); this.classList.add('drag-over')"
              ondragleave="this.classList.remove('drag-over')"
              ondrop="handleDrop(event, '${dateStr}'); this.classList.remove('drag-over')">`;
    html += `<div class="day-number">${day}</div>`;
    
    dayShifts.forEach(s => {
      const name = s.employee_name || '???';
      const role = s.role_name ? ` (${s.role_name})` : '';
      const project = s.project_name ? `[${s.project_name}] ` : '';
      const start = s.start_time ? s.start_time.substring(0, 5) : '--:--';
      const end = s.end_time ? s.end_time.substring(0, 5) : '--:--';
      const hours = s.hours || 0;
      const status = s.status || 'scheduled';
      const notApproved = s.approved === false ? ' shift-chip-pending' : '';
      html += `<div class="shift-chip ${status}${notApproved}" 
                draggable="true"
                ondragstart="handleDragStart(event, ${s.id})"
                ondragend="handleDragEnd(event)"
                oncontextmenu="event.preventDefault(); openEditShiftModal(${JSON.stringify(s).replace(/"/g, '&quot;')})"
                title="ЛКМ — удалить, ПКМ — редактировать, перетащить — сменить день">
        <strong>${project}${name}${role}</strong><br>${start} — ${end} (${hours}ч)
      </div>`;
    });
    
    if (dayShifts.length === 0) {
      html += `<div style="color:#ccc;font-size:0.7rem;text-align:center;margin-top:10px">+</div>`;
    }
    
    html += '</div>';
  }
  
  grid.innerHTML = html;
}

async function loadSchedule() {
  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();
  const start = `${year}-${String(month + 1).padStart(2, '0')}-01`;
  const lastDay = getDaysInMonth(year, month);
  const end = `${year}-${String(month + 1).padStart(2, '0')}-${String(lastDay).padStart(2, '0')}`;
  
  try {
    const res = await fetch(`${API}/shifts?start_date=${start}&end_date=${end}`);
    const shifts = await res.json();
    renderMonthGrid(shifts);
  } catch {
    showAlert('Не удалось загрузить расписание');
  }
}

// ==================== REPORT ====================

let hoursChartInstance = null;
let payChartInstance = null;
let reportWeekStart = null;

function changeReportWeek(delta) {
  if (!reportWeekStart) reportWeekStart = new Date(currentDate);
  const d = new Date(reportWeekStart);
  d.setDate(d.getDate() + delta * 7);
  reportWeekStart = d;
  loadReport();
}

function goToTodayReport() {
  reportWeekStart = getMonday(new Date());
  loadReport();
}

function renderCharts(report) {
  const names = report.map(r => r.employee_name);
  const hours = report.map(r => r.total_hours);
  const pays = report.map(r => r.estimated_pay);
  const colors = [
    'rgba(66, 165, 245, 0.8)',
    'rgba(78, 204, 163, 0.8)',
    'rgba(255, 167, 38, 0.8)',
    'rgba(171, 71, 188, 0.8)',
    'rgba(239, 83, 80, 0.8)',
    'rgba(102, 187, 106, 0.8)',
    'rgba(255, 137, 38, 0.8)',
    'rgba(100, 181, 246, 0.8)'
  ];

  // Hours chart
  if (hoursChartInstance) hoursChartInstance.destroy();
  hoursChartInstance = new Chart(document.getElementById('hoursChart'), {
    type: 'bar',
    data: {
      labels: names,
      datasets: [{
        label: 'Часы',
        data: hours,
        backgroundColor: colors,
        borderRadius: 6
      }]
    },
    options: {
      responsive: true,
      plugins: {
        title: { display: true, text: 'Отработанные часы', font: { size: 16 } },
        legend: { display: false }
      },
      scales: {
        y: { beginAtZero: true, title: { display: true, text: 'Часы' } }
      }
    }
  });

  // Pay chart
  if (payChartInstance) payChartInstance.destroy();
  payChartInstance = new Chart(document.getElementById('payChart'), {
    type: 'doughnut',
    data: {
      labels: names,
      datasets: [{
        data: pays,
        backgroundColor: colors,
        borderWidth: 2,
        borderColor: '#fff',
        label: 'Фонд оплаты'
      }]
    },
    options: {
      responsive: true,
      plugins: {
        title: { display: true, text: 'Фонд оплаты', font: { size: 16 } },
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: function(ctx) {
              return ctx.parsed + ' ₽';
            }
          }
        }
      }
    }
  });
}

async function loadReport() {
  const container = document.getElementById('reportContent');
  const label = document.getElementById('weekLabel');
  
  if (!reportWeekStart) {
    reportWeekStart = getMonday(new Date());
  }
  
  const weekStart = new Date(reportWeekStart);
  weekStart.setHours(0, 0, 0, 0);
  
  const weekEnd = new Date(weekStart);
  weekEnd.setDate(weekEnd.getDate() + 6);
  
  label.textContent = `${weekStart.toLocaleDateString('ru-RU')} — ${weekEnd.toLocaleDateString('ru-RU')}`;

  try {
    const projectId = document.getElementById('reportProjectFilter')?.value || '';
    const url = projectId ? `${API}/reports/weekly?week_start=${formatDate(weekStart)}&project_id=${projectId}` : `${API}/reports/weekly?week_start=${formatDate(weekStart)}`;
    const res = await fetch(url);
    const data = await res.json();
    const report = Array.isArray(data) ? data : [];

    if (report.length === 0) {
      container.innerHTML = '<div class="card empty-state"><p>Нет данных за эту неделю. Создайте смены на странице расписания.</p></div>';
      if (hoursChartInstance) hoursChartInstance.destroy();
      if (payChartInstance) payChartInstance.destroy();
      hoursChartInstance = null;
      payChartInstance = null;
      document.getElementById('chartsContainer').innerHTML = '';
      return;
    }

    document.getElementById('chartsContainer').innerHTML = `
      <div class="card"><canvas id="hoursChart"></canvas></div>
      <div class="card"><canvas id="payChart"></canvas></div>`;

    renderCharts(report);

    const totalHours = report.reduce((s, r) => s + r.total_hours, 0);
    const totalPay = report.reduce((s, r) => s + r.estimated_pay, 0);
    const totalShifts = report.reduce((s, r) => s + r.shifts_count, 0);

    let html = `<div class="card" style="display:flex;justify-content:space-around;padding:24px">
      <div class="report-stat"><div class="value">${totalHours.toFixed(1)}</div><div class="label">Всего часов</div></div>
      <div class="report-stat"><div class="value">${totalShifts}</div><div class="label">Смен</div></div>
      <div class="report-stat"><div class="value">${totalPay.toFixed(0)} ₽</div><div class="label">Фонд оплаты</div></div>
    </div>`;

    const statusLabels = { scheduled: 'Запланирована', working: 'Рабочая', done: 'Завершена', cancelled: 'Отменена' };

    report.forEach(r => {
      html += `<div class="report-card">
        <h3>${r.employee_name}</h3>
        <div class="report-stats">
          <div class="report-stat"><div class="value">${r.total_hours.toFixed(1)}ч</div><div class="label">Часов</div></div>
          <div class="report-stat"><div class="value">${r.shifts_count}</div><div class="label">Смен</div></div>
          <div class="report-stat"><div class="value">${r.estimated_pay.toFixed(0)} ₽</div><div class="label">Оплата</div></div>
        </div>
        <table>
          <thead><tr><th>Дата</th><th>Время</th><th>Часы</th><th>Статус</th></tr></thead>
          <tbody>`;

      r.shifts.forEach(s => {
        const date = s.date ? new Date(s.date).toLocaleDateString('ru-RU') : '';
        const start = s.start_time ? s.start_time.substring(0, 5) : '--:--';
        const end = s.end_time ? s.end_time.substring(0, 5) : '--:--';
        html += `<tr>
          <td>${date}</td>
          <td>${start} — ${end}</td>
          <td>${s.hours}</td>
          <td><span class="badge badge-${s.status}">${statusLabels[s.status] || s.status}</span></td>
        </tr>`;
      });

      html += '</tbody></table></div>';
    });

    container.innerHTML = html;
  } catch {
    container.innerHTML = '<div class="alert alert-error">Не удалось загрузить отчёт</div>';
  }
}

// ==================== EMPLOYEE DRAG ====================

let draggedEmployeeId = null;
let draggedEmployeeName = '';
let dragStartPos = { x: 0, y: 0 };
let dragTargetId = null;
let hasDragged = false;

function handleCardMouseDown(e, empId) {
  dragStartPos = { x: e.clientX, y: e.clientY };
  dragTargetId = empId;
  hasDragged = false;
}

function handleEmployeeDragStart(e, empId, empName) {
  draggedEmployeeId = empId;
  draggedEmployeeName = empName;
  hasDragged = true;
  e.dataTransfer.effectAllowed = 'copy';
  e.dataTransfer.setData('text/plain', empId);
  // Add dragging class to the card, not the child element
  const card = e.target.closest('.employee-card');
  if (card) card.classList.add('dragging');
}

function handleEmployeeDragEnd(e) {
  const card = e.target.closest('.employee-card');
  if (card) card.classList.remove('dragging');
  draggedEmployeeId = null;
  draggedEmployeeName = '';
  hasDragged = false;
  dragTargetId = null;
  document.querySelectorAll('.schedule-cell').forEach(cell => {
    cell.classList.remove('drag-over');
    cell.style.background = '';
  });
}

function handleCardClick(e, empId) {
  // Don't open edit modal if user was dragging
  if (hasDragged && dragTargetId === empId) {
    e.preventDefault();
    e.stopPropagation();
    return;
  }
  editEmployeeById(empId);
}

function openQuickShiftModal(dateStr, empId, empName, emp) {
  document.getElementById('quickShiftEmpId').value = empId;
  document.getElementById('quickShiftDate').value = dateStr;
  document.getElementById('quickShiftInfo').textContent = `Сотрудник: ${empName} | Дата: ${dateStr}`;
  document.getElementById('quickShiftStart').value = '09:00';
  document.getElementById('quickShiftEnd').value = '18:00';
  document.getElementById('quickShiftNotes').value = '';
  
  // Load roles for this employee directly from emp object
  const roleSelect = document.getElementById('quickShiftRole');
  roleSelect.innerHTML = '<option value="">Без роли</option>';
  if (emp && emp.roles && emp.roles.length > 0) {
    emp.roles.forEach(r => {
      const opt = document.createElement('option');
      opt.value = r.role_id;
      opt.textContent = `${r.role_name} (${r.rate} ₽/ч)`;
      roleSelect.appendChild(opt);
    });
  }
  
  document.getElementById('quickShiftModal').style.display = 'flex';
}

function closeQuickShiftModal() {
  document.getElementById('quickShiftModal').style.display = 'none';
}

async function saveQuickShift(e) {
  e.preventDefault();
  const data = {
    project_id: parseInt(document.getElementById('quickShiftProject').value),
    employee_id: parseInt(document.getElementById('quickShiftEmpId').value),
    role_id: document.getElementById('quickShiftRole').value || null,
    date: document.getElementById('quickShiftDate').value,
    start_time: document.getElementById('quickShiftStart').value,
    end_time: document.getElementById('quickShiftEnd').value,
    status: 'scheduled',
    notes: document.getElementById('quickShiftNotes').value
  };

  try {
    const res = await fetch(`${API}/shifts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (res.ok) {
      closeQuickShiftModal();
      loadSchedule();
    } else {
      const err = await res.json();
      if (err.conflicts) {
        showAlert('Конфликт со сменами');
      } else {
        showAlert(err.error || 'Ошибка');
      }
    }
  } catch {
    showAlert('Не удалось подключиться к серверу');
  }
}

// ==================== GLOBAL MOUSE MOVE ====================

document.addEventListener('mousemove', (e) => {
  if (dragTargetId === null) return;
  const dx = Math.abs(e.clientX - dragStartPos.x);
  const dy = Math.abs(e.clientY - dragStartPos.y);
  if (dx > 5 || dy > 5) {
    hasDragged = true;
  }
});

document.addEventListener('mouseup', () => {
  dragTargetId = null;
});

// ==================== INIT ====================

document.addEventListener('DOMContentLoaded', () => {
  const path = window.location.pathname;
  if (path === '/schedule') loadSchedule();
  if (path === '/report') loadReport();
});

function filterEmployees() {
  const query = document.getElementById('employeeSearch').value.toLowerCase();
  document.querySelectorAll('.employee-card').forEach(card => {
    const name = card.querySelector('.emp-info strong').textContent.toLowerCase();
    card.style.display = name.includes(query) ? '' : 'none';
  });
}
