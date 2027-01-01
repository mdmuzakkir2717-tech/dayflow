# DayFlow

**A focused desktop workspace for organizing your day, managing tasks, and tracking personal progress.**

DayFlow is a Windows desktop application built with Python and PySide6. It brings your daily schedule, tasks, and progress collections into one clean workspace, with an optional desktop widget for quick access.

## Features

### My Day
- Organize and view your daily schedule.
- Manage tasks and their priorities.
- Keep your daily activities organized in one place.

### Collections
- Create collections to organize projects and personal goals.
- Add and manage individual items.
- Track progress across your collections.

### History
- Review your recorded progress and activity history.
- Visualize progress through the application's history views.

### Desktop Widget
- Access your daily overview without opening the full dashboard.
- View your schedule, collections, and today's tasks.
- Expand or collapse the widget when needed.

### Personalization
- Choose between Midnight Gold, Dark, and Light themes.
- Customize the accent color.
- Configure desktop widget availability.

## Screenshots

Screenshots will be added here.

## Installation

### Windows

1. Visit the [DayFlow Releases](../../releases) page.
2. Download the latest `DayFlowSetup.exe`.
3. Run the installer.
4. Follow the installation instructions.
5. Launch DayFlow.

No separate Python installation is required when using the packaged Windows installer.

## Running from Source

### Requirements
- Windows
- Python 3.14 or compatible version
- Git

### Setup

Clone the repository:

```bash
git clone https://github.com/mdmuzakkir2717-tech/dayflow.git
cd dayflow
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the application:

```powershell
python main.py
```

## Data Storage and Privacy

DayFlow stores its application database locally on the computer.

The database is located at:

```text
%LOCALAPPDATA%\DayFlow\dayflow.db
```

Application data is kept outside the installation directory so that uninstalling and reinstalling the application does not normally remove existing tasks, collections, or settings.

## Built With

- [Python](https://www.python.org/)
- [PySide6](https://doc.qt.io/qtforpython-6/)
- SQLite
- QtAwesome
- PyInstaller
- Inno Setup

## Project Status

DayFlow is under active development. Features and the interface may evolve with future releases.

## License

See the repository's license information for usage and distribution terms. A license will be added before public distribution.", 'See the [LICENSE](LICENSE) file for usage and distribution terms.

---

**DayFlow — Make your day flow.**