from datetime import datetime

from pydantic import BaseModel, ConfigDict


class Lesson(BaseModel):
    model_config = ConfigDict(frozen=True)

    start: datetime
    end: datetime
    course: str
    teacher: str = ""
    room: str = ""
