"""SQLAlchemy models. Importing this package registers every table on Base."""

from app.models.anomaly_event import AnomalyEvent
from app.models.base import Base, TableName
from app.models.digest_run import DigestRun
from app.models.item import Item
from app.models.item_score import ItemScore
from app.models.mention_baseline import MentionBaseline
from app.models.post import Post
from app.models.price_snapshot import PriceSnapshot
from app.models.source import Source
from app.models.stock_analysis import StockAnalysis
from app.models.stock_synthesis import StockSynthesis
from app.models.user import User
from app.models.user_settings import UserSettings
from app.models.watchlist_item import WatchlistItem

__all__ = [
    "AnomalyEvent",
    "Base",
    "DigestRun",
    "Item",
    "ItemScore",
    "MentionBaseline",
    "Post",
    "PriceSnapshot",
    "Source",
    "StockAnalysis",
    "StockSynthesis",
    "TableName",
    "User",
    "UserSettings",
    "WatchlistItem",
]
