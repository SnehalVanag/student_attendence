# from django.shortcuts import render
from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
# from django.contrib.auth.models import User
from .models import User, Student, Teacher,Classes, Attendance
from django.http import JsonResponse
from django.db import IntegrityError, transaction
from django.urls import reverse
import json
from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

# Optional simple API key you can set here for quick testing (change as needed)
SIMPLE_API_KEY = getattr(settings, 'ATTENDANCE_API_KEY', None)  # or set a hard-coded value if you prefer

# Create your views here.

def Login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            # Check user in your custom User table
            user = User.objects.get(username=username, password=password)
            
            # You can redirect based on role if needed
            # Mark session as logged in for your custom user so AJAX requests have a session
            request.session['custom_user_id'] = user.id
            request.session['custom_user_role'] = user.role
            request.session['custom_user_username'] = user.username

            if user.role == "admin":
                messages.success(request, f"Welcome Admin {username}!")
                return redirect('admin')
            elif user.role == "student":
                messages.success(request, f"Welcome Student {username}!")
                return redirect('student')
            elif user.role == "teacher":
                messages.success(request, f"Welcome Teacher {username}!")
                return redirect('teacher')
            else:
                messages.warning(request, "Unknown role, please contact admin.")
                return render(request, 'attendence/login.html')

        except User.DoesNotExist:
            messages.error(request, "Invalid username or password")
            return render(request, 'attendence/login.html')

    # GET method → show login page
    return render(request, 'attendence/login.html')

def logout_view(request):
    # Clear custom session flags
    request.session.pop('custom_user_id', None)
    request.session.pop('custom_user_role', None)
    request.session.pop('custom_user_username', None)
    # Also call Django logout to clear auth session if any
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('login')

def Dashboard(req):
    return render(req,'attendence/dashboard.html')

def Teachers(req):
    return render(req,'attendence/Teacher/teacher.html')

def Admin(req):
    return render(req,'attendence/Admin/admin.html')

def add_student(request):
    # Support both regular GET (render fragment) and AJAX POST to create student
    if request.method == 'POST':
        # Require that the user is logged in via the custom User session flag
        if not request.session.get('custom_user_id'):
            return JsonResponse({'success': False, 'errors': {'__all__': 'Not authenticated'}}, status=401)

        # Accept form-encoded/multipart or JSON payloads
        if request.headers.get('Content-Type', '').startswith('application/json'):
            try:
                payload = json.loads(request.body.decode('utf-8'))
            except Exception:
                return JsonResponse({'success': False, 'errors': {'__all__': 'Invalid JSON payload'}}, status=400)
            name = (payload.get('name') or '').strip()
            roll_no = (payload.get('roll_no') or '').strip()
            department = (payload.get('department') or '').strip()
            email = (payload.get('email') or '').strip()
            password = payload.get('password')
        else:
            name = request.POST.get('name', '').strip()
            roll_no = request.POST.get('roll_no', '').strip()
            department = request.POST.get('department', '').strip()
            email = request.POST.get('email', '').strip()
            password = request.POST.get('password')

        errors = {}
        if not name:
            errors['name'] = 'Name is required.'
        if not roll_no:
            errors['roll_no'] = 'Roll number is required.'
        if not email:
            errors['email'] = 'Email is required.'

        # If password is not provided, use default placeholder
        if not password:
            password = 'change_me_123'

        # Basic validation: email uniqueness and roll_no uniqueness are enforced by model
        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        # Try to create Student and associated User (handle IntegrityError for unique fields)
        try:
            with transaction.atomic():
                # Create or reuse a User for this student. Use roll_no as username when possible.
                username = roll_no or (email.split('@')[0] if '@' in email else name.replace(' ', '').lower())
                # Ensure username uniqueness similar to teacher creation
                base_username = username
                suffix = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}{suffix}"
                    suffix += 1

                # NOTE: This project uses a custom simple User model (not Django's auth User).
                # Store the provided password. For production, consider hashing or migrating
                # to Django's auth system so passwords are stored securely.
                user = User.objects.create(username=username, password=password, role='student')

                student = Student.objects.create(
                    user=user,
                    name=name,
                    roll_no=roll_no,
                    department=department,
                    email=email
                )
        except IntegrityError as exc:
            # Determine which field likely caused the IntegrityError
            msg = str(exc).lower()
            if 'roll_no' in msg or 'roll_no' in repr(exc):
                errors['roll_no'] = 'A student with this roll number already exists.'
            if 'email' in msg or 'email' in repr(exc):
                errors['email'] = 'A student with this email already exists.'
            if 'username' in msg or 'user' in msg:
                errors['__all__'] = 'Could not create user for student.'
            if not errors:
                errors['__all__'] = 'Could not create student (integrity error).'
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        return JsonResponse({'success': True, 'message': 'Student and user created successfully.'})

    # GET → render the fragment/template
    return render(request, 'attendence/Admin/add_student.html')


def update_stu(request,id):
    student = get_object_or_404(Student, id=id)
    if request.method == "POST":
        student.name = request.POST.get("name")
        student.roll_no = request.POST.get("roll_no")
        student.department = request.POST.get("department")
        student.email = request.POST.get("email")
        
        student.save()
        return redirect('admin_view_student')
    
    return render(request, "attendence/Admin/edit_student.html", {'e': student})

def delete_stu(request):
    stu = get_object_or_404(Student, id=id)
    stu.delete()
    return redirect('delete_stu')
    return render(request, 'attendence/Admin/delete_student.html')

def view_student(request):
    stu = Student.objects.all()
    return render(request,'attendence/Admin/view_student.html',{'stu':stu})
    # return render(request, 'attendence/Admin/view_studen/t.html')

#teacher
def add_teacher(request):
    if request.method == 'POST':
        # Require that the user is logged in via the custom User session flag
        if not request.session.get('custom_user_id'):
            return JsonResponse({'success': False, 'errors': {'__all__': 'Not authenticated'}}, status=401)

        # Accept form-encoded or multipart form data
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()

        errors = {}
        if not full_name:
            errors['full_name'] = 'Full name is required.'
        if not email:
            errors['email'] = 'Email is required.'

        # Basic validation: email uniqueness is enforced by model
        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        # Create a related User and Teacher atomically. The Teacher model
        # requires a non-null `user` OneToOneField, so create a User first.
        # Build a reasonable username from the email local-part and ensure uniqueness.
        username = email.split('@')[0] if '@' in email else email
        base_username = username
        suffix = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{suffix}"
            suffix += 1

        try:
            with transaction.atomic():
                # NOTE: password is set to a default placeholder. In a real app
                # you'd want to set a secure password, send a setup email, or
                # integrate with Django's auth system.
                user = User.objects.create(username=username, password='change_me_123', role='teacher')
                teacher = Teacher.objects.create(
                    user=user,
                    full_name=full_name,
                    email=email,
                )
        except IntegrityError as exc:
            msg = str(exc).lower()
            if 'email' in msg:
                errors['email'] = 'A teacher with this email already exists.'
            elif 'username' in msg:
                errors['username'] = 'Could not create a unique username for this teacher.'
            else:
                errors['__all__'] = 'Could not create teacher (integrity error).'
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        return render(request, 'attendence/Admin/teacher/view_teacher.html')
    # GET → render the fragment/template
    return render(request, 'attendence/Admin/teacher/add_teacher.html')
# 
def update_teacher(request,id):
    teacher = get_object_or_404(Teacher, id=id)
    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip()
        errors = {}
        if not full_name:
            errors['full_name'] = 'Full name is required.'
        if not email:
            errors['email'] = 'Email is required.'
        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)
        teacher.full_name = full_name
        teacher.email = email
        try:
            teacher.save()
            return redirect('admin_view_teacher')
        except IntegrityError as exc:
            msg = str(exc).lower()
            if 'email' in msg:
                errors['email'] = 'A teacher with this email already exists.'
            else:
                errors['__all__'] = 'Could not update teacher (integrity error).'
            return JsonResponse({'success': False, 'errors': errors}, status=400)
        return JsonResponse({'success': True, 'message': 'Teacher updated.'})
    return render(request, "attendence/Admin/teacher/edit_teacher.html", {'teacher': teacher})

    # GET → return form fragment
    # view_class_url = "/admin/view-class/"  # The URL you want to pass

    # return render(
    #     request,
    #     "attendence/Admin/teacher/edit_teacher.html",
    #     {
    #         'teacher': teacher,
    #         'view_class_url': view_class_url
    #     }
    # )

def delete_teacher(request):
    return render(request, 'attendence/Admin/teacher/delete_teacher.html')

def view_teacher(request):
    teacher = Teacher.objects.all()
    return render(request,'attendence/Admin/teacher/view_teacher.html',{'teacher':teacher})





#class
def add_class(request):
    # Support AJAX POST creation and normal GET render
    if request.method == 'POST':
        # Require that the user is logged in via the custom User session flag
        if not request.session.get('custom_user_id'):
            return JsonResponse({'success': False, 'errors': {'__all__': 'Not authenticated'}}, status=401)

        # Accept form-encoded or multipart form data
        class_name = request.POST.get('class_name', '').strip()
        department = request.POST.get('department', '').strip()

        errors = {}
        if not class_name:
            errors['class_name'] = 'Class name is required.'
        if not department:
            errors['department'] = 'Department is required.'

        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        # Create a Subject to represent the class (project uses Subject model)
        try:
            classes = Classes.objects.create(class_name=class_name, department=department)
        except IntegrityError as exc:
            msg = str(exc).lower()
            if 'code' in msg or 'unique' in msg:
                errors['department'] = 'A class with this department/code already exists.'
            else:
                errors['__all__'] = 'Could not create class (integrity error).'
            return JsonResponse({'success': False, 'errors': errors}, status=400)

        return JsonResponse({'success': True, 'message': 'Class added successfully.'})

    # GET → render the fragment/template
    return render(request, 'attendence/Admin/class/add_class.html')

def edit_class(request):
    return render(request, 'attendence/Admin/class/edit_class.html')

def delete_class(request):
    # If called without id, render a generic page (not used)
    return render(request, 'attendence/Admin/class/delete_class.html')

def delete_teacher(request, id=None):
    # If id provided and request is POST, delete and return JSON
    if id and request.method == 'POST':
        t = get_object_or_404(Teacher, id=id)
        t.delete()
        return JsonResponse({'success': True, 'message': 'Teacher deleted.', 'redirect': '/admin/view-teacher/'})
    # If GET, render a simple confirmation fragment (optional)
    if id:
        teacher = get_object_or_404(Teacher, id=id)
        return render(request, 'attendence/Admin/teacher/delete_teacher.html', {'teacher': teacher})
    return render(request, 'attendence/Admin/teacher/delete_teacher.html')

def delete_class(request, id=None):
    if id and request.method == 'POST':
        c = get_object_or_404(Classes, id=id)
        c.delete()
        return JsonResponse({'success': True, 'message': 'Class deleted.', 'redirect': '/admin/view-class/'})
    if id:
        cls = get_object_or_404(Classes, id=id)
        return render(request, 'attendence/Admin/class/delete_class.html', {'class': cls})
    return render(request, 'attendence/Admin/class/delete_class.html')

def view_class(request):
    classes = Classes.objects.all()
    return render(request, 'attendence/Admin/class/view_class.html',{'classes':classes})


def Students(request):
    # Only allow access for logged-in custom student users
    user_id = request.session.get('custom_user_id')
    role = request.session.get('custom_user_role')
    if not user_id or role != 'student':
        messages.error(request, 'You must be logged in as a student to view this page.')
        return redirect('login')

    # Find Student linked to the custom User
    student = Student.objects.filter(user__id=user_id).first()
    if not student:
        messages.error(request, 'Student profile not found. Please contact admin.')
        return redirect('login')

    # Optional date filter from querystring: accept YYYY-MM-DD
    date_q = request.GET.get('date')
    attendance_qs = Attendance.objects.filter(student=student).order_by('-date')
    if date_q:
        try:
            date_obj = datetime.strptime(date_q, '%Y-%m-%d').date()
            attendance_qs = attendance_qs.filter(date=date_obj)
        except Exception:
            # ignore bad date formats and show all
            pass

    return render(request, 'attendence/Student/student.html', {'attendance_rows': attendance_qs, 'student': student})

def update_class(request, id):
    class_obj = get_object_or_404(Classes, id=id)
    if request.method == 'POST':
        class_name = request.POST.get('class_name', '').strip()
        department = request.POST.get('department', '').strip()
        errors = {}
        if not class_name:
            errors['class_name'] = 'Class name is required.'
        if not department:
            errors['department'] = 'Department is required.'
        if errors:
            return JsonResponse({'success': False, 'errors': errors}, status=400)
        class_obj.class_name = class_name
        class_obj.department = department
        try:
            class_obj.save()
            return redirect('admin_view_class')
        except IntegrityError:
            return JsonResponse({'success': False, 'errors': {'__all__': 'Could not update class.'}}, status=400)
        return JsonResponse({'success': True, 'message': 'Class updated.'})

    return render(request, 'attendence/Admin/class/edit_class.html', {'class_obj': class_obj})


def mark_attendance(request):
    """Allow a teacher to mark attendance for students for a given date and subject.

    GET: show form with date (defaults to today), subject select (subjects for the logged-in teacher),
         and list of students with current attendance prefilled if already saved.
    POST: save or update Attendance entries for each student.
    """
    # Require teacher role in custom session
    if request.session.get('custom_user_role') != 'teacher':
        messages.error(request, 'You must be logged in as a teacher to mark attendance.')
        return redirect('login')

    # Find the Teacher object for the logged-in custom user, if any
    teacher = None
    user_id = request.session.get('custom_user_id')
    if user_id:
        teacher = Teacher.objects.filter(user__id=user_id).first()

    # Classes available
    classes_qs = Classes.objects.all()
    subjects = []  # subjects removed across project; keep an empty placeholder for templates expecting it

    if request.method == 'POST':
        date_str = request.POST.get('date')
        # subject removed; ignore any posted 'subject'
        subject_id = None
        class_id = request.POST.get('class')
        if not date_str:
            messages.error(request, 'Please select a date.')
            return redirect('mark_attendance')

        # Determine students to save: filter by selected class if provided
        if class_id:
            try:
                sel_class = Classes.objects.get(id=class_id)
                students = Student.objects.filter(department=sel_class.department).order_by('roll_no')
            except Classes.DoesNotExist:
                students = Student.objects.all().order_by('roll_no')
        else:
            students = Student.objects.all().order_by('roll_no')

        saved = 0
        for s in students:
            status = request.POST.get(f'status_{s.id}', 'Absent')
            # Normalize status value
            if status not in dict(Attendance.STATUS_CHOICES):
                status = 'Absent'
            # Create or update attendance per student/date
            obj, created = Attendance.objects.update_or_create(
                student=s, date=date_str,
                defaults={'status': status}
            )
            saved += 1

        messages.success(request, f'Attendance saved for {saved} students on {date_str}.')
        # Redirect back to the same view with the same selections so teacher sees saved data
        redirect_url = reverse('mark_attendance') + f'?class={class_id or ""}&date={date_str}'
        return redirect(redirect_url)

    # GET -> possibly filter by date/subject to prefill
    date_q = request.GET.get('date')
    subject_q = request.GET.get('subject')

    selected_subject = None
    attendance_map = {}

    selected_class = None
    class_q = request.GET.get('class') or request.POST.get('class')
    if class_q:
        try:
            selected_class = Classes.objects.get(id=class_q)
        except Classes.DoesNotExist:
            selected_class = None

    # selected teacher from query if provided (optional)
    teacher_q = request.GET.get('teacher') or request.POST.get('teacher')
    selected_teacher = None
    if teacher_q:
        try:
            selected_teacher = Teacher.objects.get(id=teacher_q)
        except Teacher.DoesNotExist:
            selected_teacher = None

    if date_q:
        qs = Attendance.objects.filter(date=date_q)
        attendance_map = {a.student.id: a.status for a in qs}

    # Filter students by selected_class if provided (matching department field)
    if selected_class:
        students = Student.objects.filter(department=selected_class.department).order_by('roll_no')
    else:
        students = Student.objects.all().order_by('roll_no')
    # Build a list of student+status to make template access easy without custom filters
    students_status = []
    for s in students:
        students_status.append({
            'student': s,
            'status': attendance_map.get(s.id, 'Absent')
        })

    context = {
        'subjects': subjects,
        'classes': classes_qs,
        'teachers': Teacher.objects.all(),
        'students_status': students_status,
        'selected_subject': selected_subject,
        'selected_date': date_q,
        'selected_class': selected_class,
        'selected_teacher': selected_teacher,
    }
    # If this request is an AJAX fragment load (the dashboard uses X-Requested-With), return only the fragment
    xrw = request.headers.get('X-Requested-With', '')
    if xrw == 'XMLHttpRequest':
        return render(request, 'attendence/Teacher/mark_attendance_fragment.html', context)

    # Normal navigation: render inside the teacher dashboard layout
    return render(request, 'attendence/Teacher/mark_attendance.html', context)


@csrf_exempt
def save_attendance_api(request):
    """
    Save attendance via JSON POST.
    Payload:
    {
      "date": "YYYY-MM-DD",
      "subject": <subject_id>,
      "class": <class_id, optional>,
      "students": [
         {"student": <student_id>, "status": "Present|Absent|Leave"},
         ...
      ]
    }

    Response: { success: True, saved: N, errors: [...] }
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'POST required'}, status=405)

    # 1) Accept API key header for quick testing (optional)
    api_key = request.headers.get('X-API-KEY') or request.POST.get('api_key') or request.GET.get('api_key')
    use_api_key_ok = SIMPLE_API_KEY and api_key and api_key == SIMPLE_API_KEY

    # 2) session-based auth allowed OR API key allowed
    if not (use_api_key_ok or request.session.get('custom_user_role') == 'teacher'):
        return JsonResponse({'success': False, 'error': 'Not authenticated as teacher (or provide valid API key)'}, status=401)

    # Parse JSON body
    try:
        payload = json.loads(request.body.decode('utf-8'))
    except Exception as exc:
        return JsonResponse({'success': False, 'error': 'Invalid JSON payload', 'details': str(exc)}, status=400)

    date_str = payload.get('date')
    # subject removed; ignore any provided subject ids
    subject_id = None
    class_id = payload.get('class')
    students_list = payload.get('students')

    # subject is optional now; only date and students are required
    if not date_str or not isinstance(students_list, list):
        return JsonResponse({'success': False, 'error': 'Missing required fields (date, students)'}, status=400)

    # Validate date
    try:
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
    except Exception:
        return JsonResponse({'success': False, 'error': 'Invalid date format, expected YYYY-MM-DD'}, status=400)

    # subject removed across project
    subject = None

    # If class_id provided, get allowed students by matching department
    allowed_students_qs = Student.objects.all()
    if class_id:
        try:
            sel_class = Classes.objects.get(id=class_id)
            allowed_students_qs = Student.objects.filter(department=sel_class.department)
        except Classes.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Class not found'}, status=404)

    allowed_ids = set(allowed_students_qs.values_list('id', flat=True))

    saved = 0
    errors = []

    with transaction.atomic():
        for it in students_list:
            sid = it.get('student')
            status = it.get('status', 'Absent')
            if sid is None:
                errors.append({'item': it, 'error': 'student id missing'})
                continue
            if sid not in allowed_ids:
                errors.append({'student': sid, 'error': 'student not in selected class or not found'})
                continue
            if status not in dict(Attendance.STATUS_CHOICES):
                # normalize bad status values
                status = 'Absent'
            try:
                s = Student.objects.get(id=sid)
                Attendance.objects.update_or_create(
                    student=s,
                    date=date_obj,
                    defaults={'status': status}
                )
                saved += 1
            except Exception as exc:
                errors.append({'student': sid, 'error': str(exc)})

    return JsonResponse({'success': True, 'saved': saved, 'errors': errors})


def view_attendance(request):
    # Render a page that will call the API to fetch attendance rows
    if request.session.get('custom_user_role') != 'teacher' and request.session.get('custom_user_role') != 'admin':
        messages.error(request, 'You must be logged in to view attendance.')
        return redirect('login')

    classes_qs = Classes.objects.all()
    teachers_qs = Teacher.objects.all()
    return render(request, 'attendence/Teacher/view_attendance.html', {'classes': classes_qs, 'teachers': teachers_qs})


def view_attendance_api(request):
    # Accept GET requests with optional filters and return attendance rows as JSON
    if request.method != 'GET':
        return JsonResponse({'success': False, 'error': 'GET required'}, status=405)

    # optional filters
    date_q = request.GET.get('date')
    roll_q = request.GET.get('roll')
    name_q = request.GET.get('name')
    teacher_q = request.GET.get('teacher')
    class_q = request.GET.get('class')

    qs = Attendance.objects.select_related('student').all()
    # Normalize date if provided: accept YYYY-MM-DD or DD-MM-YYYY
    if date_q:
        date_obj = None
        for fmt in ('%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y'):
            try:
                date_obj = datetime.strptime(date_q, fmt).date()
                break
            except Exception:
                continue
        if date_obj:
            qs = qs.filter(date=date_obj)
        else:
            # if parsing failed, attempt exact match (legacy) — will likely return nothing
            qs = qs.filter(date=date_q)
    if roll_q:
        qs = qs.filter(student__roll_no__icontains=roll_q)
    if name_q:
        qs = qs.filter(student__name__icontains=name_q)
    # teacher/class filtering would require mapping; skip unless model exists
    rows = []
    for a in qs.order_by('-date'):
        rows.append({
            'id': a.id,
            'date': a.date.isoformat(),
            'student_id': a.student.id,
            'roll_no': a.student.roll_no,
            'student_name': a.student.name,
            'status': a.status,
        })
    return JsonResponse({'success': True, 'rows': rows})


def student_attendance_api(request, student_id):
    """Return attendance rows for a given student id.

    - If the logged-in custom user is a student, they may only fetch their own records.
    - Teachers and admins (by session role) may fetch any student's records.
    """
    if request.method != 'GET':
        return JsonResponse({'success': False, 'error': 'GET required'}, status=405)

    session_user_id = request.session.get('custom_user_id')
    session_role = request.session.get('custom_user_role')
    if not session_user_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated'}, status=401)

    # If student role, ensure they only request their own student id
    if session_role == 'student':
        linked_student = Student.objects.filter(user__id=session_user_id).first()
        if not linked_student or linked_student.id != student_id:
            return JsonResponse({'success': False, 'error': 'Forbidden'}, status=403)

    # At this point: authorized
    qs = Attendance.objects.select_related('student').filter(student__id=student_id)

    # Optional filters: date
    date_q = request.GET.get('date')
    if date_q:
        try:
            date_obj = datetime.strptime(date_q, '%Y-%m-%d').date()
            qs = qs.filter(date=date_obj)
        except Exception:
            pass

    rows = []
    for a in qs.order_by('-date'):
        rows.append({
            'id': a.id,
            'date': a.date.isoformat(),
            'student_id': a.student.id,
            'roll_no': a.student.roll_no,
            'student_name': a.student.name,
            'status': a.status,
        })

    return JsonResponse({'success': True, 'rows': rows})


