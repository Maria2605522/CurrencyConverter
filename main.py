import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox
from urllib import error, parse, request

API_URL = "https://v6.exchangerate-api.com/v6/{api_key}/pair/{from_cur}/{to_cur}/{amount}"
SETTINGS_FILE = "settings.json"
HISTORY_FILE = "history.json"


class CurrencyConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Currency Converter")
        self.root.geometry("950x620")

        self.history = []
        self.api_key_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.from_var = tk.StringVar(value="USD")
        self.to_var = tk.StringVar(value="RUB")
        self.result_var = tk.StringVar(value="Результат: -")

        self.currencies = [
            "USD", "EUR", "RUB", "GBP", "JPY", "CNY", "KZT", "UAH", "BYN",
            "CHF", "CAD", "AUD", "TRY", "INR", "AED", "BRL", "PLN", "SEK"
        ]

        self._build_ui()
        self._load_settings()
        self.load_history(show_message=False)

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        top = ttk.LabelFrame(main, text="Конвертация", padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="API ключ:").grid(row=0, column=0, padx=4, pady=4, sticky="w")
        ttk.Entry(top, textvariable=self.api_key_var, width=45, show="*").grid(row=0, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(top, text="Сумма:").grid(row=1, column=0, padx=4, pady=4, sticky="w")
        ttk.Entry(top, textvariable=self.amount_var, width=20).grid(row=1, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(top, text="Из:").grid(row=2, column=0, padx=4, pady=4, sticky="w")
        from_combo = ttk.Combobox(top, textvariable=self.from_var, values=self.currencies, width=10, state="readonly")
        from_combo.grid(row=2, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(top, text="В:").grid(row=2, column=2, padx=4, pady=4, sticky="w")
        to_combo = ttk.Combobox(top, textvariable=self.to_var, values=self.currencies, width=10, state="readonly")
        to_combo.grid(row=2, column=3, padx=4, pady=4, sticky="w")

        actions = ttk.Frame(top)
        actions.grid(row=3, column=0, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Button(actions, text="Конвертировать", command=self.convert).pack(side="left", padx=4)
        ttk.Button(actions, text="Сохранить историю", command=self.save_history).pack(side="left", padx=4)
        ttk.Button(actions, text="Загрузить историю", command=self.load_history).pack(side="left", padx=4)
        ttk.Button(actions, text="Очистить историю", command=self.clear_history).pack(side="left", padx=4)

        ttk.Label(main, textvariable=self.result_var, font=("Arial", 13, "bold")).pack(anchor="w", pady=(12, 8))

        hist = ttk.LabelFrame(main, text="История", padding=10)
        hist.pack(fill="both", expand=True)

        columns = ("dt", "amount", "from_cur", "to_cur", "rate", "result")
        self.tree = ttk.Treeview(hist, columns=columns, show="headings", height=16)

        self.tree.heading("dt", text="Дата/время")
        self.tree.heading("amount", text="Сумма")
        self.tree.heading("from_cur", text="Из")
        self.tree.heading("to_cur", text="В")
        self.tree.heading("rate", text="Курс")
        self.tree.heading("result", text="Результат")

        self.tree.column("dt", width=170)
        self.tree.column("amount", width=120, anchor="e")
        self.tree.column("from_cur", width=70, anchor="center")
        self.tree.column("to_cur", width=70, anchor="center")
        self.tree.column("rate", width=140, anchor="e")
        self.tree.column("result", width=140, anchor="e")

        scroll = ttk.Scrollbar(hist, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _validate_input(self):
        api_key = self.api_key_var.get().strip()
        amount_str = self.amount_var.get().strip().replace(",", ".")
        from_cur = self.from_var.get().strip()
        to_cur = self.to_var.get().strip()

        if not api_key:
            messagebox.showerror("Ошибка", "Введите API ключ.")
            return None

        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом.")
            return None

        if from_cur == to_cur:
            messagebox.showerror("Ошибка", "Выберите разные валюты для конвертации.")
            return None

        return api_key, amount, from_cur, to_cur

    def convert(self):
        validated = self._validate_input()
        if not validated:
            return

        api_key, amount, from_cur, to_cur = validated
        self._save_settings()

        url = API_URL.format(
            api_key=parse.quote(api_key),
            from_cur=parse.quote(from_cur),
            to_cur=parse.quote(to_cur),
            amount=parse.quote(f"{amount}"),
        )

        try:
            with request.urlopen(url, timeout=12) as response:
                payload = response.read().decode("utf-8")
            data = json.loads(payload)
        except error.HTTPError as err:
            messagebox.showerror("Ошибка API", f"HTTP ошибка: {err.code}")
            return
        except error.URLError as err:
            messagebox.showerror("Ошибка сети", f"Не удалось подключиться к API: {err.reason}")
            return
        except json.JSONDecodeError:
            messagebox.showerror("Ошибка", "API вернул некорректный ответ.")
            return

        if data.get("result") != "success":
            api_err = data.get("error-type", "unknown_error")
            messagebox.showerror("Ошибка API", f"Ошибка API: {api_err}")
            return

        rate = data.get("conversion_rate")
        converted = data.get("conversion_result")
        if not isinstance(rate, (int, float)) or not isinstance(converted, (int, float)):
            messagebox.showerror("Ошибка", "В ответе API отсутствуют нужные поля.")
            return

        self.result_var.set(f"Результат: {amount:.4f} {from_cur} = {converted:.4f} {to_cur}")

        row = {
            "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "amount": amount,
            "from": from_cur,
            "to": to_cur,
            "rate": float(rate),
            "result": float(converted),
        }
        self.history.insert(0, row)
        self._render_history()

    def _render_history(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for entry in self.history:
            self.tree.insert(
                "",
                "end",
                values=(
                    entry["datetime"],
                    f"{entry['amount']:.4f}",
                    entry["from"],
                    entry["to"],
                    f"{entry['rate']:.6f}",
                    f"{entry['result']:.4f}",
                ),
            )

    def save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
            self._save_settings()
            messagebox.showinfo("Успех", f"История сохранена в {os.path.abspath(HISTORY_FILE)}")
        except OSError as err:
            messagebox.showerror("Ошибка", f"Не удалось сохранить историю: {err}")

    def load_history(self, show_message=True):
        if not os.path.exists(HISTORY_FILE):
            self.history = []
            self._render_history()
            if show_message:
                messagebox.showwarning("Внимание", "Файл history.json не найден. Загружена пустая история.")
            return

        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError("Некорректный формат history.json")

            validated = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                dt = str(item.get("datetime", "")).strip()
                frm = str(item.get("from", "")).strip()
                to = str(item.get("to", "")).strip()
                amount = item.get("amount")
                rate = item.get("rate")
                result = item.get("result")
                if dt and frm and to and isinstance(amount, (int, float)) and isinstance(rate, (int, float)) and isinstance(result, (int, float)):
                    validated.append(
                        {
                            "datetime": dt,
                            "amount": float(amount),
                            "from": frm,
                            "to": to,
                            "rate": float(rate),
                            "result": float(result),
                        }
                    )

            self.history = validated
            self._render_history()
            if show_message:
                messagebox.showinfo("Успех", "История загружена.")
        except (OSError, json.JSONDecodeError, ValueError) as err:
            messagebox.showerror("Ошибка", f"Не удалось загрузить историю: {err}")

    def clear_history(self):
        self.history = []
        self._render_history()

    def _save_settings(self):
        data = {
            "api_key": self.api_key_var.get().strip(),
            "from": self.from_var.get().strip(),
            "to": self.to_var.get().strip(),
        }
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def _load_settings(self):
        if not os.path.exists(SETTINGS_FILE):
            return

        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                self.api_key_var.set(str(data.get("api_key", "")))
                frm = str(data.get("from", "USD"))
                to = str(data.get("to", "RUB"))
                if frm in self.currencies:
                    self.from_var.set(frm)
                if to in self.currencies:
                    self.to_var.set(to)
        except (OSError, json.JSONDecodeError):
            pass


if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyConverterApp(root)
    root.mainloop()
