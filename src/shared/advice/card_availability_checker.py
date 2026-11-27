"""Turn a Cardmarket price guide entry into the availability of the watched card."""

from src.shared.models.card import CardAvailability, CardWatch, PriceGuideEntry


def check_card_availability(
    watch: CardWatch, entry: PriceGuideEntry | None
) -> CardAvailability:
    """A lowest price means someone sells the card now; no entry or no price means nobody does."""
    lowest_price_eur = entry.lowest_price_eur if entry else None
    return CardAvailability(
        product_id=watch.product_id,
        name=watch.name,
        link=watch.link,
        is_in_stock=lowest_price_eur is not None,
        lowest_price_eur=lowest_price_eur,
    )
