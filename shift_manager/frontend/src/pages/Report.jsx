import { useState, useEffect } from 'react'

const API = '/api'

export default function Report() {
  const [report, setReport] = useState([])
  const [weekStart, setWeekStart] = useState(getMonday(new Date()))
  const [loading, setLoading] = useState(false)

  function getMonday(d) {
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

  const fetchReport = async () => {
    setLoading(true)
    try {
      const res = await fetch(`${API}/reports/weekly?week_start=${formatDate(weekStart)}`)
      const data = await res.json()
      setReport(Array.isArray(data) ? data : [])
    } catch {
      setReport([])
    }
    setLoading(false)
  }

  useEffect(() => { fetchReport() }, [weekStart])

  const totalHours = report.reduce((sum, r) => sum + r.total_hours, 0)
  const totalPay = report.reduce((sum, r) => sum + r.estimated_pay, 0)

  return (
    <div>
      <h1>Отчёт за неделю</h1>

      <div className="week-nav">
        <button onClick={() => { const d = new Date(weekStart); d.setDate(d.getDate() - 7); setWeekStart(d) }}>← Прошлая</button>
        <span>{formatDate(weekStart)} — {formatDate(new Date(weekStart).setDate(weekStart.getDate() + 6))}</span>
        <button onClick={() => { const d = new Date(weekStart); d.setDate(d.getDate() + 7); setWeekStart(d) }}>Следующая →</button>
        <button onClick={() => setWeekStart(getMonday(new Date()))}>Эта неделя</button>
      </div>

      {loading && <p>Загрузка...</p>}

      {report.length === 0 && !loading && (
        <div className="card empty-state">
          <p>Нет данных за эту неделю. Создайте смены на странице расписания.</p>
        </div>
      )}

      {report.length > 0 && (
        <>
          <div className="card" style={{ display: 'flex', justifyContent: 'space-around', padding: '24px' }}>
            <div className="report-stat">
              <div className="value">{totalHours.toFixed(1)}</div>
              <div className="label">Всего часов</div>
            </div>
            <div className="report-stat">
              <div className="value">{report.reduce((s, r) => s + r.shifts_count, 0)}</div>
              <div className="label">Смен</div>
            </div>
            <div className="report-stat">
              <div className="value">{totalPay.toFixed(0)} ₽</div>
              <div className="label">Фонд оплаты</div>
            </div>
          </div>

          {report.map(r => (
            <div key={r.employee_id} className="report-card">
              <h3>{r.employee_name}</h3>
              <div className="report-stats">
                <div className="report-stat">
                  <div className="value">{r.total_hours.toFixed(1)}ч</div>
                  <div className="label">Часов</div>
                </div>
                <div className="report-stat">
                  <div className="value">{r.shifts_count}</div>
                  <div className="label">Смен</div>
                </div>
                <div className="report-stat">
                  <div className="value">{r.estimated_pay.toFixed(0)} ₽</div>
                  <div className="label">Оплата</div>
                </div>
              </div>

              <table>
                <thead>
                  <tr>
                    <th>Дата</th>
                    <th>Время</th>
                    <th>Часы</th>
                    <th>Статус</th>
                  </tr>
                </thead>
                <tbody>
                  {r.shifts.map(s => (
                    <tr key={s.id}>
                      <td>{s.date ? new Date(s.date).toLocaleDateString('ru-RU') : ''}</td>
                      <td>{s.start_time?.substring(0, 5)} — {s.end_time?.substring(0, 5)}</td>
                      <td>{s.hours}</td>
                      <td>
                        <span className={`badge badge-${s.status}`}>
                          {s.status === 'scheduled' ? 'Запланирована' :
                           s.status === 'working' ? 'Рабочая' :
                           s.status === 'done' ? 'Завершена' : 'Отменена'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </>
      )}
    </div>
  )
}
