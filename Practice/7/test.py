from pathlib import Path

from func import normalize_phones, parse_card, parse_hours


def test_parse_card_full_saved_card():
    card = Path("card_sample.html").read_text(encoding="utf-8")
    result = parse_card(card)
    assert result["name"]
    assert result["address"]
    assert result["phones"] == "+7 (495) 514-38-22"
    assert result["hours"] == "ежедневно, 09:00–20:00"


def test_parse_card_missing_fields():
    card = """
        <div class="org-widget ">
          <a class="org-widget-header__title-link">Тест</a>
          <dl><dt><span class="spec__index-inner">Телефон</span></dt>
          <dd class="spec__value">8 (800) 707-06-42</dd></dl>
        </div>
    """
    result = parse_card(card)
    assert result == {
        "name": "Тест",
        "address": "",
        "phones": "8 (800) 707-06-42",
        "hours": "",
    }


def test_normalize_phones_formats():
    assert normalize_phones("+7 (495) 514-38-22") == ["+74955143822"]
    assert normalize_phones("8 (800) 707-06-42") == ["+78007070642"]
    assert normalize_phones("+7 495 120-20-45, 495 661 30 40") == [
        "+74951202045",
        "+74956613040",
    ]
    assert normalize_phones("+7 (495) 661-30-40, +7 (495) 661-30-40") == ["+74956613040"]
    assert normalize_phones("") == []


def test_parse_hours_en_dash_and_hyphen():
    assert parse_hours("ежедневно, 09:00–20:00") == {
        "daily": True, "open": "09:00", "close": "20:00",
    }
    assert parse_hours("ежедневно, 09:00-21:00") == {
        "daily": True, "open": "09:00", "close": "21:00",
    }
    assert parse_hours("пн-пт 09:00–19:00; сб 10:00-14:00") == {
        "daily": False, "open": "09:00", "close": "19:00",
    }


def test_parse_hours_24h():
    assert parse_hours("ежедневно, круглосуточно") == {
        "daily": True, "open": "00:00", "close": "24:00",
    }
