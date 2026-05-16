# SimuWork — Backend API

## تشغيل المشروع

```bash
# 1. تثبيت المكتبات
pip install -r requirements.txt

# 2. تهيئة قاعدة البيانات (مرة واحدة فقط)
python3 db/init_db.py

# 3. تشغيل السيرفر
python3 app.py
# أو إذا كنت تستخدم بيئة استضافة تدعم متغير PORT:
# PORT=5000 python3 app.py
```

## حسابات الاختبار

| البريد | كلمة المرور | الدور |
|--------|-------------|-------|
| admin@simuwork.com | admin123 | مدير النظام |
| super@simuwork.com | super123 | مشرف |
| ahmed@simuwork.com | student123 | طالب |
| youssef@simuwork.com | student123 | طالب |

---

## هيكل قاعدة البيانات

```
users          — المستخدمون (طلاب / مشرفون / إدارة)
departments    — الأقسام والمسارات التقنية
projects       — المشاريع
works_on       — ربط الطلاب بالمشاريع + التقدم
tasks          — المهام المُكلَّفة
work_hours     — ساعات العمل المسجّلة
feedback       — تقييمات المشرف
notifications  — الإشعارات
portfolio      — بورتفوليو الطالب
```

---

## API Reference

### Auth

| Method | Endpoint | الوصف |
|--------|----------|-------|
| POST | `/api/auth/login` | تسجيل الدخول |
| POST | `/api/auth/register` | إنشاء حساب |
| GET | `/api/auth/me` | بيانات المستخدم الحالي |

**مثال — Login:**
```json
POST /api/auth/login
{"email": "ahmed@simuwork.com", "password": "student123"}

Response:
{"status":"ok", "data": {"token": "JWT...", "user": {...}}}
```

**استخدام التوكن:**
```
Authorization: Bearer <token>
```

---

### Users — إدارة المستخدمين (admin/supervisor)

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/users` | كل المستخدمين `?role=student` |
| GET | `/api/users/:id` | مستخدم معين |
| PUT | `/api/users/:id` | تعديل (admin) |
| DELETE | `/api/users/:id` | حذف منطقي (admin) |

---

### Projects — المشاريع

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/projects` | مشاريعي (حسب الدور) |
| GET | `/api/projects/:id` | تفاصيل مشروع + طلاب + مهام |
| POST | `/api/projects` | إنشاء مشروع (supervisor/admin) |
| POST | `/api/projects/:id/assign` | تعيين طالب لمشروع |
| PUT | `/api/projects/:id/progress` | تحديث نسبة التقدم |

---

### Tasks — المهام

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/tasks` | مهامي (حسب الدور) |
| POST | `/api/tasks` | إنشاء مهمة جديدة |
| PUT | `/api/tasks/:id` | تعديل / تغيير الحالة |
| DELETE | `/api/tasks/:id` | حذف مهمة |

**مثال — إنشاء مهمة:**
```json
POST /api/tasks
{
  "project_id": 1,
  "assigned_to": 3,
  "title": "تصميم صفحة Dashboard",
  "priority": "high",
  "due_date": "2025-05-25",
  "estimated_hours": 5
}
```

---

### Work Hours — ساعات العمل

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/hours` | سجل الساعات |
| POST | `/api/hours` | تسجيل ساعات جديدة |

---

### Feedback — التقييمات

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/feedback` | تقييماتي |
| POST | `/api/feedback` | إضافة تقييم (supervisor) |

---

### Departments — الأقسام

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/departments` | كل الأقسام + إحصاءات |
| POST | `/api/departments` | إنشاء قسم (admin) |

---

### Dashboard Stats — إحصاءات لوحة التحكم

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/stats/student` | إحصاءات الطالب |
| GET | `/api/stats/supervisor` | إحصاءات المشرف |
| GET | `/api/stats/admin` | إحصاءات الإدارة |

---

### Notifications & Portfolio

| Method | Endpoint | الوصف |
|--------|----------|-------|
| GET | `/api/notifications` | إشعاراتي |
| PUT | `/api/notifications/read` | تحديد الكل كمقروء |
| GET | `/api/portfolio` | بورتفوليو |
| POST | `/api/portfolio` | إضافة للبورتفوليو |

---

## استجابة API الموحّدة

```json
{
  "status": "ok" | "error",
  "message": "رسالة",
  "data": { ... }
}
```

## رموز HTTP

| الكود | المعنى |
|-------|--------|
| 200 | نجاح |
| 201 | تم الإنشاء |
| 400 | خطأ في البيانات |
| 401 | غير مصادق |
| 403 | غير مصرح |
| 404 | غير موجود |
