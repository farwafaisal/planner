"""The task list and the rules that always hold for it.

Class invariant (checked by TaskStore.check_invariant):
  I1. Titles are unique, ignoring case.
  I2. Every dependency refers to a task in the store.
  I3. The dependency graph has no cycle.
  I4. A completed task has only completed prerequisites.
  I5. There are never more than MAX_TASKS tasks.
Every public method either succeeds and keeps the invariant, or raises
TaskError and leaves the store unchanged.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .ast_nodes import Priority
from .errors import TaskError

MAX_TASKS = 1000


@dataclass
class Task:
    title: str
    priority: Priority = Priority.MEDIUM
    due: Optional[date] = None
    tags: tuple = ()
    project: Optional[str] = None
    done: bool = False
    depends_on: set = field(default_factory=set)  # lower-case titles

    @property
    def key(self) -> str:
        return self.title.casefold()


class TaskStore:
    def __init__(self):
        self._tasks = {}  # key -> Task, in insertion order

    def __len__(self) -> int:
        return len(self._tasks)

    def all(self) -> list:
        return list(self._tasks.values())

    def get(self, title: str) -> Task:
        try:
            return self._tasks[title.casefold()]
        except KeyError:
            raise TaskError(f'there is no task called "{title}"') from None

    def add(self, task: Task) -> None:
        """Pre: the title is unused and there is room. Post: the task is stored."""
        if task.key in self._tasks:
            raise TaskError(f'a task called "{task.title}" already exists')
        if len(self._tasks) >= MAX_TASKS:
            raise TaskError(f"cannot hold more than {MAX_TASKS} tasks")
        if task.done or task.depends_on:
            raise TaskError("a new task must be open and have no dependencies")
        self._tasks[task.key] = task
        self.check_invariant()

    def is_blocked(self, task: Task) -> bool:
        return any(not self._tasks[key].done for key in task.depends_on)

    def complete(self, title: str) -> None:
        """Pre: all prerequisites are done. Post: the task is done."""
        task = self.get(title)
        waiting = sorted(
            self._tasks[key].title for key in task.depends_on if not self._tasks[key].done
        )
        if waiting:
            raise TaskError(f'cannot complete "{task.title}" before: {", ".join(waiting)}')
        task.done = True
        self.check_invariant()

    def reopen(self, title: str) -> None:
        """Pre: no completed task depends on it. Post: the task is open."""
        task = self.get(title)
        finished = [t.title for t in self._dependents(task) if t.done]
        if finished:
            raise TaskError(
                f'cannot reopen "{task.title}": completed tasks depend on it '
                f'({", ".join(finished)})'
            )
        task.done = False
        self.check_invariant()

    def remove(self, title: str) -> None:
        """Pre: nothing depends on the task. Post: the task is gone."""
        task = self.get(title)
        dependents = [t.title for t in self._dependents(task)]
        if dependents:
            raise TaskError(
                f'cannot remove "{task.title}": needed by {", ".join(dependents)}'
            )
        del self._tasks[task.key]
        self.check_invariant()

    def add_dependency(self, title: str, prerequisite: str) -> None:
        """Pre: no cycle would result. Post: title depends on prerequisite."""
        task, needed = self.get(title), self.get(prerequisite)
        if task.key == needed.key or self._reaches(needed, task.key):
            raise TaskError(
                f'"{task.title}" cannot depend on "{needed.title}": this makes a cycle'
            )
        if task.done and not needed.done:
            raise TaskError(
                f'"{task.title}" is already done, but "{needed.title}" is not'
            )
        task.depends_on.add(needed.key)
        self.check_invariant()

    def restore(self, saved: dict, order: list) -> None:
        """Roll back to a snapshot {key: (done, task)} taken before a bulk change."""
        self._tasks = {key: saved[key][1] for key in order}
        for done, task in saved.values():
            task.done = done
        self.check_invariant()

    def _dependents(self, task: Task) -> list:
        return [t for t in self._tasks.values() if task.key in t.depends_on]

    def _reaches(self, start: Task, target_key: str) -> bool:
        """True if target_key is a direct or indirect prerequisite of start."""
        stack, seen = [start.key], set()
        while stack:
            key = stack.pop()
            if key == target_key:
                return True
            if key not in seen:
                seen.add(key)
                stack.extend(self._tasks[key].depends_on)
        return False

    def check_invariant(self) -> None:
        """Programming-error detector; a failure here is a bug, not bad input."""
        assert len(self._tasks) <= MAX_TASKS, "I5 violated"
        for key, task in self._tasks.items():
            assert key == task.key, "I1 violated"
            assert task.depends_on <= self._tasks.keys(), "I2 violated"
            assert not any(
                self._reaches(self._tasks[dep], key) for dep in task.depends_on
            ), "I3 violated"
            assert not (task.done and self.is_blocked(task)), "I4 violated"
