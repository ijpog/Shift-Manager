import { useState, useEffect } from 'react'

const API = '/api'

export default function Employees() {
  const [employees, setEmployees] = useState([])
  const [showModal, setShowModal] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState({ name: '', phone: '', role: '', rate_per_hour: 0, skills: '', active: true })
  const [alert, setAlert] = useState(null)

  const fetchEmployees = () => {
    fetch(`${API}/employees`)
      .then(r => r.json())
      .then(setEmployees)
  }

  useEffect(() => { fetchEmployees() }, [])

  const openCreate = () => {
    setEditing(null)
    setForm({ name: '', phone: '', role: '', rate_per_hour: 0, skills: '', active: true })
    setShowModal(true)
  }

  const openEdit = (emp) => {
    setEditing(emp)
    setForm({ ...emp })
    setShowModal(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setAlert(null)

    const url = editing ? `${API}/employees/${editing.id}` : `${API}/employees`
    const method = editing ? 'PUT' : 'POST'

    try {
      const res = await fetch(url, {
        method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form)
      })

      if (res.ok) {
        setShowModal(false)
        fetchEmployees()
      } else {
        const data = await res.json()
        setAlert({ type: 'error', text: data.error || 'Ошибка' })
      }
    } catch (err) {
      setAlert({ type: 'error', text: 'Не удалось подключиться к серверу' })
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('Удалить сотрудника?')) return
    await fetch(`${API}/employees/${id}`, { method: 'DELETE' })
    fetchEmployees()
  }

  return (
    <div>
      <div className="page-header">
        <h1>Сотрудники</h1>
        <button className="btn btn-primary" onClick={openCreate}>+ Добавить</button>
      </div>

      {alert && (
        <div className={`alert alert-${alert.type}`}>{alert.text}</div>
      )}

      {employees.length === 0 ? (
        <div className="card empty-state">
          <p>Нет сотрудников. Добавьте первого!</p>
        </div>
      ) : (
        <div className="card">
          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Имя</th>
                  <th>Телефон</th>
                  <th>Роль</th>
                  <th>Ставка/час</th>
                  <th>Навыки</th>
                  <th>Статус</th>
                  <th>Действия</th>
                </tr>
              </thead>
              <tbody>
                {employees.map(emp => (
                  <tr key={emp.id}>
                    <td><strong>{emp.name}</strong></td>
                    <td>{emp.phone}</td>
                    <td>{emp.role}</td>
                    <td>{emp.rate_per_hour} ₽</td>
                    <td>{emp.skills}</td>
                    <td>
                      <span className={`badge badge-${emp.active ? 'done' : 'cancelled'}`}>
                        {emp.active ? 'Активен' : 'Неактивен'}
                      </span>
                    </td>
                    <td>
                      <div className="action-btns">
                        <button className="btn btn-secondary btn-sm" onClick={() => openEdit(emp)}>Изменить</button>
                        <button className="btn btn-danger btn-sm" onClick={() => handleDelete(emp.id)}>Удалить</button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <h3>{editing ? 'Редактировать' : 'Новый сотрудник'}</h3>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label>Имя *</label>
                <input required value={form.name} onChange={e => setForm({...form, name: e.target.value})} />
              </div>
              <div className="form-group">
                <label>Телефон</label>
                <input value={form.phone} onChange={e => setForm({...form, phone: e.target.value})} />
              </div>
              <div className="form-group">
                <label>Роль</label>
                <input value={form.role} onChange={e => setForm({...form, role: e.target.value})} placeholder="кассир, повар..." />
              </div>
              <div className="form-group">
                <label>Ставка в час (₽)</label>
                <input type="number" min="0" value={form.rate_per_hour} onChange={e => setForm({...form, rate_per_hour: +e.target.value})} />
              </div>
              <div className="form-group">
                <label>Навыки</label>
                <input value={form.skills} onChange={e => setForm({...form, skills: e.target.value})} placeholder="через запятую" />
              </div>
              <div className="form-group">
                <label>
                  <input type="checkbox" checked={form.active} onChange={e => setForm({...form, active: e.target.checked})} />
                  {' '}Активен
                </label>
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Отмена</button>
                <button type="submit" className="btn btn-primary">Сохранить</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
