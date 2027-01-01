
from database.db import get_connection


class SectionRepository:
    """
    Handles dynamic sections and the items inside them.
    """

    # --------------------------------------------------
    # SECTIONS
    # --------------------------------------------------

    def add_section(self, name):
        name = name.strip()

        if not name:
            raise ValueError("Section name cannot be empty.")

        icon_letter = name[0].upper()

        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                INSERT INTO sections (name, icon_letter)
                VALUES (?, ?)
                """,
                (name, icon_letter)
            )

            connection.commit()
            return cursor.lastrowid

        finally:
            connection.close()

    def get_all_sections(self):
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                SELECT *
                FROM sections
                WHERE archived_at IS NULL
                ORDER BY position, id
                """
            )

            return [dict(row) for row in cursor.fetchall()]

        finally:
            connection.close()

    def get_section_by_id(self, section_id):
        connection = get_connection()

        try:
            row = connection.execute(
                """
                SELECT *
                FROM sections
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (section_id,)
            ).fetchone()

            return dict(row) if row else None

        finally:
            connection.close()

    def update_section(self, section_id, name=None, position=None):
        updates = {}

        if name is not None:
            name = name.strip()

            if not name:
                raise ValueError("Section name cannot be empty.")

            updates["name"] = name
            updates["icon_letter"] = name[0].upper()

        if position is not None:
            updates["position"] = position

        if not updates:
            return False

        connection = get_connection()

        try:
            assignments = ", ".join(
                f"{field} = ?" for field in updates
            )

            values = list(updates.values())
            values.append(section_id)

            cursor = connection.execute(
                f"""
                UPDATE sections
                SET {assignments}
                WHERE id = ?
                AND archived_at IS NULL
                """,
                values
            )

            connection.commit()
            return cursor.rowcount > 0

        finally:
            connection.close()

    def archive_section(self, section_id):
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                UPDATE sections
                SET archived_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (section_id,)
            )

            connection.commit()
            return cursor.rowcount > 0

        finally:
            connection.close()

    def delete_section(self, section_id):
        """
        Permanently deletes a section, its items,
        and all associated progress history.
        """

        connection = get_connection()

        try:
            connection.execute("BEGIN")

            section = connection.execute(
                """
                SELECT id
                FROM sections
                WHERE id = ?
                """,
                (section_id,)
            ).fetchone()

            if section is None:
                connection.rollback()
                return False

            connection.execute(
                """
                DELETE FROM progress_history
                WHERE item_id IN (
                    SELECT id
                    FROM section_items
                    WHERE section_id = ?
                )
                """,
                (section_id,)
            )

            connection.execute(
                """
                DELETE FROM section_items
                WHERE section_id = ?
                """,
                (section_id,)
            )

            cursor = connection.execute(
                """
                DELETE FROM sections
                WHERE id = ?
                """,
                (section_id,)
            )

            connection.commit()
            return cursor.rowcount > 0

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    # --------------------------------------------------
    # SECTION ITEMS
    # --------------------------------------------------

    def add_item(
        self,
        section_id,
        title,
        description=""
    ):
        title = title.strip()

        if not title:
            raise ValueError("Item title cannot be empty.")

        connection = get_connection()

        try:
            section = connection.execute(
                """
                SELECT id
                FROM sections
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (section_id,)
            ).fetchone()

            if section is None:
                raise ValueError("Section does not exist.")

            cursor = connection.execute(
                """
                INSERT INTO section_items (
                    section_id,
                    title,
                    description
                )
                VALUES (?, ?, ?)
                """,
                (section_id, title, description)
            )

            connection.commit()
            return cursor.lastrowid

        finally:
            connection.close()

    def get_items(self, section_id):
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                SELECT *
                FROM section_items
                WHERE section_id = ?
                AND archived_at IS NULL
                ORDER BY position, id
                """,
                (section_id,)
            )

            return [dict(row) for row in cursor.fetchall()]

        finally:
            connection.close()

    def get_item_by_id(self, item_id):
        connection = get_connection()

        try:
            row = connection.execute(
                """
                SELECT *
                FROM section_items
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (item_id,)
            ).fetchone()

            return dict(row) if row else None

        finally:
            connection.close()

    def update_item(self, item_id, **updates):
        allowed_fields = {
            "title",
            "description",
            "position"
        }

        updates = {
            key: value
            for key, value in updates.items()
            if key in allowed_fields
        }

        if not updates:
            return False

        if "title" in updates:
            updates["title"] = updates["title"].strip()

            if not updates["title"]:
                raise ValueError("Item title cannot be empty.")

        connection = get_connection()

        try:
            assignments = ", ".join(
                f"{field} = ?" for field in updates
            )

            values = list(updates.values())
            values.append(item_id)

            cursor = connection.execute(
                f"""
                UPDATE section_items
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND archived_at IS NULL
                """,
                values
            )

            connection.commit()
            return cursor.rowcount > 0

        finally:
            connection.close()

    def archive_item(self, item_id):
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                UPDATE section_items
                SET archived_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (item_id,)
            )

            connection.commit()
            return cursor.rowcount > 0

        finally:
            connection.close()

    def delete_item(self, item_id):
        """
        Permanently deletes an item and its progress history.
        """

        connection = get_connection()

        try:
            connection.execute("BEGIN")

            item = connection.execute(
                """
                SELECT id
                FROM section_items
                WHERE id = ?
                """,
                (item_id,)
            ).fetchone()

            if item is None:
                connection.rollback()
                return False

            connection.execute(
                """
                DELETE FROM progress_history
                WHERE item_id = ?
                """,
                (item_id,)
            )

            cursor = connection.execute(
                """
                DELETE FROM section_items
                WHERE id = ?
                """,
                (item_id,)
            )

            connection.commit()
            return cursor.rowcount > 0

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()
