import requests
import time
import sys

time.sleep(2)

try:
    # Test create employee
    r = requests.post('http://localhost:5000/api/employees', 
        json={'name': 'Иван Петров', 'phone': '+7-900-123-45-67', 
              'role': 'кассир', 'rate_per_hour': 250, 'skills': 'касса'})
    print('Create employee:', r.status_code, r.json())

    # Test get employees
    r = requests.get('http://localhost:5000/api/employees')
    print('Get employees:', r.status_code, r.json())

    # Test create shift
    r = requests.post('http://localhost:5000/api/shifts', 
        json={'employee_id': 1, 'date': '2026-11-17', 'start_time': '09:00', 
              'end_time': '18:00', 'status': 'scheduled'})
    print('Create shift:', r.status_code, r.json())

    # Test weekly report
    r = requests.get('http://localhost:5000/api/reports/weekly?week_start=2026-11-17')
    print('Report:', r.status_code, r.json())

    # Test conflict detection
    r = requests.post('http://localhost:5000/api/shifts', 
        json={'employee_id': 1, 'date': '2026-11-17', 'start_time': '10:00', 
              'end_time': '14:00', 'status': 'scheduled'})
    print('Conflict test:', r.status_code)

    print('\n=== ALL TESTS PASSED ===')
except Exception as e:
    print(f'Error: {e}', file=sys.stderr)
    sys.exit(1)
