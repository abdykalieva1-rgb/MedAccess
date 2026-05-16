from django import forms
class EmployeeCheckForm(forms.Form):
    full_name = forms.CharField(label="ФИО сотрудника", max_length=255)
    employee_id = forms.CharField(label="Табельный номер", max_length=20)