from pydantic import BaseModel, ConfigDict


class PriceGuideEntry(BaseModel):
    """One product of the Cardmarket price guide. No lowest price means nobody sells it."""

    model_config = ConfigDict(frozen=True)

    product_id: int
    lowest_price_eur: float | None = None


class CardWatch(BaseModel):
    model_config = ConfigDict(frozen=True)

    product_id: int
    name: str
    link: str


class CardAvailability(BaseModel):
    model_config = ConfigDict(frozen=True)

    product_id: int
    name: str
    link: str
    is_in_stock: bool
    lowest_price_eur: float | None = None
