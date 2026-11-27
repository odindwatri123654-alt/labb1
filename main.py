from datetime import datetime
import json
import xml.etree.ElementTree as ET

from errors import BookingError
from storage import FileStorage
from repository import Repository
from service import BookingService


def main():
    service = BookingService(Repository(), Repository(), Repository())
    storage = FileStorage()
    print("Бронирование жилья. Перед выходом сохраните данные через меню.")

    while True:
        try:
            print("\n1. Добавить гостя\n2. Список гостей\n3. Добавить жильё"
                  "\n4. Список жилья\n5. Забронировать\n6. Список бронирований"
                  "\n7. Отменить бронирование\n8. Удалить жильё"
                  "\n9. Сохранить JSON\n10. Загрузить JSON"
                  "\n11. Сохранить XML\n12. Загрузить XML\n0. Выход")
            action = input("Выберите действие: ").strip()
            if action == "0":
                break
            elif action == "1":
                guest = service.add_guest(input("Имя гостя: "))
                print("Гость добавлен. Номер:", guest.id)
            elif action == "2":
                guests = service.get_guests()
                if not guests:
                    print("Гостей пока нет.")
                for guest in guests:
                    print(f"{guest.id}. {guest.name}")
            elif action == "3":
                title = input("Название жилья: ")
                capacity = int(input("Количество мест: "))
                price = int(input("Цена за ночь (целые рубли): "))
                house = service.add_housing(title, capacity, price)
                print("Жильё добавлено. Номер:", house.id)
            elif action == "4":
                houses = service.get_housing()
                if not houses:
                    print("Жилья пока нет.")
                for house in houses:
                    print(f"{house.id}. {house.title}, мест: {house.capacity}, "
                          f"цена: {house.price} руб./ночь")
            elif action == "5":
                guest_id = int(input("Номер гостя: "))
                housing_id = int(input("Номер жилья: "))
                start = datetime.strptime(input("Заезд (ДД-ММ-ГГГГ): ").strip(), "%d-%m-%Y").date()
                end = datetime.strptime(input("Выезд (ДД-ММ-ГГГГ): ").strip(), "%d-%m-%Y").date()
                people = int(input("Количество гостей: "))
                booking = service.book(guest_id, housing_id, start, end, people)
                print(f"Бронь №{booking.id}. Стоимость: {booking.total} руб.")
            elif action == "6":
                bookings = service.get_bookings()
                if not bookings:
                    print("Бронирований пока нет.")
                for booking in bookings:
                    status = "отменено" if booking.cancelled else "забронировано"
                    print(f"№{booking.id}: гость №{booking.guest_id}, "
                          f"жильё №{booking.housing_id}, {booking.start:%d-%m-%Y} — {booking.end:%d-%m-%Y}, "
                          f"гостей: {booking.people}, {booking.total} руб., {status}")
            elif action == "7":
                service.cancel(int(input("Номер бронирования: ")))
                print("Бронирование отменено.")
            elif action == "8":
                service.delete_housing(int(input("Номер жилья: ")))
                print("Жильё удалено.")
            elif action in ("9", "10", "11", "12"):
                filename = input("Путь к файлу: ").strip()
                if not filename:
                    raise BookingError("Укажите имя файла.")
                if action == "9":
                    storage.save_json(filename, service.export_data())
                    print("Данные сохранены в JSON.")
                elif action == "11":
                    storage.save_xml(filename, service.export_data())
                    print("Данные сохранены в XML.")
                else:
                    answer = input("Заменить текущие данные? (да/нет): ").strip().lower()
                    if answer != "да":
                        print("Загрузка отменена.")
                        continue
                    if action == "10":
                        data = storage.load_json(filename)
                    else:
                        data = storage.load_xml(filename)
                    service.import_data(data)
                    print("Данные загружены.")
            else:
                print("Такого пункта нет.")
        except BookingError as error:
            print("Ошибка приложения:", error)
        except json.JSONDecodeError:
            print("Ошибка: повреждён JSON-файл.")
        except ET.ParseError:
            print("Ошибка: повреждён XML-файл.")
        except FileNotFoundError:
            print("Ошибка: файл не найден.")
        except PermissionError:
            print("Ошибка: нет доступа к файлу или папке.")
        except UnicodeError:
            print("Ошибка: не удалось прочитать текст. Используйте UTF-8.")
        except ValueError:
            print("Ошибка: проверьте числа и даты. В меню дата вводится ДД-ММ-ГГГГ.")
        except OSError as error:
            print("Ошибка работы с файлом:", error)
        except KeyboardInterrupt:
            print("\nТекущее действие прервано. Для выхода выберите 0.")
        except EOFError:
            print("\nВвод завершён. Выход из программы.")
            break


if __name__ == "__main__":
    main()
