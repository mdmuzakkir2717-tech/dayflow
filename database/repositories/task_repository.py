import json
from datetime import date

from database.db import get_connection


class TaskRepository:
    """Handles task data and date-specific recurring task completions."""

    def _ensure_recurrence_tables(self, connection):
        # Safe for existing databases: creates only new tables and indexes.
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS task_recurrence (
                task_id INTEGER PRIMARY KEY,
                repeat_type TEXT NOT NULL DEFAULT 'daily'
                    CHECK (repeat_type IN ('daily', 'none')),
                start_date TEXT NOT NULL,
                end_date TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            );

            CREATE TABLE IF NOT EXISTS task_occurrences (
                task_id INTEGER NOT NULL,
                occurrence_date TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'completed')),
                completed_at TEXT,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (task_id, occurrence_date),
                FOREIGN KEY (task_id) REFERENCES tasks(id)
            );

            CREATE INDEX IF NOT EXISTS idx_task_occurrences_date
                ON task_occurrences(occurrence_date);

            CREATE INDEX IF NOT EXISTS idx_task_recurrence_dates
                ON task_recurrence(start_date, end_date);
            """
        )

    @staticmethod
    def _normalise_date(value=None):
        if value is None:
            return date.today().isoformat()
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)[:10]

    def add_task(
        self,
        title,
        description="",
        allotted_minutes=None,
        category=None,
        scheduled_date=None,
        priority="normal",
        repeat_type="none"
    ):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)

            cursor = connection.execute(
                """
                INSERT INTO tasks (
                    title, description, allotted_minutes, category,
                    scheduled_date, priority
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    title, description, allotted_minutes, category,
                    scheduled_date, priority
                )
            )
            task_id = cursor.lastrowid

            if repeat_type == "daily":
                connection.execute(
                    """
                    INSERT INTO task_recurrence
                        (task_id, repeat_type, start_date)
                    VALUES (?, 'daily', ?)
                    """,
                    (task_id, scheduled_date or date.today().isoformat())
                )

            connection.execute(
                """
                INSERT INTO task_history (task_id, event_type, event_details)
                VALUES (?, 'created', ?)
                """,
                (
                    task_id,
                    json.dumps({
                        "scheduled_date": scheduled_date,
                        "status": "pending",
                        "repeat_type": repeat_type
                    })
                )
            )
            connection.commit()
            return task_id
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def get_all_tasks(self):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            rows = connection.execute(
                """
                SELECT t.*,
                       COALESCE(r.repeat_type, 'none') AS repeat_type,
                       r.start_date AS repeat_start_date,
                       r.end_date AS repeat_end_date
                FROM tasks t
                LEFT JOIN task_recurrence r ON r.task_id = t.id
                WHERE t.status != 'archived'
                ORDER BY
                    CASE t.priority
                        WHEN 'high' THEN 1
                        WHEN 'normal' THEN 2
                        WHEN 'low' THEN 3
                    END,
                    t.created_at DESC
                """
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def get_tasks_for_date(self, selected_date):
        selected_date = self._normalise_date(selected_date)
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            rows = connection.execute(
                """
                SELECT
                    t.id, t.title, t.description, t.allotted_minutes,
                    t.priority, t.category, t.scheduled_date,
                    CASE
                        WHEN r.task_id IS NOT NULL
                            THEN COALESCE(o.status, 'pending')
                        ELSE t.status
                    END AS status,
                    t.created_at, t.updated_at, t.completed_at,
                    COALESCE(r.repeat_type, 'none') AS repeat_type,
                    r.start_date AS repeat_start_date,
                    o.completed_at AS occurrence_completed_at
                FROM tasks t
                LEFT JOIN task_recurrence r
                    ON r.task_id = t.id
                    AND r.repeat_type = 'daily'
                    AND DATE(r.start_date) <= DATE(?)
                    AND (r.end_date IS NULL OR DATE(r.end_date) >= DATE(?))
                LEFT JOIN task_occurrences o
                    ON o.task_id = t.id
                    AND o.occurrence_date = ?
                WHERE t.status != 'archived'
                  AND (
                    (r.task_id IS NOT NULL)
                    OR (
                        NOT EXISTS (
                            SELECT 1 FROM task_recurrence rx
                            WHERE rx.task_id = t.id
                              AND rx.repeat_type = 'daily'
                              AND DATE(rx.start_date) <= DATE(?)
                              AND (rx.end_date IS NULL OR DATE(rx.end_date) >= DATE(?))
                        )
                        AND t.scheduled_date = ?
                    )
                  )
                ORDER BY
                    CASE t.priority
                        WHEN 'high' THEN 1
                        WHEN 'normal' THEN 2
                        WHEN 'low' THEN 3
                    END,
                    t.created_at DESC
                """,
                (
                    selected_date, selected_date, selected_date,
                    selected_date, selected_date, selected_date
                )
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def get_task_by_id(self, task_id):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            row = connection.execute(
                """
                SELECT t.*,
                       COALESCE(r.repeat_type, 'none') AS repeat_type,
                       r.start_date AS repeat_start_date,
                       r.end_date AS repeat_end_date
                FROM tasks t
                LEFT JOIN task_recurrence r ON r.task_id = t.id
                WHERE t.id = ?
                """,
                (task_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            connection.close()

    def update_task(self, task_id, **updates):
        allowed_fields = {
            "title", "description", "allotted_minutes",
            "category", "scheduled_date", "priority"
        }
        repeat_type = updates.pop("repeat_type", None)
        updates = {k: v for k, v in updates.items() if k in allowed_fields}

        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            task = connection.execute(
                """
                SELECT * FROM tasks
                WHERE id = ? AND status != 'archived'
                """,
                (task_id,)
            ).fetchone()
            if task is None:
                return False

            old_date = task["scheduled_date"]
            new_date = updates.get("scheduled_date", old_date)

            if updates:
                assignments = ", ".join(f"{field} = ?" for field in updates)
                connection.execute(
                    f"""
                    UPDATE tasks
                    SET {assignments}, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (*updates.values(), task_id)
                )
                connection.execute(
                    """
                    INSERT INTO task_history (task_id, event_type, event_details)
                    VALUES (?, 'updated', ?)
                    """,
                    (task_id, json.dumps({"updated_fields": list(updates.keys())}))
                )

            if "scheduled_date" in updates and new_date != old_date:
                connection.execute(
                    """
                    INSERT INTO task_history (task_id, event_type, event_details)
                    VALUES (?, 'rescheduled', ?)
                    """,
                    (task_id, json.dumps({
                        "old_scheduled_date": old_date,
                        "new_scheduled_date": new_date
                    }))
                )

            if repeat_type is not None:
                existing = connection.execute(
                    "SELECT * FROM task_recurrence WHERE task_id = ?",
                    (task_id,)
                ).fetchone()

                if repeat_type == "daily":
                    start_date = new_date or date.today().isoformat()
                    connection.execute(
                        """
                        INSERT INTO task_recurrence
                            (task_id, repeat_type, start_date, end_date)
                        VALUES (?, 'daily', ?, NULL)
                        ON CONFLICT(task_id) DO UPDATE SET
                            repeat_type = 'daily',
                            start_date = excluded.start_date,
                            end_date = NULL
                        """,
                        (task_id, start_date)
                    )
                elif existing and existing["repeat_type"] == "daily":
                    today = date.today().isoformat()
                    today_occurrence = connection.execute(
                        """
                        SELECT status, completed_at
                        FROM task_occurrences
                        WHERE task_id = ? AND occurrence_date = ?
                        """,
                        (task_id, today)
                    ).fetchone()

                    # Once recurrence is switched off, today's remaining task
                    # becomes a normal one-off task without losing today's state.
                    if today_occurrence and today_occurrence["status"] == "completed":
                        connection.execute(
                            """
                            UPDATE tasks
                            SET status = 'completed', completed_at = ?,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE id = ?
                            """,
                            (today_occurrence["completed_at"], task_id)
                        )
                    else:
                        connection.execute(
                            """
                            UPDATE tasks
                            SET status = 'pending', completed_at = NULL,
                                updated_at = CURRENT_TIMESTAMP
                            WHERE id = ?
                            """,
                            (task_id,)
                        )

                    connection.execute(
                        """
                        UPDATE task_recurrence
                        SET repeat_type = 'none', end_date = ?
                        WHERE task_id = ?
                        """,
                        (today, task_id)
                    )

                connection.execute(
                    """
                    INSERT INTO task_history (task_id, event_type, event_details)
                    VALUES (?, 'repeat_changed', ?)
                    """,
                    (task_id, json.dumps({
                        "repeat_type": repeat_type,
                        "start_date": new_date
                    }))
                )

            if not updates and repeat_type is None:
                return False

            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def complete_task(self, task_id, occurrence_date=None):
        occurrence_date = self._normalise_date(occurrence_date)
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            task = connection.execute(
                "SELECT status FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()
            if task is None or task["status"] == "archived":
                return False

            recurrence = connection.execute(
                """
                SELECT repeat_type, start_date, end_date
                FROM task_recurrence WHERE task_id = ?
                """,
                (task_id,)
            ).fetchone()

            is_daily = (
                recurrence is not None
                and recurrence["repeat_type"] == "daily"
                and recurrence["start_date"] <= occurrence_date
                and (
                    recurrence["end_date"] is None
                    or recurrence["end_date"] >= occurrence_date
                )
            )

            if is_daily:
                current = connection.execute(
                    """
                    SELECT status FROM task_occurrences
                    WHERE task_id = ? AND occurrence_date = ?
                    """,
                    (task_id, occurrence_date)
                ).fetchone()
                if current and current["status"] == "completed":
                    return True

                connection.execute(
                    """
                    INSERT INTO task_occurrences
                        (task_id, occurrence_date, status, completed_at)
                    VALUES (?, ?, 'completed', CURRENT_TIMESTAMP)
                    ON CONFLICT(task_id, occurrence_date) DO UPDATE SET
                        status = 'completed',
                        completed_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (task_id, occurrence_date)
                )
                details = json.dumps({"occurrence_date": occurrence_date})
            else:
                if task["status"] == "completed":
                    return True
                connection.execute(
                    """
                    UPDATE tasks
                    SET status = 'completed',
                        completed_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (task_id,)
                )
                details = json.dumps({
                    "occurrence_date": occurrence_date,
                    "status": "completed"
                })

            connection.execute(
                """
                INSERT INTO task_history (task_id, event_type, event_details)
                VALUES (?, 'completed', ?)
                """,
                (task_id, details)
            )
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def undo_completion(self, task_id, occurrence_date=None):
        occurrence_date = self._normalise_date(occurrence_date)
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            task = connection.execute(
                "SELECT status FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()
            if task is None or task["status"] == "archived":
                return False

            recurrence = connection.execute(
                """
                SELECT repeat_type, start_date, end_date
                FROM task_recurrence WHERE task_id = ?
                """,
                (task_id,)
            ).fetchone()

            is_daily = (
                recurrence is not None
                and recurrence["repeat_type"] == "daily"
                and recurrence["start_date"] <= occurrence_date
                and (
                    recurrence["end_date"] is None
                    or recurrence["end_date"] >= occurrence_date
                )
            )

            if is_daily:
                current = connection.execute(
                    """
                    SELECT status FROM task_occurrences
                    WHERE task_id = ? AND occurrence_date = ?
                    """,
                    (task_id, occurrence_date)
                ).fetchone()
                if current is None or current["status"] != "completed":
                    return False

                connection.execute(
                    """
                    UPDATE task_occurrences
                    SET status = 'pending', completed_at = NULL,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE task_id = ? AND occurrence_date = ?
                    """,
                    (task_id, occurrence_date)
                )
                details = json.dumps({"occurrence_date": occurrence_date})
            else:
                if task["status"] != "completed":
                    return False
                connection.execute(
                    """
                    UPDATE tasks
                    SET status = 'pending', completed_at = NULL,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (task_id,)
                )
                details = json.dumps({"occurrence_date": occurrence_date})

            connection.execute(
                """
                INSERT INTO task_history (task_id, event_type, event_details)
                VALUES (?, 'completion_undone', ?)
                """,
                (task_id, details)
            )
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def archive_task(self, task_id):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            task = connection.execute(
                "SELECT status FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()
            if task is None or task["status"] == "archived":
                return False

            connection.execute(
                """
                UPDATE tasks SET status = 'archived',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (task_id,)
            )
            connection.execute(
                """
                UPDATE task_recurrence
                SET repeat_type = 'none', end_date = ?
                WHERE task_id = ?
                """,
                (date.today().isoformat(), task_id)
            )
            connection.execute(
                """
                INSERT INTO task_history (task_id, event_type, event_details)
                VALUES (?, 'archived', ?)
                """,
                (task_id, json.dumps({"previous_status": task["status"]}))
            )
            connection.commit()
            return True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def get_task_history(self, task_id):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            rows = connection.execute(
                """
                SELECT * FROM task_history
                WHERE task_id = ?
                ORDER BY event_at DESC, id DESC
                """,
                (task_id,)
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def delete_task(self, task_id):
        """Permanently delete a task while preserving its complete event history."""
        connection = get_connection()

        try:
            self._ensure_recurrence_tables(connection)

            task = connection.execute(
                "SELECT title FROM tasks WHERE id = ?",
                (task_id,)
            ).fetchone()

            if task is None:
                return False

            title = task["title"]

            # Rebuild task_history without its task foreign key.
            # This allows history to survive permanent task deletion.
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(task_history)"
                ).fetchall()
            }

            if "task_title" not in columns:
                connection.execute("""
                    CREATE TABLE task_history_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_id INTEGER NOT NULL,
                        task_title TEXT NOT NULL DEFAULT '',
                        event_type TEXT NOT NULL,
                        event_details TEXT DEFAULT '',
                        event_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                connection.execute("""
                    INSERT INTO task_history_new
                        (id, task_id, task_title, event_type,
                        event_details, event_at)
                    SELECT
                        th.id, th.task_id, t.title, th.event_type,
                        th.event_details, th.event_at
                    FROM task_history th
                    LEFT JOIN tasks t ON t.id = th.task_id
                """)

                connection.execute("DROP TABLE task_history")
                connection.execute(
                    "ALTER TABLE task_history_new RENAME TO task_history"
                )

                connection.execute("""
                    CREATE INDEX IF NOT EXISTS idx_task_history_task_id
                    ON task_history(task_id)
                """)

            # Preserve the task title on every existing event.
            connection.execute("""
                UPDATE task_history
                SET task_title = ?
                WHERE task_id = ?
            """, (title, task_id))

            # Record the permanent deletion.
            connection.execute("""
                INSERT INTO task_history
                    (task_id, task_title, event_type, event_details)
                VALUES (?, ?, 'deleted', ?)
            """, (
                task_id,
                title,
                json.dumps({"task_title": title})
            ))

            # Remove dependent recurrence data first.
            connection.execute(
                "DELETE FROM task_occurrences WHERE task_id = ?",
                (task_id,)
            )
            connection.execute(
                "DELETE FROM task_recurrence WHERE task_id = ?",
                (task_id,)
            )

            # Remove the task's original foreign-key-dependent record.
            # Its history remains preserved.
            connection.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,)
            )

            connection.commit()
            return True

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()
