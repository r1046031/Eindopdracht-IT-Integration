import re
import unicodedata
from datetime import date, datetime, time, timedelta, timezone
from html import unescape

import pytest

from src.sender.formatters.html_email_formatter import (
    ASSETS_DIRECTORY,
    LOGO_CONTENT_ID,
    LOGO_PATH,
    TEMPLATE_NAME,
    TEMPLATES_DIRECTORY,
    HtmlEmailFormatter,
    format_clock_time,
    format_day_length,
    format_delay,
    format_euro,
    format_release_countdown,
    format_time_of_day,
    load_sprites,
)
from src.shared.advice.commute_planner import plan_commute
from src.shared.models.advice import ClothingAdvice, OutfitAdvice, RainPeriod
from src.shared.models.api_status import ApiHealth, ApiStatus
from src.shared.models.briefing import DailyBriefing
from src.shared.models.calendar import CalendarDay, CalendarEvent, CalendarLabel
from src.shared.models.card import CardAvailability
from src.shared.models.cat import CatPicture
from src.shared.models.commute import DisturbanceKind, TrainDisturbance
from src.shared.models.news import NewsItem
from src.shared.models.source import SourceName
from src.shared.models.tcg import SetReleaseNotice, TcgSet
from src.shared.models.weather import Daylight, HourlyStrip, HourSlot
from tests.conftest import (
    TEST_DAY,
    local_time,
    make_day_of_hours,
    make_forecast,
    make_school_event,
    make_train,
)

REASON = "HTTP 503 after 3 attempts"
PUBLISHED = datetime(2026, 11, 30, 5, 0, tzinfo=timezone.utc)
PNG_SIGNATURE = b"\x89PNG"
PNG_COLOR_TYPE_OFFSET = 25
PNG_COLOR_TYPE_WITH_ALPHA = 6


def make_calendar_day(*events: CalendarEvent) -> CalendarDay:
    return CalendarDay(events=list(events))


def make_card(is_in_stock: bool) -> CardAvailability:
    return CardAvailability(
        product_id=871525,
        name="Lotad (WCD05 DX 63)",
        link="https://www.cardmarket.example/Lotad",
        is_in_stock=is_in_stock,
        lowest_price_eur=17.5 if is_in_stock else None,
    )


def make_strip(*slots: HourSlot) -> HourlyStrip:
    return HourlyStrip(location="Brugge", slots=list(slots))


def make_briefing(**overrides) -> DailyBriefing:
    first_lesson = make_school_event(8, 45)
    values = {
        "day": TEST_DAY,
        "forecast": make_forecast("Brugge", make_day_of_hours(feels_like_c=8.0)),
        "weather_alerts": [],
        "school_weather_notices": [],
        "hourly_strip": make_strip(HourSlot(time=time(8, 0), temperature_c=8.0, emoji="☀️")),
        "rain_periods": [
            RainPeriod(location="Brugge", start=local_time(14), end=local_time(17), max_chance_percent=80)
        ],
        "clothing": ClothingAdvice(
            outside=OutfitAdvice(items=["Interseason jacket", "Rain jacket"]),
            running=OutfitAdvice(items=["Long pants", "Sweater or long-sleeved shirt"]),
        ),
        "daylight": Daylight(
            location="Brugge",
            sunrise=time(8, 24),
            sunset=time(16, 41),
            day_length=timedelta(hours=8, minutes=17),
        ),
        "calendar": make_calendar_day(first_lesson),
        "is_commute_needed": True,
        "commute": plan_commute(first_lesson, [make_train(8, 0, delay_minutes=3), make_train(7, 30)]),
        "belgian_news": [
            NewsItem(title="Staking bij De Lijn", source="HLN", link="https://hln.example", published=PUBLISHED)
        ],
        "tech_news": [
            NewsItem(
                title="Nieuwe Python-versie uitgebracht",
                source="Tweakers",
                link="https://tweakers.net/nieuws/1/python.html",
                published=PUBLISHED,
            )
        ],
        "theme_park_news": [
            NewsItem(
                title="Plopsaland laat bezoekers zelf taal van pretparkshow kiezen",
                source="Looopings",
                link="https://www.looopings.nl/weblog/35314/Plopsaland.html",
                published=PUBLISHED,
                is_editorial_tip=True,
            )
        ],
        "meal_planner_status": ApiStatus(health=ApiHealth.LIVE, checked_at=local_time(6, 45)),
        "set_notices": [],
        "card_availability": make_card(is_in_stock=False),
        "cat_of_the_day": None,
        "failures": {},
    }
    return DailyBriefing(**{**values, **overrides})


def render(**overrides) -> str:
    return HtmlEmailFormatter().format(make_briefing(**overrides)).html


def failure_text(source_name: str) -> str:
    return f"{source_name} could not be loaded. Got this error: {REASON}."


def find_section(html: str, name: str) -> str:
    """The part of the mail from this section's comment up to the next one or the footer."""
    start = html.index(f"<!-- {name} -->")
    return re.split(r"<!-- |</main>", html[start + 1 :])[0]


def test_full_briefing_shows_every_section():
    html = render()

    assert "Monday 30 November 2026" in html
    assert 'class="forecast-location">Brugge<' in html
    assert "Rain likely:" in html
    assert "14:00–17:00 (up to 80%)" in html
    assert "Interseason jacket · Rain jacket" in html
    assert "Long pants · Sweater or long-sleeved shirt" in html
    assert "IT Integration" in html
    assert "be in Kortrijk by <strong>08:15</strong>" in html
    assert "07:24 → 08:00" in html
    assert "+3 min" in html


def test_daylight_is_shown_under_weather():
    html = render()

    assert "Sunrise 08:24 · Sunset 16:41" in html
    assert "8 h 17 min of daylight" in html
    assert html.index("Sunrise") < html.index("What to wear")


def test_hourly_strip_shows_hour_emoji_and_temperature_under_weather():
    strip = make_strip(
        HourSlot(time=time(8, 0), temperature_c=7.6, emoji="☁️"),
        HourSlot(time=time(22, 0), temperature_c=4.4, emoji="🌙"),
    )

    html = render(hourly_strip=strip)

    assert html.count("Temperature (°C)") == 1
    assert ">Temperature (°C)<" in html
    assert ">08<" in html
    assert ">22<" in html
    assert ">☁️<" in html
    assert ">🌙<" in html
    assert ">8°<" in html
    assert ">4°<" in html
    assert html.index("Temperature (°C)") < html.index("What to wear")


def test_hourly_strip_is_left_out_without_data():
    assert "Temperature (°C)" not in render(hourly_strip=None)


def test_weather_shows_only_the_home_forecast():
    html = render()

    assert html.count('class="forecast-location"') == 1
    assert "Kortrijk" not in html.split("<!-- Weather -->")[1].split("<!-- Clothing -->")[0]


def test_weather_alerts_are_shown_as_described():
    html = render(weather_alerts=["Code yellow: wind", "Fog warning"])

    assert '<p class="alert">Code yellow: wind</p>' in html
    assert '<p class="alert">Fog warning</p>' in html


def test_school_weather_notices_are_shown_under_the_forecast():
    notice = "In Kortrijk it will be 3° warmer (max 14°)."

    html = render(school_weather_notices=[notice])

    assert f'<p class="weather-notice">{notice}</p>' in html
    assert html.index(notice) < html.index("Temperature (°C)")


def test_no_weather_notices_without_differences():
    assert 'class="weather-notice"' not in render()


def test_failed_home_weather_is_explained_under_weather_and_clothing():
    html = render(
        forecast=None,
        hourly_strip=None,
        rain_periods=[],
        clothing=None,
        daylight=None,
        failures={SourceName.HOME_WEATHER: REASON},
    )

    assert failure_text("Weather for Brugge") in find_section(html, "Weather")
    assert "because the weather could not be loaded" in find_section(html, "Clothing")
    assert 'class="forecast-location"' not in html


def test_what_to_wear_shows_no_feels_like_temperature():
    html = render()

    assert "feels-like" not in html


def test_calendar_shows_time_location_and_label():
    private_event = CalendarEvent(
        start=local_time(19), end=local_time(21), title="Dinner", calendar=CalendarLabel.PRIVATE
    )
    all_day = CalendarEvent(
        start=local_time(0),
        end=local_time(0, day=date(2026, 12, 1)),
        title="Exam week",
        is_all_day=True,
        calendar=CalendarLabel.SCHOOL_EXTRA,
    )

    html = render(calendar=make_calendar_day(all_day, make_school_event(8, 45), private_event))

    assert "All day" in html
    assert "08:45–10:45" in html
    assert "A.101" in html
    assert "19:00–21:00" in html
    assert "School extra" in html
    assert "Private" in html


def test_event_without_location_shows_no_empty_details():
    event = make_school_event(9, location="")

    html = render(calendar=make_calendar_day(event), is_commute_needed=False, commute=None)

    assert '<span class="event-title">IT Integration</span></td>' in html


def test_unavailable_calendar_is_named():
    html = render(calendar=make_calendar_day(), failures={SourceName.PRIVATE_CALENDAR: REASON})

    assert failure_text("Private calendar") in find_section(html, "Calendar")
    assert "Nothing planned today" not in html


def test_day_without_events_says_so_and_needs_no_commute():
    html = render(calendar=make_calendar_day(), is_commute_needed=False, commute=None)

    assert "Nothing planned today" in html
    assert "No commute needed today." in html


def test_failed_school_timetable_is_explained_under_calendar_and_commute():
    html = render(
        calendar=make_calendar_day(),
        is_commute_needed=False,
        commute=None,
        failures={SourceName.SCHOOL_CALENDAR: REASON},
    )

    assert "No commute needed today." not in html
    assert failure_text("School calendar") in find_section(html, "Calendar")
    assert "because the school calendar could not be loaded" in find_section(html, "Commute")


@pytest.mark.parametrize(
    ("source", "section", "missing_values"),
    [
        (SourceName.SCHOOL_WEATHER, "Weather", {}),
        (SourceName.SCHOOL_EXTRA_CALENDAR, "Calendar", {}),
        (SourceName.TRAIN_CONNECTIONS, "Commute", {"commute": None}),
        (SourceName.TRAIN_DISTURBANCES, "Commute", {}),
        (SourceName.BELGIAN_NEWS, "News", {"belgian_news": None}),
        (SourceName.TECH_NEWS, "News", {"tech_news": None}),
        (SourceName.THEME_PARK_NEWS, "News", {"theme_park_news": None}),
        (SourceName.POKEMON_SETS, "Pokémon sets", {"set_notices": None}),
        (SourceName.CAT_OF_THE_DAY, "Cat of the day", {}),
    ],
)
def test_failed_source_is_explained_once_in_its_own_section(source, section, missing_values):
    html = render(**missing_values, failures={source: REASON})

    assert failure_text(source.value) in find_section(html, section)
    assert html.count("Got this error") == 1


def test_briefing_without_failures_shows_no_errors():
    assert "Got this error" not in render()
    assert 'class="small error"' not in render()


def test_no_train_in_time_shows_hint():
    lesson = make_school_event(8, 45)

    html = render(calendar=make_calendar_day(lesson), commute=plan_commute(lesson, []))

    assert "No train arrives in time" in html


def test_news_lists_show_title_source_and_link():
    html = render()

    assert '<p class="subheading">Belgium</p>' in html
    assert "Staking bij De Lijn" in html
    assert "· HLN<" in html
    assert '<p class="subheading">Tech</p>' in html
    assert "· Tweakers<" in html
    assert 'href="https://tweakers.net/nieuws/1/python.html"' in html


def test_every_news_item_gets_the_same_list_style():
    second = NewsItem(title="Treinen rijden weer", source="VRT", link="https://vrt.example", published=PUBLISHED)
    first = make_briefing().belgian_news[0]

    html = render(belgian_news=[first, second])

    assert "Read more" not in html
    assert '<li><a href="https://hln.example">Staking bij De Lijn</a> <span class="small muted">· HLN</span></li>' in html
    assert '<li><a href="https://vrt.example">Treinen rijden weer</a> <span class="small muted">· VRT</span></li>' in html


def test_failed_news_source_keeps_the_other_lists():
    html = render(belgian_news=None, failures={SourceName.BELGIAN_NEWS: REASON})

    assert "Nieuwe Python-versie uitgebracht" in html


def test_theme_park_block_shows_one_article_with_title_and_link():
    html = render()

    assert '<p class="subheading">Theme parks</p>' in html
    assert (
        '<li><a href="https://www.looopings.nl/weblog/35314/Plopsaland.html">'
        "Plopsaland laat bezoekers zelf taal van pretparkshow kiezen</a>"
        ' <span class="small muted">· Looopings</span></li>'
    ) in html


def test_theme_park_block_without_recent_article_says_so():
    html = render(theme_park_news=[])

    assert '<p class="subheading">Theme parks</p>' in html
    assert "No news from the last 24 hours." in html


def test_footer_credits_looopings():
    assert "Looopings, My Meal Planner, TCGdex" in render()


def test_set_section_is_left_out_when_empty():
    assert "Pokémon sets" not in render(set_notices=[])


def test_set_section_shows_new_sets_and_reminders():
    notices = [
        SetReleaseNotice(
            tcg_set=TcgSet(id="me07", name="Spark Storm", release_date=date(2026, 12, 1)),
            is_new=False,
            days_until_release=1,
        ),
        SetReleaseNotice(tcg_set=TcgSet(id="me08", name="Mystery Set"), is_new=True),
    ]

    html = render(set_notices=notices)

    assert "<strong>Spark Storm</strong> releases <strong>tomorrow</strong>" in html
    assert "New set announced: <strong>Mystery Set</strong> (no release date yet)" in html


def test_card_alert_is_shown_at_top_when_in_stock():
    html = render(card_availability=make_card(is_in_stock=True))

    assert 'class="banner"' in html
    assert "Lotad (WCD05 DX 63)" in html
    assert "€17.50" in html
    assert '<td class="button button--solid"><a href="https://www.cardmarket.example/Lotad">View offer</a></td>' in html
    assert html.index('class="banner"') < html.index("<!-- Weather -->")


def test_card_alert_is_hidden_when_not_in_stock():
    html = render(card_availability=make_card(is_in_stock=False))

    assert 'class="banner"' not in html


def test_failed_card_check_is_noted_in_footer():
    html = render(card_availability=None, failures={SourceName.CARD_PRICES: REASON})

    assert 'class="banner"' not in html
    assert failure_text("Cardmarket prices") in html[html.index("<footer") :]


def test_text_from_sources_is_escaped():
    event = make_school_event(9, title="<script>x</script>")

    html = render(calendar=make_calendar_day(event), is_commute_needed=False, commute=None)

    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_train_shows_platform_and_transfers():
    lesson = make_school_event(11)
    trains = [make_train(9, 45, travel_minutes=48), make_train(10, 1, travel_minutes=63, transfers=1)]

    html = render(calendar=make_calendar_day(lesson), commute=plan_commute(lesson, trains))

    assert '<p class="ticket-times">08:57 → 09:45</p>' in html
    assert "IC 945 · Platform 5 · Direct" in html
    assert "08:58 → 10:01 · IC 1001 · Platform 5 · 1 transfer(s)" in html


def test_commute_lists_disruptions_with_link_and_kind():
    lesson = make_school_event(8, 45)
    disturbance = TrainDisturbance(
        title="Brugge - Kortrijk: signal failure",
        description="Trains may be delayed.",
        kind=DisturbanceKind.DISTURBANCE,
        published_at=local_time(6),
        link="https://www.belgiantrain.be/en/travel-info/current-traffic",
    )
    commute = plan_commute(lesson, [make_train(8, 0)]).model_copy(
        update={"disturbances": [disturbance]}
    )

    html = render(calendar=make_calendar_day(lesson), commute=commute)

    assert "Disruptions on the line" in html
    assert (
        '<a href="https://www.belgiantrain.be/en/travel-info/current-traffic">'
        "Brugge - Kortrijk: signal failure</a>"
    ) in html
    assert "· Disturbance<" in html


def test_commute_without_disruptions_shows_no_disruption_list():
    html = render()

    assert "Disruptions on the line" not in html


def test_first_train_is_the_headline_and_delays_are_marked():
    html = render()

    assert "Take the 07:24" in html
    assert '<span class="delay delay--late">+3 min</span>' in html
    assert '<span class="delay">On time</span>' in html


def test_format_helpers():
    assert format_clock_time(local_time(7, 5)) == "07:05"
    assert format_time_of_day(time(16, 41)) == "16:41"
    assert format_delay(timedelta(0)) == "On time"
    assert format_delay(timedelta(minutes=4)) == "+4 min"
    assert format_day_length(timedelta(hours=8, minutes=31)) == "8 h 31 min"
    assert format_euro(17.5) == "€17.50"


@pytest.mark.parametrize(("days", "expected"), [(0, "today"), (1, "tomorrow"), (7, "in 7 days")])
def test_format_release_countdown(days, expected):
    assert format_release_countdown(days) == expected


def test_title_shows_name_and_lotad_sprite():
    html = render()

    assert "<title>Lotad's News Letter · Monday 30 November 2026</title>" in unescape(html)
    assert "Lotad's News Letter</h1>" in unescape(html)
    assert f'<img src="cid:{LOGO_CONTENT_ID}"' in html
    assert 'alt="Lotad saying good morning"' in html


def test_lotad_stands_above_the_title():
    html = render()

    assert html.index('alt="Lotad saying good morning"') < html.index('<h1 class="masthead-title">')


def test_only_lotad_says_good_morning():
    html = render()

    assert "Good morning!" not in html
    assert 'class="greeting"' not in html


def test_body_is_split_into_header_main_and_footer():
    html = render()

    assert html.index("<header") < html.index("<main>") < html.index("</main>") < html.index("<footer")


def test_stylesheet_never_sets_text_in_capitals():
    assert "uppercase" not in render()


def test_news_sits_in_a_lotad_blue_card():
    html = render()

    assert '<div class="news-card">' in html
    assert html.index('<div class="news-card">') < html.index("Staking bij De Lijn")
    assert "background-color: #317394;" in html


def test_stylesheet_has_no_green_backgrounds():
    html = render()

    for green in ("#e3f3e6", "#d9f2cf", "#e3f6dc", "#f3fbef", "#3f8f3a", "#7cc472"):
        assert green not in html


def test_briefing_supports_light_and_dark_mode():
    html = render()

    assert "color-scheme: light dark;" in html
    assert "@media (prefers-color-scheme: dark)" in html


def test_stylesheet_is_pulled_into_one_style_tag():
    html = render()

    assert html.count("<style>") == 1
    assert ".masthead-title {" in html
    assert "@media (prefers-color-scheme: dark)" in html
    assert '<meta name="color-scheme" content="light dark">' in html


def test_template_has_no_inline_styles():
    assert "style=" not in render(card_availability=make_card(is_in_stock=True), failures={SourceName.CAT_OF_THE_DAY: REASON})


def find_section_headers(html: str) -> list[tuple[str, str]]:
    """The name and number of every section header, in mail order."""
    return re.findall(r'<h2 class="section-name">(.+?)</h2></td>\s*<td class="section-number">(\d+)</td>', html)


def test_sections_are_numbered_without_gaps():
    html = render(clothing=None, set_notices=[], cat_of_the_day=None)

    assert find_section_headers(html) == [
        ("Weather", "01"),
        ("Today", "02"),
        ("Commute", "03"),
        ("News", "04"),
        ("API App task", "05"),
    ]


def find_section_sprites(html: str) -> list[tuple[str, str, str]]:
    """The content ID, alt text and section name of every section header, in mail order."""
    return re.findall(
        r'<img src="cid:(\w+)"[^>]*alt="(\w+)" class="section-sprite"></td>\s*'
        r'<td class="section-name-cell"><h2 class="section-name">(.+?)</h2>',
        html,
    )


def test_every_section_header_shows_its_own_pokemon():
    cat = CatPicture(url="https://cdn2.thecatapi.com/images/dsc.jpg", width=581, height=720)

    html = render(set_notices=None, cat_of_the_day=cat)

    assert find_section_sprites(html) == [
        ("castform", "Castform", "Weather"),
        ("zeraora", "Zeraora", "What to wear"),
        ("rotom", "Rotom", "Today"),
        ("cyclizar", "Cyclizar", "Commute"),
        ("pelipper", "Pelipper", "News"),
        ("snorlax", "Snorlax", "API App task"),
        ("pikachu", "Pikachu", "Pokémon sets"),
        ("meowth", "Meowth", "Cat of the day"),
    ]


def test_sleeping_umbreon_closes_the_mail():
    html = render()

    umbreon = html.index('alt="Umbreon sleeping"')
    assert umbreon == html.rindex("alt=")
    assert html.index("TheCatAPI.") < umbreon < html.index("</footer>")


def is_emoji(character: str) -> bool:
    return unicodedata.category(character) == "So" and character != "°"


def test_template_has_no_emoji_of_its_own():
    template = (TEMPLATES_DIRECTORY / TEMPLATE_NAME).read_text(encoding="utf-8")

    assert [character for character in template if is_emoji(character)] == []


def test_hourly_weather_icons_are_the_only_emoji():
    strip = make_strip(HourSlot(time=time(8, 0), temperature_c=8.0, emoji="🌙"))

    html = render(
        hourly_strip=strip,
        card_availability=make_card(is_in_stock=True),
        weather_alerts=["Fog warning"],
        school_weather_notices=["Colder in Kortrijk"],
    )

    assert [character for character in html if is_emoji(character)] == ["🌙"]


def test_links_are_only_white_inside_the_news_card():
    html = render()

    assert ".news-card a {\n  color: #ffffff;" in html
    assert ".story-list a {\n  text-decoration: none;\n}" in html


def test_calendar_events_get_a_chip_per_calendar():
    event = make_school_event(9).model_copy(update={"calendar": CalendarLabel.SCHOOL_EXTRA})

    html = render(calendar=make_calendar_day(event), is_commute_needed=False, commute=None)

    assert '<span class="chip chip--school-extra">School extra</span>' in html


@pytest.mark.parametrize(
    ("health", "sentence"),
    [
        (ApiHealth.LIVE, "My Meal Planner API is live"),
        (ApiHealth.HAVING_PROBLEMS, "My Meal Planner API is having problems"),
        (ApiHealth.NOT_REACHABLE, "My Meal Planner API is not reachable"),
    ],
)
def test_meal_planner_status_is_in_the_html_and_the_plain_text(health, sentence):
    checked_at = datetime(2026, 11, 30, 5, 45, tzinfo=timezone.utc)
    status = ApiStatus(health=health, checked_at=checked_at)

    email = HtmlEmailFormatter().format(make_briefing(meal_planner_status=status))

    section = find_section(email.html, "API App task")
    assert f"{sentence}</h3>" in section
    assert ("headline--problem" in section) == (health is not ApiHealth.LIVE)
    assert f"API App task\n{sentence}.\n" in email.plain_text
    for text in (section, email.plain_text):
        assert "Checked at 06:45." in text


def test_meal_planner_section_links_to_the_app_and_the_api():
    email = HtmlEmailFormatter().format(make_briefing())

    section = find_section(email.html, "API App task")
    assert '<a href="https://ilonadefevere.com">Open the app</a>' in section
    assert '<a href="https://ilonadefevere.com/api">Open the API</a>' in section
    assert "App: https://ilonadefevere.com\nAPI: https://ilonadefevere.com/api\n" in email.plain_text


def test_cat_of_the_day_is_the_last_section():
    cat = CatPicture(url="https://cdn2.thecatapi.com/images/dsc.jpg", width=581, height=720)

    html = render(cat_of_the_day=cat)

    assert '<img src="https://cdn2.thecatapi.com/images/dsc.jpg"' in html
    assert 'alt="Cat of the day" class="cat-picture"' in html
    assert html.index("News</h2>") < html.index("Cat of the day</h2>") < html.index("</main>")


def test_cat_picture_is_scaled_to_fit_the_mail():
    cat = CatPicture(url="https://cdn2.thecatapi.com/images/big.jpg", width=1040, height=600)

    html = render(cat_of_the_day=cat)

    assert 'width="520" height="300"' in html


def test_missing_cat_hides_the_section():
    html = render(cat_of_the_day=None)

    assert 'class="cat-picture"' not in html
    assert "Cat of the day</h2>" not in html


def test_email_carries_the_logo_a_subject_and_plain_text():
    email = HtmlEmailFormatter().format(make_briefing())

    assert email.subject == "Lotad's News Letter · Monday 30 November 2026"
    assert "Monday 30 November 2026" in email.plain_text
    assert "<" not in email.plain_text
    logo = email.inline_images[0]
    assert (logo.content_id, logo.data) == (LOGO_CONTENT_ID, LOGO_PATH.read_bytes())


def test_logo_is_a_png_with_transparency():
    logo = HtmlEmailFormatter().format(make_briefing()).inline_images[0]

    assert logo.media_type == "image/png"
    assert logo.data.startswith(PNG_SIGNATURE)
    assert logo.data[PNG_COLOR_TYPE_OFFSET] == PNG_COLOR_TYPE_WITH_ALPHA


def test_logo_is_not_loaded_as_a_sprite():
    content_ids = [sprite.content_id for sprite in load_sprites(ASSETS_DIRECTORY)]

    assert "castform" in content_ids
    assert LOGO_PATH.stem not in content_ids


def test_only_the_sprites_of_shown_sections_are_attached():
    briefing = make_briefing(clothing=None, set_notices=[], cat_of_the_day=None)

    email = HtmlEmailFormatter().format(briefing)

    attached = [image.content_id for image in email.inline_images]
    assert sorted(attached) == sorted(re.findall(r'src="cid:([^"]+)"', email.html))
    assert set(attached) == {LOGO_CONTENT_ID, "castform", "rotom", "cyclizar", "pelipper", "snorlax", "umbreon_asleep"}


def test_every_shown_sprite_is_attached_as_png():
    cat = CatPicture(url="https://cdn2.thecatapi.com/images/dsc.jpg", width=581, height=720)

    email = HtmlEmailFormatter().format(make_briefing(set_notices=None, cat_of_the_day=cat))

    sprites = email.inline_images[1:]
    assert sorted(["lotad-logo", *(sprite.content_id for sprite in sprites)]) == sorted(
        re.findall(r'src="cid:([^"]+)"', email.html)
    )
    assert len(sprites) == 9
    assert all(sprite.media_type == "image/png" and sprite.data.startswith(PNG_SIGNATURE) for sprite in sprites)
