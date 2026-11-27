from datetime import date

from models import Booking, Guest, Housing
from errors import BookingError


class BookingService:
    def __init__(self, guests, housing, bookings):
        self.guests = guests
        self.housing = housing
        self.bookings = bookings

    def add_guest(self, name):
        name = name.strip()
        if not name:
            raise BookingError("Имя не должно быть пустым.")
        return self.guests.add(Guest(name))

    def add_housing(self, title, capacity, price):
        title = title.strip()
        if not title or capacity <= 0 or price <= 0:
            raise BookingError("Укажите название, положительную вместимость и цену.")
        return self.housing.add(Housing(title, capacity, price))

    def get_guests(self):
        return self.guests.get_all()

    def get_housing(self):
        return self.housing.get_all()

    def get_bookings(self):
        return self.bookings.get_all()

    def book(self, guest_id, housing_id, start, end, people):
        self.guests.get(guest_id)
        house = self.housing.get(housing_id)
        if start < date.today() or end <= start:
            raise BookingError("Заезд — не в прошлом, выезд — позже заезда.")
        if people <= 0 or people > house.capacity:
            raise BookingError("Число гостей должно быть от 1 до вместимости жилья.")

        for booking in self.bookings.get_all():
            if (booking.housing_id == housing_id and not booking.cancelled
                    and start < booking.end and booking.start < end):
                raise BookingError("Жильё занято на эти даты.")

        nights = (end - start).days
        total = nights * house.price
        return self.bookings.add(Booking(guest_id, housing_id, start, end, people, total))

    def cancel(self, booking_id):
        booking = self.bookings.get(booking_id)
        if booking.cancelled:
            raise BookingError("Бронирование уже отменено.")
        booking.cancelled = True
        self.bookings.update(booking)

    def delete_housing(self, housing_id):
        self.housing.get(housing_id)
        for booking in self.bookings.get_all():
            if booking.housing_id == housing_id:
                raise BookingError("Нельзя удалить жильё с историей бронирований.")
        self.housing.delete(housing_id)

    def export_data(self):
        data = {"guests": [], "housing": [], "bookings": []}
        for guest in self.get_guests():
            data["guests"].append({"id": guest.id, "name": guest.name})
        for house in self.get_housing():
            data["housing"].append({"id": house.id, "title": house.title,
                                    "capacity": house.capacity, "price": house.price})
        for booking in self.get_bookings():
            data["bookings"].append({
                "id": booking.id, "guest_id": booking.guest_id,
                "housing_id": booking.housing_id,
                "start": booking.start.isoformat(), "end": booking.end.isoformat(),
                "people": booking.people, "total": booking.total,
                "cancelled": booking.cancelled,
            })
        return data

    def import_data(self, data):
        fields = {
            "guests": {"id", "name"},
            "housing": {"id", "title", "capacity", "price"},
            "bookings": {"id", "guest_id", "housing_id", "start", "end",
                         "people", "total", "cancelled"},
        }
        numbers = {"id", "capacity", "price", "guest_id", "housing_id",
                   "people", "total"}
        if not isinstance(data, dict) or set(data) != set(fields):
            raise BookingError("Нужны разделы guests, housing и bookings.")
        for section, required in fields.items():
            if not isinstance(data[section], list):
                raise BookingError("Раздел " + section + " должен быть списком.")
            ids = set()
            for row in data[section]:
                if not isinstance(row, dict) or set(row) != required:
                    raise BookingError("Неверные поля в разделе " + section + ".")
                for key, value in row.items():
                    if key in numbers:
                        if type(value) is not int or value <= 0:
                            raise BookingError(key + " должно быть положительным целым.")
                    elif key == "cancelled":
                        if type(value) is not bool:
                            raise BookingError("cancelled должно быть логическим значением.")
                    elif not isinstance(value, str) or not value.strip():
                        raise BookingError(key + " должно быть непустой строкой.")
                if row["id"] in ids:
                    raise BookingError("Повторяющийся номер в разделе " + section + ".")
                ids.add(row["id"])

        guests = []
        houses = []
        bookings = []
        for row in data["guests"]:
            guest = Guest(row["name"])
            guest.id = row["id"]
            guests.append(guest)
        for row in data["housing"]:
            house = Housing(row["title"], row["capacity"], row["price"])
            house.id = row["id"]
            houses.append(house)
        guest_ids = {guest.id for guest in guests}
        housing_by_id = {house.id: house for house in houses}
        for row in data["bookings"]:
            if row["guest_id"] not in guest_ids or row["housing_id"] not in housing_by_id:
                raise BookingError("Бронь ссылается на отсутствующего гостя или жильё.")
            try:
                start = date.fromisoformat(row["start"])
                end = date.fromisoformat(row["end"])
            except ValueError as error:
                raise BookingError("Дата в файле должна быть ГГГГ-ММ-ДД.") from error
            if start.isoformat() != row["start"] or end.isoformat() != row["end"]:
                raise BookingError("Дата в файле должна быть ГГГГ-ММ-ДД.")
            house = housing_by_id[row["housing_id"]]
            if end <= start or row["people"] > house.capacity:
                raise BookingError("Неверные даты или число гостей в брони.")
            if row["total"] != (end - start).days * house.price:
                raise BookingError("Стоимость брони не совпадает с числом ночей и ценой.")
            booking = Booking(row["guest_id"], row["housing_id"], start, end,
                              row["people"], row["total"])
            booking.id = row["id"]
            booking.cancelled = row["cancelled"]
            for previous in bookings:
                if (not booking.cancelled and not previous.cancelled
                        and booking.housing_id == previous.housing_id
                        and start < previous.end and previous.start < end):
                    raise BookingError("В файле есть пересекающиеся активные брони.")
            bookings.append(booking)

        self.guests.replace_all(guests)
        self.housing.replace_all(houses)
        self.bookings.replace_all(bookings)
