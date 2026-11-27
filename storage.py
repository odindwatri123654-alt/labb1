import json
import xml.etree.ElementTree as ET

from errors import BookingError


class FileStorage:
    def save_json(self, filename, data):
        text = json.dumps(data, ensure_ascii=False, indent=4)
        with open(filename, "w", encoding="utf-8") as file:
            file.write(text)

    def load_json(self, filename):
        with open(filename, "r", encoding="utf-8-sig") as file:
            return json.load(file)

    def save_xml(self, filename, data):
        root = ET.Element("booking_data")
        names = {"guests": "guest", "housing": "house", "bookings": "booking"}
        for section, item_name in names.items():
            container = ET.SubElement(root, section)
            for row in data[section]:
                item = ET.SubElement(container, item_name)
                for key, value in row.items():
                    field = ET.SubElement(item, key)
                    if type(value) is bool:
                        field.text = "true" if value else "false"
                    else:
                        field.text = str(value)
        ET.indent(root, space="    ")
        text = ET.tostring(root, encoding="unicode", xml_declaration=True)
        with open(filename, "w", encoding="utf-8") as file:
            file.write(text)

    def load_xml(self, filename):
        root = ET.parse(filename).getroot()
        names = {"guests": "guest", "housing": "house", "bookings": "booking"}
        if (root.tag != "booking_data" or root.attrib
                or len(root) != 3 or {node.tag for node in root} != set(names)):
            raise BookingError("Неверная структура корня XML.")
        data = {}
        numbers = {"id", "capacity", "price", "guest_id", "housing_id",
                   "people", "total"}
        for container in root:
            if container.attrib:
                raise BookingError("Лишние атрибуты в разделе XML.")
            rows = []
            for item in container:
                if item.tag != names[container.tag] or item.attrib:
                    raise BookingError("Неверный элемент XML.")
                row = {}
                for field in item:
                    if field.tag in row or field.attrib or len(field):
                        raise BookingError("Повторяющееся или вложенное поле XML.")
                    value = field.text or ""
                    if field.tag in numbers:
                        value = int(value)
                    elif field.tag == "cancelled":
                        if value not in ("true", "false"):
                            raise BookingError("cancelled должен быть true или false.")
                        value = value == "true"
                    row[field.tag] = value
                rows.append(row)
            data[container.tag] = rows
        return data
