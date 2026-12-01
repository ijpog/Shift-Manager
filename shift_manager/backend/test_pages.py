import requests
import time
time.sleep(1)

# Test pages render
for path in ['/', '/schedule', '/report']:
    r = requests.get(f'http://localhost:5000{path}')
    print(f'{path}: {r.status_code}, length={len(r.text)} chars')
    if 'Shift Manager' in r.text:
        print(f'  ✓ Contains title')
    if 'Сотрудники' in r.text or 'Расписание' in r.text or 'Отчёт' in r.text:
        print(f'  ✓ Contains Russian text')
