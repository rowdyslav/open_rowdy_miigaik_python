# /// script
# requires-python = ">=3.15"
# dependencies = [
#     "pydantic>=2.10",
#     "sensei>=0.1.1",
# ]
# ///
"""Асинхронный парсер каталога автосервисов Spravker на базе Sensei, Pydantic и re."""

from asyncio import run
from csv import DictWriter
from html import unescape
from pathlib import Path
from re import DOTALL, IGNORECASE, sub
from re import compile as re_compile
from typing import Annotated

from httpx import Response
from pydantic import BaseModel, BeforeValidator, Field
from sensei import Router

TARGET_URL = "https://msk.spravker.ru/avtoservisy-avtotehcentry/"

CARD_PATTERN = re_compile(
    r'<div[^>]+class="[^"]*org-widget[^"]*"[^>]*>(?P<card>.*?)</div>\s*</div>\s*</div>',
    DOTALL | IGNORECASE,
)
NAME_PATTERN = re_compile(
    r'<a[^>]+class="[^"]*org-widget-header__title-link[^"]*"[^>]*>(?P<name>.*?)</a>',
    DOTALL | IGNORECASE,
)
ADDRESS_PATTERN = re_compile(
    r'<span[^>]+class="[^"]*org-widget-header__meta--location[^"]*"[^>]*>(?P<address>.*?)</span>',
    DOTALL | IGNORECASE,
)
PHONE_PATTERN = re_compile(
    r"(?:\+7|8)\s*\(\d{3}\)\s*\d{3}-\d{2}-\d{2}",
)
HOURS_PATTERN = re_compile(
    r"<(?:dd|span|div)[^>]*>\s*(?P<hours>(?:ежедневно|круглосуточно|пн|вт|ср|чт|пт|сб|вс)[^<]{3,80})</(?:dd|span|div)>",
    DOTALL | IGNORECASE,
)
TAG_CLEANER = re_compile(r"<[^>]+>")

router = Router("https://msk.spravker.ru/")


def clean_html_text(value: object) -> str:
    """Очищает строку от HTML-тегов, спецсимволов и лишних пробелов."""
    if not isinstance(value, str):
        return ""
    without_tags = TAG_CLEANER.sub(" ", unescape(value))
    return sub(r"\s+", " ", without_tags).strip()


CleanStr = Annotated[str, BeforeValidator(clean_html_text)]


class ServiceCenter(BaseModel):
    """Модель карточки автосервиса с автоматической очисткой и валидацией полей."""

    name: CleanStr = Field(min_length=1, serialization_alias="Наименование организации")
    address: CleanStr = Field(default="Не указан", serialization_alias="Адрес организации")
    phones: str = Field(default="Не указаны", serialization_alias="Номера телефонов")
    work_hours: CleanStr = Field(default="Не указаны", serialization_alias="Часы работы")


@router.get(TARGET_URL)
async def fetch_autoservices_html() -> str:
    """Запрашивает HTML-страницу каталога автосервисов Москвы."""


@fetch_autoservices_html.finalize
def extract_html_text(response: Response) -> str:
    """Извлекает текстовое содержимое ответа из объекта httpx.Response."""
    response.raise_for_status()
    return response.text


def parse_service_centers(html: str) -> list[ServiceCenter]:
    """Извлекает карточки автосервисов из HTML с помощью регулярных выражений."""
    blocks = CARD_PATTERN.findall(html) or html.split("org-widget-header")[1:]
    items: list[ServiceCenter] = []

    for block in blocks:
        name_match = NAME_PATTERN.search(block)
        if not name_match:
            continue

        address_match = ADDRESS_PATTERN.search(block)
        hours_match = HOURS_PATTERN.search(block)
        unique_phones = list(dict.fromkeys(PHONE_PATTERN.findall(block)))

        items.append(
            ServiceCenter(
                name=name_match.group("name"),
                address=address_match.group("address") if address_match else "",
                phones="; ".join(unique_phones) if unique_phones else "Не указаны",
                work_hours=hours_match.group("hours") if hours_match else "",
            )
        )

    return items


def save_to_csv(records: list[ServiceCenter], output_path: Path) -> None:
    """Сохраняет провалидированные записи в CSV-файл с заголовками на русском языке."""
    fieldnames = [
        "Наименование организации",
        "Адрес организации",
        "Номера телефонов",
        "Часы работы",
    ]
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = DictWriter(file, fieldnames=fieldnames, delimiter=",")
        writer.writeheader()
        writer.writerows(record.model_dump(by_alias=True) for record in records)


async def main() -> None:
    """Запускает сбор данных через Sensei и сохраняет результат в result.csv."""
    output_file = Path("result.csv")
    html = await fetch_autoservices_html()

    centers = parse_service_centers(html)
    save_to_csv(centers, output_file)
    print(f"Успешно извлечено организаций: {len(centers)} -> {output_file.resolve()}")


if __name__ == "__main__":
    run(main())
