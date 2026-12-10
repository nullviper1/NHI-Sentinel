from datetime import datetime, timezone
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Inventory(Input):
    source: Text
    source_id: Text
    name: Text
    kind: Literal[
        "AI agent",
        "Service account",
        "Bot",
        "Application",
        "Automation workload",
        "API integration",
    ]
    owner: Text | None = None
    department: Text | None = None
    purpose: Text
    environment: Text = "Local"
    privilege: int | None = Field(default=None, ge=0, le=4)
    status: Literal["Active", "Disabled", "Revoked"] = "Active"
    credential_type: Text = "Unspecified"
    issued: datetime | None = None
    expires: datetime | None = None
    last_seen: datetime | None = None
    activity_reliable: bool = True
    verified_at: datetime | None = None

    @model_validator(mode="after")
    def dates(self):
        for key in ("issued", "expires", "last_seen", "verified_at"):
            value = getattr(self, key)
            if value:
                if value.tzinfo is None:
                    raise ValueError(f"{key} requires a timezone")
                setattr(self, key, value.astimezone(timezone.utc))
        if self.issued and self.expires and self.expires < self.issued:
            raise ValueError("Expiry precedes issue")
        if self.last_seen and self.last_seen > datetime.now(timezone.utc):
            raise ValueError("Activity cannot be in the future")
        return self


class Configuration(Input):
    inactivity_days: int = Field(30, ge=1, le=3650)
    failure_window_minutes: int = Field(15, ge=1, le=1440)
    failure_limit: int = Field(3, ge=1, le=100)
    purpose_caps: dict[Text, Annotated[int, Field(ge=0, le=4)]] = {
        "Reporting": 1,
        "Deployment": 3,
        "Recovery": 4,
    }
    bands: tuple[int, int, int] = (25, 50, 75)

    @model_validator(mode="after")
    def ordered(self):
        if not 0 < self.bands[0] < self.bands[1] < self.bands[2] <= 100:
            raise ValueError("Band boundaries must increase from 1 to 100")
        return self


class ReviewInput(Input):
    status: Literal["Open", "Under Review", "Exception Accepted", "Resolved"]
    assignee: Text | None = None
    note: Text
    recommendation: Text | None = None
    review_date: datetime | None = None

    @model_validator(mode="after")
    def exception_date(self):
        if self.status == "Exception Accepted" and (
            not self.review_date
            or not self.review_date.tzinfo
            or self.review_date <= datetime.now(timezone.utc)
        ):
            raise ValueError(
                "Exceptions require a future timezone-aware review date and a rationale"
            )
        return self
