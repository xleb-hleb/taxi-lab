"""
Лабораторная работа №4. Классы.
Вариант 20: История поездок такси.
Расширение ЛР №3 с использованием классов, наследования, итераторов,
перегрузки операций, __setattr__, __getitem__, статических методов и генераторов.
"""

import csv
import os
from datetime import datetime


DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "lab3", "data.csv")


# ─── Базовый класс ──────────────────────────────────────────────────────────────

class BaseRecord:
    """Базовый класс для записей предметной области."""

    def __setattr__(self, name, value):
        # Пропускаем все присваивания через __setattr__ для валидации
        allowed = self._allowed_fields() if hasattr(self, '_allowed_fields') else None
        if allowed is not None and name not in allowed and not name.startswith('_'):
            raise AttributeError(f"Недопустимое поле: '{name}'")
        object.__setattr__(self, name, value)

    def _allowed_fields(self):
        return set()

    def __eq__(self, other):
        return isinstance(other, self.__class__) and self.__dict__ == other.__dict__


# ─── Класс TaxiRide ─────────────────────────────────────────────────────────────

class TaxiRide(BaseRecord):
    """Одна поездка такси."""

    FIELDNAMES = ["id", "start_datetime", "end_datetime", "client_phone", "distance_km", "amount_rub"]

    def _allowed_fields(self):
        return set(self.FIELDNAMES)

    def __init__(self, id, start_datetime, end_datetime, client_phone, distance_km, amount_rub):
        self.id = int(id)
        self.start_datetime = start_datetime
        self.end_datetime = end_datetime
        self.client_phone = str(client_phone)
        self.distance_km = float(distance_km)
        self.amount_rub = float(amount_rub)

    def __repr__(self):
        return (f"TaxiRide(id={self.id}, start='{self.start_datetime}', "
                f"end='{self.end_datetime}', phone='{self.client_phone}', "
                f"dist={self.distance_km} km, amount={self.amount_rub} руб.)")

    def __str__(self):
        return (f"[{self.id:>4}] {self.start_datetime} — {self.end_datetime} | "
                f"{self.client_phone} | {self.distance_km:.1f} км | {self.amount_rub:.2f} руб.")

    def __lt__(self, other):
        return self.amount_rub < other.amount_rub

    def duration_minutes(self):
        """Длительность поездки в минутах."""
        fmt = "%Y-%m-%d %H:%M:%S"
        start = datetime.strptime(self.start_datetime, fmt)
        end   = datetime.strptime(self.end_datetime, fmt)
        return (end - start).total_seconds() / 60

    def to_dict(self):
        return {
            "id": self.id,
            "start_datetime": self.start_datetime,
            "end_datetime": self.end_datetime,
            "client_phone": self.client_phone,
            "distance_km": self.distance_km,
            "amount_rub": self.amount_rub,
        }

    @staticmethod
    def from_dict(d):
        return TaxiRide(**d)

    @staticmethod
    def csv_header():
        return TaxiRide.FIELDNAMES


# ─── Класс LongRide (наследование) ─────────────────────────────────────────────

class LongRide(TaxiRide):
    """Длинная поездка (дистанция > 20 км). Расширяет TaxiRide."""

    def _allowed_fields(self):
        return super()._allowed_fields() | {"category"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.category = "long"

    def __repr__(self):
        return f"Long{super().__repr__()}"

    @staticmethod
    def is_long(ride):
        return ride.distance_km > 20


# ─── Класс RideCollection ───────────────────────────────────────────────────────

class RideCollection:
    """Коллекция поездок с поддержкой итерации, индексирования и генераторов."""

    def __init__(self, rides=None):
        # _rides — внутреннее хранилище; не проверяется через _allowed_fields BaseRecord
        object.__setattr__(self, '_rides', list(rides) if rides else [])

    # Итератор
    def __iter__(self):
        return iter(self._rides)

    # Доступ по индексу
    def __getitem__(self, idx):
        return self._rides[idx]

    def __len__(self):
        return len(self._rides)

    def __repr__(self):
        return f"RideCollection({len(self._rides)} поездок)"

    def append(self, ride):
        self._rides.append(ride)

    # Генератор: поездки с суммой выше порога
    def rides_above_amount(self, threshold):
        for ride in self._rides:
            if ride.amount_rub >= threshold:
                yield ride

    # Генератор: поездки по телефону
    def rides_by_phone(self, phone):
        for ride in self._rides:
            if ride.client_phone == phone:
                yield ride

    # Генератор длинных поездок
    def long_rides(self):
        for ride in self._rides:
            if LongRide.is_long(ride):
                yield LongRide(ride.id, ride.start_datetime, ride.end_datetime,
                               ride.client_phone, ride.distance_km, ride.amount_rub)

    @staticmethod
    def load_from_csv(filename):
        rides = []
        with open(filename, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ride = TaxiRide.from_dict(row)
                if LongRide.is_long(ride):
                    ride = LongRide(ride.id, ride.start_datetime, ride.end_datetime,
                                    ride.client_phone, ride.distance_km, ride.amount_rub)
                rides.append(ride)
        return RideCollection(rides)

    def save_to_csv(self, filename):
        with open(filename, encoding="utf-8", newline="", mode="w") as f:
            writer = csv.DictWriter(f, fieldnames=TaxiRide.csv_header())
            writer.writeheader()
            for ride in self._rides:
                d = ride.to_dict()
                writer.writerow(d)

    def sort_by_phone(self):
        return RideCollection(sorted(self._rides, key=lambda r: r.client_phone))

    def sort_by_distance(self):
        return RideCollection(sorted(self._rides, key=lambda r: r.distance_km))

    def next_id(self):
        return max((r.id for r in self._rides), default=0) + 1


# ─── Главная функция ────────────────────────────────────────────────────────────

def add_ride_interactive(collection):
    """Добавление новой поездки через консоль."""
    def read_datetime(prompt):
        while True:
            s = input(prompt).strip()
            try:
                datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
                return s
            except ValueError:
                print("Формат: ГГГГ-ММ-ДД ЧЧ:ММ:СС")

    def read_float(prompt):
        while True:
            try:
                return float(input(prompt))
            except ValueError:
                print("Ошибка: введите число.")

    new_id   = collection.next_id()
    start_dt = read_datetime("Начало (ГГГГ-ММ-ДД ЧЧ:ММ:СС): ")
    end_dt   = read_datetime("Конец  (ГГГГ-ММ-ДД ЧЧ:ММ:СС): ")
    phone    = input("Телефон (+7XXXXXXXXXX): ").strip()
    distance = read_float("Дистанция (км): ")
    amount   = read_float("Сумма (руб): ")

    ride = TaxiRide(new_id, start_dt, end_dt, phone, distance, amount)
    if LongRide.is_long(ride):
        ride = LongRide(new_id, start_dt, end_dt, phone, distance, amount)
        print("Это длинная поездка!")
    collection.append(ride)
    print(f"Поездка добавлена: {ride}")


def main():
    print("=" * 65)
    print("Лабораторная работа №4. Вариант 20. Классы — поездки такси.")
    print("=" * 65)

    collection = RideCollection.load_from_csv(DATA_FILE)
    print(f"\nЗагружено: {collection}")

    while True:
        print("\nМеню:")
        print("  1 — Вывести все поездки")
        print("  2 — Сортировка по телефону")
        print("  3 — Сортировка по дистанции")
        print("  4 — Фильтр: поездки с суммой >= X")
        print("  5 — Длинные поездки (> 20 км)")
        print("  6 — Поездки по телефону")
        print("  7 — Доступ по индексу")
        print("  8 — Добавить поездку и сохранить")
        print("  0 — Выход")
        choice = input("Выбор: ").strip()

        if choice == "1":
            for ride in collection:
                print(ride)
        elif choice == "2":
            for ride in collection.sort_by_phone():
                print(ride)
        elif choice == "3":
            for ride in collection.sort_by_distance():
                print(ride)
        elif choice == "4":
            try:
                threshold = float(input("Минимальная сумма: "))
            except ValueError:
                print("Ошибка.")
                continue
            for ride in collection.rides_above_amount(threshold):
                print(ride)
        elif choice == "5":
            count = 0
            for ride in collection.long_rides():
                print(ride)
                count += 1
            print(f"Итого длинных поездок: {count}")
        elif choice == "6":
            phone = input("Телефон: ").strip()
            for ride in collection.rides_by_phone(phone):
                print(ride)
        elif choice == "7":
            try:
                idx = int(input(f"Индекс (0..{len(collection)-1}): "))
                print(repr(collection[idx]))
                print(f"Длительность: {collection[idx].duration_minutes():.1f} мин.")
            except (ValueError, IndexError) as e:
                print(f"Ошибка: {e}")
        elif choice == "8":
            add_ride_interactive(collection)
            collection.save_to_csv(DATA_FILE)
            print("Файл сохранён.")
        elif choice == "0":
            break
        else:
            print("Неизвестная команда.")


if __name__ == "__main__":
    main()
