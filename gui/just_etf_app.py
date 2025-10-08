import sys
import os
import json
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel,
    QListWidget, QVBoxLayout, QHBoxLayout, QFileDialog,
    QLineEdit, QMessageBox, QInputDialog, QProgressBar, QFrame, QCheckBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon, QPalette, QColor
from scrapers.excel_from_scraper import PrintToExcel
from utils.paths import SETTINGS_FILE, CURRENT_ISINS_FILE, LOGO_PATH


class ScraperWorker(QThread):
    progress_signal = pyqtSignal(int, int, str)  
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, scraper, isin_file, save_path):
        super().__init__()
        self.scraper = scraper
        self.isin_file = isin_file
        self.save_path = save_path

    def run(self):
        try:
            with open(self.isin_file, "r", encoding="utf-8") as f:
                isins = [line.strip() for line in f if line.strip()]

            total = len(isins)
            for index, isin in enumerate(isins, 1):
                self.progress_signal.emit(index, total, isin)
                success, etf_data = self.scraper.extract_single_etf(isin)
                if success and isinstance(etf_data, dict) and etf_data:
                    self.scraper.excel_rows.append(etf_data)  

            # ✅ fix: apelează cu argumentul corect
            self.scraper.save_to_excel(excel_path=self.save_path)

            self.finished_signal.emit(self.save_path)

        except Exception as e:
            self.error_signal.emit(str(e))



class JustETFApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("JustETF Scraper")
        self.setGeometry(200, 200, 600, 700)
        self.setWindowIcon(QIcon(LOGO_PATH))

        self.driver = None
        self.worker = None

        self.load_settings()
        self.driver = self.init_driver()
        self.scraper = PrintToExcel(shared_driver=self.driver, debug=self.debug_mode)

        self.set_custom_palette()
        self.init_ui()
        self.load_isins()

    def init_driver(self):
        options = webdriver.ChromeOptions()
        if self.stealth_mode:
            options.add_argument("--headless=new")
        return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    def set_custom_palette(self):
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor("#f0f0f5"))
        palette.setColor(QPalette.Button, QColor("#e6e6ff"))
        palette.setColor(QPalette.ButtonText, Qt.black)
        palette.setColor(QPalette.Base, QColor("#ffffff"))
        palette.setColor(QPalette.Text, Qt.black)
        palette.setColor(QPalette.Highlight, QColor("#9999ff"))
        palette.setColor(QPalette.HighlightedText, Qt.white)
        self.setPalette(palette)

    def set_wait_cursor(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)

    def restore_cursor(self):
        QApplication.restoreOverrideCursor()

    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                settings = json.load(f)
                self.selected_isin_file = settings.get("isin_file", CURRENT_ISINS_FILE)
                self.save_folder = settings.get("save_folder", "data/xlsx")
                self.save_name = settings.get("save_name", "etf_data_all.xlsx")
                self.stealth_mode = settings.get("stealth_mode", True)
                self.debug_mode = settings.get("debug_mode", False)
        else:
            self.selected_isin_file = CURRENT_ISINS_FILE
            self.save_folder = "data/xlsx"
            self.save_name = "etf_data_all.xlsx"
            self.stealth_mode = True
            self.debug_mode = False

    def save_settings(self):
        settings = {
            "isin_file": CURRENT_ISINS_FILE,
            "save_folder": self.save_folder,
            "save_name": self.save_name,
            "stealth_mode": self.stealth_checkbox.isChecked(),
            "debug_mode": self.debug_checkbox.isChecked()
        }
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)

    def add_divider(self, layout):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("background-color: #aaa; min-height: 3px;")
        layout.addWidget(line)

    def init_ui(self):
        layout = QVBoxLayout()
        font = QFont()
        font.setPointSize(11)

        self.label = QLabel("ISIN-uri pentru căutare:")
        self.label.setFont(font)
        layout.addWidget(self.label)

        self.isin_list = QListWidget()
        self.isin_list.setFont(font)
        layout.addWidget(self.isin_list)

        hlayout = QHBoxLayout()
        self.add_button = QPushButton("Adaugă ISIN")
        self.add_button.clicked.connect(self.add_isin)
        self.add_button.setFont(font)
        hlayout.addWidget(self.add_button)

        self.remove_button = QPushButton("Șterge ISIN Selectat")
        self.remove_button.clicked.connect(self.remove_isin)
        self.remove_button.setFont(font)
        hlayout.addWidget(self.remove_button)
        layout.addLayout(hlayout)
        self.add_divider(layout)

        self.select_file_button = QPushButton("Selectează Fișier ISIN text")
        self.select_file_button.clicked.connect(self.select_isin_file)
        self.select_file_button.setFont(font)
        layout.addWidget(self.select_file_button)

        self.filename_display = QLineEdit()
        self.filename_display.setReadOnly(True)
        self.filename_display.setFont(font)
        layout.addWidget(self.filename_display)
        self.add_divider(layout)

        self.select_save_folder_button = QPushButton("Selectează Folder Salvare")
        self.select_save_folder_button.clicked.connect(self.select_save_folder)
        self.select_save_folder_button.setFont(font)
        layout.addWidget(self.select_save_folder_button)

        self.save_name_input = QLineEdit()
        self.save_name_input.setText(self.save_name)
        self.save_name_input.setFont(font)
        layout.addWidget(self.save_name_input)
        self.add_divider(layout)

        settings_row = QHBoxLayout()
        self.stealth_checkbox = QCheckBox("Stealth mode")
        self.stealth_checkbox.setChecked(self.stealth_mode)
        self.stealth_checkbox.setFont(font)
        settings_row.addWidget(self.stealth_checkbox)

        self.debug_checkbox = QCheckBox("Debugging")
        self.debug_checkbox.setChecked(self.debug_mode)
        self.debug_checkbox.setFont(font)
        settings_row.addWidget(self.debug_checkbox)

        layout.addLayout(settings_row)
        self.add_divider(layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("Status: Așteptare...")
        self.status_label.setFont(font)
        layout.addWidget(self.status_label)
        self.add_divider(layout)

        self.scrape_button = QPushButton("Caută ETF-uri")
        self.scrape_button.clicked.connect(self.run_scraper)
        self.scrape_button.setFont(font)
        layout.addWidget(self.scrape_button)

        self.exit_button = QPushButton("Salvează și Ieși")
        self.exit_button.clicked.connect(self.confirm_exit)
        self.exit_button.setFont(font)
        layout.addWidget(self.exit_button)

        self.setLayout(layout)

    def load_isins(self):
        self.isin_list.clear()
        if os.path.exists(CURRENT_ISINS_FILE):
            with open(CURRENT_ISINS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    self.isin_list.addItem(line.strip())
        self.filename_display.setText(os.path.abspath(CURRENT_ISINS_FILE))

    def validate_isin(self, isin):
        return bool(re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}\d", isin))

    def add_isin(self):
        isin, ok = QInputDialog.getText(self, "Adaugă ISIN", "Adaugă ISIN nou:")
        if ok and isin.strip():
            isin = isin.strip().upper()
            if self.validate_isin(isin):
                self.isin_list.addItem(isin)
                self.save_isins()
            else:
                QMessageBox.warning(self, "ISIN invalid", "ISIN-ul introdus nu este valid.")

    def remove_isin(self):
        for item in self.isin_list.selectedItems():
            self.isin_list.takeItem(self.isin_list.row(item))
        self.save_isins()

    def save_isins(self):
        with open(CURRENT_ISINS_FILE, "w", encoding="utf-8") as f:
            for i in range(self.isin_list.count()):
                f.write(self.isin_list.item(i).text() + "\n")

    def select_isin_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Selectează Fișier ISIN text", "", "Fisiere text (*.txt)")
        if file_path:
            with open(file_path, "r", encoding="utf-8") as src, open(CURRENT_ISINS_FILE, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            self.selected_isin_file = CURRENT_ISINS_FILE
            self.load_isins()

    def select_save_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Selectează folder de salvare")
        if folder:
            self.save_folder = folder

    def run_scraper(self):
        self.set_wait_cursor()
        self.save_isins()
        self.save_name = self.save_name_input.text().strip() or "etf_data_all.xlsx"
        self.save_settings()

        save_path = os.path.normpath(os.path.join(self.save_folder, self.save_name))

        # Dacă fișierul Excel există, întrebăm utilizatorul ce să facă
        if os.path.exists(save_path):
            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.Question)
            msg_box.setWindowTitle("Fișier existent")
            msg_box.setText(f"Fișierul '{save_path}' există deja.\nCe dorești să faci?")
            msg_box.addButton("Suprascrie fișierul", QMessageBox.YesRole)
            msg_box.addButton("Adaugă la fișierul existent", QMessageBox.NoRole)
            cancel_button = msg_box.addButton("Anulează", QMessageBox.RejectRole)
            msg_box.setDefaultButton(cancel_button)

            msg_box.exec_()
            choice = msg_box.clickedButton().text()
            if "Anulează" in choice:
                self.restore_cursor()
                return
            elif "Suprascrie" in choice:
                try:
                    os.remove(save_path)
                except PermissionError:
                    self.restore_cursor()
                    QMessageBox.critical(self, "Eroare", "Nu s-a putut șterge fișierul. Închide Excelul și încearcă din nou.")
                    return
            elif "Adaugă" in choice:
                try:
                    import pandas as pd
                    df_existing = pd.read_excel(save_path)
                    for _, row in df_existing.iterrows():
                        self.scraper.excel_rows.append(row.to_dict())
                except Exception as e:
                    self.restore_cursor()
                    QMessageBox.critical(self, "Eroare", f"Eroare la citirea fișierului existent:\n{e}")
                    return

        self.status_label.setText("Începem căutarea ETF-urilor...")
        QApplication.processEvents()

        self.worker = ScraperWorker(self.scraper, CURRENT_ISINS_FILE, save_path)
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.scrape_finished)
        self.worker.error_signal.connect(self.scrape_error)
        self.worker.start()

    def update_progress(self, index, total, isin):
        self.status_label.setText(f"Procesare {index}/{total} - {isin}")
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(index)

    def scrape_finished(self, path):
        self.restore_cursor()
        QMessageBox.information(self, "Succes", f"Datele au fost extrase cu succes în:\n{path}")
        self.status_label.setText("Status: Complet")

    def scrape_error(self, error):
        self.restore_cursor()
        QMessageBox.critical(self, "Eroare", error)
        self.status_label.setText("Status: Eroare")

    def confirm_exit(self):
        reply = QMessageBox.question(self, "Confirmare Ieșire", "Sigur dorești să salvezi și să închizi aplicația?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.exit_and_save()

    def exit_and_save(self):
        self.restore_cursor()
        self.save_isins()
        self.save_settings()
        self.close()
