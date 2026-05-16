"""
SimuWork Backend — Flask REST API
Run: python3 app.py
Base URL: http://localhost:5000/api
"""

import os, sqlite3, json
from datetime import timedelta
from functools import wraps

from flask import Flask, request, jsonify, g
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt_identity, get_jwt
)
import bcrypt

# ─── App setup ───────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder='public', static_url_path='')
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'simuwork-secret-key-2025-change-in-prod')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=7)

CORS(app, resources={r"/api/*": {"origins": "*"}})
jwt = JWTManager(app)

DB_PATH = os.path.join(os.path.dirname(__file__), 'simuwork.db')


# ─── DB helpers ──────────────────────────────────────────────────────────────
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop('db', None)
    if db:
        db.close()


def query(sql, params=(), one=False):
    cur = get_db().execute(sql, params)
    rows = cur.fetchall()
    return (dict(rows[0]) if rows else None) if one else [dict(r) for r in rows]


def execute(sql, params=()):
    db = get_db()
    cur = db.execute(sql, params)
    db.commit()
    return cur.lastrowid


def ok(data=None, msg="success", code=200):
    return jsonify({"status": "ok", "message": msg, "data": data}), code


def err(msg="error", code=400):
    return jsonify({"status": "error", "message": msg}), code


# ─── Auth decorators ─────────────────────────────────────────────────────────
def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            if claims.get('role') not in roles:
                return err("غير مصرح لك بهذا الإجراء", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


# ════════════════════════════════════════════════════════════════════════════
#  AUTH ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''

    user = query("SELECT * FROM users WHERE email=? AND is_active=1", (email,), one=True)
    if not user:
        return err("البريد الإلكتروني أو كلمة المرور غير صحيحة", 401)

    if not bcrypt.checkpw(password.encode(), user['password'].encode()):
        return err("البريد الإلكتروني أو كلمة المرور غير صحيحة", 401)

    token = create_access_token(
        identity=str(user['id']),
        additional_claims={'role': user['role'], 'name': user['name']}
    )
    user.pop('password', None)
    return ok({'token': token, 'user': user})


@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    name     = (data.get('name') or '').strip()
    email    = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    role     = data.get('role', 'student')
    track    = data.get('track')

    if not name or not email or not password:
        return err("الاسم والبريد وكلمة المرور مطلوبة")
    if role not in ('student', 'supervisor', 'admin'):
        return err("دور غير صالح")

    if query("SELECT id FROM users WHERE email=?", (email,), one=True):
        return err("البريد الإلكتروني مستخدم بالفعل")

    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    initials = ''.join(p[0].upper() for p in name.split()[:2])
    dept_row = query("SELECT id FROM departments WHERE track_key=?", (track,), one=True) if track else None
    dept_id = dept_row['id'] if dept_row else None

    uid = execute(
        "INSERT INTO users(name,email,password,role,track,dept_id,avatar_initials) VALUES(?,?,?,?,?,?,?)",
        (name, email, hashed, role, track, dept_id, initials)
    )
    user = query("SELECT id,name,email,role,track,dept_id,avatar_initials,created_at FROM users WHERE id=?", (uid,), one=True)
    token = create_access_token(
        identity=str(uid),
        additional_claims={'role': role, 'name': name}
    )
    return ok({'token': token, 'user': user}, "تم إنشاء الحساب بنجاح", 201)


@app.route('/api/auth/me', methods=['GET'])
@jwt_required()
def me():
    uid = int(get_jwt_identity())
    user = query(
        "SELECT id,name,email,role,track,dept_id,avatar_initials,is_active,created_at FROM users WHERE id=?",
        (uid,), one=True
    )
    if not user:
        return err("المستخدم غير موجود", 404)
    return ok(user)


# ════════════════════════════════════════════════════════════════════════════
#  USERS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/users', methods=['GET'])
@role_required('admin', 'supervisor')
def list_users():
    role_filter = request.args.get('role')
    if role_filter:
        users = query(
            "SELECT id,name,email,role,track,dept_id,avatar_initials,is_active,created_at FROM users WHERE role=?",
            (role_filter,)
        )
    else:
        users = query(
            "SELECT id,name,email,role,track,dept_id,avatar_initials,is_active,created_at FROM users"
        )
    return ok(users)


@app.route('/api/users/<int:uid>', methods=['GET'])
@jwt_required()
def get_user(uid):
    me_id = int(get_jwt_identity())
    claims = get_jwt()
    if me_id != uid and claims['role'] not in ('admin', 'supervisor'):
        return err("غير مصرح", 403)
    user = query(
        "SELECT id,name,email,role,track,dept_id,avatar_initials,is_active,created_at FROM users WHERE id=?",
        (uid,), one=True
    )
    if not user:
        return err("المستخدم غير موجود", 404)
    return ok(user)


@app.route('/api/users/<int:uid>', methods=['PUT'])
@role_required('admin')
def update_user(uid):
    data = request.get_json()
    fields, vals = [], []
    for col in ('name', 'email', 'role', 'track', 'is_active'):
        if col in data:
            fields.append(f"{col}=?")
            vals.append(data[col])
    if not fields:
        return err("لا توجد بيانات للتحديث")
    vals.append(uid)
    execute(f"UPDATE users SET {','.join(fields)}, updated_at=datetime('now') WHERE id=?", vals)
    return ok(msg="تم التحديث")


@app.route('/api/users/<int:uid>', methods=['DELETE'])
@role_required('admin')
def delete_user(uid):
    execute("UPDATE users SET is_active=0 WHERE id=?", (uid,))
    return ok(msg="تم الحذف")


# ════════════════════════════════════════════════════════════════════════════
#  DEPARTMENTS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/departments', methods=['GET'])
@jwt_required()
def list_departments():
    depts = query("SELECT * FROM departments")
    # enrich with counts
    for d in depts:
        d['student_count'] = query(
            "SELECT COUNT(*) as c FROM users WHERE dept_id=? AND role='student'",
            (d['id'],), one=True
        )['c']
        d['project_count'] = query(
            "SELECT COUNT(*) as c FROM projects WHERE dept_id=?",
            (d['id'],), one=True
        )['c']
    return ok(depts)


@app.route('/api/departments', methods=['POST'])
@role_required('admin')
def create_department():
    data = request.get_json()
    did = execute(
        "INSERT INTO departments(name, track_key, icon, description) VALUES(?,?,?,?)",
        (data['name'], data['track_key'], data.get('icon','📁'), data.get('description',''))
    )
    return ok({'id': did}, "تم إنشاء القسم", 201)


# ════════════════════════════════════════════════════════════════════════════
#  PROJECTS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/projects', methods=['GET'])
@jwt_required()
def list_projects():
    uid   = int(get_jwt_identity())
    role  = get_jwt()['role']
    track = request.args.get('track')

    if role == 'student':
        sql = """
            SELECT p.*, w.progress, d.name as dept_name, u.name as supervisor_name
            FROM projects p
            JOIN works_on w ON w.project_id=p.id AND w.student_id=?
            LEFT JOIN departments d ON d.id=p.dept_id
            LEFT JOIN users u ON u.id=p.supervisor_id
        """
        rows = query(sql, (uid,))
    elif role == 'supervisor':
        sql = """
            SELECT p.*, d.name as dept_name
            FROM projects p
            LEFT JOIN departments d ON d.id=p.dept_id
            WHERE p.supervisor_id=?
        """
        rows = query(sql, (uid,))
    else:  # admin
        sql = """
            SELECT p.*, d.name as dept_name, u.name as supervisor_name
            FROM projects p
            LEFT JOIN departments d ON d.id=p.dept_id
            LEFT JOIN users u ON u.id=p.supervisor_id
        """
        rows = query(sql)

    if track:
        rows = [r for r in rows if r.get('track') == track]

    return ok(rows)


@app.route('/api/projects/<int:pid>', methods=['GET'])
@jwt_required()
def get_project(pid):
    proj = query(
        """SELECT p.*, d.name as dept_name, u.name as supervisor_name
           FROM projects p
           LEFT JOIN departments d ON d.id=p.dept_id
           LEFT JOIN users u ON u.id=p.supervisor_id
           WHERE p.id=?""",
        (pid,), one=True
    )
    if not proj:
        return err("المشروع غير موجود", 404)

    # students on this project
    proj['students'] = query(
        """SELECT u.id, u.name, u.avatar_initials, w.progress
           FROM works_on w JOIN users u ON u.id=w.student_id
           WHERE w.project_id=?""",
        (pid,)
    )
    # tasks
    proj['tasks'] = query(
        """SELECT t.*, u.name as assignee_name
           FROM tasks t JOIN users u ON u.id=t.assigned_to
           WHERE t.project_id=?""",
        (pid,)
    )
    return ok(proj)


@app.route('/api/projects', methods=['POST'])
@role_required('supervisor', 'admin')
def create_project():
    data  = request.get_json()
    uid   = int(get_jwt_identity())
    role  = get_jwt()['role']
    sup_id = uid if role == 'supervisor' else data.get('supervisor_id', uid)

    pid = execute(
        """INSERT INTO projects(title, description, track, dept_id, supervisor_id, status, deadline)
           VALUES (?,?,?,?,?,?,?)""",
        (data['title'], data.get('description',''), data['track'],
         data.get('dept_id'), sup_id,
         data.get('status','active'), data.get('deadline'))
    )
    return ok({'id': pid}, "تم إنشاء المشروع", 201)


@app.route('/api/projects/<int:pid>/assign', methods=['POST'])
@role_required('supervisor', 'admin')
def assign_student(pid):
    data = request.get_json()
    student_id = data.get('student_id')
    if not student_id:
        return err("student_id مطلوب")
    try:
        execute(
            "INSERT INTO works_on(student_id, project_id) VALUES(?,?)",
            (student_id, pid)
        )
    except sqlite3.IntegrityError:
        return err("الطالب مسجّل في هذا المشروع بالفعل")
    return ok(msg="تم التكليف")


@app.route('/api/projects/<int:pid>/progress', methods=['PUT'])
@jwt_required()
def update_progress(pid):
    uid  = int(get_jwt_identity())
    data = request.get_json()
    progress = data.get('progress', 0)
    execute(
        "UPDATE works_on SET progress=? WHERE student_id=? AND project_id=?",
        (progress, uid, pid)
    )
    return ok(msg="تم تحديث التقدم")


# ════════════════════════════════════════════════════════════════════════════
#  TASKS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/tasks', methods=['GET'])
@jwt_required()
def list_tasks():
    uid  = int(get_jwt_identity())
    role = get_jwt()['role']

    if role == 'student':
        tasks = query(
            """SELECT t.*, p.title as project_title, u.name as assigned_by_name
               FROM tasks t
               JOIN projects p ON p.id=t.project_id
               JOIN users u ON u.id=t.assigned_by
               WHERE t.assigned_to=?
               ORDER BY t.created_at DESC""",
            (uid,)
        )
    elif role == 'supervisor':
        tasks = query(
            """SELECT t.*, p.title as project_title, u.name as assignee_name
               FROM tasks t
               JOIN projects p ON p.id=t.project_id
               JOIN users u ON u.id=t.assigned_to
               WHERE t.assigned_by=?
               ORDER BY t.created_at DESC""",
            (uid,)
        )
    else:
        tasks = query(
            """SELECT t.*, p.title as project_title, u.name as assignee_name
               FROM tasks t
               JOIN projects p ON p.id=t.project_id
               JOIN users u ON u.id=t.assigned_to
               ORDER BY t.created_at DESC"""
        )
    return ok(tasks)


@app.route('/api/tasks', methods=['POST'])
@role_required('supervisor', 'admin')
def create_task():
    data = request.get_json()
    uid  = int(get_jwt_identity())
    required = ('project_id', 'assigned_to', 'title')
    if not all(data.get(f) for f in required):
        return err(f"الحقول المطلوبة: {', '.join(required)}")

    tid = execute(
        """INSERT INTO tasks
           (project_id, assigned_to, assigned_by, title, description,
            priority, due_date, estimated_hours)
           VALUES (?,?,?,?,?,?,?,?)""",
        (data['project_id'], data['assigned_to'], uid,
         data['title'], data.get('description',''),
         data.get('priority','medium'), data.get('due_date'),
         data.get('estimated_hours', 0))
    )
    # notify the student
    execute(
        "INSERT INTO notifications(user_id, title, body, type) VALUES(?,?,?,?)",
        (data['assigned_to'], "مهمة جديدة! 📋",
         f"تم تكليفك بمهمة: {data['title']}", "info")
    )
    return ok({'id': tid}, "تم إنشاء المهمة", 201)


@app.route('/api/tasks/<int:tid>', methods=['PUT'])
@jwt_required()
def update_task(tid):
    uid  = int(get_jwt_identity())
    role = get_jwt()['role']
    data = request.get_json()

    task = query("SELECT * FROM tasks WHERE id=?", (tid,), one=True)
    if not task:
        return err("المهمة غير موجودة", 404)

    # student can only update status
    if role == 'student':
        if task['assigned_to'] != uid:
            return err("غير مصرح", 403)
        if 'status' in data:
            execute("UPDATE tasks SET status=?, updated_at=datetime('now') WHERE id=?",
                    (data['status'], tid))
        return ok(msg="تم التحديث")

    fields, vals = [], []
    for col in ('title','description','priority','status','due_date','estimated_hours'):
        if col in data:
            fields.append(f"{col}=?"); vals.append(data[col])
    if fields:
        vals.append(tid)
        execute(f"UPDATE tasks SET {','.join(fields)}, updated_at=datetime('now') WHERE id=?", vals)
    return ok(msg="تم التحديث")


@app.route('/api/tasks/<int:tid>', methods=['DELETE'])
@role_required('supervisor', 'admin')
def delete_task(tid):
    execute("DELETE FROM tasks WHERE id=?", (tid,))
    return ok(msg="تم الحذف")


# ════════════════════════════════════════════════════════════════════════════
#  WORK HOURS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/hours', methods=['GET'])
@jwt_required()
def list_hours():
    uid  = int(get_jwt_identity())
    role = get_jwt()['role']

    if role == 'student':
        rows = query(
            """SELECT w.*, p.title as project_title
               FROM work_hours w JOIN projects p ON p.id=w.project_id
               WHERE w.student_id=?
               ORDER BY w.logged_at DESC""",
            (uid,)
        )
        total = sum(r['hours'] for r in rows)
        by_project = {}
        for r in rows:
            pid = r['project_id']
            by_project.setdefault(pid, {'project_title': r['project_title'], 'hours': 0})
            by_project[pid]['hours'] += r['hours']
        return ok({'logs': rows, 'total': total, 'by_project': list(by_project.values())})

    elif role == 'supervisor':
        rows = query(
            """SELECT w.*, u.name as student_name, p.title as project_title
               FROM work_hours w
               JOIN users u ON u.id=w.student_id
               JOIN projects p ON p.id=w.project_id
               WHERE p.supervisor_id=?
               ORDER BY w.logged_at DESC""",
            (uid,)
        )
    else:
        rows = query(
            """SELECT w.*, u.name as student_name, p.title as project_title
               FROM work_hours w
               JOIN users u ON u.id=w.student_id
               JOIN projects p ON p.id=w.project_id
               ORDER BY w.logged_at DESC"""
        )
    return ok(rows)


@app.route('/api/hours', methods=['POST'])
@role_required('student')
def log_hours():
    uid  = int(get_jwt_identity())
    data = request.get_json()
    project_id = data.get('project_id')
    hours      = data.get('hours')

    if not project_id or not hours:
        return err("project_id وhours مطلوبان")
    if float(hours) <= 0:
        return err("الساعات يجب أن تكون أكبر من 0")

    # verify student is on this project
    wo = query("SELECT id FROM works_on WHERE student_id=? AND project_id=?",
               (uid, project_id), one=True)
    if not wo:
        return err("غير مسجّل في هذا المشروع")

    hid = execute(
        "INSERT INTO work_hours(student_id, project_id, hours, note) VALUES(?,?,?,?)",
        (uid, project_id, float(hours), data.get('note', ''))
    )
    return ok({'id': hid}, "تم تسجيل الساعات", 201)


# ════════════════════════════════════════════════════════════════════════════
#  FEEDBACK
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/feedback', methods=['GET'])
@jwt_required()
def list_feedback():
    uid  = int(get_jwt_identity())
    role = get_jwt()['role']

    if role == 'student':
        rows = query(
            """SELECT f.*, u.name as supervisor_name, u.avatar_initials,
                      p.title as project_title
               FROM feedback f
               JOIN users u ON u.id=f.supervisor_id
               LEFT JOIN projects p ON p.id=f.project_id
               WHERE f.student_id=?
               ORDER BY f.created_at DESC""",
            (uid,)
        )
    elif role == 'supervisor':
        rows = query(
            """SELECT f.*, u.name as student_name,
                      p.title as project_title
               FROM feedback f
               JOIN users u ON u.id=f.student_id
               LEFT JOIN projects p ON p.id=f.project_id
               WHERE f.supervisor_id=?
               ORDER BY f.created_at DESC""",
            (uid,)
        )
    else:
        rows = query(
            """SELECT f.*, s.name as student_name, sv.name as supervisor_name
               FROM feedback f
               JOIN users s ON s.id=f.student_id
               JOIN users sv ON sv.id=f.supervisor_id
               ORDER BY f.created_at DESC"""
        )
    return ok(rows)


@app.route('/api/feedback', methods=['POST'])
@role_required('supervisor', 'admin')
def create_feedback():
    uid  = int(get_jwt_identity())
    data = request.get_json()
    required = ('student_id', 'rating')
    if not all(data.get(f) for f in required):
        return err(f"الحقول المطلوبة: {', '.join(required)}")
    if not (1 <= int(data['rating']) <= 5):
        return err("التقييم بين 1 و 5")

    fid = execute(
        "INSERT INTO feedback(supervisor_id, student_id, project_id, rating, comment) VALUES(?,?,?,?,?)",
        (uid, data['student_id'], data.get('project_id'),
         int(data['rating']), data.get('comment', ''))
    )
    stars = '★' * int(data['rating'])
    execute(
        "INSERT INTO notifications(user_id, title, body, type) VALUES(?,?,?,?)",
        (data['student_id'], "تقييم جديد من المشرف ⭐",
         f"حصلت على {stars} ({data['rating']}/5)", "success")
    )
    return ok({'id': fid}, "تم إرسال التقييم", 201)


# ════════════════════════════════════════════════════════════════════════════
#  NOTIFICATIONS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/notifications', methods=['GET'])
@jwt_required()
def list_notifications():
    uid = int(get_jwt_identity())
    notifs = query(
        "SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 50",
        (uid,)
    )
    unread = sum(1 for n in notifs if not n['is_read'])
    return ok({'notifications': notifs, 'unread': unread})


@app.route('/api/notifications/read', methods=['PUT'])
@jwt_required()
def mark_read():
    uid = int(get_jwt_identity())
    execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (uid,))
    return ok(msg="تم تحديد الكل كمقروء")


# ════════════════════════════════════════════════════════════════════════════
#  PORTFOLIO
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/portfolio', methods=['GET'])
@jwt_required()
def list_portfolio():
    uid = int(get_jwt_identity())
    student_id = request.args.get('student_id', uid)
    rows = query(
        """SELECT po.*, p.title as project_title, p.status as project_status
           FROM portfolio po
           LEFT JOIN projects p ON p.id=po.project_id
           WHERE po.student_id=?
           ORDER BY po.created_at DESC""",
        (student_id,)
    )
    for r in rows:
        if r.get('tech_stack'):
            try: r['tech_stack'] = json.loads(r['tech_stack'])
            except: pass
    return ok(rows)


@app.route('/api/portfolio', methods=['POST'])
@role_required('student')
def add_portfolio():
    uid  = int(get_jwt_identity())
    data = request.get_json()
    tech = json.dumps(data.get('tech_stack', []))
    pid  = execute(
        "INSERT INTO portfolio(student_id, project_id, title, description, tech_stack) VALUES(?,?,?,?,?)",
        (uid, data.get('project_id'), data['title'], data.get('description',''), tech)
    )
    return ok({'id': pid}, "تمت الإضافة للبورتفوليو", 201)


# ════════════════════════════════════════════════════════════════════════════
#  DASHBOARD STATS
# ════════════════════════════════════════════════════════════════════════════

@app.route('/api/stats/student', methods=['GET'])
@jwt_required()
def student_stats():
    uid = int(get_jwt_identity())

    total_hours = query(
        "SELECT COALESCE(SUM(hours),0) as h FROM work_hours WHERE student_id=?",
        (uid,), one=True
    )['h']

    active_projects = query(
        """SELECT COUNT(*) as c FROM works_on w
           JOIN projects p ON p.id=w.project_id
           WHERE w.student_id=? AND p.status='active'""",
        (uid,), one=True
    )['c']

    completed_tasks = query(
        "SELECT COUNT(*) as c FROM tasks WHERE assigned_to=? AND status='done'",
        (uid,), one=True
    )['c']

    avg_rating = query(
        "SELECT ROUND(AVG(rating),1) as r FROM feedback WHERE student_id=?",
        (uid,), one=True
    )['r'] or 0

    # hours last 7 days
    weekly = query(
        """SELECT date(logged_at) as day, SUM(hours) as h
           FROM work_hours WHERE student_id=?
           AND logged_at >= date('now','-7 days')
           GROUP BY day ORDER BY day""",
        (uid,)
    )

    return ok({
        'total_hours': total_hours,
        'active_projects': active_projects,
        'completed_tasks': completed_tasks,
        'avg_rating': avg_rating,
        'weekly_hours': weekly,
    })


@app.route('/api/stats/supervisor', methods=['GET'])
@role_required('supervisor', 'admin')
def supervisor_stats():
    uid  = int(get_jwt_identity())
    role = get_jwt()['role']

    if role == 'supervisor':
        students = query(
            """SELECT DISTINCT w.student_id FROM works_on w
               JOIN projects p ON p.id=w.project_id
               WHERE p.supervisor_id=?""",
            (uid,)
        )
        student_ids = [s['student_id'] for s in students]
        total_students = len(student_ids)
        active_projects = query(
            "SELECT COUNT(*) as c FROM projects WHERE supervisor_id=? AND status='active'",
            (uid,), one=True
        )['c']
        pending_reviews = query(
            "SELECT COUNT(*) as c FROM projects WHERE supervisor_id=? AND status='pending_review'",
            (uid,), one=True
        )['c']
    else:
        total_students = query("SELECT COUNT(*) as c FROM users WHERE role='student'", one=True)['c']
        active_projects = query("SELECT COUNT(*) as c FROM projects WHERE status='active'", one=True)['c']
        pending_reviews = query("SELECT COUNT(*) as c FROM projects WHERE status='pending_review'", one=True)['c']

    return ok({
        'total_students': total_students,
        'active_projects': active_projects,
        'pending_reviews': pending_reviews,
    })


@app.route('/api/stats/admin', methods=['GET'])
@role_required('admin')
def admin_stats():
    total_users    = query("SELECT COUNT(*) as c FROM users WHERE is_active=1", one=True)['c']
    total_students = query("SELECT COUNT(*) as c FROM users WHERE role='student' AND is_active=1", one=True)['c']
    total_projects = query("SELECT COUNT(*) as c FROM projects WHERE status='completed'", one=True)['c']
    total_hours    = query("SELECT COALESCE(SUM(hours),0) as h FROM work_hours", one=True)['h']

    by_track = query(
        """SELECT track, COUNT(*) as count, COALESCE(SUM(h.total),0) as hours
           FROM users u
           LEFT JOIN (
               SELECT student_id, SUM(hours) as total FROM work_hours GROUP BY student_id
           ) h ON h.student_id=u.id
           WHERE u.role='student' AND u.is_active=1
           GROUP BY track"""
    )

    return ok({
        'total_users': total_users,
        'total_students': total_students,
        'completed_projects': total_projects,
        'total_hours': total_hours,
        'by_track': by_track,
    })


@app.route('/api/stats/public', methods=['GET'])
def public_stats():
    total_students = query("SELECT COUNT(*) as c FROM users WHERE role='student' AND is_active=1", one=True)['c']
    completed_projects = query("SELECT COUNT(*) as c FROM projects WHERE status='completed'", one=True)['c']
    total_hours = query("SELECT COALESCE(SUM(hours),0) as h FROM work_hours", one=True)['h']

    by_track = query(
        """SELECT track, COUNT(*) as count, COALESCE(SUM(h.total),0) as hours
           FROM users u
           LEFT JOIN (
               SELECT student_id, SUM(hours) as total FROM work_hours GROUP BY student_id
           ) h ON h.student_id=u.id
           WHERE u.role='student' AND u.is_active=1
           GROUP BY track"""
    )

    return ok({
        'total_students': total_students,
        'completed_projects': completed_projects,
        'total_hours': total_hours,
        'by_track': by_track,
    })


# ════════════════════════════════════════════════════════════════════════════
#  SERVE FRONTEND (static files)
# ════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return err("المسار غير موجود", 404)
    return app.send_static_file('index.html')


if __name__ == '__main__':
    host = '0.0.0.0'
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'

    print(f"\n🚀  SimuWork API running on http://{host}:{port}")
    print("📚  Endpoints:")
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
        if '/api/' in rule.rule:
            print(f"   {list(rule.methods - {'HEAD','OPTIONS'})} {rule.rule}")
    print()
    app.run(debug=debug, host=host, port=port)
