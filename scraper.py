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
        self.wait_time = 10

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

        price_block = soup.select_one("div#realtime-quotes div.row div.val span:nth-of-type(2)")
        if price_block:
            results["Price"] = price_block.text.strip()

        range_block = soup.select_one("div.range-indicator-row span.val2")
        if range_block:
            results["52w L/H"] = range_block.get_text(strip=True)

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

    def _parse_spread_procent(self, text: str) -> str:
        if not text:
            return 0
        try:
            number = float(text.replace('%', '').strip()) * 100
            return str(number)
        except ValueError:
            self._log(f"[ERROR] Failed to parse spread percentage: {text}")
            return 0

    def extract_etf_data(self, isin: str) -> dict:
        url = f"https://www.justetf.com/en/etf-profile.html?isin={isin}"
        self.driver.get(url)
        self._accept_cookies()
        time.sleep(2)

        WebDriverWait(self.driver, self.wait_time).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div[data-testid='fund-overview-table-row']"))
        )
        self._log(f"[DEBUG] Page title: {self.driver.title}")

        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)

        soup = BeautifulSoup(self.driver.page_source, "html.parser")
        nume_etf = soup.select_one("h1#etf-title")
        ticker = soup.select_one("div.identfier h2:contains('Ticker') span.val span.d-inline-block")
        wkn = soup.select_one("div.identfier h2:contains('WKN') span.val span.d-inline-block")

        def safe_extract(selector: str) -> Optional[str]:
            try:
                return self.driver.find_element(By.CSS_SELECTOR, selector).text.strip()
            except Exception:
                return None

        overview_data = self._extract_data_overview()
        low, high = self._parse_52w_LH(overview_data.get("52w L/H"))
        if low is not None and high is not None:
            overview_data["52w L/H"] = f"{low} / {high}"

        return {
            "ISIN": isin,
            "Price": overview_data.get("Price"),
            "52w L/H": overview_data.get("52w L/H"),
            "Simbol": ticker.text.strip() if ticker else None,
            "WKN": wkn.text.strip() if wkn else None,
            "Numele Companiei": nume_etf.text.strip() if nume_etf else None,
            "Monedă": overview_data.get("Fund currency"),
            "Tip ETF": "UCITS",
            "Fund Provider": overview_data.get("Fund provider"),
            "Index Track": safe_extract("div.description"),
            "USA Exposure (%)": None,
            "Return per Risk - 1y": overview_data.get("Return per risk - 1 year"),
            "Return per Risk - 3y": overview_data.get("Return per risk - 3 years"),
            "Return per Risk - 5y": overview_data.get("Return per risk - 5 years"),
            "Fund Size": overview_data.get("Fund size"),
            "Holdings": overview_data.get("Holdings"),
            "1Y %": overview_data.get("Performance - 1 year"),
            "5Y %": overview_data.get("Performance - 5 years"),
            "MAX %": overview_data.get("Performance - since inception"),
            "Valoare Start": None,
            "Valoare Actual": safe_extract("div.price-box span.price-box__price"),
            "CAGR": overview_data.get("CAGR"),
            "Volatility (1Y)": overview_data.get("Volatility - 1 year"),
            "TER": overview_data.get("TER"),
            "Spread": overview_data.get("Spread"),
            "Spread %": self._parse_spread_procent(overview_data.get("Spread")),
            "Fund Domicile": overview_data.get("Fund domicile"),
            "Ireland": "Ireland" in overview_data.get("Fund domicile", ""),
            "Distribution policy": overview_data.get("Distribution policy"),
            "Replication": overview_data.get("Replication")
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