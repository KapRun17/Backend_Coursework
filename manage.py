#!/usr/bin/env python
"""Утилита командной строки для управления проектом Django."""

import os
import sys


def main():
    """Запускает административные команды Django."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Не удалось импортировать Django. Убедитесь, что пакет установлен "
            "и доступен в переменной окружения PYTHONPATH. Возможно, "
            "виртуальное окружение не было активировано."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
