from database.db import get_connection


class SettingsRepository:

    def get_setting(self, key, default=None):
        connection = get_connection()

        try:
            row = connection.execute(
                """
                SELECT setting_value
                FROM settings
                WHERE setting_key = ?
                """,
                (key,)
            ).fetchone()

            return row["setting_value"] if row else default

        finally:
            connection.close()

    def set_setting(self, key, value):
        connection = get_connection()

        try:
            connection.execute(
                """
                INSERT INTO settings (setting_key, setting_value)
                VALUES (?, ?)
                ON CONFLICT(setting_key)
                DO UPDATE SET setting_value = excluded.setting_value
                """,
                (key, str(value))
            )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()