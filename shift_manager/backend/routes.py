from flask import jsonify, request, render_template, url_for, session, redirect
from datetime import datetime, date, time
from models import db, Employee, Shift, Role, EmployeeRole, User, Project
from sqlalchemy.orm import joinedload
from functools import wraps


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def register_routes(app):
    # --- Auth ---

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            user = User.query.filter_by(username=username).first()
            
            if user and user.check_password(password):
                session['user_id'] = user.id
                session['username'] = user.username
                session['role'] = user.role
                return redirect(url_for('schedule'))
            else:
                return render_template('login.html', error='Неверное имя пользователя или пароль')
        
        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.clear()
        return redirect(url_for('login'))

    @app.route('/api/shifts/<int:shift_id>/approve', methods=['POST'])
    @login_required
    def approve_shift(shift_id):
        if session.get('role') != 'admin':
            return jsonify({'error': 'Доступ запрещён'}), 403
        
        shift = Shift.query.get_or_404(shift_id)
        shift.approved = True
        db.session.commit()
        return jsonify(shift.to_dict())

    @app.route('/schedule')
    @login_required
    def schedule():
        employees = Employee.query.options(
            joinedload(Employee.roles).joinedload(EmployeeRole.role)
        ).filter_by(active=True).all()
        emp_list = []
        for emp in employees:
            emp_list.append(emp.to_dict())
        projects = Project.query.all()
        return render_template('schedule.html', employees=emp_list, user_role=session.get('role'), projects=projects)

    @app.route('/report')
    @login_required
    def report():
        projects = Project.query.all()
        return render_template('report.html', projects=projects)

    @app.route('/projects')
    @login_required
    def projects():
        if session.get('role') != 'admin':
            return redirect(url_for('schedule'))
        return render_template('projects.html')

    # --- Projects ---

    @app.route('/api/projects', methods=['GET'])
    @login_required
    def get_projects():
        projects = Project.query.all()
        return jsonify([p.to_dict() for p in projects])

    @app.route('/api/projects', methods=['POST'])
    @login_required
    def create_project():
        if session.get('role') != 'admin':
            return jsonify({'error': 'Доступ запрещён'}), 403
        
        data = request.get_json()
        if not data or not data.get('name'):
            return jsonify({'error': 'Name is required'}), 400

        project = Project(name=data['name'])
        db.session.add(project)
        db.session.commit()
        return jsonify(project.to_dict()), 201

    @app.route('/api/projects/<int:project_id>', methods=['DELETE'])
    @login_required
    def delete_project(project_id):
        if session.get('role') != 'admin':
            return jsonify({'error': 'Доступ запрещён'}), 403
        
        project = Project.query.get_or_404(project_id)
        db.session.delete(project)
        db.session.commit()
        return '', 204

    # --- Roles ---

    @app.route('/api/roles', methods=['GET'])
    @login_required
    def get_roles():
        roles = Role.query.all()
        return jsonify([r.to_dict() for r in roles])

    @app.route('/api/roles', methods=['POST'])
    @login_required
    def create_role():
        data = request.get_json()
        if not data or not data.get('name'):
            return jsonify({'error': 'Name is required'}), 400

        role = Role(
            name=data['name'],
            rate_per_hour=data.get('rate_per_hour', 0)
        )
        db.session.add(role)
        db.session.commit()
        return jsonify(role.to_dict()), 201

    @app.route('/api/roles/<int:role_id>', methods=['DELETE'])
    @login_required
    def delete_role(role_id):
        role = Role.query.get_or_404(role_id)
        db.session.delete(role)
        db.session.commit()
        return '', 204

    # --- Employees ---

    @app.route('/api/employees', methods=['GET'])
    @login_required
    def get_employees():
        employees = Employee.query.all()
        return jsonify([e.to_dict() for e in employees])

    @app.route('/api/employees', methods=['POST'])
    @login_required
    def create_employee():
        data = request.get_json()
        if not data or not data.get('name'):
            return jsonify({'error': 'Name is required'}), 400

        # Create or get roles
        role_ids = []
        for role_data in data.get('roles', []):
            role_name = role_data.get('name', '')
            role_rate = role_data.get('rate', 0)
            
            role = Role.query.filter_by(name=role_name).first()
            if role:
                role_ids.append(role.id)
            else:
                role = Role(name=role_name, rate_per_hour=role_rate)
                db.session.add(role)
                db.session.flush()
                role_ids.append(role.id)

        emp = Employee(
            name=data['name'],
            phone=data.get('phone', ''),
            skills=data.get('skills', ''),
            active=data.get('active', True)
        )
        db.session.add(emp)
        db.session.flush()

        # Assign roles
        for role_id in role_ids:
            emp_role = EmployeeRole(employee_id=emp.id, role_id=role_id)
            db.session.add(emp_role)

        db.session.commit()
        return jsonify(emp.to_dict()), 201

    @app.route('/api/employees/<int:emp_id>', methods=['GET'])
    @login_required
    def get_employee(emp_id):
        emp = Employee.query.get_or_404(emp_id)
        return jsonify(emp.to_dict())

    @app.route('/api/employees/<int:emp_id>', methods=['PUT'])
    @login_required
    def update_employee(emp_id):
        emp = Employee.query.get_or_404(emp_id)
        data = request.get_json()

        for field in ['name', 'phone', 'skills', 'active']:
            if field in data:
                setattr(emp, field, data[field])

        # Update roles
        existing_roles = EmployeeRole.query.filter_by(employee_id=emp.id).all()
        existing_role_ids = [er.role_id for er in existing_roles]

        new_role_ids = []
        for role_data in data.get('roles', []):
            role_name = role_data.get('name', '')
            role_rate = role_data.get('rate', 0)
            
            role = Role.query.filter_by(name=role_name).first()
            if not role:
                role = Role(name=role_name, rate_per_hour=role_rate)
                db.session.add(role)
                db.session.flush()
            else:
                role.rate_per_hour = role_rate
            new_role_ids.append(role.id)

        # Remove old roles
        for er in existing_roles:
            db.session.delete(er)

        # Add new roles
        for role_id in new_role_ids:
            emp_role = EmployeeRole(employee_id=emp.id, role_id=role_id)
            db.session.add(emp_role)

        db.session.commit()
        return jsonify(emp.to_dict())

    @app.route('/api/employees/<int:emp_id>', methods=['DELETE'])
    @login_required
    def delete_employee(emp_id):
        emp = Employee.query.get_or_404(emp_id)
        db.session.delete(emp)
        db.session.commit()
        return '', 204

    # --- Shifts ---

    @app.route('/api/shifts', methods=['GET'])
    @login_required
    def get_shifts():
        """Get shifts, optionally filtered by date range."""
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')

        query = Shift.query

        if start_date and end_date:
            query = query.filter(
                Shift.date >= datetime.strptime(start_date, '%Y-%m-%d').date(),
                Shift.date <= datetime.strptime(end_date, '%Y-%m-%d').date()
            )
        elif start_date:
            query = query.filter(Shift.date >= datetime.strptime(start_date, '%Y-%m-%d').date())

        shifts = query.order_by(Shift.date, Shift.start_time).all()
        return jsonify([s.to_dict() for s in shifts])

    @app.route('/api/shifts', methods=['POST'])
    @login_required
    def create_shift():
        data = request.get_json()
        required = ['employee_id', 'project_id', 'date', 'start_time', 'end_time']
        for field in required:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400

        # Check for conflicts
        conflicts = check_conflicts(data['employee_id'], data.get('role_id'),
                                    data['date'], data['start_time'], data['end_time'])
        if conflicts:
            return jsonify({
                'error': 'Conflict detected',
                'conflicts': [c.to_dict() for c in conflicts]
            }), 409

        # Parse inputs
        try:
            shift_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            start_t = datetime.strptime(data['start_time'], '%H:%M').time()
            end_t = datetime.strptime(data['end_time'], '%H:%M').time()
        except ValueError:
            return jsonify({'error': 'Invalid date or time format. Use YYYY-MM-DD and HH:MM'}), 400

        shift = Shift(
            employee_id=data['employee_id'],
            role_id=data.get('role_id'),
            project_id=data['project_id'],
            date=shift_date,
            start_time=start_t,
            end_time=end_t,
            status=data.get('status', 'scheduled'),
            notes=data.get('notes', '')
        )
        db.session.add(shift)
        db.session.commit()
        return jsonify(shift.to_dict()), 201

    @app.route('/api/shifts/<int:shift_id>', methods=['GET'])
    @login_required
    def get_shift(shift_id):
        shift = Shift.query.get_or_404(shift_id)
        return jsonify(shift.to_dict())

    @app.route('/api/shifts/<int:shift_id>', methods=['PUT'])
    @login_required
    def update_shift(shift_id):
        shift = Shift.query.get_or_404(shift_id)
        data = request.get_json()

        # Check conflicts if date/time changed
        if any(k in data for k in ['employee_id', 'date', 'start_time', 'end_time']):
            emp_id = data.get('employee_id', shift.employee_id)
            role_id = data.get('role_id', shift.role_id)
            shift_date = data.get('date', shift.date.isoformat())
            start_time = data.get('start_time', shift.start_time.isoformat())
            end_time = data.get('end_time', shift.end_time.isoformat())

            conflicts = check_conflicts(emp_id, role_id, shift_date, start_time, end_time,
                                        exclude_shift_id=shift_id)
            if conflicts:
                return jsonify({
                    'error': 'Conflict detected',
                    'conflicts': [c.to_dict() for c in conflicts]
                }), 409

        for field in ['employee_id', 'role_id', 'project_id', 'date', 'start_time', 'end_time', 'status', 'notes', 'approved']:
            if field in data:
                if field == 'date':
                    setattr(shift, field, datetime.strptime(data[field], '%Y-%m-%d').date())
                elif field in ('start_time', 'end_time'):
                    setattr(shift, field, datetime.strptime(data[field], '%H:%M').time())
                else:
                    setattr(shift, field, data[field])

        db.session.commit()
        return jsonify(shift.to_dict())

    @app.route('/api/shifts/<int:shift_id>', methods=['DELETE'])
    @login_required
    def delete_shift(shift_id):
        shift = Shift.query.get_or_404(shift_id)
        db.session.delete(shift)
        db.session.commit()
        return '', 204

    # --- Reports ---

    @app.route('/api/reports/weekly', methods=['GET'])
    @login_required
    def weekly_report():
        """Get weekly report: hours per employee for a given week."""
        week_start = request.args.get('week_start')
        if not week_start:
            return jsonify({'error': 'week_start parameter required (YYYY-MM-DD)'}), 400

        try:
            start = datetime.strptime(week_start, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid date format'}), 400

        from datetime import timedelta
        end = start + timedelta(days=6)

        project_id = request.args.get('project_id')
        query = Shift.query.filter(
            Shift.date >= start,
            Shift.date <= end,
            Shift.status != 'cancelled',
            Shift.approved == True
        )
        if project_id:
            shifts = query.filter(Shift.project_id == int(project_id)).all()
        else:
            shifts = query.all()

        # Group by employee
        report = {}
        for s in shifts:
            emp_id = s.employee_id
            if emp_id not in report:
                emp = Employee.query.get(emp_id)
                report[emp_id] = {
                    'employee_id': emp_id,
                    'employee_name': emp.name if emp else 'Unknown',
                    'total_hours': 0,
                    'shifts_count': 0,
                    'estimated_pay': 0,
                    'shifts': []
                }
            report[emp_id]['total_hours'] += s.get_hours()
            report[emp_id]['shifts_count'] += 1
            report[emp_id]['shifts'].append(s.to_dict())
            # Use role rate if available
            if s.role and s.role.rate_per_hour:
                report[emp_id]['estimated_pay'] += round(s.get_hours() * s.role.rate_per_hour, 2)

        return jsonify(list(report.values()))

    # --- Conflict check helper ---

    def check_conflicts(employee_id, role_id, shift_date, start_time, end_time, exclude_shift_id=None):
        """Check for overlapping shifts for the same employee on the same date."""
        try:
            s_date = datetime.strptime(shift_date, '%Y-%m-%d').date()
            s_start = datetime.strptime(start_time, '%H:%M').time()
            s_end = datetime.strptime(end_time, '%H:%M').time()
        except ValueError:
            return []

        query = Shift.query.filter(
            Shift.employee_id == employee_id,
            Shift.date == s_date,
            Shift.status != 'cancelled'
        )
        
        if role_id:
            query = query.filter(Shift.role_id == role_id)

        shifts = query.all()

        if exclude_shift_id:
            shifts = [s for s in shifts if s.id != exclude_shift_id]

        conflicts = []
        for s in shifts:
            if times_overlap(s_start, s_end, s.start_time, s.end_time):
                conflicts.append(s)

        return conflicts


def times_overlap(start1, end1, start2, end2):
    """Check if two time ranges overlap."""
    d = datetime.combine(date.min, start1)
    e1 = datetime.combine(date.min, end1)
    s2 = datetime.combine(date.min, start2)
    e2 = datetime.combine(date.min, end2)

    if e1 < d:
        e1 += __import__('datetime').timedelta(days=1)
    if e2 < s2:
        e2 += __import__('datetime').timedelta(days=1)

    return start1 < end2 and start2 < end1
