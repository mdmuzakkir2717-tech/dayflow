import json
from datetime import date, timedelta

from database.db import get_connection


class HistoryRepository:
    """Retrieves historical task and progress records, including daily repeats."""

    def _ensure_recurrence_tables(self, connection):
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
            """
        )

    def get_all_task_history(self, limit=100):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            rows = connection.execute(
                """
                SELECT
                    th.id,
                    th.task_id,
                    COALESCE(
                        NULLIF(th.task_title, ''),
                        t.title,
                        'Unknown task'
                    ) AS task_title,
                    th.event_type,
                    th.event_details,
                    th.event_at
                FROM task_history th
                LEFT JOIN tasks t ON th.task_id = t.id
                
                ORDER BY th.event_at DESC, th.id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def get_task_history_for_date(self, selected_date):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            rows = connection.execute(
                """
                SELECT
                    th.id,
                    th.task_id,
                    COALESCE(
                        NULLIF(th.task_title, ''),
                        t.title,
                        'Unknown task'
                    ) AS task_title,
                    th.event_type,
                    th.event_details,
                    th.event_at
                FROM task_history th
                LEFT JOIN tasks t ON th.task_id = t.id
                WHERE DATE(th.event_at) = DATE(?)
                ORDER BY th.event_at DESC, th.id DESC
                """,
                (selected_date,)
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def _get_task_states_as_of(self, selected_date):
        selected_date = str(selected_date)[:10]
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)

            rows = connection.execute(
                """
                SELECT t.*,
                       r.repeat_type,
                       r.start_date AS repeat_start_date,
                       r.end_date AS repeat_end_date
                FROM tasks t
                LEFT JOIN task_recurrence r ON r.task_id = t.id
                WHERE DATE(t.created_at) <= DATE(?)
                ORDER BY t.created_at ASC
                """,
                (selected_date,)
            ).fetchall()

            results = []
            status_mapping = {
                "created": "pending",
                "completed": "completed",
                "completion_undone": "pending",
                "archived": "archived"
            }

            for row in rows:
                task = dict(row)
                events = connection.execute(
                    """
                    SELECT * FROM task_history
                    WHERE task_id = ? AND DATE(event_at) <= DATE(?)
                    ORDER BY event_at ASC, id ASC
                    """,
                    (task["id"], selected_date)
                ).fetchall()

                historical_date = task["scheduled_date"]
                historical_status = "pending"

                for event_row in events:
                    event = dict(event_row)
                    details_raw = event.get("event_details") or ""
                    try:
                        details = json.loads(details_raw)
                    except (json.JSONDecodeError, TypeError):
                        details = {}

                    if not isinstance(details, dict):
                        details = {}

                    if event["event_type"] == "created":
                        if "scheduled_date" in details:
                            historical_date = details["scheduled_date"]
                    elif event["event_type"] == "rescheduled":
                        if "new_scheduled_date" in details:
                            historical_date = details["new_scheduled_date"]

                    if event["event_type"] in status_mapping:
                        historical_status = status_mapping[event["event_type"]]

                recurrence = connection.execute(
                    """
                    SELECT repeat_type, start_date, end_date
                    FROM task_recurrence
                    WHERE task_id = ?
                    """,
                    (task["id"],)
                ).fetchone()

                # A row with repeat_type='none' and an end_date represents a
                # recurrence that was later switched off. Its past occurrences
                # must remain visible in history.
                occurrence = connection.execute(
                    """
                    SELECT status, completed_at
                    FROM task_occurrences
                    WHERE task_id = ? AND occurrence_date = ?
                    """,
                    (task["id"], selected_date)
                ).fetchone()

                is_recurring_on_date = (
                    recurrence is not None
                    and recurrence["start_date"] <= selected_date
                    and (
                        recurrence["end_date"] is None
                        or recurrence["end_date"] >= selected_date
                    )
                )

                # An occurrence row also proves that this task existed as a
                # recurring task on that date, even if its repeat settings were
                # edited later. Keep those past records visible.
                if is_recurring_on_date or occurrence is not None:
                    task["historical_scheduled_date"] = selected_date
                    task["scheduled_date"] = selected_date
                    task["historical_status"] = (
                        "archived" if historical_status == "archived"
                        else (occurrence["status"] if occurrence else "pending")
                    )
                    task["repeat_type"] = "daily"
                    results.append(task)
                    continue

                # Non-recurring task (or a recurring task outside its active range).
                if historical_date is None:
                    continue

                # If the task was recurring previously, do not treat its original
                # scheduled_date as an additional one-off task.
                if recurrence is not None:
                    continue

                task["historical_scheduled_date"] = historical_date
                task["scheduled_date"] = historical_date
                task["historical_status"] = historical_status
                task["repeat_type"] = "none"
                results.append(task)

            return results
        finally:
            connection.close()

    def get_tasks_for_date(self, selected_date):
        selected_date = str(selected_date)[:10]
        tasks = self._get_task_states_as_of(selected_date)
        return [
            task for task in tasks
            if str(task["historical_scheduled_date"])[:10] == selected_date
        ]

    def get_activity_for_date(self, selected_date):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            task_events = connection.execute(
                """
                SELECT
                    th.id,
                    th.task_id,
                    COALESCE(
                        NULLIF(th.task_title, ''),
                        t.title,
                        'Unknown task'
                    ) AS task_title,
                    th.event_type,
                    th.event_details,
                    th.event_at
                FROM task_history th
                LEFT JOIN tasks t ON th.task_id = t.id
                
                WHERE DATE(th.event_at) = DATE(?)
                ORDER BY th.event_at DESC, th.id DESC
                """,
                (selected_date,)
            ).fetchall()

            progress_events = connection.execute(
                """
                SELECT ph.*, si.title AS item_title, s.name AS section_name
                FROM progress_history ph
                LEFT JOIN section_items si ON ph.item_id = si.id
                LEFT JOIN sections s ON si.section_id = s.id
                WHERE DATE(ph.updated_at) = DATE(?)
                ORDER BY ph.updated_at DESC, ph.id DESC
                """,
                (selected_date,)
            ).fetchall()

            return {
                "tasks": [dict(row) for row in task_events],
                "progress": [dict(row) for row in progress_events]
            }
        finally:
            connection.close()

    def get_all_progress_history(self, limit=100):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT ph.*, si.title AS item_title, s.name AS section_name
                FROM progress_history ph
                LEFT JOIN section_items si ON ph.item_id = si.id
                LEFT JOIN sections s ON si.section_id = s.id
                ORDER BY ph.updated_at DESC, ph.id DESC
                LIMIT ?
                """,
                (limit,)
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def get_summary(self, start_date, end_date):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)

            tasks_created = connection.execute(
                """
                SELECT COUNT(*) FROM tasks
                WHERE DATE(created_at) BETWEEN DATE(?) AND DATE(?)
                """,
                (start_date, end_date)
            ).fetchone()[0]

            one_off_completed = connection.execute(
                """
                SELECT COUNT(DISTINCT th.task_id)
                FROM task_history th
                WHERE th.event_type = 'completed'
                  AND DATE(th.event_at) BETWEEN DATE(?) AND DATE(?)
                  AND NOT EXISTS (
                      SELECT 1 FROM task_recurrence r
                      WHERE r.task_id = th.task_id
                  )
                """,
                (start_date, end_date)
            ).fetchone()[0]

            recurring_completed = connection.execute(
                """
                SELECT COUNT(*)
                FROM task_occurrences
                WHERE status = 'completed'
                  AND DATE(occurrence_date)
                      BETWEEN DATE(?) AND DATE(?)
                """,
                (start_date, end_date)
            ).fetchone()[0]

            progress_updates = connection.execute(
                """
                SELECT COUNT(*) FROM progress_history
                WHERE DATE(updated_at) BETWEEN DATE(?) AND DATE(?)
                """,
                (start_date, end_date)
            ).fetchone()[0]

            recurrence_rows = connection.execute(
                """
                SELECT task_id, start_date, end_date
                FROM task_recurrence
                WHERE DATE(start_date) <= DATE(?)
                  AND (end_date IS NULL OR DATE(end_date) >= DATE(?))
                """,
                (end_date, start_date)
            ).fetchall()

            recurring_total = 0
            recurring_done = connection.execute(
                """
                SELECT COUNT(*) FROM task_occurrences
                WHERE status = 'completed'
                  AND DATE(occurrence_date)
                      BETWEEN DATE(?) AND DATE(?)
                """,
                (start_date, end_date)
            ).fetchone()[0]

            for row in recurrence_rows:
                first = max(date.fromisoformat(start_date), date.fromisoformat(row["start_date"]))
                last = min(
                    date.fromisoformat(end_date),
                    date.fromisoformat(row["end_date"]) if row["end_date"] else date.fromisoformat(end_date)
                )
                if first <= last:
                    recurring_total += (last - first).days + 1

            recurring_total = max(recurring_total, recurring_done)

            nonrecurring = self._get_nonrecurring_summary_tasks(
                connection, start_date, end_date
            )
            one_off_completed_states = sum(
                1 for task in nonrecurring
                if task["historical_status"] == "completed"
            )
            one_off_pending_states = sum(
                1 for task in nonrecurring
                if task["historical_status"] == "pending"
            )
            one_off_archived_states = sum(
                1 for task in nonrecurring
                if task["historical_status"] == "archived"
            )

            completed = recurring_done + one_off_completed_states
            unfinished = recurring_total - recurring_done + one_off_pending_states
            archived = one_off_archived_states
            active_total = completed + unfinished
            completion_rate = round(completed / active_total * 100) if active_total else 0

            return {
                "tasks_created": tasks_created,
                "tasks_completed": one_off_completed + recurring_completed,
                "unfinished": unfinished,
                "archived": archived,
                "progress_updates": progress_updates,
                "completion_rate": completion_rate
            }
        finally:
            connection.close()

    def _get_nonrecurring_summary_tasks(self, connection, start_date, end_date):
        # Reconstruct one-off tasks at the end of the requested range.
        # Recurring occurrences are counted separately above.
        end_tasks = self._get_task_states_as_of(end_date)
        return [
            task for task in end_tasks
            if task.get("repeat_type") == "none"
            and task.get("historical_scheduled_date")
            and start_date <= str(task["historical_scheduled_date"])[:10] <= end_date
        ]

    def get_completion_dates(self, start_date, end_date):
        connection = get_connection()
        try:
            self._ensure_recurrence_tables(connection)
            one_off = connection.execute(
                """
                SELECT DATE(th.event_at) AS activity_date
                FROM task_history th
                WHERE th.event_type = 'completed'
                  AND DATE(th.event_at) BETWEEN DATE(?) AND DATE(?)
                  AND NOT EXISTS (
                      SELECT 1 FROM task_recurrence r
                      WHERE r.task_id = th.task_id
                  )
                ORDER BY th.event_at ASC
                """,
                (start_date, end_date)
            ).fetchall()

            recurring = connection.execute(
                """
                SELECT occurrence_date AS activity_date
                FROM task_occurrences
                WHERE status = 'completed'
                  AND DATE(occurrence_date) BETWEEN DATE(?) AND DATE(?)
                ORDER BY occurrence_date ASC
                """,
                (start_date, end_date)
            ).fetchall()

            dates = [row["activity_date"] for row in one_off]
            dates.extend(row["activity_date"] for row in recurring)
            return sorted(dates)
        finally:
            connection.close()

    def get_progress_dates(self, start_date, end_date):
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT DATE(updated_at) AS activity_date
                FROM progress_history
                WHERE DATE(updated_at) BETWEEN DATE(?) AND DATE(?)
                ORDER BY updated_at ASC
                """,
                (start_date, end_date)
            ).fetchall()
            return [row["activity_date"] for row in rows]
        finally:
            connection.close()
