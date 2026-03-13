import json
import os
from datetime import datetime, date
from typing import Optional, Dict, List, Any


DATA_FILE = "finance_data.json"
DATE_FMT = "%Y-%m-%d"


def load_data(file_path: str) -> Dict[str, Any]:
    """Зчитує дані з JSON-файлу або повертає структуру за замовчуванням."""
    if not os.path.exists(file_path):
        return {"budget": None, "expenses": []}

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        # Якщо файл пошкоджений/не читається — стартуємо з чистих даних.
        return {"budget": None, "expenses": []}

    if not isinstance(data, dict):
        return {"budget": None, "expenses": []}

    budget = data.get("budget", None)
    expenses = data.get("expenses", [])
    if budget is not None and not isinstance(budget, (int, float)):
        budget = None
    if not isinstance(expenses, list):
        expenses = []

    normalized: Dict[str, Any] = {"budget": float(budget) if budget is not None else None, "expenses": []}
    for item in expenses:
        if not isinstance(item, dict):
            continue
        amount = item.get("amount")
        category = item.get("category")
        date_str = item.get("date")
        comment = item.get("comment", "")
        if not isinstance(amount, (int, float)):
            continue
        if not isinstance(category, str) or not category.strip():
            continue
        if not isinstance(date_str, str):
            continue
        if not is_valid_date(date_str):
            continue
        if comment is None:
            comment = ""
        if not isinstance(comment, str):
            comment = str(comment)
        normalized["expenses"].append(
            {
                "amount": float(amount),
                "category": category.strip(),
                "date": date_str,
                "comment": comment.strip(),
            }
        )
    return normalized


def save_data(file_path: str, data: Dict[str, Any]) -> None:
    """Записує дані в JSON-файл (після кожної зміни)."""
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_valid_date(date_str: str) -> bool:
    try:
        datetime.strptime(date_str, DATE_FMT)
        return True
    except ValueError:
        return False


def parse_date_input(value: str) -> str:
    """
    Перетворює введення користувача у дату формату YYYY-MM-DD.
    Дозволяє 'сьогодні'/'today' або порожній рядок (трактується як сьогодні).
    """
    raw = value.strip()
    if raw == "" or raw.lower() in {"сьогодні", "today"}:
        return date.today().strftime(DATE_FMT)
    if is_valid_date(raw):
        return raw
    raise ValueError("Невірний формат дати. Використовуйте YYYY-MM-DD (наприклад 2026-03-13).")


def parse_amount(value: str) -> float:
    """
    Парсить суму. Дозволяє десятковий роздільник '.' або ','.
    Сума має бути додатною.
    """
    raw = value.strip().replace(" ", "").replace(",", ".")
    amount = float(raw)
    if amount <= 0:
        raise ValueError("Сума має бути більшою за 0.")
    return amount


def format_money(value: Optional[float]) -> str:
    if value is None:
        return "не встановлено"
    return f"{value:.2f}"


def total_expenses(expenses: List[Dict[str, Any]]) -> float:
    return sum(float(e["amount"]) for e in expenses)


def remaining_budget(data: Dict[str, Any]) -> Optional[float]:
    if data["budget"] is None:
        return None
    return float(data["budget"]) - total_expenses(data["expenses"])


def cmd_help() -> None:
    print(
        "\nДоступні команди:\n"
        "- допомога\n"
        "- встановити бюджет\n"
        "- додати витрату\n"
        "- показати витрати\n"
        "- витрати за дату\n"
        "- витрати за період\n"
        "- витрати за категорією\n"
        "- залишок\n"
        "- звіт за категоріями\n"
        "- вийти\n"
    )


def prompt_budget() -> float:
    while True:
        value = input("Введіть суму бюджету: ").strip()
        try:
            return parse_amount(value)
        except ValueError as e:
            print(f"Помилка: {e}")


def prompt_expense() -> dict:
    # Основні поля витрати: сума, категорія, дата, коментар.
    while True:
        amount_raw = input("Сума витрати: ").strip()
        try:
            amount = parse_amount(amount_raw)
            break
        except ValueError as e:
            print(f"Помилка: {e}")

    while True:
        category = input("Категорія: ").strip()
        if category:
            break
        print("Помилка: категорія не може бути порожньою.")

    while True:
        date_raw = input("Дата (YYYY-MM-DD) або Enter/\"сьогодні\": ").strip()
        try:
            date_str = parse_date_input(date_raw)
            break
        except ValueError as e:
            print(f"Помилка: {e}")

    comment = input("Коментар (необов'язково): ").strip()
    return {"amount": amount, "category": category, "date": date_str, "comment": comment}


def print_expenses(expenses: List[Dict[str, Any]]) -> None:
    if not expenses:
        print("Немає витрат для відображення.")
        return

    # Виводимо у зручному форматі, відсортувавши за датою.
    sorted_items = sorted(expenses, key=lambda e: (e["date"], e["category"].lower()))
    print("\nСписок витрат:")
    for idx, e in enumerate(sorted_items, 1):
        comment_part = f" | {e['comment']}" if e.get("comment") else ""
        print(f"{idx}. {e['date']} | {e['category']} | {e['amount']:.2f}{comment_part}")
    print(f"Разом витрат: {total_expenses(expenses):.2f}\n")


def filter_by_date(expenses: List[Dict[str, Any]], date_str: str) -> List[Dict[str, Any]]:
    return [e for e in expenses if e["date"] == date_str]


def filter_by_period(expenses: List[Dict[str, Any]], start_date: str, end_date: str) -> List[Dict[str, Any]]:
    start = datetime.strptime(start_date, DATE_FMT).date()
    end = datetime.strptime(end_date, DATE_FMT).date()
    if end < start:
        start, end = end, start
    result: List[Dict[str, Any]] = []
    for e in expenses:
        d = datetime.strptime(e["date"], DATE_FMT).date()
        if start <= d <= end:
            result.append(e)
    return result


def filter_by_category(expenses: List[Dict[str, Any]], category: str) -> List[Dict[str, Any]]:
    wanted = category.strip().lower()
    return [e for e in expenses if e["category"].strip().lower() == wanted]


def report_by_categories(expenses: List[Dict[str, Any]]) -> Dict[str, float]:
    totals: Dict[str, float] = {}
    for e in expenses:
        cat = e["category"].strip()
        totals[cat] = totals.get(cat, 0.0) + float(e["amount"])
    return dict(sorted(totals.items(), key=lambda kv: (-kv[1], kv[0].lower())))


def warn_if_over_budget(data: Dict[str, Any]) -> None:
    # Попередження після додавання витрати: чи не перевищено бюджет.
    if data["budget"] is None:
        return
    rem = remaining_budget(data)
    if rem is None:
        return
    if rem < 0:
        print(f"Увага: бюджет перевищено на {abs(rem):.2f}!")


def normalize_command(text: str) -> str:
    return " ".join(text.strip().lower().split())


def main() -> None:
    data = load_data(DATA_FILE)

    print("Вітаю! Я консольний бот “Фінансовий трекер студента”.")
    print("Напишіть “допомога”, щоб побачити список команд.\n")

    while True:
        cmd = normalize_command(input("Команда> "))

        if cmd in {"вийти", "exit", "quit"}:
            print("До зустрічі!")
            return

        if cmd in {"допомога", "help", "?"}:
            cmd_help()
            continue

        if cmd == "встановити бюджет":
            data["budget"] = prompt_budget()
            save_data(DATA_FILE, data)
            print(f"Бюджет встановлено: {data['budget']:.2f}")
            continue

        if cmd == "додати витрату":
            expense = prompt_expense()
            data["expenses"].append(expense)
            save_data(DATA_FILE, data)
            print("Витрату додано.")
            warn_if_over_budget(data)
            continue

        if cmd == "показати витрати":
            print_expenses(data["expenses"])
            continue

        if cmd == "витрати за дату":
            raw = input("Введіть дату (YYYY-MM-DD) або Enter/\"сьогодні\": ").strip()
            try:
                d = parse_date_input(raw)
            except ValueError as e:
                print(f"Помилка: {e}")
                continue
            print_expenses(filter_by_date(data["expenses"], d))
            continue

        if cmd == "витрати за період":
            start_raw = input("Початкова дата (YYYY-MM-DD): ").strip()
            end_raw = input("Кінцева дата (YYYY-MM-DD): ").strip()
            try:
                start_d = parse_date_input(start_raw)
                end_d = parse_date_input(end_raw)
            except ValueError as e:
                print(f"Помилка: {e}")
                continue
            print_expenses(filter_by_period(data["expenses"], start_d, end_d))
            continue

        if cmd == "витрати за категорією":
            category = input("Категорія: ").strip()
            if not category:
                print("Помилка: категорія не може бути порожньою.")
                continue
            print_expenses(filter_by_category(data["expenses"], category))
            continue

        if cmd == "залишок":
            if data["budget"] is None:
                print("Бюджет ще не встановлено. Використайте команду “встановити бюджет”.")
                continue
            rem = remaining_budget(data)
            print(f"Бюджет: {format_money(data['budget'])}")
            print(f"Витрачено: {total_expenses(data['expenses']):.2f}")
            print(f"Залишок: {format_money(rem)}")
            continue

        if cmd == "звіт за категоріями":
            totals = report_by_categories(data["expenses"])
            if not totals:
                print("Немає витрат для звіту.")
                continue
            print("\nЗвіт за категоріями:")
            for cat, amount in totals.items():
                print(f"- {cat}: {amount:.2f}")
            print("")
            continue

        if cmd == "":
            continue

        print("Не розумію команду. Напишіть “допомога”, щоб побачити доступні команди.")


if __name__ == "__main__":
    main()

