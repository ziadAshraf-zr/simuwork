"""
SimuWork — Database initialization + seed data
Run once: python3 db/init_db.py
"""

import sqlite3, bcrypt, json, os, sys

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'simuwork.db')
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), 'schema.sql')


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_pw(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def init_db():
    conn = get_conn()
    with open(SCHEMA_PATH, 'r') as f:
        conn.executescript(f.read())
    conn.commit()
    print("✅  Schema created")
    return conn


def seed(conn):
    c = conn.cursor()

    # ── Departments ──────────────────────────────────────────────────────────
    depts = [
        ("تطوير الويب",         "web",      "🌐", "تطوير مواقع وتطبيقات ويب"),
        ("قواعد البيانات",      "db",       "🗄️", "تصميم وإدارة قواعد البيانات"),
        ("الذكاء الاصطناعي",    "ai",       "🤖", "تعلم الآلة والذكاء الاصطناعي"),
        ("تطوير التطبيقات",     "mobile",   "📱", "تطبيقات الموبايل"),
        ("الأمن السيبراني",     "security", "🔒", "أمن الشبكات والمعلومات"),
        ("الحوسبة السحابية",    "cloud",    "☁️", "البنية التحتية السحابية"),
    ]
    c.executemany(
        "INSERT OR IGNORE INTO departments(name, track_key, icon, description) VALUES(?,?,?,?)",
        depts
    )
    conn.commit()

    # fetch dept ids
    dept_map = {row['track_key']: row['id']
                for row in c.execute("SELECT id, track_key FROM departments")}

    # ── Users ────────────────────────────────────────────────────────────────
    users = [
        # (name, email, plain_pw, role, track, dept_key, initials)
        ("Dr. Mahmoud Dirar",    "admin@simuwork.com",   "admin123",   "admin",      None,       None,       "MD"),
        ("Eng. Basmala Magdy",   "super@simuwork.com",   "super123",   "supervisor", None,       "web",      "BM"),
        ("Ahmed Hamza",          "ahmed@simuwork.com",   "student123", "student",    "web",      "web",      "AH"),
        ("Youssef Mostafa",      "youssef@simuwork.com", "student123", "student",    "db",       "db",       "YM"),
        ("Riad Ramadan",         "riad@simuwork.com",    "student123", "student",    "web",      "web",      "RR"),
        ("Ziad Ashraf",          "ziad@simuwork.com",    "student123", "student",    "ai",       "ai",       "ZA"),
        ("Mohammed Gharyani",    "mohammed@simuwork.com","student123", "student",    "db",       "db",       "MG"),
        ("Ahmed Elbashry",       "elbashry@simuwork.com","student123", "student",    "web",      "web",      "AE"),
        ("Ahmed Sobhi",          "sobhi@simuwork.com",   "student123", "student",    "mobile",   "mobile",   "AS"),
        ("Hamza Essam",          "hamza@simuwork.com",   "student123", "student",    "security", "security", "HE"),
    ]

    for name, email, pw, role, track, dept_key, initials in users:
        dept_id = dept_map.get(dept_key) if dept_key else None
        c.execute(
            """INSERT OR IGNORE INTO users
               (name, email, password, role, track, dept_id, avatar_initials)
               VALUES (?,?,?,?,?,?,?)""",
            (name, email, hash_pw(pw), role, track, dept_id, initials)
        )
    conn.commit()
    print("✅  Users seeded (10 users)")

    user_map = {row['email']: row['id']
                for row in c.execute("SELECT id, email FROM users")}

    # ── Projects ─────────────────────────────────────────────────────────────
    sup_id = user_map['super@simuwork.com']
    projects = [
        ("موقع إدارة المخزون",        "تطوير واجهة أمامية كاملة لنظام إدارة مخزون مع لوحة تحكم تفاعلية",    "web",      dept_map['web'],      sup_id, "active",          "2025-05-28"),
        ("DB نظام المستشفى",           "تصميم ERD وتنفيذ قاعدة بيانات كاملة لنظام إدارة مستشفى",             "db",       dept_map['db'],       sup_id, "pending_review",   "2025-05-20"),
        ("تطبيق قائمة المهام",         "تطبيق ويب تفاعلي لإدارة المهام بـ JavaScript",                       "web",      dept_map['web'],      sup_id, "completed",       "2025-05-10"),
        ("نظام تسجيل الطلاب",          "واجهة تسجيل مستخدمين مع تحقق من البيانات",                           "web",      dept_map['web'],      sup_id, "active",          "2025-06-05"),
        ("نموذج ML للتصنيف",           "بناء نموذج تصنيف بيانات بسيط باستخدام scikit-learn",                 "ai",       dept_map['ai'],       sup_id, "active",          "2025-06-10"),
        ("تصميم DB للمكتبة",           "قاعدة بيانات لنظام إدارة مكتبة مع استعلامات SQL متقدمة",              "db",       dept_map['db'],       sup_id, "active",          "2025-06-01"),
    ]
    c.executemany(
        """INSERT OR IGNORE INTO projects
           (title, description, track, dept_id, supervisor_id, status, deadline)
           VALUES (?,?,?,?,?,?,?)""",
        projects
    )
    conn.commit()

    proj_ids = [row['id'] for row in c.execute("SELECT id FROM projects ORDER BY id")]
    print(f"✅  Projects seeded ({len(proj_ids)} projects)")

    # ── Works On ─────────────────────────────────────────────────────────────
    works_on_data = [
        (user_map['ahmed@simuwork.com'],    proj_ids[0], 72),
        (user_map['ahmed@simuwork.com'],    proj_ids[1], 90),
        (user_map['ahmed@simuwork.com'],    proj_ids[2], 100),
        (user_map['youssef@simuwork.com'],  proj_ids[1], 55),
        (user_map['youssef@simuwork.com'],  proj_ids[5], 40),
        (user_map['riad@simuwork.com'],     proj_ids[0], 88),
        (user_map['riad@simuwork.com'],     proj_ids[3], 65),
        (user_map['ziad@simuwork.com'],     proj_ids[4], 30),
        (user_map['mohammed@simuwork.com'], proj_ids[5], 68),
        (user_map['elbashry@simuwork.com'], proj_ids[3], 50),
    ]
    c.executemany(
        "INSERT OR IGNORE INTO works_on(student_id, project_id, progress) VALUES(?,?,?)",
        works_on_data
    )
    conn.commit()

    # ── Tasks ────────────────────────────────────────────────────────────────
    tasks_data = [
        (proj_ids[0], user_map['ahmed@simuwork.com'],   sup_id, "تصميم صفحة الـ Dashboard",      "تصميم واجهة لوحة التحكم الرئيسية",    "high",   "pending",     "2025-05-20", 5),
        (proj_ids[0], user_map['ahmed@simuwork.com'],   sup_id, "ربط API بصفحة المنتجات",          "ربط الـ REST API بصفحة عرض المنتجات", "high",   "pending",     "2025-05-21", 4),
        (proj_ids[1], user_map['ahmed@simuwork.com'],   sup_id, "رسم ERD قاعدة البيانات",          "إنشاء مخطط ERD كامل للمستشفى",        "medium", "done",        "2025-05-15", 3),
        (proj_ids[1], user_map['youssef@simuwork.com'], sup_id, "كتابة SQL Queries للتقارير",      "استعلامات SQL للتقارير الإدارية",      "medium", "pending",     "2025-05-22", 6),
        (proj_ids[0], user_map['ahmed@simuwork.com'],   sup_id, "مراجعة الكود مع المشرف",          "جلسة code review أسبوعية",            "low",    "pending",     "2025-05-25", 2),
        (proj_ids[4], user_map['ziad@simuwork.com'],    sup_id, "تطبيق ML الأول - تصنيف بيانات",   "بناء أول نموذج تصنيف",                "high",   "in_progress", "2025-05-30", 8),
        (proj_ids[3], user_map['riad@simuwork.com'],    sup_id, "ربط REST API لصفحة التسجيل",      "ربط API تسجيل المستخدمين",            "medium", "in_progress", "2025-06-01", 5),
        (proj_ids[5], user_map['youssef@simuwork.com'], sup_id, "تصميم جداول قاعدة المكتبة",       "إنشاء هيكل الجداول والعلاقات",        "medium", "pending",     "2025-06-01", 4),
    ]
    c.executemany(
        """INSERT OR IGNORE INTO tasks
           (project_id, assigned_to, assigned_by, title, description,
            priority, status, due_date, estimated_hours)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        tasks_data
    )
    conn.commit()
    print("✅  Tasks seeded")

    # ── Work Hours ───────────────────────────────────────────────────────────
    hours_data = [
        (user_map['ahmed@simuwork.com'],    proj_ids[0], 5,  "عمل على صفحة المنتجات",        "2025-05-10"),
        (user_map['ahmed@simuwork.com'],    proj_ids[0], 4,  "تصميم الـ CSS",                "2025-05-11"),
        (user_map['ahmed@simuwork.com'],    proj_ids[1], 6,  "رسم ERD",                      "2025-05-12"),
        (user_map['ahmed@simuwork.com'],    proj_ids[0], 8,  "ربط API",                      "2025-05-13"),
        (user_map['ahmed@simuwork.com'],    proj_ids[1], 7,  "SQL Queries",                  "2025-05-14"),
        (user_map['ahmed@simuwork.com'],    proj_ids[2], 3,  "إتمام المشروع",                "2025-05-10"),
        (user_map['youssef@simuwork.com'],  proj_ids[1], 6,  "تصميم الجداول",                "2025-05-11"),
        (user_map['youssef@simuwork.com'],  proj_ids[1], 5,  "كتابة Queries",                "2025-05-13"),
        (user_map['youssef@simuwork.com'],  proj_ids[5], 4,  "ERD المكتبة",                  "2025-05-14"),
        (user_map['riad@simuwork.com'],     proj_ids[0], 9,  "HTML/CSS كامل",                "2025-05-12"),
        (user_map['riad@simuwork.com'],     proj_ids[3], 8,  "ربط API التسجيل",              "2025-05-13"),
        (user_map['ziad@simuwork.com'],     proj_ids[4], 4,  "دراسة النموذج",                "2025-05-12"),
        (user_map['mohammed@simuwork.com'], proj_ids[5], 7,  "تصميم قاعدة المكتبة",         "2025-05-11"),
        (user_map['mohammed@simuwork.com'], proj_ids[5], 5,  "الـ Foreign Keys",             "2025-05-13"),
    ]
    c.executemany(
        "INSERT INTO work_hours(student_id, project_id, hours, note, logged_at) VALUES(?,?,?,?,?)",
        hours_data
    )
    conn.commit()
    print("✅  Work hours seeded")

    # ── Feedback ─────────────────────────────────────────────────────────────
    feedback_data = [
        (sup_id, user_map['ahmed@simuwork.com'],    proj_ids[1], 5, "أحمد أبدى تقدماً ممتازاً في مشروع قاعدة البيانات. الـ ERD متقن جداً!"),
        (sup_id, user_map['ahmed@simuwork.com'],    proj_ids[0], 4, "الكود نظيف، لكن ينقصه التعليقات داخل الكود. استمر!"),
        (sup_id, user_map['riad@simuwork.com'],     proj_ids[0], 5, "رياض ممتاز، التصميم والكود على أعلى مستوى."),
        (sup_id, user_map['youssef@simuwork.com'],  proj_ids[1], 4, "يوسف يسير بخطى جيدة، أنصح بالتركيز على التوثيق."),
        (sup_id, user_map['ziad@simuwork.com'],     proj_ids[4], 2, "زياد يحتاج متابعة أكثر، التقدم بطيء نسبياً هذا الأسبوع."),
    ]
    c.executemany(
        """INSERT INTO feedback
           (supervisor_id, student_id, project_id, rating, comment)
           VALUES (?,?,?,?,?)""",
        feedback_data
    )
    conn.commit()
    print("✅  Feedback seeded")

    # ── Notifications ────────────────────────────────────────────────────────
    notifs = [
        (user_map['ahmed@simuwork.com'],   "مهمة جديدة!",           "تم تكليفك بـ: تصميم صفحة الـ Dashboard",         "info"),
        (user_map['ahmed@simuwork.com'],   "تقييم جديد من المشرف",   "حصلت على 5/5 في مشروع قاعدة البيانات 🎉",         "success"),
        (user_map['youssef@simuwork.com'], "تذكير بالموعد النهائي",  "مشروع DB نظام المستشفى يستحق قبل 22 مايو",        "warning"),
        (user_map['riad@simuwork.com'],    "تقييم جديد",             "حصلت على 5/5 من المشرف — عمل ممتاز!",            "success"),
        (user_map['ziad@simuwork.com'],    "تنبيه تقدم",             "تقدمك في مسار AI بطيء، نصيحة: زد ساعات العمل",   "warning"),
    ]
    c.executemany(
        "INSERT INTO notifications(user_id, title, body, type) VALUES(?,?,?,?)",
        notifs
    )

    # ── Portfolio ────────────────────────────────────────────────────────────
    portfolio_data = [
        (user_map['ahmed@simuwork.com'], proj_ids[2], "تطبيق قائمة المهام",  "تطبيق ويب تفاعلي",               '["HTML","CSS","JS"]'),
        (user_map['ahmed@simuwork.com'], proj_ids[1], "DB نظام المستشفى",    "قاعدة بيانات كاملة",              '["MySQL","ERD"]'),
        (user_map['riad@simuwork.com'],  proj_ids[0], "موقع إدارة المخزون",  "لوحة تحكم مع REST API",           '["HTML","CSS","JS","REST API"]'),
    ]
    c.executemany(
        "INSERT INTO portfolio(student_id, project_id, title, description, tech_stack) VALUES(?,?,?,?,?)",
        portfolio_data
    )
    conn.commit()
    print("✅  Notifications & Portfolio seeded")
    print("\n🚀  Database ready at:", DB_PATH)
    print("\n   Test accounts:")
    print("   admin@simuwork.com   / admin123   (admin)")
    print("   super@simuwork.com   / super123   (supervisor)")
    print("   ahmed@simuwork.com   / student123 (student)")


if __name__ == '__main__':
    conn = init_db()
    seed(conn)
    conn.close()
