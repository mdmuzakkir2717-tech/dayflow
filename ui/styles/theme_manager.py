
from pathlib import Path


THEMES = {
    "Midnight Gold": {},
    "Dark": {
        "#171A22": "#11151C",
        "#20242E": "#1A2029",
        "#202630": "#1B222C",
        "#292F3A": "#242C37",
        "#303541": "#303A47",
        "#303642": "#303A47",
        "#323946": "#394453",
        "#3B4351": "#414D5C",
        "#414A59": "#465363",
        "#454E5D": "#465363",
        "#353C49": "#414D5C",
        "#252B34": "#202832",
        "#272D37": "#202832",
        "#A7ADBA": "#B0BAC8",
        "#8993A3": "#8491A2",
        "#E8EAF0": "#EDF1F7",
        "#F1F2F5": "#F3F5F8",
        "#DCE1EC": "#DCE4EF",
    },
    "Light": {
        "#171A22": "#F4F6FA",
        "#20242E": "#FFFFFF",
        "#202630": "#FFFFFF",
        "#292F3A": "#FFFFFF",
        "#303541": "#EEF1F6",
        "#303642": "#E9EDF3",
        "#323946": "#F6F8FB",
        "#3B4351": "#DCE2EA",
        "#414A59": "#CBD3DF",
        "#454E5D": "#CBD3DF",
        "#353C49": "#DCE2EA",
        "#252B34": "#F4F6FA",
        "#272D37": "#DCE2EA",
        "#A7ADBA": "#647084",
        "#8993A3": "#748096",
        "#E8EAF0": "#202938",
        "#F1F2F5": "#202938",
        "#DCE1EC": "#344054",
        "#243A32": "#E5F5EC",
        "#47775D": "#A6D6B8",
        "#85D9AC": "#228B5A",
        "#293C34": "#E5F5EC",
        "#657286": "#8B96A8",
        "#687282": "#8792A3",
    },
}


ACCENTS = {
    "Gold": {
        "main": "#F5C95D",
        "hover": "#FFD978",
        "pale": "#F5D98A",
        "surface": "#403824",
        "selection": "#49412D",
        "border": "#8B7544",
    },
    "Blue": {
        "main": "#6BA8FF",
        "hover": "#91BEFF",
        "pale": "#A8CBFF",
        "surface": "#263B55",
        "selection": "#304966",
        "border": "#527EAD",
    },
    "Purple": {
        "main": "#B69AFF",
        "hover": "#CBB7FF",
        "pale": "#D5C5FF",
        "surface": "#3A3153",
        "selection": "#493D68",
        "border": "#806BAA",
    },
    "Green": {
        "main": "#72D6A0",
        "hover": "#98E6B9",
        "pale": "#A9EBC5",
        "surface": "#294638",
        "selection": "#355B47",
        "border": "#56896C",
    },
}


def load_stylesheet(theme="Midnight Gold", accent="Gold"):
    stylesheet_path = Path(__file__).with_name("dark_theme.qss")

    with open(stylesheet_path, "r", encoding="utf-8") as file:
        stylesheet = file.read()

    # Replace accent colours with temporary placeholders first.
    placeholders = {
        "#F5C95D": "@ACCENT_MAIN@",
        "#FFD978": "@ACCENT_HOVER@",
        "#F5D98A": "@ACCENT_PALE@",
        "#403824": "@ACCENT_SURFACE@",
        "#49412D": "@ACCENT_SELECTION@",
        "#8B7544": "@ACCENT_BORDER@",
    }

    for old, new in placeholders.items():
        stylesheet = stylesheet.replace(old, new)

    # Apply the selected background and text palette.
    theme_colors = THEMES.get(theme, THEMES["Midnight Gold"])

    for old, new in theme_colors.items():
        stylesheet = stylesheet.replace(old, new)

    # Apply the selected accent.
    accent_colors = ACCENTS.get(accent, ACCENTS["Gold"])

    replacements = {
        "@ACCENT_MAIN@": accent_colors["main"],
        "@ACCENT_HOVER@": accent_colors["hover"],
        "@ACCENT_PALE@": accent_colors["pale"],
        "@ACCENT_SURFACE@": accent_colors["surface"],
        "@ACCENT_SELECTION@": accent_colors["selection"],
        "@ACCENT_BORDER@": accent_colors["border"],
    }

    for old, new in replacements.items():
        stylesheet = stylesheet.replace(old, new)

    # Settings card styling.
    stylesheet += """

    QFrame#settings_card {
        background-color: #292F3A;
        border: 1px solid #3B4351;
        border-radius: 13px;
    }

    QLabel#settings_description {
        color: #A7ADBA;
        font-size: 13px;
    }
    """

    if theme == "Light":
        stylesheet += """

        QFrame#settings_card {
            background-color: #FFFFFF;
            border: 1px solid #DCE2EA;
        }

        QLabel#settings_description {
            color: #647084;
        }
        """

    elif theme == "Dark":
        stylesheet += """

        QFrame#settings_card {
            background-color: #242C37;
            border: 1px solid #414D5C;
        }

        QLabel#settings_description {
            color: #B0BAC8;
        }
        """

    return stylesheet
