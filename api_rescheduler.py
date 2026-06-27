"""
Book an appointment via HTTP (GET times + POST appointment) using the session
from the browser. Much faster than the UI; avoids datepicker and confirm clicks.
"""
from datetime import date
from typing import Dict, Tuple

import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.webdriver import WebDriver

from settings import CONSULATES, TEST_MODE, USER_CONSULATE, REQUEST_HEADERS


def _session_headers(driver: WebDriver) -> Tuple[Dict, str]:
    """Build Cookie header and base headers from the current driver session."""
    cookie_str = "".join(
        f"{c['name']}={c['value']};" for c in driver.get_cookies()
    )
    headers = {
        **REQUEST_HEADERS,
        "Cookie": cookie_str,
        "User-Agent": driver.execute_script("return navigator.userAgent"),
        "Referer": driver.current_url,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    return headers, cookie_str


def _get_form_data(driver: WebDriver) -> Dict:
    """Read hidden form fields and submit button from the appointment form."""
    data = {}
    try:
        form = driver.find_element(By.ID, "appointment-form")
    except Exception:
        form = driver.find_element(By.TAG_NAME, "form")
    for inp in form.find_elements(By.CSS_SELECTOR, "input[type='hidden']"):
        name = inp.get_attribute("name")
        if name:
            data[name] = inp.get_attribute("value") or ""
    submit = form.find_elements(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']")
    if submit:
        name = submit[0].get_attribute("name")
        val = submit[0].get_attribute("value")
        if name:
            data[name] = val or "Reschedule"
    return data


def api_reschedule(driver: WebDriver, date_to_book: date) -> bool:
    """
    Try to book the given date via direct HTTP (times API + POST).
    Returns True if the response indicates success, False otherwise.
    Uses the driver only for session (cookies) and reading form tokens; no UI clicks.
    When TEST_MODE is True, does not POST (so we never actually book).
    """
    if TEST_MODE:
        return False  # Fall through to UI path, which also won't confirm in TEST_MODE
    schedule_base = driver.current_url.rstrip("/").split("/appointment")[0]
    if not schedule_base:
        return False
    appointment_url = schedule_base + "/appointment"
    facility_id = str(CONSULATES[USER_CONSULATE])
    date_str = date_to_book.strftime("%Y-%m-%d")
    times_url = (
        f"{appointment_url}/times/{facility_id}.json"
        f"?date={date_str}&appointments[expedite]=false"
    )

    headers, _ = _session_headers(driver)
    timeout = 15

    # 1) GET available times for this date
    try:
        r = requests.get(times_url, headers=headers, timeout=timeout)
        r.raise_for_status()
        payload = r.json()
    except Exception:
        return False

    available_times = payload.get("available_times") or payload.get("available_slots")
    if not available_times or not isinstance(available_times, list):
        return False
    last = available_times[-1]
    if last is None:
        return False
    if isinstance(last, str):
        time_slot = last.strip()
    elif isinstance(last, dict):
        time_slot = (last.get("time") or last.get("slot") or "").strip()
    else:
        return False
    if not time_slot:
        return False

    # 2) Form data from current page (CSRF and other hidden fields)
    form_data = _get_form_data(driver)
    if not form_data.get("authenticity_token"):
        return False
    form_data["appointments[consulate_appointment][facility_id]"] = facility_id
    form_data["appointments[consulate_appointment][date]"] = date_str
    form_data["appointments[consulate_appointment][time]"] = time_slot

    # 3) POST to confirm the appointment
    try:
        r = requests.post(
            appointment_url,
            headers=headers,
            data=form_data,
            timeout=timeout,
            allow_redirects=True,
        )
    except Exception:
        return False

    text = (r.text or "").lower()
    if "successfully scheduled" in text or "successfully rescheduled" in text:
        return True
    if "you need to sign in" in text or "sign in" in text and "error" in text:
        return False
    return False
