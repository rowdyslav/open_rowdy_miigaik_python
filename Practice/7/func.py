from re import DOTALL, finditer, search, sub


def _clean_text(value: str) -> str:
    """Убирает HTML-теги и заменяет последовательности пробельных символов одним пробелом."""
    return sub(r"\s+", " ", sub(r"<[^>]+>", " ", value)).strip()



def parse_card(card: str) -> dict[str, str]:
    """Извлекает из HTML карточки словарь с названием, адресом, телефонами и часами работы."""
    result = {"name": "", "address": "", "phones": "", "hours": ""}

    name_match = search(
        r'<a[^>]*class="[^"]*org-widget-header__title-link[^"]*"[^>]*>(?P<name>.*?)</a>',
        card,
        DOTALL,
    )
    if name_match:
        result["name"] = _clean_text(name_match.group("name"))

    address_match = search(
        r'<span[^>]*class="[^"]*org-widget-header__meta--location[^"]*"[^>]*>(?P<address>.*?)</span>',
        card,
        DOTALL,
    )
    if address_match:
        result["address"] = _clean_text(address_match.group("address"))

    field_pattern = (
        r'<span[^>]*class="[^"]*spec__index-inner[^"]*"[^>]*>(?P<label>.*?)</span>'
        r"\s*</dt>\s*"
        r'<dd[^>]*class="[^"]*spec__value[^"]*"[^>]*>(?P<value>.*?)</dd>'
    )
    label_to_key = {"Телефон": "phones", "Часы работы": "hours"}
    for match in finditer(field_pattern, card, DOTALL):
        label = _clean_text(match.group("label"))
        if label in label_to_key:
            result[label_to_key[label]] = _clean_text(match.group("value"))

    return result



def normalize_phones(text: str) -> list[str]:
    """Возвращает список телефонов в формате +7XXXXXXXXXX без повторов."""
    phones: list[str] = []
    for match in finditer(r"(?:\+7|8)?[\d\s()-]{10,20}", text):
        digits = sub(r"\D", "", match.group(0))
        if len(digits) == 11 and digits[0] in ("7", "8"):
            normalized = "+7" + digits[1:]
        elif len(digits) == 10:
            normalized = "+7" + digits
        else:
            continue
        if normalized not in phones:
            phones.append(normalized)
    return phones



def parse_hours(text: str) -> dict[str, object]:
    """Возвращает словарь с признаком ежедневной работы, временем открытия и закрытия."""
    daily = "ежедневно" in text.lower()
    if "круглосуточно" in text.lower():
        return {"daily": daily, "open": "00:00", "close": "24:00"}

    interval = search(r"(?P<open>\d{2}:\d{2})\s*[–-]\s*(?P<close>\d{2}:\d{2})", text)
    if interval:
        return {"daily": daily, "open": interval.group("open"), "close": interval.group("close")}
    return {"daily": daily, "open": "", "close": ""}
