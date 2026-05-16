from django.contrib import admin
from .models import Employee, AccessLog

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    # Добавили отображение табельного номера в списке
    list_display = ('full_name', 'employee_id', 'position', 'is_active')
    search_fields = ('full_name', 'employee_id')

@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    # Убрали температуру и is_allowed, заменили на статус и маску/халат
    list_display = ('employee', 'timestamp', 'has_mask', 'has_robe', 'status')
    list_filter = ('status', 'timestamp', 'has_mask')