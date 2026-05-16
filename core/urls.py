from django.contrib import admin
from django.urls import path
from access_control import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.employee_verify, name='employee_verify'),  # Вход

    # 6 основных разделов:
    path('index/', views.index, name='index'),  # 1. Главная
    path('scan/', views.video_page, name='video_page'),  # 2. Камера
    path('logs/', views.logs_view, name='logs'),  # 3. Журнал
    path('employees/', views.employees_list, name='employees'),  # 4. Сотрудники
    path('analytics/', views.analytics_view, name='analytics'),  # 5. Аналитика
    path('settings/', views.settings_view, name='settings'),  # 6. Настройки

    path('video_feed/', views.video_feed, name='video_feed'),
    path('verify/',views.verify, name='verify'),
    path('check-scan-status/', views.check_scan_status, name='check_scan_status'),
]