
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from app.models.job import JobStatus


class JobCreate(BaseModel):
    task_name: Literal[
        "add_numbers",
        "multiply_numbers",
        "generate_csv_report",
    ]

    payload: dict[str, Any]

    priority: int = Field(default=5, ge=1, le=10)
    max_retries: int = Field(default=3, ge=0, le=10)
    scheduled_at: datetime | None = None

    @model_validator(mode="after")
    def validate_payload(self):
        if self.task_name in ("add_numbers", "multiply_numbers"):
            if set(self.payload) != {"a", "b"}:
                raise ValueError(
                    "Payload must contain exactly two keys: a and b"
                )

            if not all(
                isinstance(self.payload[key], int)
                and not isinstance(self.payload[key], bool)
                for key in ("a", "b")
            ):
                raise ValueError("a and b must be integers")

        elif self.task_name == "generate_csv_report":
            if set(self.payload) != {"filename", "columns", "rows"}:
                raise ValueError(
                    "CSV payload must contain filename, columns, and rows"
                )

            filename = self.payload["filename"]
            columns = self.payload["columns"]
            rows = self.payload["rows"]

            if (
                not isinstance(filename, str)
                or not filename.strip()
                or not filename.lower().endswith(".csv")
                or "/" in filename
                or "\\" in filename
            ):
                raise ValueError("Provide a valid CSV filename")

            if (
                not isinstance(columns, list)
                or not columns
                or len(columns) > 50
                or not all(
                    isinstance(column, str) and column.strip()
                    for column in columns
                )
                or len(columns) != len(set(columns))
            ):
                raise ValueError(
                    "Columns must be a list of 1-50 unique strings"
                )

            if not isinstance(rows, list) or len(rows) > 10000:
                raise ValueError("Rows must be a list with at most 10000 items")

            for row in rows:
                if (
                    not isinstance(row, dict)
                    or set(row.keys()) != set(columns)
                ):
                    raise ValueError(
                        "Every row must contain exactly the specified columns"
                    )

        return self


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_name: str
    payload: dict
    result: dict | None
    status: JobStatus
    priority: int
    retry_count: int
    max_retries: int
    scheduled_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
    skip: int
    limit: int
