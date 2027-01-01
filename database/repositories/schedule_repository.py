
import json

from database.db import get_connection


class ScheduleRepository:
    """
    Handles all timetable database operations.

    days_of_week is stored as a JSON list.
    Example: [0, 2, 4] means Monday, Wednesday, Friday.
    """

    # --------------------------------------------------
    # ADD ACTIVITY
    # --------------------------------------------------

    def add_activity(
        self,
        activity_name,
        start_time,
        end_time,
        days_of_week,
        description=""
    ):
        activity_name = activity_name.strip()

        if not activity_name:
            raise ValueError("Activity name cannot be empty.")

        if not start_time or not end_time or start_time >= end_time:
            raise ValueError("Invalid activity time range.")

        if not days_of_week:
            raise ValueError("Select at least one weekday.")

        if any(day not in range(7) for day in days_of_week):
            raise ValueError("Weekdays must be between 0 and 6.")

        days_json = json.dumps(sorted(set(days_of_week)))

        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                INSERT INTO timetable (
                    activity_name,
                    start_time,
                    end_time,
                    days_of_week,
                    description
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    activity_name,
                    start_time,
                    end_time,
                    days_json,
                    description
                )
            )

            connection.commit()
            return cursor.lastrowid

        finally:
            connection.close()

    # --------------------------------------------------
    # GET ACTIVITIES
    # --------------------------------------------------

    def get_all_activities(self):
        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                SELECT *
                FROM timetable
                WHERE archived_at IS NULL
                ORDER BY start_time
                """
            )

            return [dict(row) for row in cursor.fetchall()]

        finally:
            connection.close()

    def get_activities_for_day(self, day_of_week):
        if day_of_week not in range(7):
            raise ValueError("Weekday must be between 0 and 6.")

        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                SELECT *
                FROM timetable
                WHERE archived_at IS NULL
                ORDER BY start_time
                """
            )

            activities = []

            for row in cursor.fetchall():
                activity = dict(row)
                days = json.loads(activity["days_of_week"] or "[]")

                if day_of_week in days:
                    activities.append(activity)

            return activities

        finally:
            connection.close()

    def get_activity_by_id(self, activity_id):
        connection = get_connection()

        try:
            row = connection.execute(
                """
                SELECT *
                FROM timetable
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (activity_id,)
            ).fetchone()

            return dict(row) if row else None

        finally:
            connection.close()

    # --------------------------------------------------
    # UPDATE ACTIVITY
    # --------------------------------------------------

    def update_activity(self, activity_id, **updates):
        allowed_fields = {
            "activity_name",
            "start_time",
            "end_time",
            "days_of_week",
            "description"
        }

        updates = {
            key: value
            for key, value in updates.items()
            if key in allowed_fields
        }

        if not updates:
            return False

        connection = get_connection()

        try:
            current = connection.execute(
                """
                SELECT *
                FROM timetable
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (activity_id,)
            ).fetchone()

            if current is None:
                return False

            current = dict(current)
            updated = {**current, **updates}

            if not updated["activity_name"].strip():
                raise ValueError("Activity name cannot be empty.")

            if (
                not updated["start_time"]
                or not updated["end_time"]
                or updated["start_time"] >= updated["end_time"]
            ):
                raise ValueError("Invalid activity time range.")

            if "days_of_week" in updates:
                days = updates["days_of_week"]

                if not days or any(day not in range(7) for day in days):
                    raise ValueError("Invalid weekdays.")

                updates["days_of_week"] = json.dumps(sorted(set(days)))

            assignments = ", ".join(
                f"{field} = ?" for field in updates
            )

            values = list(updates.values())
            values.append(activity_id)

            connection.execute(
                f"""
                UPDATE timetable
                SET {assignments},
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                values
            )

            connection.commit()
            return True

        finally:
            connection.close()

    # --------------------------------------------------
    # DELETE ACTIVITY
    # --------------------------------------------------

    def delete_activity(self, activity_id):
        """
        Archive an activity instead of permanently deleting it.
        """

        connection = get_connection()

        try:
            cursor = connection.execute(
                """
                UPDATE timetable
                SET archived_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND archived_at IS NULL
                """,
                (activity_id,)
            )

            connection.commit()
            return cursor.rowcount > 0

        finally:
            connection.close()
