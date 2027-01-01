
from database.repositories.task_repository import TaskRepository
from database.repositories.history_repository import HistoryRepository


tasks = TaskRepository()
history = HistoryRepository()

# Create a temporary task.
task_id = tasks.add_task(
    title="Rescheduling Test",
    scheduled_date="2026-12-26"
)

print("Created task:", task_id)

# Move it to December 27.
tasks.update_task(
    task_id,
    scheduled_date="2026-12-27"
)

print("\nDecember 26:")
for task in history.get_tasks_for_date("2026-12-26"):
    if task["id"] == task_id:
        print(task["title"], task["historical_scheduled_date"])

print("\nDecember 27:")
for task in history.get_tasks_for_date("2026-12-27"):
    if task["id"] == task_id:
        print(task["title"], task["historical_scheduled_date"])

print("\nRecorded events:")
for event in tasks.get_task_history(task_id):
    print(event["event_type"], event["event_details"])
