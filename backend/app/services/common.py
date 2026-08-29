"""Shared query and normalization helpers."""

from enum import StrEnum

from sqlalchemy import Select, asc, desc


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


def normalize_username(username: str) -> str:
    """Strip a leading @ and lower-case for consistent lookups."""
    return username.strip().lstrip("@").lower()


def normalize_ticker(ticker: str) -> str:
    return ticker.strip().upper()


def apply_sort(
    statement: Select[tuple[object, ...]],
    column: object,
    sort_order: SortOrder,
) -> Select[tuple[object, ...]]:
    direction = desc if sort_order is SortOrder.DESC else asc
    return statement.order_by(direction(column))
