import sys
import os
import threading
from pathlib import Path
import winreg as reg
import ctypes
import psutil


def is_admin():
    """Проверяет права администратора"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def setup_autostart(enable=True):
    """Настраивает автозапуск"""
    try:
        key = reg.HKEY_CURRENT_USER
        subkey = r"Software\Microsoft\Windows\CurrentVersion\Run"

        with reg.OpenKey(key, subkey, 0, reg.KEY_ALL_ACCESS) as registry_key:
            if enable:
                # Получаем путь к исполняемому файлу
                if getattr(sys, 'frozen', False):
                    exe_path = sys.executable
                else:
                    exe_path = os.path.abspath(__file__)

                reg.SetValueEx(registry_key, "VoiceAssistant", 0, reg.REG_SZ, exe_path)
                print("Автозапуск включен")
            else:
                try:
                    reg.DeleteValue(registry_key, "VoiceAssistant")
                    print("Автозапуск отключен")
                except FileNotFoundError:
                    pass
    except Exception as e:
        print(f"Ошибка настройки автозапуска: {e}")


def setup_environment():
    """Настройка окружения"""
    appdata_path = os.getenv('APPDATA')
    data_dir = Path(appdata_path) / "VoiceAssistant"
    data_dir.mkdir(exist_ok=True)

    current_dir = Path(__file__).parent
    sys.path.insert(0, str(current_dir))

    # Настраиваем автозапуск при первом запуске
    autostart_flag = data_dir / "autostart_setup"
    if not autostart_flag.exists():
        if is_admin():
            setup_autostart(True)
            autostart_flag.touch()
        else:
            print("Требуются права администратора для настройки автозапуска")


def is_assistant_running():
    """Проверяет, запущен ли уже ассистент"""
    current_pid = os.getpid()
    for process in psutil.process_iter(['pid', 'name']):
        try:
            if 'python' in process.info['name'].lower() and process.info['pid'] != current_pid:
                cmdline = ' '.join(process.cmdline()).lower()
                if 'voiceassistant' in cmdline or 'lis.py' in cmdline:
                    return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False


def main():
    """Основная функция запуска"""
    # Проверяем, не запущен ли уже ассистент
    if is_assistant_running():
        print("Ассистент уже запущен!")
        return

    setup_environment()

    try:
        from src.asis.Lis import VoiceAssistant
        print("=" * 50)
        print("🎵 Эльфийка-Помощник запускается...")
        print("=" * 50)

        assistant = VoiceAssistant()
        assistant.run()

    except Exception as e:
        print(f"❌ Ошибка запуска: {e}")
        input("Нажмите Enter для выхода...")


if __name__ == "__main__":
    main()