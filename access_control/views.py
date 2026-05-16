from django.shortcuts import render, redirect
from django.http import StreamingHttpResponse
from .models import Employee,AccessLog
import cv2
import time
def index(request):
    return render(request, 'index.html')
# 1. Функция для работы с камерой (OpenCV)
def gen_frames():
    camera = cv2.VideoCapture(0)
    while True:
        success, frame = camera.read()
        if not success:
            break
        else:
            # Здесь будет логика распознавания халата/маски
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')


def employee_verify(request):
    # Если это POST-запрос (человек ввел данные на форме первый раз)
    if request.method == 'POST':
        fio = request.POST.get('fio', '').strip()
        tab_num_raw = request.POST.get('tab_num', '').strip()

        try:
            temp = float(request.POST.get('temperature', 0.0))
        except ValueError:
            temp = 0.0

        # Очищаем результаты старых проверок в сессии перед новым сканированием
        request.session['verification_done'] = False
        request.session['is_allowed'] = False
        request.session['error_message'] = None

        try:
            employee = Employee.objects.get(employee_id=tab_num_raw, full_name__icontains=fio)
        except Employee.DoesNotExist:
            context = {
                'verification_done': True,
                'is_allowed': False,
                'error_message': f"ОТКАЗ: Сотрудник '{fio}' с номером {tab_num_raw} не найден!",
                'fio': fio, 'tab_num': tab_num_raw, 'temp': temp
            }
            return render(request, 'access_control/verify.html', context)

        # Проверка первичной температуры тела
        if temp > 37.2:
            context = {
                'verification_done': True,
                'is_allowed': False,
                'error_message': f"ОТКАЗ: Повышенная температура ({temp}°C)",
                'fio': employee.full_name, 'tab_num': employee.employee_id, 'temp': temp
            }
            AccessLog.objects.create(status='Denied', employee=employee, has_mask=False, has_robe=False)
            return render(request, 'access_control/verify.html', context)

        # Если с базой и температурой всё ок — сохраняем в сессию и отправляем на КАМЕРУ
        request.session['employee_name'] = employee.full_name
        request.session['employee_id'] = employee.employee_id
        request.session['employee_temp'] = temp
        return redirect('video_page')

    # ЕСЛИ ЭТО GET-ЗАПРОС:
    # Проверяем, вернулся ли пользователь автоматически со страницы камеры!
    if request.session.get('verification_done'):
        context = {
            'verification_done': True,
            'is_allowed': request.session.get('is_allowed', False),
            'error_message': request.session.get('error_message'),
            'fio': request.session.get('employee_name'),
            'tab_num': request.session.get('employee_id'),
            'temp': request.session.get('employee_temp'),
            # Передаем состояние СИЗ для чекбоксов в HTML
            'cap': request.session.get('cap', False),
            'gown': request.session.get('gown', False),
            'gloves': request.session.get('gloves', False),
        }
        # Сбрасываем флаг, чтобы при обычном обновлении страницы форма снова становилась пустой
        request.session['verification_done'] = False
        return render(request, 'access_control/verify.html', context)

    # Если просто открыли страницу /verify/ первый раз
    return render(request, 'access_control/verify.html')


def video_feed(request):
    employee_id = request.session.get('employee_id')
    temp = request.session.get('employee_temp', 36.6)

    def gen():
        cap = cv2.VideoCapture(0)
        start_time = time.time()
        duration = 5.0
        final_allowed = False
        last_robe, last_cap, last_gloves = False, False, False

        while True:
            success, frame = cap.read()
            if not success:
                break

            elapsed_time = time.time() - start_time
            time_left = max(0.0, duration - elapsed_time)

            # Распознавание СИЗ (сейчас подставим твои реальные переменные)
            robe, cap_status, gloves = detect_ppe(frame)
            last_robe, last_cap, last_gloves = robe, cap_status, gloves

            if robe and cap_status and gloves:
                final_allowed = True
                cv2.putText(frame, "STATUS: OK", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            else:
                cv2.putText(frame, f"SCANNING... {time_left:.1f}s", (30, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                            (0, 255, 255), 2)

            _, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\n' b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

            if final_allowed or elapsed_time >= duration:
                break

        cap.release()

        # Запись результатов сканирования в сессию для выдачи на экран verify.html
        try:
            employee = Employee.objects.get(employee_id=employee_id)

            AccessLog.objects.create(
                employee=employee,
                status='Allowed' if final_allowed else 'Denied',
                has_mask=last_cap,
                has_robe=last_robe
            )

            # Заполняем сессию данными автоматической проверки СИЗ
            request.session['verification_done'] = True
            request.session['is_allowed'] = final_allowed
            request.session['cap'] = last_cap
            request.session['gown'] = last_robe
            request.session['gloves'] = last_gloves

            if not final_allowed:
                request.session['error_message'] = "ОТКАЗ: Неполный комплект защитной спецодежды (СИЗ)!"
            else:
                request.session['error_message'] = None

        except Employee.DoesNotExist:
            pass

    return StreamingHttpResponse(gen(), content_type='multipart/x-mixed-replace; boundary=frame')


def logs_view(request):
    # Берем все записи, сортируем: новые вверху
    logs = AccessLog.objects.all().order_by('-timestamp')
    return render(request, 'access_control/logs.html', {'logs': logs})

def employees_list(request):
    # Получаем список всех сотрудников из базы
    employees = Employee.objects.all().order_by('full_name')
    return render(request, 'access_control/employees.html', {'employees': employees})


from django.db.models import Count
from datetime import timedelta
from django.utils import timezone


def analytics_view(request):
    # Данные для круговой диаграммы
    allowed_count = AccessLog.objects.filter(status='Allowed').count()
    denied_count = AccessLog.objects.filter(status='Denied').count()

    # Статистика по маскам и халатам
    mask_count = AccessLog.objects.filter(has_mask=True).count()
    robe_count = AccessLog.objects.filter(has_robe=True).count()

    context = {
        'allowed': allowed_count,
        'denied': denied_count,
        'mask_ok': mask_count,
        'robe_ok': robe_count,
    }
    return render(request, 'access_control/analytics.html', context)
def settings_view(request):
    # Здесь можно передать текущие настройки из БД, если они есть
    return render(request, 'access_control/settings.html')


def verify(request):
    return render(request, 'access_control/verify.html')

def index(request):
    # Если ты хочешь, чтобы главная и страница логина были одним и тем же:
    return render(request, 'access_control/index.html')


import cv2
from .models import AccessLog, Employee


# Заглушка для логики распознавания (сюда потом вставим YOLO)
def detect_ppe(frame):
    # Логика поиска объектов: халат, чепчик, перчатки
    has_robe = True  # Пример
    has_cap = True  # Пример
    has_gloves = False  # Пример
    return has_robe, has_cap, has_gloves


from django.http import JsonResponse
import random  # Пока для теста, потом заменим на YOLO





def check_scan_status(request):
    """ Эндпоинт, который JavaScript на фронтенде будет опрашивать каждую секунду """
    return JsonResponse({
        'verified': request.session.get('ppe_verified', False),
        'allowed': request.session.get('ppe_allowed', False),
    })


def video_page(request):
    """Отображает страницу со сканером камеры"""
    if 'employee_name' not in request.session:
        return redirect('employee_verify')

    # Очищаем результаты старых сканировании СИЗ перед новым запуском
    request.session['verification_done'] = False
    request.session['is_allowed'] = False
    request.session['error_message'] = None

    return render(request, 'access_control/camera.html')