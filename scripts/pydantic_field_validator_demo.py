"""Demonstration of Pydantic v2 field validation with @field_validator.

Run with:  python scripts/pydantic_field_validator_demo.py

Docs: https://docs.pydantic.dev/latest/concepts/validators/
API:  https://docs.pydantic.dev/latest/api/functional_validators/#pydantic.functional_validators.field_validator
"""

import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError, ValidationInfo, field_validator

# ---------------------------------------------------------------------------
# 1. mode='after' (the default): runs AFTER Pydantic has parsed the field,
#    so `value` already has the annotated type. Raise ValueError/AssertionError
#    to reject, or return a transformed value.
# ---------------------------------------------------------------------------
class User(BaseModel):
    username: str
    email: str
    age: int
    password: str
    display_name: str = ""  # a default: validators do NOT run on it unless validate_default=True

    # --- Reuse one validator for several fields (decorator pattern) ---------
    @field_validator("username", "display_name", mode="before")
    @classmethod
    def strip_and_title(cls, value: Any) -> Any:
        # 'before' mode receives the RAW input (could be str, int, None...)
        if isinstance(value, str):
            return value.strip().title()
        return value

    # --- Validation of default values ---------------------------------------
    # Validators skip defaults. Field(validate_default=True) forces them to run.
    nickname: str = Field(default="anonymous", validate_default=True)

    @field_validator("nickname", mode="after")
    @classmethod
    def nickname_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("nickname cannot be blank")
        return v

    # --- Range check with a clear, user-facing message ----------------------
    @field_validator("age", mode="after")
    @classmethod
    def age_must_be_adult(cls, v: int) -> int:
        if not 18 <= v <= 120:
            raise ValueError(f"age must be between 18 and 120, got {v}")
        return v

    # --- Regex / format check ----------------------------------------------
    @field_validator("email", mode="after")
    @classmethod
    def email_must_be_valid(cls, v: str) -> str:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError(f"not a valid email address: {v!r}")
        return v.lower()  # after-validators may also normalise the value

    # --- Using `info` to look at already-validated fields -------------------
    # Validation runs in field-definition order, so `email` is available here.
    @field_validator("password", mode="after")
    @classmethod
    def password_not_in_email(cls, v: str, info: ValidationInfo) -> str:
        if len(v) < 8:
            raise ValueError("password must be at least 8 characters")
        email: str = info.data.get("email", "")
        local_part = email.split("@", 1)[0]
        if local_part and local_part in v:
            raise ValueError("password must not contain the email local part")
        return v


# ---------------------------------------------------------------------------
# 2. mode='before' for lenient parsing: accept raw input and coerce it
#    before Pydantic's str/int/list parsing takes over.
# ---------------------------------------------------------------------------
class Product(BaseModel):
    name: str
    price: float
    tags: list[str]

    @field_validator("price", mode="before")
    @classmethod
    def parse_price(cls, value: Any) -> Any:
        # Accept "$1,299.50" or "1299,50" and hand a clean value to the float parser
        if isinstance(value, str):
            return value.replace("$", "").replace(",", "").strip()
        return value

    @field_validator("tags", mode="before")
    @classmethod
    def split_tags(cls, value: Any) -> Any:
        # Accept a comma-separated string instead of a list
        if isinstance(value, str):
            return [t.strip() for t in value.split(",") if t.strip()]
        return value


# ---------------------------------------------------------------------------
# 3. mode='wrap': you call `handler(value)` yourself, so you can inspect or
#    swallow errors. Signature: (cls, value, handler) or (value, handler).
# ---------------------------------------------------------------------------
from pydantic import ValidatorFunctionWrapHandler  # noqa: E402


class Settings(BaseModel):
    retries: int

    @field_validator("retries", mode="wrap")
    @classmethod
    def clamp_retries(cls, value: Any, handler: ValidatorFunctionWrapHandler) -> int:
        try:
            result = handler(value)
        except ValidationError:
            # "unlimited" etc. -> fall back instead of failing
            return 0
        return min(max(result, 0), 10)  # clamp to 0..10


# ---------------------------------------------------------------------------
# 4. '*' applies the validator to every field (including subclass fields).
# ---------------------------------------------------------------------------
class StrictStrings(BaseModel):
    first: str
    second: str

    @field_validator("*", mode="before")
    @classmethod
    def no_numbers_as_strings(cls, v: Any, info: ValidationInfo) -> Any:
        # In strict-ish spirit: don't let ints silently become "123"
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            raise ValueError(f"{info.field_name}: expected a string, got {type(v).__name__}")
        return v


def banner(title: str) -> None:
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


def show(label: str, data: dict[str, Any], model: type[BaseModel]) -> None:
    print(f"\n--- {label}")
    print(f"input : {data}")
    try:
        print(f"result: {model.model_validate(data)!r}")
    except ValidationError as e:
        print(f"FAILED with {len(e.errors())} error(s):")
        # e.errors() is structured: list of dicts with loc/msg/type/input
        for err in e.errors(include_url=False):
            print(f"  - {'.'.join(map(str, err['loc'])) or '<model>'}: {err['msg']}  [type={err['type']}]")
        # e.error_count() and string form are also available
        # print(e)


if __name__ == "__main__":
    banner("1. mode='after' - happy path (note the before-mode normalisation too)")
    show(
        "valid user",
        {
            "username": "  jane doe ",
            "email": "Jane@Example.COM",
            "age": 30,
            "password": "s3cretpassword",
        },
        User,
    )

    banner("2. mode='after' - multiple failures, collected into ONE ValidationError")
    show(
        "several invalid fields",
        {"username": "bob", "email": "not-an-email", "age": 15, "password": "bob12345"},
        User,
    )

    banner("3. info.data - password checked against the already-validated email")
    show("password contains email local part", {"username": "bob", "email": "bob@x.io", "age": 40, "password": "bobpassword"}, User)

    banner("4. Defaults are not validated unless validate_default=True")
    print(User(username="jane", email="j@x.io", age=20, password="longenough1"))  # nickname='anonymous' passed the validator
    # If you set nickname="" the validator runs and rejects it:
    show("blank nickname", {"username": "jane", "email": "j@x.io", "age": 20, "password": "longenough1", "nickname": "  "}, User)

    banner("5. mode='before' - lenient parsing of raw input")
    show("price with $ and commas, tags as a string", {"name": "Laptop", "price": "$1,299.50", "tags": "tech, portable ,"}, Product)

    banner("6. mode='wrap' - handler() lets you recover from errors and clamp")
    show("retries inside range", {"retries": 5}, Settings)
    show("retries out of range (clamped)", {"retries": 999}, Settings)
    show("retries unparseable (falls back to 0)", {"retries": "unlimited"}, Settings)

    banner("7. '*' - apply to every field")
    show("ok", {"first": "a", "second": "b"}, StrictStrings)
    show("int given for a str field", {"first": 123, "second": "b"}, StrictStrings)
