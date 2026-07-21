from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

FormFieldType = Literal[
    "text",
    "phone",
    "email",
    "number",
    "textarea",
    "select",
    "checkbox",
]


class FormSelectOption(BaseModel):
    value: str
    label: str


class FormFieldSchema(BaseModel):
    name: str = Field(min_length=1)
    label: str
    type: FormFieldType
    required: bool = False
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    pattern: Optional[str] = None
    min: Optional[int] = None
    max: Optional[int] = None
    options: list[FormSelectOption] = Field(default_factory=list)
    min_lines: Optional[int] = None
    max_lines: Optional[int] = None
    obscure_text: bool = False
    helper_text: Optional[str] = None
    initial_value: Optional[Any] = None


class FormSchema(BaseModel):
    version: int
    fields: list[FormFieldSchema]
