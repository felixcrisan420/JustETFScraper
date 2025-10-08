import json
import time
from typing import Optional
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from fake_useragent import UserAgent
import undetected_chromedriver as uc
from bs4 import BeautifulSoup
import re


class JustETFScraper:
    def __init__(self, headless: bool = True, debug: bool = False):
        self.headless = headless
        self.debug = debug
        self.driver = self._make_driver()
        self.wait_time = 30

    def _log(self, msg: str):
        if self.debug:
            print(msg)

    def _make_driver(self) -> uc.Chrome:
        ua = UserAgent()
        options = uc.ChromeOptions()

        if self.headless:
            options.add_argument("--headless=new")

        options.add_argument("--incognito")
        options.add_argument(f"--user-agent={ua.random}")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-extensions")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-popup-blocking")
        options.add_argument("--disable-default-apps")
        options.add_argument("--disable-background-networking")
        options.add_argument("--disable-sync")
        options.add_argument("--disable-translate")
        options.add_argument("--metrics-recording-only")
        options.add_argument("--disable-hang-monitor")
        options.add_argument("--disable-prompt-on-repost")
        options.add_argument("--password-store=basic")
        options.add_argument("--no-first-run")
        options.add_argument("--disable-features=Translate,AutofillServerCommunication")

        driver = uc.Chrome(options=options)
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                window.navigator.chrome = { runtime: {} };
                Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
                Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
            """
        })
        return driver

    def _accept_cookies(self):
        try:
            WebDriverWait(self.driver, 5).until(
                EC.element_to_be_clickable((By.ID, "CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll"))
            ).click()
            self._log("[INFO] Clicked cookie banner via: #CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll")
            time.sleep(1)
        except Exception:
            self._log("[INFO] No cookie banner detected.")

    def _extract_data_overview(self) -> dict:
        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        results = {}

        rows = soup.select("div[data-testid='fund-overview-table-row']")
        for row in rows:
            cols = row.find_all("div", recursive=False)
            if len(cols) >= 2:
                label = cols[0].get_text(strip=True)
                value = cols[1].get_text(strip=True)
                results[label] = value

        details_table = soup.select("table.etf-data-table tbody tr")
        for row in details_table:
            try:
                label_td = row.select_one("td.vallabel")
                val_td = row.select("td")[-1]
                label = label_td.get_text(strip=True) if label_td else None
                value = val_td.get_text(strip=True) if val_td else None
                if label and value:
                    results[label] = value
            except Exception as e:
                self._log(f"[WARN] Failed to parse details table row: {e}")

        price_combo = soup.select_one("div.col-xs-7 div.val")
        if price_combo:
            spans = price_combo.find_all("span")
            if len(spans) >= 2:
                results["Valoare Actual"] = spans[1].get_text(strip=True)
                results["Currency"] = spans[0].get_text(strip=True)

        range_block = soup.select_one("div.range-indicator-row span.val2")
        if range_block:
            results["52w L/H"] = range_block.get_text(strip=True)

        usa_row = soup.select_one("tr:has(td:contains('United States'))")
        if usa_row:
            span = usa_row.select_one("span")
            if span:
                results["USA Exposure (%)"] = span.get_text(strip=True)

        holdings_div = soup.select_one("div.vallabel:contains('Holdings') + div.val")
        if holdings_div:
            results["Holdings"] = holdings_div.get_text(strip=True)

        spread_row = soup.select_one("div.range-indicator-row-reversed span.val2")
        if spread_row:
            results["Spread"] = spread_row.get_text(strip=True)

        return results

    def _parse_52w_LH(self, text: str) -> Optional[tuple]:
        if not text:
            return None
        try:
            match = re.search(r'\.(?=\d)', text)
            if not match:
                return None
            split_index = match.start()
            low_str = text[:split_index].replace('.', '')
            high_str = text[split_index+1:]
            low = float(low_str)
            high = float(high_str)
            return low, high
        except (ValueError, TypeError):
            return None

    def _parse_spread_procent(self, text: str) -> Optional[float]:
        if not text:
            return 0.0
        try:
            return float(text.replace('%', '').strip())
        except ValueError:
            self._log(f"[ERROR] Failed to parse spread percentage: {text}")
            return 0.0

    def extract_etf_data(self, isin: str) -> dict:
        url = f"https://www.justetf.com/en/etf-profile.html?isin={isin}"
        self.driver.get(url)
        self._accept_cookies()
        time.sleep(2)

        try:
            WebDriverWait(self.driver, self.wait_time).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1#etf-title"))
            )
            self._log(f"[DEBUG] Page title: {self.driver.title}")
        except TimeoutException:
            self._log(f"[ERROR] ETF page did not load properly: {isin}")
            return {}

        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)

        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        simbol = soup.select_one("span#etf_identifier_2")
        nume_etf = soup.select_one("h1#etf-title")

        overview_data = self._extract_data_overview()
        parsed_52w = self._parse_52w_LH(overview_data.get("52w L/H"))
        if parsed_52w:
            low, high = parsed_52w
            overview_data["52w L/H"] = f"{low} / {high}"

        inception_date = overview_data.get("Inception/ Listing Date")
        start_year = None
        if inception_date:
            match = re.search(r'(\d{4})', inception_date)
            if match:
                start_year = match.group(1)

        # Compute Valoare Start and CAGR if possible
        valoare_actual = overview_data.get("Valoare Actual")
        max_pct = overview_data.get("Since inception (MAX)")
        valoare_start = None
        cagr = None
        try:
            if valoare_actual and max_pct and start_year:
                actual = float(valoare_actual.replace(',', '').strip())
                pct = float(max_pct.replace('%', '').strip()) / 100
                valoare_start = actual / (1 + pct)

                # Calculate CAGR
                current_year = time.localtime().tm_year
                n = current_year - int(start_year)
                if n > 0:
                    cagr = (actual / valoare_start) ** (1 / n) - 1
        except Exception as e:
            self._log(f"[WARN] Could not compute Valoare Start or CAGR: {e}")

        overview_data["Total expense ratio"] = overview_data.get("Total expense ratio")[:5].strip()

        return {
            "Simbol": simbol.text.strip() if simbol else None,
            "Numele Companiei": nume_etf.text.strip() if nume_etf else None,
            "ISIN": isin,
            "Monedă": overview_data.get("Fund currency"),
            "Tip ETF": overview_data.get("Investment focus"),
            "Fund Provider": overview_data.get("Fund Provider"),
            "Index Track": overview_data.get("Index"),
            "USA Exposure (%)": overview_data.get("USA Exposure (%)"),
            "Return per Risk - 1y": overview_data.get("Return per risk 1 year") if overview_data.get("Return per risk 1 year")!="-" else "0.00",
            "Return per Risk - 3y": overview_data.get("Return per risk 3 years") if overview_data.get("Return per risk 3 years")!="-" else "0.00",
            "Return per Risk - 5y": overview_data.get("Return per risk 5 years") if overview_data.get("Return per risk 5 years")!="-" else "0.00",
            "Fund Size": overview_data.get("Fund size"),
            "Holdings": overview_data.get("Holdings") if overview_data.get("Holdings") else None,
            "1Y %": overview_data.get("1 year") if overview_data.get("1 year") else None,
            "5Y %": overview_data.get("5 years") if overview_data.get("5 years") else None,
            "MAX %": overview_data.get("Since inception (MAX)") if overview_data.get("Since inception (MAX)") else None,
            "Valoare Start": round(valoare_start, 2) if valoare_start else None,
            "Valoare Actual": overview_data.get("Valoare Actual"),
            "START": start_year,
            "CAGR": f"{cagr:.2%}" if cagr else None,
            "Volatility (1Y)": overview_data.get("Volatility 1 year"),
            "TER": overview_data.get("Total expense ratio"),
            "Spread": self._parse_spread_procent(overview_data.get("Spread")),
            "Spread %": overview_data.get("Spread"),
            "Fund Domicile": overview_data.get("Fund domicile"),
            "Ireland":  "x" if "Ireland" in overview_data.get("Fund domicile", "") else "",
            "Distribution policy": overview_data.get("Distribution policy"),
            "Replication": overview_data.get("Replication"),
            "52w L/H": overview_data.get("52w L/H"),
            "link": url
        }

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception as e:
                self._log(f"[WARN] Driver quit failed: {e}")


if __name__ == "__main__":
    scraper = JustETFScraper(headless=False, debug=True)
    isin = "IE000YYE6WK5"
    etf_data = scraper.extract_etf_data(isin)
    print(json.dumps(etf_data, indent=2, ensure_ascii=False))
    scraper.close()
