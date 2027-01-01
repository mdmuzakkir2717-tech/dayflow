
from database.db import get_connection


class ProgressRepository:
    """
    Handles item progress updates and progress history.
    """

    def update_progress(
        self,
        item_id,
        new_progress,
        description=""
    ):
        if not isinstance(new_progress, int) or not 0 <= new_progress <= 100:
            raise ValueError("Progress must be an integer between 0 and 100.")

        connection = get_connection()

        try:
            item = connection.execute(
                """
                SELECT progress
                FROM section_items
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (item_id,)
            ).fetchone()

            if item is None:
                raise ValueError("Item does not exist or is archived.")

            old_progress = item["progress"] or 0

            connection.execute(
                """
                UPDATE section_items
                SET progress = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_progress, item_id)
            )

            connection.execute(
                """
                INSERT INTO progress_history (
                    item_id,
                    old_progress,
                    new_progress,
                    update_description
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    item_id,
                    old_progress,
                    new_progress,
                    description
                )
            )

            connection.commit()
            return True

        finally:
            connection.close()

    def get_progress_history(self, item_id):
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                SELECT *
                FROM progress_history
                WHERE item_id = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (item_id,)
            )

            return [dict(row) for row in cursor.fetchall()]

        finally:
            connection.close()
