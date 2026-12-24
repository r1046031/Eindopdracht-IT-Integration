from src.sender.formatters.image_embedder import embed_images
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from tests.test_html_email_formatter import make_briefing


def test_preview_shows_the_logo_without_a_separate_file():
    html = embed_images(HtmlEmailFormatter().format(make_briefing()))

    assert '<img src="data:image/webp;base64,' in html
    assert "cid:" not in html
