import sys
from pathlib import Path
import pandas as pd
import json
import time
import os
import random
from openpyxl.styles import Alignment, PatternFill, Border, Side
from openpyxl import load_workbook
import atexit

from .base_scraper import JustETFScraper
from utils.colors import RED, GREEN, YELLOW, BLUE, RESET
from utils.loggers import DualLogger, ErrorLogger


class PrintToExcel(JustETFScraper):
    def __init__(self, shared_driver=None, debug=False):
        super().__init__()
        self.driver = shared_driver
        self.debug = debug
        self.headless = shared_driver is None
        self.excel_rows = []  # Store extracted rows for later Excel saving

    def run(self, isin_file_path: str, headless: bool = True, debug: bool = False):
        sys.stdout = DualLogger()
        self.debug = debug
        self.headless = headless
        if self.driver is None:
            self.driver = self._make_driver()

        os.system('cls' if os.name == 'nt' else 'clear')
        start_time = time.time()
        try:
            with open(isin_file_path, "r", encoding="utf-8") as file:
                isins = [line.strip() for line in file if line.strip()]
                print(f"{GREEN}[INFO] Found {len(isins)} ISINs to scrape.{RESET}")
        except FileNotFoundError:
            print(f"{RED}[ERROR] ISIN file not found: {isin_file_path}{RESET}")
            return

        if not isins:
            print("[ERROR] No ISINs found.")
            return

        self.driver.get(f"https://www.justetf.com/en/etf-profile.html?isin={isins[0]}")
        self._accept_cookies()
        sleep_time = random.uniform(5, 8)
        print(f"{YELLOW}[INFO] Sleeping for {sleep_time:.2f} seconds{RESET}")
        time.sleep(sleep_time)

        json_output = []
        err_cnt = 0
        i = 1

        error_logger = ErrorLogger("data/errors/errors.log")

        for index, isin in enumerate(isins):
            try:
                print(f"[INFO][{i}/{len(isins)}] Scraping ISIN: {isin}")
                success, etf_data = self.extract_single_etf(isin)
                if success and isinstance(etf_data, dict) and etf_data:
                    json_output.append(etf_data)
                    self._log(f'[DEBUG] {etf_data.get("Simbol", isin)}')
                    self.excel_rows.append(etf_data)
                    random_sleep = random.uniform(3, 8)
                    print(f"{YELLOW}[INFO] Sleeping for {random_sleep:.2f} seconds{RESET}")
                    time.sleep(random_sleep)

                    i += 1
                else:
                    err_msg = f"[ERROR] No valid data extracted for {isin}: {etf_data}"
                    print(err_msg)
                    error_logger.log(err_msg)
                    err_cnt += 1
            except Exception as e:
                err_msg = f"[ERROR] Failed to scrape {isin}: {e}"
                print(err_msg)
                error_logger.log(err_msg)
                err_cnt += 1

        Path("data/json").mkdir(parents=True, exist_ok=True)
        with open("data/json/etf_data_all.json", "w", encoding="utf-8") as f:
            json.dump(json_output, f, indent=2, ensure_ascii=False)

        try:
            self.save_to_excel(self.excel_rows)
        except Exception as e:
            print(f"{RED}[ERROR] Could not save Excel file: {e}{RESET}")

        if err_cnt == 0:
            error_logger.log("No errors encountered during scraping.")
        error_logger.close()
        atexit.register(self.close)
        print(f"{BLUE}[INFO] Completed in {time.time() - start_time:.2f}s{RESET}")

    def _clean(self, val):
        try:
            if val in [None, "", "-1", -1, -1.0]:
                return ""
            if isinstance(val, str) and val.strip() == "-1":
                return ""
            if isinstance(val, float) and round(val, 3) == -1.0:
                return ""
            return str(val)
        except Exception:
            return ""

    def extract_single_etf(self, isin: str):
        try:
            self.driver.get(f"https://www.justetf.com/en/etf-profile.html?isin={isin}")
            self._accept_cookies()
            sleep_time = random.uniform(2, 5)
            print(f"{YELLOW}[INFO] Sleeping for {sleep_time:.2f} seconds{RESET}")
            time.sleep(sleep_time)
            etf_data = self.extract_etf_data(isin)
            print(f"[DEBUG] ETF data for {isin}: {etf_data}")  # Debugging aid
            if etf_data:
                return True, etf_data
            return False, "No data extracted."
        except Exception as e:
            return False, str(e)

    def save_to_excel(self, excel_rows: list = None, excel_path: str = "data/xlsx/etf_data_all.xlsx"):
        from pathlib import Path
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, PatternFill, Border, Side
        import os

        Path("data/xlsx").mkdir(parents=True, exist_ok=True)
        excel_rows = excel_rows or self.excel_rows
        if not excel_rows or not isinstance(excel_rows, list):
            raise ValueError("Excel rows must be a non-empty list.")

        # 1. Mapping intern: chei brute → titluri prietenoase
        COLUMN_MAPPING = {
            "Simbol": "Simbol",
            "Numele Companiei": "Numele Companiei",
            "ISIN": "ISIN",
            "Monedă": "Monedă",
            "Tip ETF": "Tip ETF",
            "Fund Provider": "Fund Provider",
            "Index Track": "Domeniu/Index Track",
            "USA Exposure (%)": "USA %",
            "Return per Risk - 1y": "1 year -Return per risk",
            "Return per Risk - 3y": "3 years -Return per risk",
            "Return per Risk - 5y": "5 years -Return per risk",
            "Fund Size": "FUND",
            "Holdings": "HOLDINGS",
            "1Y %": "1 YEAR %",
            "5Y %": "5 YEAS %",
            "MAX %": "MAX %",
            "Valoare Start": "Valoare Start",
            "Valoare Actual": "Valoare Actual",
            "START": "START",
            "CAGR": "CAGR",
            "Volatility (1Y)": "Volatility  - 1 year  (in EUR)",
            "TER": "TER",
            "Spread": "SPREAD",
            "Spread %": "SPREAD PROCENT",
            "Ireland": "Ireland",
            "Distribution policy": "Distribution policy",
            "Replication": "Replication",
            "Detin": "Detin"
}

        ordered_keys = list(COLUMN_MAPPING.keys())

        # 2. Șterge dacă fișierul deja există
        if os.path.exists(excel_path):
            try:
                os.remove(excel_path)
            except PermissionError:
                raise PermissionError("Please close the Excel file before continuing.")

        wb = Workbook()
        ws = wb.active
        ws.title = "ETF Data"

        # 3. Scriem headerul prietenos
        for col_index, key in enumerate(ordered_keys, start=1):
            title = COLUMN_MAPPING.get(key, key)
            cell = ws.cell(row=1, column=col_index, value=title)
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # 4. Scriem datele ETF-urilor
        for row_index, row in enumerate(excel_rows, start=2):
            for col_index, key in enumerate(ordered_keys, start=1):
                value = row.get(key, "")
                ws.cell(row=row_index, column=col_index, value=str(value))

        # 5. Formatări (culoare, border, wrap text)
        highlight_fill = PatternFill(start_color="FFFFCC", end_color="FFFFCC", fill_type="solid")
        green_fill = PatternFill(start_color="00FF00", end_color="00FF00", fill_type="solid")
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'),
                            top=Side(style='thin'), bottom=Side(style='thin'))

        highlight_labels = ["1Y %", "5Y %", "MAX %"]
        green_label = "CAGR"

        header_row = [cell.value for cell in ws[1]]
        highlight_indexes = [i for i, col in enumerate(header_row) if col in highlight_labels]
        green_index = header_row.index(green_label) if green_label in header_row else -1

        for i, row in enumerate(ws.iter_rows(), start=1):
            if i == 1:
                ws.row_dimensions[i].height = 30  # mai mic pentru header
            else:
                ws.row_dimensions[i].height = 65

            for j, cell in enumerate(row):
                cell.alignment = Alignment(
                    wrap_text=False if i == 1 else True,
                    horizontal="center",
                    vertical="center"
                )
                cell.border = thin_border
                if i > 1:
                    if j in highlight_indexes:
                        cell.fill = highlight_fill
                    elif j == green_index:
                        cell.fill = green_fill

        # 6. Autodimensionare
        for col in ws.columns:
            max_length = 0
            col_letter = col[0].column_letter
            for cell in col:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            ws.column_dimensions[col_letter].width = max_length + 2

        wb.save(excel_path)


if __name__ == "__main__":
    scraper = PrintToExcel()
    scraper.run("data/isins/test_isin.txt", headless=True, debug=False)
    print(f"{GREEN}[INFO] Scraping completed and data saved to Excel.{RESET}")
