from django.db import models

class Employee(models.Model):
    full_name = models.CharField(max_length=255)
    position = models.CharField(max_length=100)
    employee_id = models.CharField(
        max_length=50,
        verbose_name="Табельный номер",
        null=True,
        blank=True
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.full_name

class AccessLog(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)
    has_mask = models.BooleanField(default=False)
    has_robe = models.BooleanField(default=False)
    status = models.CharField(max_length=20) # 'Allowed' или 'Denied'

    def __str__(self):
        return f"{self.employee.full_name} - {self.timestamp}"