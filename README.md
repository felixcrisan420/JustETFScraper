# JustETF Scraper

Automated Python tool and GUI application for extracting ETF metadata and performance indicators from [JustETF](https://www.justetf.com/) given a list of ISIN codes, then exporting the results to structured JSON and formatted Excel workbooks.

---
##  Key Features
- **Headless / Stealth Web Scraping** using `undetected-chromedriver` with extensive anti–bot evasion flags.
- **Batch ISIN Processing**: Provide a text file with one ISIN per line.
- **Robust Data Extraction**: Captures identification, performance, risk metrics, spread, domicile, replication, and more.
- **Computed Metrics**: Derives 52-week low/high, starting value, and CAGR when possible.
- **Excel Export**: Nicely formatted sheet (`data/xlsx/etf_data_all.xlsx`) with conditional cell styling.
- **JSON Output**: Raw structured data saved to `data/json/etf_data_all.json`.
- **GUI Application (PyQt5)**: Add/remove ISINs, toggle stealth/debug, monitor progress with a live status and progress bar.
- **Incremental / Append Mode** when an output Excel file already exists.
- **Logging**: Separate runtime log and error log with ANSI color stripping for readability.

---
##  Project Structure
```
JustETFScraper/
  run_app.py                # Entry point to launch the GUI
  scraper.py                # Standalone simple scraper variant
  scrapers/
    base_scraper.py         # Core scraping logic (JustETFScraper class)
    excel_from_scraper.py   # Inherits scraper + Excel + batch orchestration
  gui/
    just_etf_app.py         # PyQt5 GUI application
  utils/
    colors.py               # ANSI color codes
    loggers.py              # DualLogger & ErrorLogger
    paths.py                # Central file path constants
  data/
    isins/                  # Input ISIN text files
    json/                   # JSON outputs
    xlsx/                   # Excel outputs
    errors/                 # Error logs
    runtime/                # Runtime log
  app_info/
    current_isins.txt       # Active working ISIN list for GUI
    settings.json           # Persisted GUI settings
  requirements.txt
  settings.json             # Base default settings for non‑GUI usage
```

---
##  Data Fields Extracted (Typical)
| Field | Description |
|-------|-------------|
| ISIN | International identifier provided as input |
| Simbol | Trading symbol (ticker) |
| Numele Companiei | ETF name/title |
| Monedă | Fund currency |
| Tip ETF | Investment focus / UCITS type |
| Fund Provider | Issuer / provider |
| Index Track | Underlying index / strategy |
| USA Exposure (%) | % exposure to US holdings (if available) |
| Return per Risk - 1y / 3y / 5y | Risk-adjusted performance periods |
| Fund Size | Assets under management |
| Holdings | Number of constituents |
| 1Y %, 5Y %, MAX % | Absolute performance returns |
| Valoare Start / Valoare Actual | Derived starting price & current price |
| START | Inception year |
| CAGR | Computed compound annual growth rate |
| Volatility (1Y) | 1-year historical volatility |
| TER | Total Expense Ratio |
| Spread / Spread % | Market spread (parsed raw + normalized) |
| 52w L/H | 52-week low/high (normalized) |
| Fund Domicile | Jurisdiction |
| Ireland | Convenience flag if domiciled in Ireland |
| Distribution policy | Accumulating / Distributing |
| Replication | Physical / Synthetic |
| link | Source URL |

> Some fields may be empty if not available on the profile page.

---
##  Installation
### 1. Clone
```bash
git clone https://github.com/felixcrisan420/JustETFScraper.git
cd JustETFScraper/JustETFScraper
```

### 2. Python Environment
Use Python 3.11+ (adjust as needed):
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install --upgrade pip
```

### 3. Dependencies
Install requirements:
```bash
pip install -r requirements.txt
```
> Note: `requirements.txt` currently lists some stdlib names (`re`, `json`) and duplicates. These can be safely ignored; they are not installable packages. Consider cleaning this file (see Roadmap).

### 4. Chrome / Driver
The project uses either:
- `undetected-chromedriver` (in `base_scraper.py` / headless batch mode), or
- `webdriver-manager` + standard Selenium Chrome (in GUI `just_etf_app.py`).

Ensure Google Chrome is installed. Drivers are auto-managed.

---
##  Quick Start (CLI / Script Mode)
Run a quick single scrape test:
```bash
python scraper.py
```
This will fetch a hardcoded test ISIN and print JSON.

Batch scrape to Excel & JSON using the extended class:
```bash
python -m scrapers.excel_from_scraper
```
(or add a small wrapper) which will read `data/isins/test_isin.txt` by default in the provided `__main__` block.

To target a specific list:
1. Create a file like `data/isins/my_isins.txt` with one ISIN per line.
2. Modify the `__main__` call in `excel_from_scraper.py` or write a small script:
```python
from scrapers.excel_from_scraper import PrintToExcel
scraper = PrintToExcel()
scraper.run("data/isins/my_isins.txt", headless=True, debug=False)
```

---
##  GUI Usage
Launch the GUI:
```bash
python run_app.py
```
Features:
- Add / remove ISINs interactively (validates format via regex)
- Choose save folder & output filename
- Toggle Stealth (headless) mode and Debug mode
- Progress bar with current ISIN
- Append or overwrite existing Excel file on conflict
- Settings persist to `app_info/settings.json`

The active ISIN collection is always stored in `app_info/current_isins.txt`.

---
##  Configuration
Two JSON settings locations:
1. Root `settings.json` (baseline defaults, optional for non-GUI scripts)
2. `app_info/settings.json` (GUI-generated persistent state)

Important keys:
- `isin_file`: Path to the working ISIN list
- `save_folder`: Folder for Excel export
- `save_name`: Output Excel filename
- `stealth_mode`: If true, headless mode for GUI driver
- `debug_mode`: Verbose console output

Paths are centrally defined in `utils/paths.py`.

---
##  Outputs
| Path | Purpose |
|------|---------|
| `data/json/etf_data_all.json` | Aggregated JSON list of ETF dictionaries |
| `data/xlsx/etf_data_all.xlsx` | Formatted Excel export |
| `data/runtime/runtime.log` | Combined stdout (color stripped) |
| `data/errors/errors.log` | Errors per ISIN (fresh run each time) |

If overwriting Excel fails (file open), a `PermissionError` is raised and surfaced.

---
##  Logging & Error Handling
- `DualLogger` mirrors stdout to both terminal and runtime log, stripping ANSI sequences.
- `ErrorLogger` captures scraping failures, missing data, or parse issues.
- Sleeps between requests are randomized to reduce detection risk.
- Cookie consent clicking is attempted once per session.

---
##  Extending / Customization
Want to add extra metrics or new export formats?
1. Enhance parsing inside `JustETFScraper._extract_data_overview()` in `base_scraper.py`.
2. Add post-processing / derived computations after raw extraction in `extract_etf_data`.
3. Adjust Excel layout / column mapping in `PrintToExcel.save_to_excel()`.
4. Integrate another target site by creating a sibling scraper class and adapting the GUI worker.

Edge considerations:
- Missing fields show as blanks in Excel (see `_clean()` logic usage when extended).
- Some performance metrics appear as `-` on site; code normalizes to `0.00` for risk ratios.

---
##  Disclaimers
- For educational / personal use. Respect the JustETF Terms of Service.
- Excessive automated requests may violate usage policies; use prudent intervals.
- Data accuracy is best-effort; always verify before financial decisions.

---
##  Roadmap / TODO
- Clean `requirements.txt` (remove stdlib / duplicates, pin Selenium & PyQt version consistently)
- Add unit tests for parsing & Excel writer
- Introduce retry / backoff logic on transient failures
- Async / multiprocessing for faster batch (while respecting rate limits)
- CLI interface (argparse) for batch runs
- Option to resume from last successful ISIN
- Add packaging (setup.cfg / pyproject.toml) & distribution
- Internationalization of GUI labels (currently some Romanian text)
- Optional CSV export

---
##  Contributing
Pull requests welcome! Please:
1. Open an issue describing change / enhancement.
2. Keep PRs focused & documented.
3. Follow existing style; avoid unrelated formatting churn.

---
##  License
MIT Licence.

---
##  Acknowledgements
- [Selenium](https://www.selenium.dev/)
- [undetected-chromedriver](https://github.com/ultrafunkamsterdam/undetected-chromedriver)
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/)
- [PyQt](https://riverbankcomputing.com/software/pyqt/)
- [pandas / openpyxl]

---
##  Issues
Found a bug or a field extraction mismatch? Open an issue with:
- ISIN(s) affected
- Console/log excerpts
- Expected vs actual values

---
Happy scraping!
