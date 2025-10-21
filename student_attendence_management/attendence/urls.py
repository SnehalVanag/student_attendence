from django.urls import path
from . import views


urlpatterns = [
    path('', views.Login, name='login'),
    path('dashboard', views.Dashboard, name='dashboard'),
    path('admin_dashboard', views.Admin, name='admin'),

    #student
    path('admin/add-student/', views.add_student, name='admin_add_student'),
    # path('admin/edit-student/', views.edit_student, name='admin_edit_student'),
    # path('admin/delete-student/', views.delete_student, name='admin_delete_student'),
    path('admin/view-student/', views.view_student, name='admin_view_student'),
    path('update_stu/<int:id>/',views.update_stu,name="update_stu"),
    path('delete_stu/<int:id>/',views.delete_stu,name="delete_stu"),


    # Teacher
    path('admin/add-teacher/', views.add_teacher, name='admin_add_teacher'),
    path('update_teacher/<int:id>', views.update_teacher, name='update_teacher'),
    path('admin/delete-teacher/', views.delete_teacher, name='admin_delete_teacher'),
    path('admin/delete-teacher/<int:id>/', views.delete_teacher, name='delete_teacher'),
    path('admin/view-teacher/', views.view_teacher, name='admin_view_teacher'),

    #class
    path('admin/add-class/', views.add_class, name='admin_add_class'),
    path('admin/edit-class/', views.edit_class, name='admin_edit_class'),
    path('admin/delete-class/', views.delete_class, name='admin_delete_class'),
    path('admin/delete-class/<int:id>/', views.delete_class, name='delete_class'),
    path('admin/view-class/', views.view_class, name='admin_view_class'),
    path('admin/update-class/<int:id>/', views.update_class, name='update_class'),



    path('student', views.Students, name='student'),
    path('teacher', views.Teachers, name='teacher'),
    path('teacher/mark-attendance/', views.mark_attendance, name='mark_attendance'),
    path('teacher/view-attendance/', views.view_attendance, name='view_attendance'),
    path('api/mark-attendance/', views.save_attendance_api, name='api_mark_attendance'),
    path('api/view-attendance/', views.view_attendance_api, name='api_view_attendance'),
    path('api/student-attendance/<int:student_id>/', views.student_attendance_api, name='api_student_attendance'),
    # path('dashboard/', views.Dashboard, name='dashboard'),
]
