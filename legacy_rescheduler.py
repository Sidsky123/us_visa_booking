from time import sleep
from datetime import datetime, date

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.chrome.webdriver import WebDriver

from settings import TEST_MODE, NUM_PARTICIPANTS

# This is frankly very, very bad and should be rewritten with requests
# when I get a test account
def legacy_reschedule(driver: WebDriver, date_to_book: date):
    # No refresh: we're already on the appointment page (same session that got dates).
    # Skipping refresh saves several seconds so the slot is less likely to be taken.

    # Continue btn: applicable when there are more than one applicant for scheduling
    if NUM_PARTICIPANTS > 1:
        continueBtn = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.XPATH, "//main[@id='main']/div[@class='mainContent']/form/div[2]/div/input"))
            )
        continueBtn.click()

    date_selection_box = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located(
            (
                By.ID, 'appointments_consulate_appointment_date_input'
            )
        )
    )
    date_selection_box.click()
    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "ui-datepicker-div"))
    )

    # Datepicker nav: next/prev month (jQuery UI classes or fallback XPath)
    def _click_next():
        try:
            driver.find_element(By.CLASS_NAME, "ui-datepicker-next").click()
        except Exception:
            driver.find_element(By.XPATH, "//div[@id='ui-datepicker-div']/div[2]/div/a").click()
        sleep(0.3)

    def _click_prev():
        try:
            driver.find_element(By.CLASS_NAME, "ui-datepicker-prev").click()
        except Exception:
            # Some datepickers: first link = prev, second = next
            links = driver.find_elements(By.XPATH, "//div[@id='ui-datepicker-div']/div[2]//a")
            if len(links) >= 1:
                links[0].click()
        sleep(0.3)

    def get_displayed_month_year():
        title = driver.find_element(By.CLASS_NAME, "ui-datepicker-title").text.strip()
        # e.g. "March 2026" or "March" in one span and "2026" in another
        parts = title.split()
        if len(parts) >= 2:
            month_str, year_str = parts[0], parts[-1]
            try:
                dt = datetime.strptime(f"{month_str} {year_str}", "%B %Y")
                return dt.month, dt.year
            except ValueError:
                dt = datetime.strptime(f"{month_str} {year_str}", "%b %Y")
                return dt.month, dt.year
        return None, None

    def _wait_month_change(prev_month_year):
        try:
            WebDriverWait(driver, 5).until(lambda d: get_displayed_month_year() != prev_month_year)
        except Exception:
            # Some UIs don't update the title reliably; avoid a hard failure
            sleep(0.2)

    # Navigate to the target month/year so we can click the slot we want (minimizes delay)
    print("Trying to pick time and reschedule...")
    target_month, target_year = date_to_book.month, date_to_book.year
    max_nav = 60  # avoid infinite loop; allow farther navigation
    for _ in range(max_nav):
        disp_month, disp_year = get_displayed_month_year()
        if (disp_month, disp_year) == (target_month, target_year):
            break
        if (disp_year, disp_month) < (target_year, target_month):
            prev = (disp_month, disp_year)
            _click_next()
            _wait_month_change(prev)
        else:
            prev = (disp_month, disp_year)
            _click_prev()
            _wait_month_change(prev)
    else:
        print(f"{datetime.now().strftime('%H:%M:%S')} Could not navigate to {date_to_book}\n")
        return False

    # Click the specific day (must be selectable; don't depend on brittle td.class == " undefined")
    day_str = str(date_to_book.day)
    picker = driver.find_element(By.ID, "ui-datepicker-div")

    def find_clickable_day_link():
        # Clickable days are anchors inside tds that are not unselectable/disabled
        candidates = picker.find_elements(
            By.CSS_SELECTOR,
            "td:not(.ui-datepicker-unselectable):not(.ui-state-disabled) a",
        )
        for a in candidates:
            if a.text.strip() == day_str:
                return a
        return None

    ava_date_btn = find_clickable_day_link()
    if not ava_date_btn:
        # One fast retry: sometimes the calendar repaints right after navigation
        sleep(0.4)
        ava_date_btn = find_clickable_day_link()
    if not ava_date_btn:
        print(f"{datetime.now().strftime('%H:%M:%S')} SLOT '{date_to_book}' no longer available (day not selectable)\n")
        return False
    ava_date_btn.click()

    # confirm selected date
    sleep(2)
    date_box = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located(
            (
                By.ID, 'appointments_consulate_appointment_date'
            )
        )
    )
    date_selected = datetime.strptime(date_box.get_attribute('value'), "%Y-%m-%d").date()
    print(date_selected)
    if not date_selected <= date_to_book:
        print(f"{datetime.now().strftime('%H:%M:%S')} SLOT '{date_to_book}' no longer available\n")
        return False
    else:
        print(f"{datetime.now().strftime('%H:%M:%S')} SLOT '{date_selected}' is still available. Booking....\n")

    # Select time of the date:
    sleep(2)
    appointment_time = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.ID, "appointments_consulate_appointment_time"))
    )
    appointment_time.click()
    appointment_time_options = appointment_time.find_elements(By.TAG_NAME, "option")
    appointment_time_options[len(appointment_time_options) - 1].click()

    # Click "Reschedule"
    driver.find_element(
        By.XPATH,
        "//form[@id='appointment-form']/div[2]/fieldset/ol/li/input",
    ).click()
    sleep(2)
    try:
        confirm = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "/html/body/div[6]/div/div/a[2]"))
        )
    finally:
        sleep(2)
        driver.implicitly_wait(0.1)
        if not TEST_MODE:
            confirm.click()
            return True

    return False
