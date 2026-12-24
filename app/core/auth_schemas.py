from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints, TypeAdapter

Role = Literal["user", "manager", "admin"]
Email = Annotated[str, StringConstraints(
    strip_whitespace=True, to_lower=True, max_length=254,
    pattern=r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9\-]+(?:\.[a-zA-Z0-9\-]+)+$",
)]
email_adapter = TypeAdapter(Email)


class Register(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120, pattern=r"^[^\x00]+$")]
    password: Annotated[str, StringConstraints(min_length=12, max_length=72)]


class Profile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    email: str
    full_name: str
    role: Role
    is_active: bool


class AccessToken(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UserRoleChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "manager"]
