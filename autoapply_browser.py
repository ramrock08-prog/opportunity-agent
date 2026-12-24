"""Playwright driver and ATS adapters for auto-apply.

Imported lazily by :mod:`autoapply`, so the API process and the tests do
not need Playwright installed. Install it with::

    pip install -r requirements-dev.txt
    playwright install

Every adapter fills the form the way a careful human would, then either
submits or stops and reports ``needs_review``. It never solves a CAPTCHA
and never invents an answer: a required field with no known answer stops
the submission.
"""

from pathlib import Path

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright
except ImportError:  # The rest of the app works without Playwright.
    sync_playwright = None

    class PlaywrightTimeout(Exception):
        """Placeholder so references stay valid without Playwright."""


SUBMIT_SELECTORS = {
    "greenhouse": [
        "#submit_app",
        "button[type=submit]",
        "input[type=submit]",
    ],
    "lever": [
        "button[type=submit]",
        "input[type=submit='submit']",
    ],
    "ashby": [
        "button[type=submit]",
    ],
    "_generic": [
        "button[type=submit]",
        "input[type=submit]",
        "button:has-text('Submit')",
        "button:has-text('Apply')",
    ],
}

CONFIRMATION_PHRASES = (
    "thank you",
    "thanks for applying",
    "application submitted",
    "application received",
    "we received your application",
    "successfully submitted",
    "your application has been",
)

CAPTCHA_MARKERS = (
    "recaptcha",
    "hcaptcha",
    "cf-turnstile",
    "g-recaptcha",
)

# Answer values that mean "tick the box".
_AFFIRMATIVE = {"yes", "true", "1", "y"}
_NEGATIVE = {"no", "false", "0", "n"}


class ApplicationBot:
    """A short-lived, synchronous browser session that submits forms."""

    def __init__(self, settings, answers, log=print):
        self.settings = settings
        self.answers = answers
        self.log = log
        self._playwright = None
        self._browser = None
        self._context = None

    # -- lifecycle --------------------------------------------------

    def __enter__(self):
        if sync_playwright is None:
            raise RuntimeError(
                "Auto-apply needs Playwright. Install it with "
                "'pip install -r requirements-dev.txt' and "
                "'playwright install'."
            )

        self._playwright = sync_playwright().start()
        self._browser = self._launch_browser()
        self._context = self._browser.new_context(
            viewport={"width": 1280, "height": 900},
            accept_downloads=True,
            locale="en-US",
        )
        return self

    def __exit__(self, exc_type, exc, tb):
        for closer in (self._context, self._browser):
            try:
                if closer is not None:
                    closer.close()
            except Exception:
                pass

        try:
            if self._playwright is not None:
                self._playwright.stop()
        except Exception:
            pass

        return False

    def _launch_browser(self):
        channel = (self.settings.browser_channel or "").strip()

        if channel:
            try:
                return self._playwright.chromium.launch(
                    channel=channel,
                    headless=self.settings.headless,
                )
            except Exception as error:
                self.log(
                    f"Could not launch '{channel}' ({error}); "
                    "falling back to bundled Chromium."
                )

        try:
            return self._playwright.chromium.launch(
                headless=self.settings.headless
            )
        except Exception as error:
            raise RuntimeError(
                "Could not launch a browser. Run 'playwright install' "
                "or set browser_channel to an installed browser."
            ) from error

    # -- public API -------------------------------------------------

    def apply(self, entry: dict, dry_run: bool = False) -> dict:
        """Fill and (unless dry_run) submit one application."""
        ats = entry.get("ats") or "generic"
        page = self._context.new_page()
        page.set_default_timeout(20000)

        try:
            self._open_application(page, entry)
            self._dismiss_cookie_banner(page)

            if self._has_captcha(page):
                return {
                    "decision": "needs_review",
                    "reason": "A CAPTCHA blocks automated submission.",
                    "detail": "",
                }

            filled = self._fill_standard_fields(page)
            missing = self._required_but_empty(page)

            if missing:
                return {
                    "decision": "needs_review",
                    "reason": (
                        "Required questions need your answer: "
                        + "; ".join(missing[:4])
                    ),
                    "detail": f"filled={filled}",
                }

            allow_submit = self.settings.submit and not dry_run

            if ats == "generic" and not self.settings.allow_generic:
                allow_submit = False

            if not allow_submit:
                return {
                    "decision": "filled",
                    "reason": (
                        "Form filled; submission disabled "
                        f"(filled={filled})."
                    ),
                    "detail": "",
                }

            return self._submit(page, entry, ats)
        except PlaywrightTimeout:
            return {
                "decision": "failed",
                "reason": "Timed out loading or filling the form.",
                "detail": "",
            }
        except Exception as error:  # noqa: BLE001 - report, never crash
            return {
                "decision": "failed",
                "reason": f"Browser error: {error}",
                "detail": "",
            }
        finally:
            page.close()

    # -- navigation -------------------------------------------------

    def _open_application(self, page, entry: dict) -> None:
        url = entry["application_url"]
        ats = entry.get("ats")

        if ats == "lever" and not url.rstrip("/").endswith("/apply"):
            url = url.rstrip("/") + "/apply"

        page.goto(url, wait_until="domcontentloaded")

        # Some postings hide the form behind an "Apply" button.
        for label in ("Apply for this job", "Apply Now", "Apply"):
            try:
                button = page.get_by_role(
                    "link", name=label, exact=False
                )
                if button.count() and button.first.is_visible():
                    button.first.click(timeout=3000)
                    page.wait_for_timeout(1000)
                    break
            except Exception:
                continue

        page.wait_for_timeout(800)

    def _dismiss_cookie_banner(self, page) -> None:
        for label in ("Accept all", "Accept All", "Accept", "I agree"):
            try:
                button = page.get_by_role(
                    "button", name=label, exact=True
                )
                if button.count() and button.first.is_visible():
                    button.first.click(timeout=2000)
                    break
            except Exception:
                continue

    def _has_captcha(self, page) -> bool:
        try:
            html = page.content().lower()
        except Exception:
            return False

        return any(marker in html for marker in CAPTCHA_MARKERS)

    # -- form filling -----------------------------------------------

    def _fill_standard_fields(self, page) -> int:
        from autoapply import resolve_answer

        filled = 0
        elements = page.query_selector_all(
            "input, textarea, select"
        )

        for element in elements:
            try:
                if not element.is_visible() or element.is_disabled():
                    continue

                field_type = (
                    element.get_attribute("type") or "text"
                ).lower()

                if field_type in ("hidden", "submit", "button"):
                    continue

                label = self._field_label(element)

                if field_type == "file":
                    filled += self._handle_file(element, label)
                    continue

                answer = resolve_answer(self.answers, label)

                if field_type == "checkbox":
                    filled += self._handle_checkbox(element, answer)
                    continue

                if field_type == "radio":
                    continue  # handled as a group below

                if not answer:
                    continue

                if element.evaluate("el => el.tagName") == "SELECT":
                    if self._select_by_text(element, answer):
                        filled += 1
                    continue

                current = element.input_value() or ""

                if current.strip():
                    continue

                element.fill(answer)
                filled += 1
            except Exception:
                continue

        filled += self._handle_radio_groups(page)
        return filled

    def _field_label(self, element) -> str:
        try:
            return element.evaluate(
                """
                (el) => {
                  const labels = el.labels ? Array.from(el.labels) : [];
                  const parts = labels.map((l) => l.innerText || '');
                  parts.push(el.getAttribute('aria-label') || '');
                  parts.push(el.getAttribute('placeholder') || '');
                  parts.push(el.getAttribute('name') || '');
                  parts.push(el.getAttribute('id') || '');
                  parts.push(el.getAttribute('data-field-label') || '');
                  return parts.filter(Boolean).join(' ');
                }
                """
            )
        except Exception:
            return ""

    def _handle_file(self, element, label: str) -> int:
        lowered = label.lower()
        path = ""

        if "cover" in lowered and self.settings.cover_letter_path:
            path = self.settings.cover_letter_path
        elif self.settings.resume_path:
            path = self.settings.resume_path

        if not path or not Path(path).exists():
            return 0

        try:
            element.set_input_files(path)
            return 1
        except Exception:
            return 0

    def _handle_checkbox(self, element, answer: str) -> int:
        decision = (answer or "").strip().lower()

        if decision not in _AFFIRMATIVE and decision not in _NEGATIVE:
            return 0

        try:
            should_check = decision in _AFFIRMATIVE
            checked = element.is_checked()

            if should_check != checked:
                element.click()
                return 1
        except Exception:
            return 0

        return 0

    def _handle_radio_groups(self, page) -> int:
        from autoapply import resolve_answer

        filled = 0

        try:
            names = page.evaluate(
                """
                () => Array.from(
                  new Set(
                    Array.from(document.querySelectorAll(
                      "input[type=radio]"
                    )).map((el) => el.name).filter(Boolean)
                  )
                )
                """
            )
        except Exception:
            return 0

        for name in names:
            try:
                group = page.query_selector_all(
                    f"input[type=radio][name='{name}']"
                )

                if not group:
                    continue

                label = self._field_label(group[0])
                answer = resolve_answer(self.answers, label)

                if not answer:
                    continue

                target = answer.strip().lower()

                for option in group:
                    option_label = self._field_label(option)

                    if target and target in option_label.lower():
                        option.click()
                        filled += 1
                        break
            except Exception:
                continue

        return filled

    def _select_by_text(self, element, answer: str) -> bool:
        target = (answer or "").strip().lower()

        try:
            options = element.evaluate(
                """
                (el) => Array.from(el.options).map((o) => ({
                  value: o.value, text: o.textContent || ''
                }))
                """
            )
        except Exception:
            return False

        for option in options:
            text = (option.get("text") or "").strip().lower()
            value = (option.get("value") or "").strip().lower()

            if target and (target == text or target == value
                           or target in text):
                try:
                    element.select_option(value=option["value"])
                    return True
                except Exception:
                    return False

        return False

    def _required_but_empty(self, page) -> list[str]:
        try:
            return page.evaluate(
                """
                () => {
                  const out = [];
                  for (const el of document.querySelectorAll(
                    "input, textarea, select"
                  )) {
                    const type = (el.type || '').toLowerCase();
                    if (['hidden','submit','button','file'].includes(type))
                      continue;
                    if (el.offsetParent === null) continue;
                    if (!el.required && !el.getAttribute(
                        'aria-required')) continue;
                    if (type === 'checkbox' || type === 'radio') {
                      if (!el.checked) {
                        const labels = el.labels
                          ? Array.from(el.labels)
                              .map((l) => l.innerText).join(' ')
                          : '';
                        out.push(`${el.name || type}: ${labels}`.trim());
                      }
                      continue;
                    }
                    if (!String(el.value || '').trim()) {
                      const labels = el.labels
                        ? Array.from(el.labels)
                            .map((l) => l.innerText).join(' ')
                        : '';
                      out.push(
                        `${el.name || el.id || type}: ${labels}`
                          .trim().slice(0, 120)
                      );
                    }
                  }
                  return out;
                }
                """
            ) or []
        except Exception:
            return []

    # -- submission -------------------------------------------------

    def _submit(self, page, entry: dict, ats: str) -> dict:
        selectors = SUBMIT_SELECTORS.get(ats, SUBMIT_SELECTORS["_generic"])
        before_url = page.url
        clicked = False

        for selector in selectors:
            try:
                button = page.locator(selector).first

                if button.count() and button.is_visible():
                    button.click(timeout=8000)
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            return {
                "decision": "needs_review",
                "reason": "Could not find a submit button.",
                "detail": "",
            }

        page.wait_for_timeout(2500)
        confirmed = self._detect_success(page, before_url)

        if confirmed:
            return {
                "decision": "submitted",
                "reason": f"Submitted via {ats}.",
                "detail": page.url,
            }

        return {
            "decision": "needs_review",
            "reason": (
                "Submitted the form but could not confirm the "
                "confirmation screen."
            ),
            "detail": page.url,
        }

    def _detect_success(self, page, before_url: str) -> bool:
        try:
            if page.url != before_url and "apply" not in page.url.lower():
                return True

            text = page.inner_text("body").lower()
        except Exception:
            return False

        return any(phrase in text for phrase in CONFIRMATION_PHRASES)
