
import ctypes
import sys
import subprocess
import winreg
from pathlib import Path

from PySide6.QtWidgets import QApplication

from database.db import initialize_database
from database.settings_repository import SettingsRepository

from ui.styles.theme_manager import load_stylesheet
from ui.windows.main_window import MainWindow


STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_NAME = "DayFlowWidget"

widget_mutex_handle = None


def start_widget_process():
    """Launch the desktop widget as an independent process."""

    if getattr(sys, "frozen", False):
        command = [sys.executable, "--widget"]
    else:
        command = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--widget"
        ]

    return subprocess.Popen(command)


def register_widget_startup():
    """Register the widget to start with Windows."""

    if getattr(sys, "frozen", False):
        command = f'"{sys.executable}" --widget'
    else:
        command = (
            f'"{sys.executable}" '
            f'"{Path(__file__).resolve()}" --widget'
        )

    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        STARTUP_KEY,
        0,
        winreg.KEY_SET_VALUE
    ) as key:
        winreg.SetValueEx(
            key,
            STARTUP_NAME,
            0,
            winreg.REG_SZ,
            command
        )


def unregister_widget_startup():
    """Remove the widget from Windows startup."""

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            STARTUP_KEY,
            0,
            winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, STARTUP_NAME)

    except FileNotFoundError:
        pass


def update_widget_startup(enabled):
    """Handle widget enable/disable from dashboard settings."""

    if enabled:
        # Launch independently of registry registration.
        start_widget_process()

        try:
            register_widget_startup()
        except OSError as error:
            print("Could not register Windows startup:", error)

    else:
        unregister_widget_startup()


def widget_already_running():
    """Prevent multiple DayFlow widget instances."""

    global widget_mutex_handle

    mutex_name = "Global\\DayFlowWidgetSingleInstance"

    handle = ctypes.windll.kernel32.CreateMutexW(
        None,
        True,
        mutex_name
    )

    if not handle:
        raise ctypes.WinError()

    ERROR_ALREADY_EXISTS = 183

    if ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        ctypes.windll.kernel32.CloseHandle(handle)
        return True

    widget_mutex_handle = handle
    return False


def run_widget():
    """Run only one independent desktop widget."""

    settings_repository = SettingsRepository()

    enabled = settings_repository.get_setting(
        "desktop_widget_enabled",
        "true"
    )

    if enabled.lower() != "true":
        return 0

    if widget_already_running():
        return 0

    from ui.windows.desktop_widget import DesktopWidget

    app = QApplication(sys.argv)
    app.setApplicationName("DayFlow")

    theme = settings_repository.get_setting(
        "appearance_theme",
        "Midnight Gold"
    )

    accent = settings_repository.get_setting(
        "appearance_accent",
        "Gold"
    )

    widget = DesktopWidget()
    widget.apply_appearance(theme, accent)
    widget.show()

    def close_widget_process():
        app.quit()

    widget.destroyed.connect(close_widget_process)

    return app.exec()


def run_dashboard():
    """Run the main DayFlow dashboard."""

    app = QApplication(sys.argv)
    app.setApplicationName("DayFlow")

    settings_repository = SettingsRepository()

    theme = settings_repository.get_setting(
        "appearance_theme",
        "Midnight Gold"
    )

    accent = settings_repository.get_setting(
        "appearance_accent",
        "Gold"
    )

    app.setStyleSheet(load_stylesheet(theme, accent))

    window = MainWindow()
    window.navigation.apply_accent(accent)

    # Start widget and register startup when enabled.
    widget_enabled = settings_repository.get_setting(
        "desktop_widget_enabled",
        "true"
    )

    if widget_enabled.lower() == "true":
        start_widget_process()

        try:
            register_widget_startup()
        except OSError as error:
            print("Could not register Windows startup:", error)

    else:
        unregister_widget_startup()

    # Apply appearance changes to the dashboard.
    def apply_appearance(selected_theme, selected_accent):
        app.setStyleSheet(
            load_stylesheet(selected_theme, selected_accent)
        )

        window.navigation.apply_accent(selected_accent)

    window.settings_page.appearance_changed.connect(
        apply_appearance
    )

    # Handle widget enable/disable.
    window.settings_page.desktop_widget_changed.connect(
        update_widget_startup
    )

    window.show()

    return app.exec()


def main():
    initialize_database()

    if "--widget" in sys.argv:
        sys.exit(run_widget())

    sys.exit(run_dashboard())


if __name__ == "__main__":
    main()
