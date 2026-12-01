import os
from flask import Flask, render_template, session, redirect, url_for, request
from flask_cors import CORS
from models import db, User


def create_app():
    app = Flask(__name__, template_folder='templates')
    app.config['SECRET_KEY'] = 'shift-manager-secret-key-2026'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///shifts.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    CORS(app)

    with app.app_context():
        db.create_all()

        # Создаём пользователей по умолчанию, если их нет
        if not User.query.filter_by(username='admin').first():
            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            db.session.add(admin)

        if not User.query.filter_by(username='employee').first():
            emp = User(username='employee', role='employee')
            emp.set_password('employee123')
            db.session.add(emp)

        db.session.commit()

        from routes import register_routes
        register_routes(app)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=False, port=5000)
