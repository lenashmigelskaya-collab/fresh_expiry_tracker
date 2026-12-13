import json
from datetime import datetime, date, timedelta

CATALOG_FILE = "catalog.json"
BATCHES_FILE = "batches.json"
MARKDOWN_DAYS = 2  # За сколько дней до конца срока клеим уценку

def calculate_expiry_date(prod_date_str: str, shelf_life_days: int) -> str:
    """Считает дату окончания срока годности в формате YYYY-MM-DD."""
    prod_date = datetime.strptime(prod_date_str, "%d.%m.%Y").date()
    expiry_date = prod_date + timedelta(days=shelf_life_days)
    return expiry_date.strftime("%Y-%m-%d")


def get_batch_status(expiry_date_str: str, current_date: date) -> str:
    """Возвращает статус товара на заданную дату: EXPIRED, MARKDOWN или OK."""
    expiry = datetime.strptime(expiry_date_str, "%Y-%m-%d").date()
    days_left = (expiry - current_date).days

    if days_left <= 0:
        return "EXPIRED"
    elif days_left <= MARKDOWN_DAYS:
        return "MARKDOWN"
    return "OK"

with open(CATALOG_FILE, "r", encoding="utf-8") as file:
    catalog = json.load(file)


def load_batches():
    try:
        with open(BATCHES_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []


def save_batches(batches):
    with open(BATCHES_FILE, "w", encoding="utf-8") as file:
        json.dump(batches, file, ensure_ascii=False, indent=2)


def check_notifications(batches):
    """Проверяет активные партии и выводит уведомления по отделам."""
    today = date.today()
    alerts = []

    for index, batch in enumerate(batches):
        if batch.get("status") != "active":
            continue

        expiry = datetime.strptime(batch["expiry_date"], "%Y-%m-%d").date()
        days_left = (expiry - today).days

        if days_left <= 0:
            alerts.append((index, "EXPIRED", days_left, batch))
        elif days_left <= MARKDOWN_DAYS:
            alerts.append((index, "MARKDOWN", days_left, batch))

    print("\n" + "=" * 50)
    print(f" ОПОВЕЩЕНИЯ ТСД НА {today.strftime('%d.%m.%Y')}:")
    if not alerts:
        print(" Все активные партии в норме. Товаров под уценку или списание нет.")
    else:
        for idx, alert_type, days_left, item in alerts:
            exp_str = datetime.strptime(item["expiry_date"], "%Y-%m-%d").strftime("%d.%m.%Y")
            if alert_type == "EXPIRED":
                print(
                    f"[ПРОСРОЧЕНО! СНЯТЬ С ПОЛКИ] Раздел «{item['department']}»: "
                    f"{item['name']} (арт. {item['article']}, {item['qty']} шт.) — "
                    f"срок истёк {exp_str}!"
                )
            else:
                print(
                    f"⚠Посмотрите раздел «{item['department']}»: у товара "
                    f"«{item['name']}» (арт. {item['article']}, {item['qty']} шт.) "
                    f"срок годности подойдёт к концу через {days_left} дн. (до {exp_str}). "
                    f"Проверьте остаток на полке и наклейте этикетку уценки!"
                )
    print("=" * 50)
    return alerts


def add_new_batch():
    departments = {"1": "Хлеб", "2": "Молоко", "3": "Мясо"}
    print("\nВыберите отдел: 1 — Хлеб | 2 — Молоко | 3 — Мясо")
    dept_choice = input("Номер отдела: ").strip()
    selected_dept = departments.get(dept_choice)

    if not selected_dept:
        print("Ошибка: такого отдела нет.")
        return

    print(f"Открыт отдел: {selected_dept}")
    barcode = input("Отсканируйте (введите) штрихкод товара: ").strip()
    product = catalog.get(barcode)

    if not product:
        print("Товар с таким штрихкодом не найден в базе магазина.")
        return
    if product["department"] != selected_dept:
        print(
            f"Внимание! Этот товар относится к отделу «{product['department']}», "
            f"а не к отделу «{selected_dept}»."
        )
        return

    print("\n--- КАРТОЧКА ТОВАРА ---")
    print(f"Название: {product['name']}")
    print(f"Артикул: {product['article']}")
    print(f"Остаток в магазине: {product['stock']} шт.")
    print(f"Срок хранения по норме: {product['shelf_life_days']} сут.")

    while True:
        prod_date_str = input("\nВведите дату изготовления (ДД.ММ.ГГГГ): ").strip()
        try:
            prod_date = datetime.strptime(prod_date_str, "%d.%m.%Y").date()
            break
        except ValueError:
            print("Ошибка формата! Введите дату как ДД.ММ.ГГГГ (например, 13.11.2026).")

    expiry_date = prod_date + timedelta(days=product["shelf_life_days"])

    while True:
        qty_str = input(f"Сколько штук этой партии на полке (макс. {product['stock']}): ").strip()
        try:
            qty = int(qty_str)
            if qty <= 0:
                print("Количество должно быть больше нуля.")
                continue
            break
        except ValueError:
            print("Ошибка: введите целое число.")

    batches = load_batches()
    batches.append({
        "barcode": barcode,
        "article": product["article"],
        "name": product["name"],
        "department": selected_dept,
        "qty": qty,
        "production_date": prod_date.strftime("%Y-%m-%d"),
        "expiry_date": expiry_date.strftime("%Y-%m-%d"),
        "status": "active"
    })
    save_batches(batches)

    print(f"\nПартия сохранена! Годен до: {expiry_date.strftime('%d.%m.%Y')}")


def process_alert():
    """Позволяет отметить партию как уценённую, снятую с полки или проданную."""
    batches = load_batches()
    alerts = check_notifications(batches)
    if not alerts:
        return

    print("\nВыберите позицию для отработки:")
    for num, (idx, alert_type, days_left, item) in enumerate(alerts, start=1):
        print(f"{num}. [{item['department']}] {item['name']} — {item['qty']} шт.")

    choice = input("Введите номер позиции (или 0 для отмены): ").strip()
    if choice == "0":
        return

    try:
        selected = alerts[int(choice) - 1]
    except (ValueError, IndexError):
        print("Неверный номер позиции.")
        return

    batch_index = selected[0]
    print("Укажите результат проверки:")
    print("1 — Наклеена этикетка уценки")
    print("2 — Товар снят с полки (просрочка / списание)")
    print("3 — Товар уже раскуплен покупателями")

    action = input("Действие: ").strip()
    statuses = {"1": "discounted", "2": "written_off", "3": "sold_out"}

    if action in statuses:
        batches[batch_index]["status"] = statuses[action]
        save_batches(batches)
        print("Статус партии обновлён, уведомление закрыто!")
    else:
        print("Неверное действие.")


def main():
    batches = load_batches()
    check_notifications(batches)

    while True:
        print("\n=== МЕНЮ ТСД ===")
        print("1 — Сканировать товар и внести дату изготовления")
        print("2 — Проверить оповещения по срокам годности")
        print("3 — Отработать оповещение (уценка / снятие / продано)")
        print("0 — Выход")

        cmd = input("Выберите действие: ").strip()
        if cmd == "1":
            add_new_batch()
        elif cmd == "2":
            check_notifications(load_batches())
        elif cmd == "3":
            process_alert()
        elif cmd == "0":
            print("Смена закрыта. До свидания!")
            break
        else:
            print("Неизвестная команда.")


if __name__ == "__main__":
    main()