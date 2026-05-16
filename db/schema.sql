-- SimuWork Database Schema

PRAGMA foreign_keys = ON;

-- ═══════════════════════════════════
--  USERS (employees / students / supervisors / admins)
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    email       TEXT    NOT NULL UNIQUE,
    password    TEXT    NOT NULL,
    role        TEXT    NOT NULL CHECK(role IN ('student','supervisor','admin')),
    track       TEXT,               -- for students: web, db, ai, mobile, security, cloud
    dept_id     INTEGER REFERENCES departments(id),
    avatar_initials TEXT,
    is_active   INTEGER DEFAULT 1,
    created_at  TEXT    DEFAULT (datetime('now')),
    updated_at  TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  DEPARTMENTS
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS departments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    track_key   TEXT    NOT NULL UNIQUE,   -- web, db, ai, mobile, security, cloud
    icon        TEXT,
    description TEXT,
    created_at  TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  PROJECTS
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS projects (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    description     TEXT,
    track           TEXT    NOT NULL,
    dept_id         INTEGER REFERENCES departments(id),
    supervisor_id   INTEGER REFERENCES users(id),
    status          TEXT    DEFAULT 'active' CHECK(status IN ('active','pending_review','completed','archived')),
    deadline        TEXT,
    created_at      TEXT    DEFAULT (datetime('now')),
    updated_at      TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  WORKS_ON  (student ↔ project assignment)
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS works_on (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES users(id),
    project_id  INTEGER NOT NULL REFERENCES projects(id),
    progress    INTEGER DEFAULT 0 CHECK(progress BETWEEN 0 AND 100),
    joined_at   TEXT    DEFAULT (datetime('now')),
    UNIQUE(student_id, project_id)
);

-- ═══════════════════════════════════
--  TASKS
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      INTEGER NOT NULL REFERENCES projects(id),
    assigned_to     INTEGER NOT NULL REFERENCES users(id),
    assigned_by     INTEGER NOT NULL REFERENCES users(id),
    title           TEXT    NOT NULL,
    description     TEXT,
    priority        TEXT    DEFAULT 'medium' CHECK(priority IN ('high','medium','low')),
    status          TEXT    DEFAULT 'pending' CHECK(status IN ('pending','in_progress','done')),
    due_date        TEXT,
    estimated_hours INTEGER DEFAULT 0,
    created_at      TEXT    DEFAULT (datetime('now')),
    updated_at      TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  WORK_HOURS  (hour logging per student/project)
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS work_hours (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES users(id),
    project_id  INTEGER NOT NULL REFERENCES projects(id),
    hours       REAL    NOT NULL CHECK(hours > 0),
    note        TEXT,
    logged_at   TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  FEEDBACK  (supervisor → student)
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS feedback (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    supervisor_id   INTEGER NOT NULL REFERENCES users(id),
    student_id      INTEGER NOT NULL REFERENCES users(id),
    project_id      INTEGER REFERENCES projects(id),
    rating          INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    comment         TEXT,
    created_at      TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  NOTIFICATIONS
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS notifications (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    title       TEXT    NOT NULL,
    body        TEXT,
    type        TEXT    DEFAULT 'info',   -- info, success, warning, error
    is_read     INTEGER DEFAULT 0,
    created_at  TEXT    DEFAULT (datetime('now'))
);

-- ═══════════════════════════════════
--  PORTFOLIO  (student showcase)
-- ═══════════════════════════════════
CREATE TABLE IF NOT EXISTS portfolio (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  INTEGER NOT NULL REFERENCES users(id),
    project_id  INTEGER REFERENCES projects(id),
    title       TEXT    NOT NULL,
    description TEXT,
    tech_stack  TEXT,                      -- JSON array stored as text
    created_at  TEXT    DEFAULT (datetime('now'))
);

-- INDEXES for performance
CREATE INDEX IF NOT EXISTS idx_users_email      ON users(email);
CREATE INDEX IF NOT EXISTS idx_works_on_student ON works_on(student_id);
CREATE INDEX IF NOT EXISTS idx_tasks_assigned   ON tasks(assigned_to);
CREATE INDEX IF NOT EXISTS idx_hours_student    ON work_hours(student_id);
CREATE INDEX IF NOT EXISTS idx_feedback_student ON feedback(student_id);
CREATE INDEX IF NOT EXISTS idx_notif_user       ON notifications(user_id);
