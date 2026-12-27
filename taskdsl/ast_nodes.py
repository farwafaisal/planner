"""Abstract Syntax Tree. Immutable nodes, independent of ANTLR.

Invariant: every node carries the 1-based source line it came from, and
dates, priorities and string escapes are already decoded and validated.
"""

from dataclasses import dataclass, fields, is_dataclass
from datetime import date
from enum import IntEnum
from typing import Optional, Tuple


class Priority(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

    def __str__(self) -> str:
        return self.name.lower()


@dataclass(frozen=True)
class Node:
    line: int


# ------------------------------------------------------------------- values
@dataclass(frozen=True)
class Literal(Node):
    value: object  # str | int | date | Priority


@dataclass(frozen=True)
class Variable(Node):
    name: str


@dataclass(frozen=True)
class Count(Node):
    condition: Optional[Node]


# --------------------------------------------------------------- conditions
@dataclass(frozen=True)
class Not(Node):
    operand: Node


@dataclass(frozen=True)
class BoolOp(Node):
    operator: str  # "and" | "or"
    left: Node
    right: Node


@dataclass(frozen=True)
class Flag(Node):
    name: str  # "done" | "overdue" | "blocked"


@dataclass(frozen=True)
class FieldCompare(Node):
    field: str  # "priority" | "due"
    operator: str
    value: Node


@dataclass(frozen=True)
class HasTag(Node):
    tag: str


@dataclass(frozen=True)
class TitleContains(Node):
    text: str


@dataclass(frozen=True)
class InProject(Node):
    name: str


# --------------------------------------------------------------- statements
@dataclass(frozen=True)
class Attributes(Node):
    priority: Optional[Priority]
    due: Optional[Node]
    tags: Optional[Tuple[str, ...]]


@dataclass(frozen=True)
class AddTask(Node):
    title: str
    attributes: Attributes


@dataclass(frozen=True)
class UpdateTask(Node):
    title: str
    attributes: Attributes


@dataclass(frozen=True)
class ChangeState(Node):
    action: str  # "complete" | "reopen" | "remove"
    title: Optional[str]  # exactly one of title / condition is set
    condition: Optional[Node]


@dataclass(frozen=True)
class Depend(Node):
    title: str
    prerequisite: str


@dataclass(frozen=True)
class ListTasks(Node):
    condition: Optional[Node]
    sort_key: Optional[str]


@dataclass(frozen=True)
class Print(Node):
    parts: Tuple[Node, ...]


@dataclass(frozen=True)
class Let(Node):
    name: str
    value: Literal


@dataclass(frozen=True)
class If(Node):
    left: Node
    operator: str
    right: Node
    then: Tuple[Node, ...]
    otherwise: Tuple[Node, ...]


@dataclass(frozen=True)
class Project(Node):
    name: str
    body: Tuple[Node, ...]


@dataclass(frozen=True)
class Program(Node):
    statements: Tuple[Node, ...]


def dump(node: object, indent: int = 0) -> str:
    """Render an AST as an indented tree."""
    pad = "  " * indent
    if not is_dataclass(node):
        return f"{pad}{node}"
    header = f"{pad}{type(node).__name__} (line {node.line})"
    lines = [header]
    for field in fields(node):
        value = getattr(node, field.name)
        if field.name == "line" or value is None or value == ():
            continue
        if is_dataclass(value):
            lines.append(f"{pad}  {field.name}:")
            lines.append(dump(value, indent + 2))
        elif isinstance(value, tuple):
            lines.append(f"{pad}  {field.name}:")
            lines.extend(dump(item, indent + 2) for item in value)
        else:
            lines.append(f"{pad}  {field.name}: {value}")
    return "\n".join(lines)
