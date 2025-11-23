import os
from pathlib import Path
import subprocess
import speech_recognition as sr
import pyttsx3
import datetime
import webbrowser
import json
import random
import wikipedia
import time
import pyautogui
import threading
import pygetwindow as gw
import re
import psutil
import sqlite3
from collections import defaultdict
import keyboard
import pyperclip
from VoiceAssistant.src.asis.config import get_app_data_path

class VoiceAssistant:
    def __init__(self, gui_callback=None):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        self.setup_data_paths()

        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 180)
            self.engine.setProperty('volume', 0.9)
        except Exception as e:
            print(f"Ошибка инициализации TTS: {e}")
            self.engine = None

        self.setup_voice()

        self.is_listening = True
        self.music_process = None
        self.search_history = []
        self.max_history_size = 10
        self.custom_commands = {}
        self.learn_mode = False
        self.current_learning = {}
        self.music_playing = False

        self.music_hotkeys = {
            'play_pause': 'K',
            'mute': 'M',
            'forward': 'L',
            'backward': 'J',
            'volume_up': 'up',
            'volume_down': 'down',
            'like': 'F',
            'dislike': 'D',
            'repeat': 'R',
            'shuffle': 'S',
            'next_track': 'N',
            'prev_track': 'P',
            'fullscreen': 'W'
        }

        self.behavior_patterns = defaultdict(list)
        self.context_memory = []

        self.setup_learning_database()
        self.load_search_history()
        self.load_custom_commands()
        self.load_behavior_patterns()

        self.calibrate_microphone()
        self.setup_hotkey_monitoring()

        print("✅ Ассистент инициализирован")

    def setup_hotkey_monitoring(self):
        """Настраивает мониторинг горячих клавиш в фоне"""

        def hotkey_listener():
            while self.is_listening:
                try:
                    # Быстрый доступ к ассистенту
                    if keyboard.is_pressed('ctrl+alt+a'):
                        self.speak("Я здесь! Чем могу помочь?")
                        time.sleep(1)
                    # Управление музыкой
                    elif keyboard.is_pressed('ctrl+alt+m'):
                        self.play_music()
                        time.sleep(1)
                    elif keyboard.is_pressed('ctrl+alt+s'):
                        self.stop_music()
                        time.sleep(1)
                    time.sleep(0.1)
                except Exception as e:
                    print(f"Ошибка мониторинга клавиш: {e}")
                    time.sleep(1)

        hotkey_thread = threading.Thread(target=hotkey_listener, daemon=True)
        hotkey_thread.start()

    def setup_data_paths(self):
        """Настраивает пути для хранения данных"""
        self.app_dir = get_app_data_path()

        # Конкретные пути к файлам
        self.commands_path = self.app_dir / "commands.json"
        self.history_path = self.app_dir / "search_history.json"
        self.learning_db_path = self.app_dir / "learning.db"
        self.config_path = self.app_dir / "config.json"

        print(f"Данные приложения хранятся в: {self.app_dir}")

    def setup_voice(self):
        """Настройка мягкого женского голоса"""
        if self.engine is None:
            return

        try:
            voices = self.engine.getProperty('voices')

            # Ищем мягкий женский голос
            preferred_voices = []
            for voice in voices:
                voice_name_lower = voice.name.lower()
                # Ищем русские женские голоса
                if any(name in voice_name_lower for name in ['elena', 'irina', 'anna', 'svetlana', 'natalya', 'maria']):
                    preferred_voices.append(voice)
                elif 'female' in voice_name_lower and 'russian' in voice_name_lower:
                    preferred_voices.append(voice)
                elif any(name in voice_name_lower for name in ['альтер', 'голос']):
                    preferred_voices.append(voice)

            if preferred_voices:
                selected_voice = preferred_voices[0]
                self.engine.setProperty('voice', selected_voice.id)
                print(f"Выбран голос: {selected_voice.name}")
            elif len(voices) > 0:
                self.engine.setProperty('voice', voices[0].id)
                print(f"Выбран голос по умолчанию: {voices[0].name}")

            # Настраиваем мягкое звучание
            self.engine.setProperty('rate', 160)  # Средняя скорость
            self.engine.setProperty('volume', 0.8)  # Не слишком громко
            self.engine.setProperty('pitch', 110)  # Более высокий тон

        except Exception as e:
            print(f"Ошибка настройки голоса: {e}")

    def show_avatar(self):
        """Показывает аватар (сообщение в консоль)"""
        print("🧝♀️ Аватар эльфийки активирован")
        self.speak("Привет! Я здесь, чтобы помочь тебе!")

    def hide_avatar(self):
        """Скрывает аватар"""
        print("🧝♀️ Аватар скрыт")
        self.speak("Пока! Надеюсь скоро увидеться снова!")


    def tell_skills(self):
        """Рассказывает о своих умениях"""
        skills_text = """
    Я помощник! Вот что я умею:

    🎵 Управлять музыкой: включить, пауза, громче, следующий трек
    🖥️ Работать с компьютером: открывать программы, делать скриншоты
    🌐 Искать в интернете: погода, википедия, новости
    ⏰ Управлять временем: таймеры, будильники
    📝 Обучение: запоминать новые команды
    🎮 Горячие клавиши: быстрое управление музыкой и приложениями

    И я постоянно учусь новому! Просто скажи 'научи меня' чтобы добавить новую команду.
    """
        print("📚 Мои умения:")
        print(skills_text)
        self.speak("Рассказываю о своих умениях!")

    def control_music(self, action):
        """Управление музыкой с помощью горячих клавиш"""
        try:
            if action in self.music_hotkeys:
                key = self.music_hotkeys[action]
                pyautogui.press(key)

                action_names = {
                    'play_pause': 'пауза' if self.music_playing else 'воспроизведение',
                    'mute': 'без звука',
                    'forward': 'вперед',
                    'backward': 'назад',
                    'volume_up': 'громче',
                    'volume_down': 'тише',
                    'like': 'лайк',
                    'dislike': 'дизлайк',
                    'repeat': 'режим повтора',
                    'shuffle': 'перемешать',
                    'next_track': 'следующий трек',
                    'prev_track': 'предыдущий трек',
                    'fullscreen': 'полный экран'
                }

                if action in action_names:
                    response = f"Музыка: {action_names[action]}"
                    print(f"🎵 {response}")
                    self.speak(response)

                if action == 'play_pause':
                    self.music_playing = not self.music_playing

                return True
            return False
        except Exception as e:
            error_msg = f"Ошибка управления музыкой: {e}"
            print(error_msg)
            return False

    def play_music(self, query=None):
        """Включить музыку с поддержкой горячих клавиш"""
        try:
            if self.music_playing:
                return self.control_music('play_pause')

            yandex_music_paths = [
                r"C:\Users\{}\AppData\Local\Programs\YandexMusic\Яндекс Музыка.exe".format(os.getenv('USERNAME')),
                r"C:\Program Files (x86)\Yandex\YandexMusic\YandexMusic.exe",
                r"C:\Program Files\Yandex\YandexMusic\YandexMusic.exe"
            ]

            if not self.is_yandex_music_running():
                music_path = None
                for path in yandex_music_paths:
                    if os.path.exists(path):
                        music_path = path
                        break

                if music_path:
                    subprocess.Popen([music_path])
                    response = "Запускаю Яндекс.Музыку"
                    print(f"🎵 {response}")
                    self.speak(response)
                    time.sleep(5)
                else:
                    webbrowser.open("https://music.yandex.ru")
                    response = "Открываю музыку в браузере"
                    print(f"🎵 {response}")
                    self.speak(response)
                    time.sleep(3)

            self.control_music('play_pause')
            self.music_playing = True

        except Exception as e:
            error_msg = "Ошибка при запуске музыки"
            print(error_msg)
            self.speak(error_msg)

    def is_yandex_music_running(self):
        """Проверяет, запущено ли приложение Яндекс.Музыки"""
        for process in psutil.process_iter(['name']):
            if 'yandexmusic' in process.info['name'].lower():
                return True
        return False

    def stop_music(self):
        """Остановить музыку"""
        try:
            pyautogui.press('K')
            self.music_playing = False
            print("🎵 Музыка остановлена")
            self.speak("Музыка остановлена")
        except Exception as e:
            print(f"❌ Не удалось остановить музыку: {e}")
            self.speak("Не удалось остановить музыку")

    def open_calculator(self):
        """Открыть калькулятор"""
        try:
            subprocess.Popen('calc.exe')
            self.speak("Открываю калькулятор")
        except:
            self.speak("Не удалось открыть калькулятор")

    def open_calendar(self):
        """Открыть календарь"""
        try:
            webbrowser.open("https://calendar.google.com")
            self.speak("Открываю календарь")
        except:
            self.speak("Не удалось открыть календарь")

    def close_window(self):
        """Закрыть активное окно"""
        try:
            pyautogui.hotkey('alt', 'f4')
            self.speak("Закрываю окно")
        except:
            self.speak("Не удалось закрыть окно")

    def minimize_window(self):
        """Свернуть активное окно"""
        try:
            pyautogui.hotkey('win', 'down')
            self.speak("Сворачиваю окно")
        except:
            self.speak("Не удалось свернуть окно")

    def maximize_window(self):
        """Развернуть активное окно"""
        try:
            pyautogui.hotkey('win', 'up')
            self.speak("Разворачиваю окно")
        except:
            self.speak("Не удалось развернуть окно")

    def switch_window(self):
        """Переключить окно"""
        try:
            pyautogui.hotkey('alt', 'tab')
            self.speak("Переключаю окно")
        except:
            self.speak("Не удалось переключить окно")

    def take_screenshot(self):
        """Сделать скриншот"""
        try:
            screenshot = pyautogui.screenshot()
            screenshots_dir = self.app_dir / "Screenshots"
            screenshots_dir.mkdir(exist_ok=True)

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_path = screenshots_dir / f"screenshot_{timestamp}.png"
            screenshot.save(screenshot_path)

            self.speak("Скриншот сохранен")
        except:
            self.speak("Не удалось сделать скриншот")

    def get_system_info(self):
        """Получить информацию о системе"""
        try:
            # Процессор
            cpu_percent = psutil.cpu_percent(interval=1)
            # Память
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            # Диск
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent

            info = f"Процессор: {cpu_percent}%, Память: {memory_percent}%, Диск: {disk_percent}%"
            self.speak(info)
        except:
            self.speak("Не удалось получить информацию о системе")

    def open_task_manager(self):
        """Открыть диспетчер задач"""
        try:
            subprocess.Popen('taskmgr.exe')
            self.speak("Открываю диспетчер задач")
        except:
            self.speak("Не удалось открыть диспетчер задач")

    def lock_computer(self):
        """Заблокировать компьютер"""
        try:
            os.system("rundll32.exe user32.dll,LockWorkStation")
            self.speak("Компьютер заблокирован")
        except:
            self.speak("Не удалось заблокировать компьютер")

    def shutdown_computer(self, delay=60):
        """Выключить компьютер"""
        try:
            os.system(f"shutdown /s /t {delay}")
            self.speak(f"Компьютер выключится через {delay} секунд")
        except:
            self.speak("Не удалось выключить компьютер")

    def cancel_shutdown(self):
        """Отменить выключение компьютера"""
        try:
            os.system("shutdown /a")
            self.speak("Выключение отменено")
        except:
            self.speak("Не удалось отменить выключение")

    def set_timer(self, minutes):
        """Установить таймер"""
        try:
            seconds = int(minutes) * 60

            def timer_alert():
                time.sleep(seconds)
                self.speak("Время вышло! Таймер завершен.")

            timer_thread = threading.Thread(target=timer_alert)
            timer_thread.daemon = True
            timer_thread.start()

            self.speak(f"Таймер установлен на {minutes} минут")
        except:
            self.speak("Не удалось установить таймер")

    def write_text(self, text):
        """Напечатать текст в активном окне"""
        try:
            pyautogui.write(text, interval=0.05)
            self.speak("Текст напечатан")
        except:
            self.speak("Не удалось напечатать текст")

    def copy_to_clipboard(self, text):
        """Скопировать текст в буфер обмена"""
        try:
            pyperclip.copy(text)
            self.speak("Текст скопирован в буфер обмена")
        except:
            self.speak("Не удалось скопировать текст")

    def paste_from_clipboard(self):
        """Вставить текст из буфера обмена"""
        try:
            pyautogui.hotkey('ctrl', 'v')
            self.speak("Текст вставлен")
        except:
            self.speak("Не удалось вставить текст")

    def calibrate_microphone(self):
        """Калибровка микрофона для уменьшения шума"""
        try:
            with self.microphone as source:
                print("Калибровка микрофона...")
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
            print("Калибровка завершена")
        except Exception as e:
            print(f"Ошибка калибровки: {e}")

    def setup_learning_database(self):
        """Создает базу данных для самообучения"""
        conn = sqlite3.connect(self.learning_db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS behavior_patterns (
                id INTEGER PRIMARY KEY,
                context TEXT,
                command TEXT,
                action TEXT,
                success_rate REAL,
                usage_count INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS context_links (
                id INTEGER PRIMARY KEY,
                trigger TEXT,
                response TEXT,
                context TEXT,
                weight REAL DEFAULT 1.0
            )
        ''')

        conn.commit()
        conn.close()

    def save_behavior_pattern(self, context, command, action, success=True):
        """Сохраняет паттерн поведения для самообучения"""
        conn = sqlite3.connect(self.learning_db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, success_rate, usage_count FROM behavior_patterns 
            WHERE context=? AND command=? AND action=?
        ''', (context, command, action))

        result = cursor.fetchone()

        if result:
            pattern_id, old_success_rate, usage_count = result
            new_count = usage_count + 1
            new_success_rate = ((old_success_rate * usage_count) + (1 if success else 0)) / new_count

            cursor.execute('''
                UPDATE behavior_patterns 
                SET success_rate=?, usage_count=?, timestamp=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (new_success_rate, new_count, pattern_id))
        else:
            cursor.execute('''
                INSERT INTO behavior_patterns (context, command, action, success_rate, usage_count)
                VALUES (?, ?, ?, ?, ?)
            ''', (context, command, action, 1.0 if success else 0.0, 1))

        conn.commit()
        conn.close()

    def load_behavior_patterns(self):
        """Загружает паттерны поведения из базы данных"""
        try:
            # ИСПРАВЛЕНИЕ: используем learning_db_path вместо learning_db
            conn = sqlite3.connect(self.learning_db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT context, command, action, success_rate 
                FROM behavior_patterns 
                WHERE usage_count > 1 AND success_rate > 0.5
                ORDER BY success_rate DESC, usage_count DESC
            ''')

            for context, command, action, success_rate in cursor.fetchall():
                self.behavior_patterns[command].append({
                    'context': context,
                    'action': action,
                    'success_rate': success_rate
                })

            conn.close()
            print("✓ Паттерны поведения загружены")
        except Exception as e:
            print(f"Ошибка загрузки паттернов: {e}")

    def analyze_context(self):
        """Анализирует текущий контекст для самообучения"""
        try:
            context = {
                'time_of_day': datetime.datetime.now().hour,
                'active_window': self.get_active_window_title(),
                'previous_commands': self.context_memory[-3:] if self.context_memory else [],
                'day_of_week': datetime.datetime.now().strftime('%A')
            }
            return json.dumps(context, ensure_ascii=False)
        except:
            return "default"

    def get_active_window_title(self):
        """Получает заголовок активного окна"""
        try:
            window = gw.getActiveWindow()
            return window.title if window else "unknown"
        except:
            return "unknown"

    def learn_from_success(self, command, action, result):
        """Учится на успешных действиях"""
        context = self.analyze_context()
        self.save_behavior_pattern(context, command, action, success=True)

        self.context_memory.append({
            'command': command,
            'action': action,
            'result': result,
            'timestamp': time.time()
        })

        if len(self.context_memory) > 10:
            self.context_memory.pop(0)

    def learn_from_failure(self, command, attempted_action):
        """Учится на неудачных действиях"""
        context = self.analyze_context()
        self.save_behavior_pattern(context, command, attempted_action, success=False)

    def predict_best_action(self, command):
        """Предсказывает лучшее действие на основе прошлого опыта"""
        context = self.analyze_context()

        if command in self.behavior_patterns:
            best_action = None
            best_score = 0

            for pattern in self.behavior_patterns[command]:
                context_similarity = self.calculate_context_similarity(context, pattern['context'])
                total_score = pattern['success_rate'] * context_similarity

                if total_score > 0.6:
                    best_score = total_score
                    best_action = pattern['action']

            if best_score > 0.6:
                return best_action

        return None

    def calculate_context_similarity(self, context1, context2):
        """Вычисляет схожесть контекстов"""
        try:
            ctx1 = json.loads(context1)
            ctx2 = json.loads(context2)

            similarity = 0
            factors = 0

            if abs(ctx1.get('time_of_day', 0) - ctx2.get('time_of_day', 0)) <= 2:
                similarity += 0.3
            factors += 0.3

            if ctx1.get('day_of_week') == ctx2.get('day_of_week'):
                similarity += 0.2
            factors += 0.2

            if ctx1.get('active_window') == ctx2.get('active_window'):
                similarity += 0.5
            factors += 0.5

            return similarity / factors if factors > 0 else 0

        except:
            return 0.5

    def auto_learn_from_patterns(self):
        """Автоматически обучается на основе частых паттернов"""
        conn = sqlite3.connect(self.learning_db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT command, action, COUNT(*) as usage_count 
            FROM behavior_patterns 
            WHERE success_rate > 0.7 
            GROUP BY command, action 
            HAVING usage_count >= 2
        ''')

        for command, action, count in cursor.fetchall():
            if command not in self.custom_commands:
                self.add_custom_command(command, "auto_learned", action)
                print(f"Автообучение: добавлена команда '{command}'")

        conn.close()

    def observe_and_learn(self):
        """Наблюдает за действиями пользователя и учится"""
        try:
            current_window = self.get_active_window_title()
            hour = datetime.datetime.now().hour

            if "chrome" in current_window.lower() or "browser" in current_window.lower():
                if 9 <= hour <= 11:
                    self.save_behavior_pattern(
                        json.dumps({'time_of_day': hour, 'activity': 'morning'}),
                        "утренние новости",
                        "open_browser",
                        success=True
                    )

        except Exception as e:
            print(f"Ошибка наблюдения: {e}")

    # def setup_voice(self):
    #     """Настройка голоса"""
    #     if self.engine is None:
    #         print("Движок TTS не доступен")
    #         return
    #
    #     try:
    #         voices = self.engine.getProperty('voices')
    #         print(f"Найдено голосов: {len(voices)}")
    #
    #         # Выводим все доступные голоса для отладки
    #         for i, voice in enumerate(voices):
    #             print(f"{i}: {voice.name} ({voice.id})")
    #             if 'russian' in voice.languages or 'ru' in voice.name.lower():
    #                 print(f"  -> Русский голос найден: {voice.name}")
    #
    #         # Пытаемся найти русский голос
    #         russian_voices = []
    #         for voice in voices:
    #             voice_name_lower = voice.name.lower()
    #             if any(name in voice_name_lower for name in ['russian', 'russkij', 'rur', 'ru']):
    #                 russian_voices.append(voice)
    #             elif any(name in voice_name_lower for name in ['elena', 'irina', 'anna', 'sasha', 'pavel']):
    #                 russian_voices.append(voice)
    #
    #         if russian_voices:
    #             selected_voice = russian_voices[0]
    #             self.engine.setProperty('voice', selected_voice.id)
    #             print(f"Выбран голос: {selected_voice.name}")
    #         elif voices:
    #             self.engine.setProperty('voice', voices[0].id)
    #             print(f"Выбран голос по умолчанию: {voices[0].name}")
    #         else:
    #             print("Голоса не найдены!")
    #
    #         # Тестируем голос
    #         self.engine.setProperty('rate', 150)  # Более медленная скорость
    #         self.engine.setProperty('volume', 0.8)
    #
    #         # Тестовое произношение
    #         print("Тестируем голос...")
    #         self.engine.say("Тест")
    #         self.engine.runAndWait()
    #         print("Тест голоса завершен")
    #
    #     except Exception as e:
    #         print(f"Ошибка настройки голоса: {e}")

    def save_search_history(self):
        """Сохраняет историю поиска в AppData"""
        try:
            with open(self.history_path, 'w', encoding='utf-8') as f:
                json.dump(self.search_history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения истории: {e}")

    def load_search_history(self):
        """Загружает историю поиска из AppData"""
        try:
            if self.history_path.exists():
                with open(self.history_path, 'r', encoding='utf-8') as f:
                    self.search_history = json.load(f)
            else:
                self.search_history = []
                self.save_search_history()  # Создаем файл
        except Exception as e:
            print(f"Ошибка загрузки истории: {e}")
            self.search_history = []

    def load_custom_commands(self):
        """Загружает команды из AppData"""
        try:
            if self.commands_path.exists():
                with open(self.commands_path, 'r', encoding='utf-8') as f:
                    self.custom_commands = json.load(f)
            else:
                # Создаем пример команд при первом запуске
                self.custom_commands = self.create_default_commands()
                self.save_custom_commands()
        except Exception as e:
            print(f"Ошибка загрузки команд: {e}")
            self.custom_commands = self.create_default_commands()

    def create_default_commands(self):
        """Создает команды по умолчанию"""
        return {
            "скажи погоду": {
                "type": "say",
                "response": "Погода сегодня отличная!"
            },
            "кто твой создатель": {
                "type": "say",
                "response": "эээм"
            },
            "открой настройки": {
                "type": "say",
                "response": "Настройки можно открыть через графический интерфейс"
            }
        }

    def save_custom_commands(self):
        """Сохраняет команды в AppData"""
        try:
            with open(self.commands_path, 'w', encoding='utf-8') as f:
                json.dump(self.custom_commands, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"Ошибка сохранения команд: {e}")

    # def get_data_info(self):
    #     """Возвращает информацию о данных (для GUI)"""
    #     return {
    #         "app_data_dir": str(self.app_dir),
    #         "commands_file": str(self.commands_path),
    #         "history_file": str(self.history_path),
    #         "database_file": str(self.learning_db_path),
    #         "commands_count": len(self.custom_commands),
    #         "history_count": len(self.search_history),
    #         "database_size": self.learning_db_path.stat().st_size if self.learning_db_path.exists() else 0
    #     }

    def backup_data(self, backup_path=None):
        """Создает резервную копию данных"""
        if not backup_path:
            backup_path = self.app_dir / "backup"
            backup_path.mkdir(exist_ok=True)

        import shutil
        import datetime

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = Path(backup_path) / f"backup_{timestamp}"
        backup_dir.mkdir(parents=True)

        try:
            # Копируем все файлы данных
            for file_path in [self.commands_path, self.history_path, self.learning_db_path]:
                if file_path.exists():
                    shutil.copy2(file_path, backup_dir / file_path.name)

            # Копируем скриншоты если они есть
            screenshots_dir = self.app_dir / "Screenshots"
            if screenshots_dir.exists():
                shutil.copytree(screenshots_dir, backup_dir / "Screenshots")

            return str(backup_dir)
        except Exception as e:
            print(f"Ошибка резервного копирования: {e}")
            return None

    def restore_data(self, backup_dir):
        """Восстанавливает данные из резервной копии"""
        try:
            import shutil
            backup_path = Path(backup_dir)

            for file_name in ["commands.json", "search_history.json", "learning.db"]:
                backup_file = backup_path / file_name
                if backup_file.exists():
                    target_file = self.app_dir / file_name
                    shutil.copy2(backup_file, target_file)

            # Восстанавливаем скриншоты
            screenshots_backup = backup_path / "Screenshots"
            screenshots_target = self.app_dir / "Screenshots"
            if screenshots_backup.exists():
                if screenshots_target.exists():
                    shutil.rmtree(screenshots_target)
                shutil.copytree(screenshots_backup, screenshots_target)

            # Перезагружаем данные
            self.load_custom_commands()
            self.load_search_history()
            self.load_behavior_patterns()

            return True
        except Exception as e:
            print(f"Ошибка восстановления: {e}")
            return False

    def add_custom_command(self, trigger, command_type, response, path=None):
        """Добавляет новую команду"""
        try:
            self.custom_commands[trigger.lower()] = {
                "type": command_type,
                "response": response
            }
            if path:
                self.custom_commands[trigger.lower()]["path"] = path

            self.save_custom_commands()
            self.speak(f"Команда '{trigger}' добавлена!")
        except Exception as e:
            print(f"Ошибка добавления команды: {e}")
            self.speak("Не удалось добавить команду")

    def speak(self, text):
        """Альтернативный метод озвучивания"""
        try:
            import win32com.client
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Speak(text)
        except:
            # Используем системные команды
            import os
            os.system(
                f'espeak "{text}"' if os.name != 'nt' else f'powershell -Command "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak(\'{text}\')"')

    def listen(self):
        """Слушает и распознает речь"""
        try:
            with self.microphone as source:
                print("Слушаю...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=7, phrase_time_limit=7)

            command = self.recognizer.recognize_google(audio, language="ru-RU").lower()
            print(f"Вы сказали: {command}")
            return command
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            self.speak("Проблемы с подключением к интернету")
            return ""
        except Exception as e:
            print(f"Ошибка при прослушивании: {e}")
            return ""

    def greet(self):
        """Приветствие"""
        hour = datetime.datetime.now().hour
        if 5 <= hour < 12:
            greeting = "Доброе утро!"
        elif 12 <= hour < 18:
            greeting = "Добрый день!"
        elif 18 <= hour < 23:
            greeting = "Добрый вечер!"
        else:
            greeting = "Доброй ночи!"

        self.speak(f"{greeting} Я слушаю")

    def tell_time(self):
        """Сказать текущее время"""
        now = datetime.datetime.now()
        time_string = now.strftime("%H:%M")
        self.speak(f"Сейчас {time_string}")

    def search_web(self, query=None):
        """Поиск в интернете"""
        if not query:
            self.speak("Что мне найти?")
            query = self.listen()

        if query:
            self.add_to_search_history(query)
            webbrowser.open(f"https://ya.ru/search?text={query}")
            self.speak(f"Ищу {query}")

    def add_to_search_history(self, query):
        """Добавляет запрос в историю"""
        if query and query not in self.search_history:
            self.search_history.insert(0, query)
            if len(self.search_history) > self.max_history_size:
                self.search_history.pop()
            self.save_search_history()

    def open_website(self, site_name):
        """Открывает веб-сайт"""
        sites = {
            "youtube": "https://youtube.com",
            "вконтакте": "https://vk.com",
            "google": "https://google.com",
            "яндекс": "https://yandex.ru",
            "яндекс музыку": "https://music.yandex.ru",
            "github": "https://github.com"
        }

        if site_name in sites:
            webbrowser.open(sites[site_name])
            self.speak(f"Открываю {site_name}")
        else:
            self.speak("Извините, я не знаю этот сайт")

    def show_search_history(self):
        """Показывает историю поиска"""
        if not self.search_history:
            self.speak("История поиска пуста")
            return

        self.speak("Вот ваши последние запросы:")
        for i, query in enumerate(self.search_history[:5], 1):
            self.speak(f"{i}. {query}")

    def clear_search_history(self):
        """Очищает историю поиска"""
        self.search_history = []
        self.save_search_history()
        self.speak("История поиска очищена")

    def weather(self, city="Москва"):
        """Погода"""
        weather_options = [
            "сегодня солнечно",
            "ожидается дождь",
            "пасмурно",
            "легкий ветер",
            "прекрасная погода"
        ]
        self.speak(f"В городе {city} {random.choice(weather_options)}")

    def tell_joke(self):
        """Рассказывает анекдот"""
        jokes_ru = [
            "Почему программисты так плохо танцуют? У них нет ритма — только алгоритмы.",
            "Как называется утка-программист? Крякозябра.",
            "Почему Python стал таким популярным? Потому что его создатель ненавидел фигурные скобки!",
            "Программист звонит в библиотеку и спрашивает: есть ли у вас книги о том, как избавиться от женщин? Библиотекарь отвечает: да, но они в отделе фантастики."
        ]
        self.speak(random.choice(jokes_ru))

    def wikipedia_search(self, query=None):
        """Поиск в Википедии"""
        if not query:
            self.speak("Что мне найти в Википедии?")
            query = self.listen()

        if query:
            try:
                wikipedia.set_lang("ru")
                summary = wikipedia.summary(query, sentences=2)
                self.speak(summary)
            except:
                self.speak("Не удалось найти информацию в Википедии")

    def play_music(self, query=None):
        """Включить музыку"""
        try:
            yandex_music_paths = [
                r"C:\Users\prove\AppData\Local\Programs\YandexMusic\Яндекс Музыка.exe".format(os.getlogin()),
                r"C:\Program Files (x86)\Yandex\YandexMusic\YandexMusic.exe",
                r"C:\Program Files\Yandex\YandexMusic\YandexMusic.exe"
            ]

            # Проверяем, запущено ли приложение
            if not self.is_yandex_music_running():
                # Ищем правильный путь
                music_path = None
                for path in yandex_music_paths:
                    if os.path.exists(path):
                        music_path = path
                        break

                if music_path:
                    # Запускаем приложение
                    subprocess.Popen([music_path])
                    self.speak("Запускаю")
                    time.sleep(5)  # Ждем запуска приложения
                else:
                    self.speak("Не удалось найти Яндекс.Музыку на вашем компьютере")
                    return

            # Если передан запрос, ищем и воспроизводим
            if query:
                self.speak(f"Ищу {query} в Яндекс.Музыке")
                # Здесь можно добавить автоматизацию поиска через UI
                # Пока просто открываем приложение
            else:
                # Продолжаем воспроизведение или начинаем
                self.simulate_play_command()
                self.speak("Включаю музыку")

            self.music_playing = True

        except Exception as e:
            self.speak("Произошла ошибка при запуске музыки")
            print(f"Ошибка: {e}")

    def simulate_play_command(self):
        """Имитация нажатия кнопки play/пауза"""
        try:
            # Используем SendKeys или pyautogui для управления
            import pyautogui
            pyautogui.press('K')  # Стандартная медиа-кнопка
        except:
            # Резервный вариант - пробел (работает в большинстве плееров)
            import pyautogui
            pyautogui.press('space')

    def set_volume(self, level):
        """Установка громкости"""
        try:
            if "громче" in level:
                for _ in range(5):
                    pyautogui.press('volumeup')
                self.speak("Сделала громче")
            elif "тише" in level:
                for _ in range(5):
                    pyautogui.press('volumedown')
                self.speak("Сделала тише")
        except:
            self.speak("Не удалось изменить громкость")

    def start_learning(self):
        """Начинает процесс обучения"""
        self.current_learning = {"шаг один": True}
        self.learn_mode = True
        self.speak("Хорошо. Скажите фразу, которую я должна запомнить.")

    def process_learning(self, command):
        """Обрабатывает процесс обучения"""
        if "шаг один" in self.current_learning:
            self.current_learning["trigger"] = command
            self.current_learning["шаг два"] = True
            self.speak(
                f"Отлично! Я запомнила фразу: '{command}'. Что я должна делать?")
            return True

        elif "шаг два" in self.current_learning and "шаг три" not in self.current_learning:
            if any(word in command for word in ["открыть", "запустить"]):
                if any(word in command for word in ["сайт", "вебсайт"]):
                    self.current_learning["type"] = "website"
                    self.speak("Хорошо, открываю сайт. Пожалуйста, продиктуйте адрес сайта.")
                else:
                    self.current_learning["type"] = "program"
                    self.speak("Хорошо, запускаю программу. Пожалуйста, продиктуйте название программы.")
            elif any(word in command for word in ["сказать", "ответить"]):
                self.current_learning["type"] = "say"
                self.speak("Хорошо, я скажу ответ. Пожалуйста, скажите, что я должна говорить.")
            else:
                self.speak("Пожалуйста, скажите 'открыть программу', 'открыть сайт' или 'сказать ответ'.")
                return True

            self.current_learning["шаг три"] = True
            return True

        elif "шаг три" in self.current_learning:
            try:
                if self.current_learning["type"] == "say":
                    self.add_custom_command(
                        self.current_learning["trigger"],
                        "say",
                        command
                    )

                elif self.current_learning["type"] == "website":
                    website_url = command
                    if not website_url.startswith(("http://", "https://")):
                        website_url = "https://" + website_url

                    self.add_custom_command(
                        self.current_learning["trigger"],
                        "website",
                        website_url
                    )

                elif self.current_learning["type"] == "program":
                    self.add_custom_command(
                        self.current_learning["trigger"],
                        "program",
                        f"Запускаю {command}",
                        command
                    )

                self.learn_mode = False
                self.current_learning = {}
                return True

            except Exception as e:
                print(f"Ошибка обработки команды: {e}")
                self.speak("Произошла ошибка. Давайте попробуем еще раз.")
                return True

        return False

    def execute_custom_command(self, command_data):
        """Выполняет пользовательскую команду"""
        try:
            if command_data["type"] == "say":
                self.speak(command_data["response"])

            elif command_data["type"] == "website":
                webbrowser.open(command_data["response"])
                self.speak("Открываю сайт")

            elif command_data["type"] == "program":
                # Упрощенная версия - просто пытаемся открыть через браузер или поиск
                if "path" in command_data:
                    query = command_data["path"]
                    webbrowser.open(f"https://ya.ru/search?text={query}")
                    self.speak(f"Ищу {query}")
                else:
                    self.speak("Выполняю команду")

            return True
        except Exception as e:
            print(f"Ошибка выполнения команды: {e}")
            self.speak("Не удалось выполнить команду")
            return False

    def offer_help_based_on_context(self, unknown_command):
        """Предлагает помощь на основе контекста"""
        if "открой" in unknown_command or "запусти" in unknown_command:
            program_name = unknown_command.replace("открой", "").replace("запусти", "").strip()
            self.speak(f"Вы хотите открыть {program_name}?Научите.")
        else:
            self.speak("Не знаю команду.")

    def process_command(self, command):
        """Обработка команд с самообучением"""
        if not command:
            return False

        # Специальные команды для эльфийки - ПЕРЕМЕСТИТЬ В НАЧАЛО
        if any(word in command for word in ["покажись", "появись", "аватар"]):
            self.show_avatar()
            return True

        elif any(word in command for word in ["спрячься", "скройся", "исчезни"]):
            self.hide_avatar()
            return True

        elif any(word in command for word in ["умение", "умеешь", "навык", "что ты можешь"]):
            self.tell_skills()
            return True

        # Пробуем предсказать действие
        predicted_action = self.predict_best_action(command)
        if predicted_action:
            self.speak(f"Кажется, вы хотите {predicted_action}")

        # Режим обучения
        if self.learn_mode:
            result = self.process_learning(command)
            if result:
                self.learn_from_success("learning", "process_learning", "success")
            return result

        # Пользовательские команды
        for trigger, command_data in self.custom_commands.items():
            if trigger in command:
                result = self.execute_custom_command(command_data)
                if result:
                    self.learn_from_success(command, "custom_command", "success")
                else:
                    self.learn_from_failure(command, "custom_command")
                return result

        # Стандартные команды
        command_map = [
            (["привет", "здравствуй", "хай"], self.greet),
            (["время", "час", "который час"], self.tell_time),
            (["погода", "погоду"], lambda: self.weather()),
            (["музык", "песн", "включи музыку"], lambda: self.play_music()),
            (["стоп", "останови музыку"], self.stop_music),
            (["найди", "поиск", "ищи"], lambda: self.search_web(command)),
            (["открой"], lambda: self.open_website(command.replace("открой", "").strip())),
            (["википеди", "вики"], lambda: self.wikipedia_search(command)),
            (["история", "запросы"], self.show_search_history),
            (["очисти историю"], self.clear_search_history),
            (["анекдот", "шутк", "пошути"], self.tell_joke),
            (["громче", "тише"], lambda: self.set_volume(command)),
            (["научи", "новая команда"], self.start_learning),
            (["пока", "выключись", "отдыхай"], self.quit),
        ]

        for keywords, handler in command_map:
            if any(keyword in command for keyword in keywords):
                try:
                    handler()
                    self.learn_from_success(command, "standard_command", "success")
                    return True
                except Exception as e:
                    self.learn_from_failure(command, "standard_command")
                    print(f"Ошибка выполнения команды: {e}")
                    return False

        music_commands = {
            'пауза': 'play_pause',
            'продолжи': 'play_pause',
            'включи музыку': 'play_pause',
            'выключи музыку': 'play_pause',
            'дальше': 'next_track',
            'следующий трек': 'next_track',
            'предыдущий': 'prev_track',
            'громче': 'volume_up',
            'тише': 'volume_down',
            'лайк': 'like',
            'дизлайк': 'dislike',
            'повтор': 'repeat',
            'перемешать': 'shuffle',
            'полный экран': 'fullscreen'
        }

        for key, action in music_commands.items():
            if key in command:
                if self.control_music(action):
                    return True

        desktop_commands = [
            (['калькулятор', 'посчитай'], self.open_calculator),
            (['календарь'], self.open_calendar),
            (['закрой окно', 'закрыть окно'], self.close_window),
            (['сверни окно', 'свернуть окно'], self.minimize_window),
            (['разверни окно', 'развернуть окно'], self.maximize_window),
            (['переключи окно', 'следующее окно'], self.switch_window),
            (['скриншот', 'сфотографируй экран'], self.take_screenshot),
            (['система', 'информация о системе'], self.get_system_info),
            (['диспетчер задач'], self.open_task_manager),
            (['заблокируй компьютер', 'заблокировать компьютер'], self.lock_computer),
            (['выключи компьютер', 'выключить компьютер'], lambda: self.shutdown_computer(60)),
            (['отмени выключение', 'отменить выключение'], self.cancel_shutdown),
            (['таймер'], lambda: self.set_timer(5)),  # По умолчанию 5 минут
        ]

        for keywords, handler in desktop_commands:
            if any(keyword in command for keyword in keywords):
                try:
                    # Извлекаем число для таймера
                    if 'таймер' in command:
                        numbers = re.findall(r'\d+', command)
                        if numbers:
                            handler = lambda: self.set_timer(int(numbers[0]))

                    handler()
                    return True
                except Exception as e:
                    print(f"Ошибка выполнения команды: {e}")
                    return False

        # Неизвестная команда
        self.learn_from_failure(command, "unknown_command")
        self.offer_help_based_on_context(command)
        return False

    def quit(self):
        """Завершение работы"""
        self.speak("До свидания!")
        self.is_listening = False

    def start_observation_mode(self):
        """Запускает фоновый режим наблюдения"""

        def observation_loop():
            while self.is_listening:
                try:
                    self.observe_and_learn()
                    self.auto_learn_from_patterns()
                    time.sleep(300)  # Каждые 5 минут
                except Exception as e:
                    print(f"Ошибка наблюдения: {e}")
                    time.sleep(60)

        observation_thread = threading.Thread(target=observation_loop, daemon=True)
        observation_thread.start()

    def run_minimal(self):
        """Минимальный режим для фоновой работы"""
        self.speak("Эльфийка-помощник запущена в фоновом режиме!")
        while self.is_listening:
            try:
                command = self.listen()
                if command:
                    self.process_command(command)
                time.sleep(0.5)
            except Exception as e:
                print(f"Фоновый режим: {e}")
                time.sleep(1)

    def run(self):
        """Полноценный режим работы"""
        self.greet()
        self.start_observation_mode()

        while self.is_listening:
            try:
                command = self.listen()
                if command:
                    processed = self.process_command(command)
                    if not processed:
                        self.speak("Прости, я не поняла команду. Скажи 'что ты умеешь' чтобы узнать мои возможности.")
                else:
                    time.sleep(0.5)
            except KeyboardInterrupt:
                self.speak("До свидания! Сохраняю все знания.")
                self.is_listening = False
            except Exception as e:
                print(f"Ошибка: {e}")
                time.sleep(1)


if __name__ == "__main__":
    print("Запуск голосового ассистента...")
    print("Проверка доступных голосов...")

    # Предварительная проверка TTS
    try:
        test_engine = pyttsx3.init()
        voices = test_engine.getProperty('voices')
        print(f"Доступно голосов в системе: {len(voices)}")
        for voice in voices:
            print(f" - {voice.name}")
        test_engine.stop()
    except Exception as e:
        print(f"Ошибка при проверке TTS: {e}")

    assistant = VoiceAssistant()
    assistant.run()