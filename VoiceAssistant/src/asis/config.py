from pathlib import Path
import os
import json


def get_app_data_path():
    """Возвращает путь к папке данных приложения"""
    if os.name == 'nt':  # Windows
        app_data = Path(os.getenv('APPDATA'))
    else:  # Linux/Mac
        app_data = Path.home() / '.local' / 'share'

    app_dir = app_data / "VoiceAssistant"
    app_dir.mkdir(exist_ok=True)

    # Создаем подпапки
    (app_dir / "Screenshots").mkdir(exist_ok=True)
    (app_dir / "backup").mkdir(exist_ok=True)

    return app_dir