# Cat of the day

Add a "Cat of the day" section to the morning briefing with one random cat photo from TheCatAPI.

## Agreed decisions

- Source: [TheCatAPI](https://thecatapi.com/) `GET https://api.thecatapi.com/v1/images/search`, no API key (one call a day is well within the anonymous limit).
- The mail links to the image URL through `<img src>`, so there is no attachment and no new dependency. The payload stays small for Blob Storage and Service Bus.
- Placement: the last section of the mail, as a sign-off. If the API fails, the section is left out and the failure is logged, the same way other failing sources are handled.

## Constraints and guidance

- Follow the best practices and guidelines in `AGENTS.md` (there is no `ARCHITECTURE.md` in this repo), the `clean-code`, `python-api-client`, and `python-pytest` skills, and the briefing e-mail style memory (sentence case, Lotad blue, light/dark).
- Reuse `send_with_retry` and validate the payload with Pydantic. Raise `PayloadValidationError` when the payload is invalid or the list is empty.
- No secrets and no new environment variables. The constants go at the top of the client module.
- No Azure, hosting, or infrastructure files.
- Commit gate: after each file, ask for a yes/no commit approval before moving on to the next file.

## Implementation plan

1. [x] **Model**: add `src/shared/models/cat.py` with a frozen `CatPicture` (`url`, `width`, `height`).
2. [x] **Client**: add `src/fetcher/clients/cat_client.py` with `CatClient.fetch_random_picture()` and `CatClientSettings`. It takes the first item of the response list.
3. [x] **Client tests**: add `tests/test_cat_client.py` with an inline sample response (same style as the Hacker News tests), covering the happy path, an empty list, an invalid payload, and a retry on 5xx.
4. [x] **Briefing model**: add `cat_of_the_day: CatPicture | None` to `DailyBriefing`.
5. [x] **Builder**: add a `CatSource` protocol, a `cat` field in `BriefingSources`, and a `_fetch_cat_of_the_day` method that returns `None` on `BriefingError`. Update `tests/test_briefing_builder.py` to test both success and failure.
6. [x] **Wiring**: create the `CatClient` in `src/preview_briefing.py`.
7. [x] **Template**: add a sentence-case "Cat of the day" section at the end of `daily_briefing.html.j2`. The image is responsive (`max-width:100%`, width and height attributes, alt text) and the section is hidden when the value is `None`.
8. [ ] **Formatter tests**: update `tests/test_html_email_formatter.py` to check that the section is shown when a picture is present and absent when the value is `None`.
9. [ ] **Docs**: add TheCatAPI to the sources and current-status lists in `AGENTS.md`.
10. [ ] **Verify**: run `pytest`, then `python -m src.preview_briefing` and check the cat in the `output/` HTML in both light and dark mode.

## Definition of done

- [ ] All tests pass.
- [ ] The project runs (`python -m src.preview_briefing` writes the briefing).
- [ ] The preview mail ends with a "Cat of the day" section that shows a cat photo.
- [ ] If the cat API fails, the rest of the briefing still renders, without the cat section, and the error is logged.
- [ ] This plan file is removed after the work is complete.
