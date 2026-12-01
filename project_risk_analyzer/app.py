# -*- coding: utf-8 -*-
"""Flask-приложение для оценки проектных рисков"""

from flask import Flask, render_template, request, jsonify, session, send_from_directory
from flask_cors import CORS
import model as data_model
from datetime import datetime, timedelta
import os
import docx

app = Flask(__name__)
app.secret_key = 'super-secret-key-for-risk-assessment-app'
app.permanent_session_lifetime = timedelta(days=1)

# Папка для загруженных документов
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Разрешаем CORS для всех запросов с cookies
CORS(app, supports_credentials=True, resources={r"/*": {"origins": "*"}})


@app.after_request
def after_request(response):
    """Добавляем заголовки CORS для поддержки сессий"""
    # Получаем origin из запроса
    origin = request.headers.get('Origin', '')
    response.headers['Access-Control-Allow-Origin'] = origin
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type, Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response


# ============================================================================
# РОЛИ И ПРАВА
# ============================================================================

ROLES = {
    "Сотрудник ТЕХ": {"password": "", "icon": "🔧", "permissions": ["view"]},
    "Сотрудник УП": {"password": "", "icon": "📋", "permissions": ["view", "edit"]},
    "РП": {"password": "", "icon": "👔", "permissions": ["view", "edit", "create", "delete"]},
    "Админ": {"password": "", "icon": "⚙️", "permissions": ["view", "edit", "create", "delete", "admin"]},
}


def is_admin():
    """Проверка, что пользователь - админ"""
    return session.get('user_role') == 'Админ'


def has_permission(permission):
    """Проверка наличия права у текущего пользователя"""
    if 'user_role' not in session:
        return False
    role = session['user_role']
    user_permissions = ROLES.get(role, {}).get("permissions", [])
    return permission in user_permissions


def require_permission(permission):
    """Декоратор для проверки прав"""
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session:
                return jsonify({"error": "Не авторизован"}), 401
            
            role = session['user_role']
            user_permissions = ROLES.get(role, {}).get("permissions", [])
            
            # Админ имеет все права
            if "admin" in user_permissions:
                return f(*args, **kwargs)
            
            if permission not in user_permissions:
                return jsonify({"error": "Нет прав"}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ============================================================================
# АВТОРИЗАЦИЯ
# ============================================================================

@app.route('/login', methods=['POST'])
def login():
    """Вход в систему"""
    data = request.json
    role = data.get("role", "")
    password = data.get("password", "")
    
    if role not in ROLES:
        return jsonify({"error": "Неизвестная роль"}), 400
    
    if password != ROLES[role]["password"]:
        return jsonify({"error": "Неверный пароль"}), 400
    
    session['user_role'] = role
    session.permanent = True
    
    return jsonify({"message": f"Добро пожаловать, {role}!"})


@app.route('/logout', methods=['POST'])
def logout():
    """Выход из системы"""
    session.clear()
    return jsonify({"message": "Вы вышли из системы"})


@app.route('/api/check-auth', methods=['GET'])
def check_auth():
    """Проверка авторизации"""
    if 'user_role' in session:
        return jsonify({
            "authenticated": True,
            "role": session['user_role'],
            "icon": ROLES[session['user_role']]["icon"]
        })
    return jsonify({"authenticated": False})


# ============================================================================
# ОСНОВНАЯ СТРАНИЦА
# ============================================================================

@app.route('/')
def index():
    """Главная страница"""
    current_role = session.get('user_role')
    
    if not current_role:
        return render_template('index.html', 
                             projects=[], 
                             doc_types=data_model.DOCUMENT_TYPES, 
                             current_role=None, 
                             ROLES=ROLES, 
                             users=[],
                             authenticated=False,
                             chart_data={"labels": [], "risks": [], "colors": []})
    
    user_permissions = ROLES.get(current_role, {}).get("permissions", [])
    data = data_model.load_data()
    users = data.get("users", [])
    projects = []
    
    for p_data in data.get("projects", []):
        project_perms = p_data.get("permissions", {})
        user_perms = project_perms.get("user_permissions", {})
        
        # Определяем права текущего пользователя для этого проекта
        user_role = current_role
        user_id = None
        for u in users:
            if u.get("role") == user_role:
                user_id = u["id"]
                break
        
        # Проверяем индивидуальные права пользователя
        individual_perms = user_perms.get(str(user_id), None) if user_id else None
        
        if individual_perms:
            # Есть индивидуальные права - используем их
            can_view = individual_perms.get("visible", False)
            can_edit = individual_perms.get("editable", False)
        else:
            # Нет индивидуальных прав - используем общие
            can_view = project_perms.get("visible", False)
            can_edit = project_perms.get("editable", False)
        
        # Админ видит и может всё
        if "admin" in user_permissions:
            can_view = True
            can_edit = True
        
        # Если нет прав на просмотр - пропускаем проект
        if not can_view:
            continue
        
        # Получаем список пользователей проекта
        project_users_list = p_data.get("permissions", {}).get("project_users", [])
        project_users_data = [u for u in users if u["id"] in project_users_list]
        
        docs_list = []
        for i, doc in enumerate(p_data.get("documents", [])):
            docs_list.append({
                "index": i,
                "name": doc.get("name", "Без названия"),
                "type": doc.get("type", ""),
                "date": doc.get("date", ""),
                "content": doc.get("content", ""),
                "quality_score": doc.get("quality_score"),
            })
        
        project_info = {
            "id": p_data["id"],
            "name": p_data["name"],
            "impact": p_data["impact"],
            "doc_count": len(docs_list),
            "final_risk": p_data.get("final_risk"),
            "avg_system_risk": p_data.get("avg_system_risk"),
            "avg_mgmt_risk": p_data.get("avg_mgmt_risk"),
            "documents": docs_list,
            "permissions": project_perms,
            "project_users": project_users_data,  # Только пользователи проекта
            "can_edit": can_edit and ("edit" in user_permissions or "admin" in user_permissions),
            "can_delete": can_edit and ("delete" in user_permissions or "admin" in user_permissions),
            "can_create": "create" in user_permissions,
            "can_evaluate": can_view and ("view" in user_permissions),
            "can_manage_permissions": "admin" in user_permissions,
        }
        projects.append(project_info)
    
    # Подготовка данных для диаграммы
    chart_data = {
        "labels": [],
        "risks": [],
        "colors": []
    }
    
    for p in projects:
        if p["final_risk"] is not None:
            chart_data["labels"].append(p["name"])
            chart_data["risks"].append(p["final_risk"])
            # Цвет в зависимости от риска
            if p["final_risk"] < 0.3:
                chart_data["colors"].append("#28a745")  # зелёный
            elif p["final_risk"] < 0.6:
                chart_data["colors"].append("#ffc107")  # жёлтый
            else:
                chart_data["colors"].append("#dc3545")  # красный
    
    return render_template('index.html', 
                         projects=projects, 
                          doc_types=data_model.DOCUMENT_TYPES,
                         current_role=current_role, 
                         ROLES=ROLES, 
                         users=users,
                         authenticated=True,
                         chart_data=chart_data)


# ============================================================================
# API: ПОЛЬЗОВАТЕЛИ
# ============================================================================

@app.route('/api/users', methods=['GET'])
@require_permission("admin")
def get_users():
    data = data_model.load_data()
    return jsonify({"users": data.get("users", [])})


@app.route('/api/users', methods=['POST'])
@require_permission("admin")
def create_user():
    data = request.json
    username = data.get("name", "").strip()
    role = data.get("role", "")
    
    if not username:
        return jsonify({"error": "Введите имя"}), 400
    if role not in ROLES:
        return jsonify({"error": "Неизвестная роль"}), 400
    
    projects_data = data_model.load_data()
    users = projects_data.get("users", [])
    user_id = len(users) + 1
    
    users.append({"id": user_id, "name": username, "role": role})
    projects_data["users"] = users
    data_model.save_data(projects_data)
    
    return jsonify({"id": user_id, "message": f"Пользователь '{username}' создан"})


@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@require_permission("admin")
def delete_user(user_id):
    projects_data = data_model.load_data()
    projects_data["users"] = [u for u in projects_data.get("users", []) if u["id"] != user_id]
    data_model.save_data(projects_data)
    return jsonify({"message": "Пользователь удалён"})


# ============================================================================
# API: ПРОЕКТЫ
# ============================================================================

@app.route('/api/projects', methods=['POST'])
@require_permission("create")
def create_project():
    data = request.json
    project_name = data.get("name", "").strip()
    impact = int(data.get("impact", 5))
    
    if not project_name:
        return jsonify({"error": "Введите название"}), 400
    if impact < 1 or impact > 10:
        return jsonify({"error": "Приоритет от 1 до 10"}), 400
    
    projects_data = data_model.load_data()
    project_id = len(projects_data["projects"]) + 1
    
    new_project = {
        "id": project_id,
        "name": project_name,
        "impact": impact,
        "documents": [],
        "final_risk": None,
        "permissions": {
            "visible": False,
            "editable": False,
            "user_permissions": {},
            "project_users": []  # Список user_id, имеющих доступ к этому проекту
        },
    }
    
    projects_data["projects"].append(new_project)
    data_model.save_data(projects_data)
    
    return jsonify({"id": project_id, "message": f"Проект '{project_name}' создан"})


@app.route('/api/projects/<int:project_id>', methods=['DELETE'])
@require_permission("delete")
def delete_project(project_id):
    projects_data = data_model.load_data()
    projects_data["projects"] = [p for p in projects_data["projects"] if p["id"] != project_id]
    data_model.save_data(projects_data)
    return jsonify({"message": "Проект удалён"})


@app.route('/api/projects/<int:project_id>', methods=['PUT'])
@require_permission("edit")
def update_project(project_id):
    data = request.json
    impact = int(data.get("impact", 5))
    
    if impact < 1 or impact > 10:
        return jsonify({"error": "Приоритет от 1 до 10"}), 400
    
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    project["impact"] = impact
    project["final_risk"] = None
    data_model.save_data(projects_data)
    
    return jsonify({"message": "Приоритет обновлён"})


@app.route('/api/projects/<int:project_id>/permissions', methods=['PUT'])
@require_permission("admin")
def update_project_permissions(project_id):
    data = request.json
    visible = data.get("visible", False)
    editable = data.get("editable", False)
    
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    project["permissions"]["visible"] = visible
    project["permissions"]["editable"] = editable
    project["final_risk"] = None
    data_model.save_data(projects_data)
    
    return jsonify({"message": "Общие разрешения обновлены"})


@app.route('/api/projects/<int:project_id>/user-permissions', methods=['PUT'])
@require_permission("admin")
def update_user_permissions(project_id):
    """Обновление индивидуальных разрешений пользователя для проекта"""
    data = request.json
    user_id = str(data.get("user_id"))
    visible = data.get("visible", False)
    editable = data.get("editable", False)
    
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    # Получаем текущие user_permissions или создаём новый словарь
    user_perms = project["permissions"].get("user_permissions", {})
    
    if visible or editable:
        # Устанавливаем индивидуальные права
        user_perms[user_id] = {"visible": visible, "editable": editable}
    else:
        # Если обе галочки сняты - удаляем индивидуальные права (используются общие)
        if user_id in user_perms:
            del user_perms[user_id]
    
    project["permissions"]["user_permissions"] = user_perms
    project["final_risk"] = None
    data_model.save_data(projects_data)
    
    return jsonify({"message": "Индивидуальные разрешения обновлены"})


@app.route('/api/projects/<int:project_id>/add-user/<int:user_id>', methods=['POST'])
@require_permission("admin")
def add_user_to_project(project_id, user_id):
    """Добавить пользователя в проект"""
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    project_users = project["permissions"].get("project_users", [])
    
    if user_id not in project_users:
        project_users.append(user_id)
        project["permissions"]["project_users"] = project_users
        data_model.save_data(projects_data)
    
    return jsonify({"message": "Пользователь добавлен в проект"})


@app.route('/api/projects/<int:project_id>/remove-user/<int:user_id>', methods=['DELETE'])
@require_permission("admin")
def remove_user_from_project(project_id, user_id):
    """Удалить пользователя из проекта"""
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    project_users = project["permissions"].get("project_users", [])
    project["permissions"]["project_users"] = [uid for uid in project_users if uid != user_id]
    data_model.save_data(projects_data)
    
    return jsonify({"message": "Пользователь удалён из проекта"})


# ============================================================================
# API: ДОКУМЕНТЫ
# ============================================================================

@app.route('/api/projects/<int:project_id>/documents', methods=['POST'])
@require_permission("edit")
def add_document(project_id):
    data = request.json
    doc_type = data.get("type")
    doc_name = data.get("name", "").strip()
    content = data.get("content", "")
    
    # Если есть загруженный файл - извлекаем текст
    if 'file' in request.files:
        file = request.files['file']
        if file and file.filename.endswith('.docx'):
            try:
                doc = docx.Document(file)
                content = '\n'.join([para.text for para in doc.paragraphs])
                if not doc_name:
                    doc_name = os.path.splitext(file.filename)[0]
            except Exception as e:
                return jsonify({"error": f"Ошибка чтения файла: {str(e)}"}), 400
    
    if not doc_type or not content:
        return jsonify({"error": "Выберите тип и добавьте содержимое"}), 400
    
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    project["documents"].append({
        "name": doc_name,
        "type": doc_type,
        "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "content": content,
        "quality_score": None,
    })
    
    data_model.save_data(projects_data)
    return jsonify({"message": "Документ добавлен"})


@app.route('/api/projects/<int:project_id>/documents/<int:doc_index>', methods=['DELETE'])
@require_permission("edit")
def delete_document(project_id, doc_index):
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    
    if 0 <= doc_index < len(project["documents"]):
        project["documents"].pop(doc_index)
        data_model.save_data(projects_data)
    
    return jsonify({"message": "Документ удалён"})


@app.route('/api/projects/<int:project_id>/documents/<int:doc_index>', methods=['PUT'])
@require_permission("edit")
def edit_document(project_id, doc_index):
    data = request.json
    doc_name = data.get("name", "").strip()
    doc_type = data.get("type")
    content = data.get("content", "")
    
    if not doc_type or not content:
        return jsonify({"error": "Заполните тип и содержимое"}), 400
    
    projects_data = data_model.load_data()
    project = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
    
    if not project:
        return jsonify({"error": "Проект не найден"}), 404
    if not 0 <= doc_index < len(project["documents"]):
        return jsonify({"error": "Документ не найден"}), 404
    
    old_date = project["documents"][doc_index].get("date", "")
    
    project["documents"][doc_index]["name"] = doc_name or f"Документ {doc_index + 1}"
    project["documents"][doc_index]["type"] = doc_type
    project["documents"][doc_index]["content"] = content
    project["documents"][doc_index]["date"] = old_date
    project["documents"][doc_index]["quality_score"] = None
    
    data_model.save_data(projects_data)
    return jsonify({"message": "Документ обновлён"})


# ============================================================================
# API: ЗАГРУЗКА ФАЙЛОВ
# ============================================================================

@app.route('/api/files', methods=['GET'])
@require_permission("view")
def get_uploaded_files():
    """Получить список загруженных файлов"""
    files = []
    for filename in os.listdir(app.config['UPLOAD_FOLDER']):
        if filename.endswith('.docx'):
            files.append(filename)
    return jsonify({"files": files})


@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# ============================================================================
# API: ОЦЕНКА РИСКОВ
# ============================================================================

@app.route('/api/projects/<int:project_id>/evaluate', methods=['POST'])
@require_permission("view")
def evaluate_project(project_id):
    try:
        projects_data = data_model.load_data()
        project_data = next((p for p in projects_data["projects"] if p["id"] == project_id), None)
        
        if not project_data:
            return jsonify({"error": "Проект не найден"}), 404
        if not project_data.get("documents"):
            return jsonify({"error": "Добавьте хотя бы один документ"}), 400
        
        from model import Project
        proj = Project(project_data["name"], project_data["impact"])
        
        for doc in project_data["documents"]:
            proj.add_document(doc["type"], doc["content"])
        
        results = proj.calculate_risk(data_model.model)
        
        if not results:
            return jsonify({"error": "Ошибка расчёта"}), 500
        
        project_data["final_risk"] = results["final_risk"]
        project_data["avg_system_risk"] = results["avg_system_risk"]
        project_data["avg_mgmt_risk"] = results["avg_mgmt_risk"]
        
        for i, doc in enumerate(project_data["documents"]):
            if i < len(results["documents"]):
                doc["quality_score"] = results["documents"][i]["quality_score"]
        
        data_model.save_data(projects_data)
        return jsonify(results)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ============================================================================
# ЗАПУСК
# ============================================================================

if __name__ == '__main__':
    app.run(debug=True, port=5000)
