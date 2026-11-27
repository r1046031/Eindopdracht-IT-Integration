from src.fetcher.clients.cardmarket_client import LOTAD_WATCH
from src.shared.advice.card_availability_checker import check_card_availability
from src.shared.models.card import PriceGuideEntry


def test_low_price_means_in_stock():
    entry = PriceGuideEntry(product_id=LOTAD_WATCH.product_id, lowest_price_eur=17.5)

    availability = check_card_availability(LOTAD_WATCH, entry)

    assert availability.is_in_stock
    assert availability.lowest_price_eur == 17.5
    assert availability.name == "Lotad (WCD05 DX 63)"
    assert availability.link == LOTAD_WATCH.link


def test_null_low_means_not_in_stock():
    entry = PriceGuideEntry(product_id=LOTAD_WATCH.product_id, lowest_price_eur=None)

    availability = check_card_availability(LOTAD_WATCH, entry)

    assert not availability.is_in_stock
    assert availability.lowest_price_eur is None


def test_missing_entry_means_not_in_stock():
    availability = check_card_availability(LOTAD_WATCH, None)

    assert not availability.is_in_stock
    assert availability.product_id == 871525
