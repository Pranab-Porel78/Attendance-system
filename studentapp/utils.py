from datetime import date, datetime, time, timedelta
from django.db.models import Count
from .models import Attendance


# =========================
# SHIFT CONFIGURATION
# =========================
SHIFTS = {
    "SHIFT_1": {
        "start": time(19, 40),
        "end": time(19, 41),
        "grace_minutes": 5
    },
    "SHIFT_2": {
        "start": time(18, 0),
        "end": time(18, 5),
        "grace_minutes": 5
    }
}


# =========================
# ENTRY TIME CHECK
# =========================
def is_entry_allowed(current_time, shift_name):
    shift = SHIFTS.get(shift_name)
    if not shift:
        return False
    start_time = shift["start"]

    entry_start = (
        datetime.combine(datetime.today(), start_time)
        - timedelta(minutes=30)
    ).time()

    entry_end = (
        datetime.combine(datetime.today(), start_time)
        + timedelta(minutes=shift["grace_minutes"])
    ).time()

    return entry_start <= current_time <= entry_end


# =========================
# EXIT TIME CHECK
# =========================
def is_exit_allowed(current_time, shift_name):
    shift = SHIFTS.get(shift_name)
    if not shift:
        return False
    end_time = shift["end"]

    exit_start = end_time
    exit_end = (
        datetime.combine(datetime.today(), end_time)
        + timedelta(minutes=30)
    ).time()

    return exit_start <= current_time <= exit_end


# =========================
# FINAL ATTENDANCE STATUS
# =========================
def evaluate_attendance(entry_time, exit_time, shift_name):
    shift = SHIFTS[shift_name]

    start = shift["start"]
    end = shift["end"]
    grace = shift["grace_minutes"]

    entry_minutes = entry_time.hour * 60 + entry_time.minute
    exit_minutes = exit_time.hour * 60 + exit_time.minute

    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute

    # Late entry
    if entry_minutes > start_minutes + grace:
        return "Late"

    # Early exit
    if exit_minutes < end_minutes:
        return "Left Early"

    return "Present"
from studentapp.models import Attendance

TOTAL_SHIFTS_PER_DAY = 2  
from studentapp.models import Attendance

def calculate_daily_percentage(student, target_date):
    """
    Percentage for ONE DAY only
    """

    if not isinstance(target_date, date):
        return 0
    attended_shifts = Attendance.objects.filter(
        student=student,
        date=target_date,
        status__in=["Present", "Late"]
    ).values("shift").distinct().count()

    return int((attended_shifts / TOTAL_SHIFTS_PER_DAY) * 100)


def calculate_range_percentage(student, start_date, end_date):
    """
    Percentage for DATE RANGE (dashboard filters)
    """
    if not isinstance(start_date, date) or not isinstance(end_date, date):
        return 0

    if start_date > end_date:
        return 0
    
    total_days = (end_date - start_date).days + 1
    total_expected_shifts = total_days * TOTAL_SHIFTS_PER_DAY

    attended_shifts = Attendance.objects.filter(
        student=student,
        date__range=(start_date, end_date),
        status__in=["Present", "Late"]
    ).values("date", "shift").distinct().count()

    if total_expected_shifts == 0:
        return 0

    return int((attended_shifts / total_expected_shifts) * 100)