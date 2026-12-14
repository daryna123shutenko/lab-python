"""Перетворення HTML-карток на первинні записи."""

from bs4 import BeautifulSoup, Tag

COLUMNS = ["source_file", "card_index", "record_id", "observed_at", "group", "x", "y"]
CARD_SELECTOR = "main#measurements article.measurement"


def _text(card: Tag, selector: str) -> str:
    node = card.select_one(selector)
    return node.get_text(" ", strip=True) if node is not None else ""


def parse_page(html: str, source_file: str) -> list[dict[str, str | int]]:
    """Витягти первинні поля в порядку HTML-карток, зберігши числовий текст."""
    cards = BeautifulSoup(html, "html.parser").select(CARD_SELECTOR)
    if not cards:
        raise ValueError(f"{source_file}: відсутній контейнер або картки вимірювань.")
    records = []
    for index, card in enumerate(cards, start=1):
        time = card.select_one("time")
        records.append(
            {
                "source_file": source_file,
                "card_index": index,
                "record_id": str(card.get("data-id", "")).strip(),
                "observed_at": str(time.get("datetime", "")).strip() if time else "",
                "group": _text(card, ".group"),
                "x": _text(card, ".x"),
                "y": _text(card, ".y"),
            }
        )
    return records
