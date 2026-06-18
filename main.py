import flet as ft
import subprocess
import os
import threading

# ---------- НАСТРОЙКИ ----------
# Основные диски (буква, путь, логин, пароль) – без логинов/паролей, т.к. локальные
MAIN = [
    ("Z:", r"\\127.0.0.1\Testshare\scan", None, None),
    ("Y:", r"\\127.0.0.1\Testshare\exchange", None, None),
]

# Дополнительные диски: (короткое имя, описание, путь)
EXTRA = [
    ("OID", "отд. исполнительной документации", r"\\127.0.0.1\Testshare\OID"),
    ("PTO", "производственно технический отд", r"\\127.0.0.1\Testshare\PTO"),
    ("IT", "информационные технологии", r"\\127.0.0.1\Testshare\IT"),
    ("OGE", "отд. главного энергетика", r"\\127.0.0.1\Testshare\OGE"),
    ("OPB", "отд. производственной безопасности", r"\\127.0.0.1\Testshare\OPB"),
]

# Резервные буквы (если занята)
BACKUP = ["V", "U", "T", "S", "R", "Q", "P", "O", "N", "M", "L", "K", "J", "I", "H", "G", "F", "E", "D"]

# ---------- ФУНКЦИИ ----------
def free_drive():
    for letter in BACKUP:
        if not os.path.exists(f"{letter}:\\"):
            return f"{letter}:"
    return None

def connect_drive(letter, path, log):
    if not letter:
        letter = free_drive()
        if not letter:
            log("❌ Нет свободных букв")
            return
    if os.path.exists(f"{letter}\\"):
        new = free_drive()
        if new:
            letter = new
        else:
            log("❌ Нет свободных букв")
            return
    cmd = ["net", "use", letter, path]
    log(f"Подключаю {letter} -> {path}")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding='cp866')
        if res.returncode == 0:
            log(f"✅ {letter} подключён")
        else:
            subprocess.run(["net", "use", path, "/delete", "/y"], capture_output=True)
            retry = subprocess.run(cmd, capture_output=True, text=True, encoding='cp866')
            if retry.returncode == 0:
                log(f"✅ {letter} подключён (повторно)")
            else:
                log(f"❌ Ошибка: {retry.stderr.strip()}")
    except Exception as e:
        log(f"❌ Исключение: {e}")

def disconnect_drive(path, log):
    log(f"Отключаю {path}")
    try:
        subprocess.run(["net", "use", path, "/delete", "/y"], check=True)
        log(f"✅ {path} отключён")
    except:
        log(f"❌ Не удалось отключить {path}")

# ---------- ИНТЕРФЕЙС ----------
def main(page: ft.Page):
    page.title = "Сетевые диски"
    page.window_width = 600
    page.window_height = 500

    log_text = ft.TextField(multiline=True, read_only=True, height=180, label="Журнал")
    status = ft.Text("Готов")

    # Чекбоксы с полными описаниями
    checkboxes = []
    for short, desc, path in EXTRA:
        cb = ft.Checkbox(label=f"{short} - {desc}")   # тут будет "OID - отд. исполнительной документации"
        cb.data = path
        checkboxes.append(cb)

    def log(msg):
        log_text.value += msg + "\n"
        page.update()

    def set_busy(busy, msg=""):
        btn_main.disabled = busy
        btn_extra.disabled = busy
        btn_disconnect.disabled = busy
        status.value = msg if msg else ("Выполняется..." if busy else "Готов")
        page.update()

    def on_main(e):
        def task():
            set_busy(True, "Подключаю основные...")
            for letter, path, _, _ in MAIN:
                connect_drive(letter, path, log)
            set_busy(False)
        threading.Thread(target=task, daemon=True).start()

    def on_extra(e):
        def task():
            set_busy(True, "Подключаю выбранные...")
            for cb in checkboxes:
                if cb.value:
                    path = cb.data
                    connect_drive("", path, log)   # буква подбирается автоматически
            set_busy(False)
        threading.Thread(target=task, daemon=True).start()

    def on_disconnect(e):
        def task():
            set_busy(True, "Отключаю выбранные...")
            for cb in checkboxes:
                if cb.value:
                    path = cb.data
                    disconnect_drive(path, log)
            set_busy(False)
        threading.Thread(target=task, daemon=True).start()

    btn_main = ft.Button("Подключить основные", on_click=on_main)
    btn_extra = ft.Button("Подключить выбранные", on_click=on_extra)
    btn_disconnect = ft.Button("Отключить выбранные", on_click=on_disconnect)

    main_info = ft.Column([ft.Text(f"{letter} → {path}") for letter, path, _, _ in MAIN])

    page.add(
        ft.Text("Сетевые диски", size=30),
        ft.Divider(),
        ft.Text("Основные:", weight="bold"),
        main_info,
        ft.Row([btn_main]),
        ft.Divider(),
        ft.Text("Дополнительные:", weight="bold"),
        ft.Container(content=ft.Column(checkboxes, scroll=ft.ScrollMode.AUTO), height=200, padding=10),
        ft.Row([btn_extra, btn_disconnect]),
        ft.Divider(),
        log_text,
        status,
    )

if __name__ == "__main__":
    ft.run(main)