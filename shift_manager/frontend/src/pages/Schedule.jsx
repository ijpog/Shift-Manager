import { useState, useEffect, useMemo } from 'react'

const API = '/api'

const DAYS_RU = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс']

export default function Schedule() {
  const [employees, setEmployees] = useState([])
  const [shifts, setShifts] = useState([])
  const [currentWeek, setCurrentWeek] = useState(getWeekStart(new Date()))
  const [showModal, setShowModal] = useState(false)
  const [form, setForm] = useState({ employee_id: '', date: '', start_time: '09:00', end_time: '18:00', notes: '', status: 'scheduled' })
  const [alert, setAlert] = useState(null)

  function getWeekStart(d) {
    const date = new Date(d)
    const day = date.getDay()
    const diff = date.getDate() - day + (day === 0 ? -6 : 1)
    date.setDate(diff)
    date.setHours(0, 0, 0, 0)
    return date
  }

  function formatDate(d) {
    return d.toISOString().split('T')[0]
  }

  function formatDateShort(d) {
    return d.getDate().toString()
  }

  const weekDates = useMemo(() => {
    const dates = []
    for (let i = 0; i < 7; i++) {
      const d = new Date(currentWeek)
      d.setDate(d.getDate() + i)
      dates.push(d)
    }
    return dates
  }, [currentWeek])

  const weekLabel = `${formatDateShort(weekDates[0])} — ${formatDateShort(weekDates[6])} ${weekDates[6].toLocaleString('ru', { month: 'long' })}`

  const fetchEmployees = () => {
    fetch(`${API}/employees`)
      .then(r => r.json())
      .then(setEmployees)
  }

  const fetchShifts = () => {
    const start = formatDate(weekDates[0])
    const end = formatDate(weekDates[6])
    fetch(`${API}/shifts?start_date=${start}&end_date=${end}`)
      .then(r => r.json())
      .then(setShifts)
  }

  useEffect(() => { fetchEmployees() }, [])
  useEffect(() => { fetchShifts() }, [currentWeek])

  const openCreate = (date) => {
    setForm({ employee_id: '', date: date || formatDate(new Date()), start_time: '09:00', end_time: '18:00', notes: '', status: 'scheduled' })
    setShowModal(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setAlert(null)

    try {
      const res = await fetch(`${API}/shifts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form)
      })

      if (res.ok) {
        setShowModal(false)
        fetchShifts()
      } else {
        const data = await res.json()
        if (data.conflicts) {
          const names = data.conflicts.map(c => `${c.employee_name} ${c.start_time?.substring(0,5)}-${c.end_time?.substring(0,5)}`).join(', ')
          setAlert({ type: 'error', text: `Конфликт со сменами: ${names}` })
        } else {
          setAlert({ type: 'error', text: data.error || 'Ошибка' })
        }
      }
    } catch (err) {
      setAlert({ type: 'error', text: 'Не удалось подключиться к серверу' })
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('Удалить смену?')) return
    await fetch(`${API}/shifts/${id}`, { method: 'DELETE' })
    fetchShifts()
  }

  const getShiftsForDate = (dateStr) => shifts.filter(s => s.date === dateStr)

  const statusLabels = { scheduled: 'Запланирована', working: 'Рабочая', done: 'Завершена', cancelled: 'Отменена' }

  return (
    <div>
      <h1>Расписание смен</h1>

      {alert && (
        <div className={`alert alert-${alert.type}`}>{alert.text}</div>
      )}

      <div className="week-nav">
        <button onClick={() => setCurrentWeek(new Date(currentWeek).setDate(currentWeek.getDate() - 7)) || setCurrentWeek(new Date(currentWeek))}>← Назад</button>
        <span>{weekLabel}</span>
        <button onClick={() => setCurrentWeek(getWeekStart(new Date()))}>Сегодня</button>
        <button onClick={() => setCurrentWeek(new Date(currentWeek).setDate(currentWeek.getDate() + 7)) || setCurrentWeek(new Date(currentWeek))}>Вперёд →</button>
      </div>

      <div className="schedule-grid">
        {DAYS_RU.map((day, i) => (
          <div key={i} className="schedule-header">{day}</div>
        ))}

        {weekDates.map((date, i) => {
          const dateStr = formatDate(date)
          const isToday = dateStr === formatDate(new Date())
          const dayShifts = getShiftsForDate(dateStr)

          return (
            <div key={i} className={`schedule-cell ${isToday ? 'today' : ''}`} onClick={() => openCreate(dateStr)}>
              <div className="day-number">{formatDateShort(date)}</div>
              {dayShifts.map(s => (
                <div key={s.id} className="shift-chip" onClick={e => { e.stopPropagation(); handleDelete(s.id) }} title="Нажмите для удаления">
                  <strong>{s.employee_name}</strong><br />
                  {s.start_time?.substring(0, 5)} — {s.end_time?.substring(0, 5)} ({s.hours}ч)
                </div>
              ))}
              {dayShifts.length === 0 && (
                <div style={{ color: '#ccc', fontSize: '0.8rem', textAlign: 'center', marginTop: '20px' }}>+ Добавить</div>
              )}
            </div>
          )
        })}
      </div>

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3>Новая смена</h3>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>Сотрудник *</label>
                <select required value={form.employee_id} onChange={e => setForm({...form, employee_id: +e.target.value})}>
                  <option value="">Выберите...</option>
                  {employees.filter(e => e.active).map(emp => (
                    <option key={emp.id} value={emp.id}>{emp.name} ({emp.role})</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>Дата *</label>
                <input type="date" required value={form.date} onChange={e => setForm({...form, date: e.target.value})} />
              </div>
              <div style={{ display: 'flex', gap: '12px' }}>
                <div className="form-group" style={{ flex: 1 }}>
                  <label>Начало *</label>
                  <input type="time" required value={form.start_time} onChange={e => setForm({...form, start_time: e.target.value})} />
                </div>
                <div className="form-group" style={{ flex: 1 }}>
                  <label>Конец *</label>
                  <input type="time" required value={form.end_time} onChange={e => setForm({...form, end_time: e.target.value})} />
                </div>
              </div>
              <div className="form-group">
                <label>Статус</label>
                <select value={form.status} onChange={e => setForm({...form, status: e.target.value})}>
                  <option value="scheduled">Запланирована</option>
                  <option value="working">Рабочая</option>
                  <option value="done">Завершена</option>
                  <option value="cancelled">Отменена</option>
                </select>
              </div>
              <div className="form-group">
                <label>Примечания</label>
                <textarea rows={2} value={form.notes} onChange={e => setForm({...form, notes: e.target.value})} />
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Отмена</button>
                <button type="submit" className="btn btn-primary">Создать смену</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
