"""The text of the briefing e-mail must be readable: WCAG AA asks for a contrast ratio of at least 4.5:1."""

import re

import pytest

from src.sender.formatters.html_email_formatter import TEMPLATES_DIRECTORY

MINIMUM_CONTRAST_RATIO = 4.5
DARK_MODE_QUERY = "@media (prefers-color-scheme: dark) {"
NARROW_SCREEN_QUERY = "@media (max-width: 620px) {"

BACKGROUND_BY_TEXT = [
    (".page", ".page"),
    (".page", ".container"),
    (".page", ".banner"),
    (".page", ".ticket"),
    ("a", ".container"),
    (".muted", ".container"),
    (".muted", ".ticket"),
    (".error", ".container"),
    (".alert", ".container"),
    (".masthead-title", ".container"),
    (".masthead-date", ".masthead-date"),
    (".section-header", ".section-header"),
    (".headline", ".container"),
    (".headline--problem", ".container"),
    (".subheading", ".container"),
    (".forecast-location", ".container"),
    (".forecast-temperature", ".container"),
    (".strip", ".strip"),
    (".strip-label", ".strip"),
    (".strip-hour", ".strip"),
    (".strip-temperature", ".strip"),
    (".button--solid a", ".button--solid"),
    (".button--outline a", ".container"),
    (".rows .time-cell", ".container"),
    (".news-card", ".news-card"),
    (".news-card a", ".news-card"),
    (".news-card .section-header", ".news-card .section-header"),
    (".news-card .headline", ".news-card"),
    (".news-card .subheading", ".news-card"),
    (".news-card .muted", ".news-card"),
    (".news-card .error", ".news-card"),
    (".chip--school", ".chip--school"),
    (".chip--school-extra", ".chip--school-extra"),
    (".chip--private", ".chip--private"),
    (".ticket-times", ".ticket"),
    (".delay", ".delay"),
    (".delay--late", ".delay--late"),
    (".footer-text", ".container"),
]


def parse_colors(css: str, property_name: str) -> dict[str, str]:
    """The colour that each selector sets for one property."""
    colors = {}
    for selectors, declarations in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        color = re.search(rf"(?<![\w-]){property_name}:\s*(#[0-9a-f]{{6}})", declarations)
        if color:
            colors.update({selector.strip(): color[1] for selector in selectors.split(",")})
    return colors


def load_theme_colors(property_name: str) -> dict[str, dict[str, str]]:
    css = (TEMPLATES_DIRECTORY / "daily_briefing.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    light_css, remaining_css = css.split(DARK_MODE_QUERY)
    dark_css = remaining_css.split(NARROW_SCREEN_QUERY)[0]
    light = parse_colors(light_css, property_name)
    return {"light": light, "dark": light | parse_colors(dark_css, property_name)}


TEXT_COLORS = load_theme_colors("color")
BACKGROUND_COLORS = load_theme_colors("background-color")


def calculate_luminance(color: str) -> float:
    channels = [int(color[start : start + 2], 16) / 255 for start in (1, 3, 5)]
    red, green, blue = [
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels
    ]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def calculate_contrast_ratio(first_color: str, second_color: str) -> float:
    darker, lighter = sorted([calculate_luminance(first_color), calculate_luminance(second_color)])
    return (lighter + 0.05) / (darker + 0.05)


def test_contrast_ratio_of_black_on_white():
    assert calculate_contrast_ratio("#000000", "#ffffff") == pytest.approx(21)


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize(("text", "background"), BACKGROUND_BY_TEXT)
def test_text_is_readable_on_its_background(theme, text, background):
    ratio = calculate_contrast_ratio(TEXT_COLORS[theme][text], BACKGROUND_COLORS[theme][background])

    assert ratio >= MINIMUM_CONTRAST_RATIO


def test_every_text_color_is_checked():
    checked = {text for text, _ in BACKGROUND_BY_TEXT}

    assert set(TEXT_COLORS["dark"]) - {"body"} == checked
