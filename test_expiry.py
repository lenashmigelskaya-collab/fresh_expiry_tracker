from datetime import date
import pytest
from main import calculate_expiry_date, get_batch_status


# 1. Тест расчёта даты окончания срока
def test_calculate_expiry_date_sverdlovskaya():
    result = calculate_expiry_date("13.11.2026", 30)
    assert result == "2026-12-13"


# 2. Тест ошибки при неверном формате даты (негативный сценарий)
def test_calculate_expiry_date_invalid_format():
    with pytest.raises(ValueError):
        calculate_expiry_date("2026/11/13", 30)


# 3. Параметризованный тест граничных значений
@pytest.mark.parametrize(
    "current_day, expected_status",
    [
        (date(2026, 12, 10), "OK"),        # Осталось 3 дня -> рано для уценки
        (date(2026, 12, 11), "MARKDOWN"),  # Осталось ровно 2 дня -> клеим уценку!
        (date(2026, 12, 12), "MARKDOWN"),  # Остался 1 день -> уценка активна
        (date(2026, 12, 13), "EXPIRED"),   # День окончания (0 дней) -> снять с полки!
        (date(2026, 12, 14), "EXPIRED"),   # Просрочено (-1 день) -> снять с полки!
    ],
)
def test_get_batch_status_boundaries(current_day, expected_status):
    expiry_date = "2026-12-13"
    assert get_batch_status(expiry_date, current_day) == expected_status