from __future__ import annotations

from typing import Optional

from app.schemas.forms import FormFieldSchema, FormSchema, FormSelectOption


class FormsService:
    """
    Server-driven form schemas.

    Edit `_SCHEMAS` below (or swap which dict is bound to a form_id) to change
    the Flutter UI without rebuilding the client — only reload the demo page.
    """

    # Matches Flutter `MockDynamicFormApi.demoSchema` (formId=demo).
    _DEMO_SCHEMA = FormSchema(
        version=1,
        fields=[
            FormFieldSchema(
                name="full_name",
                label="Имя и фамилия",
                type="text",
                required=True,
                min_length=2,
                max_length=60,
            ),
            FormFieldSchema(
                name="email",
                label="Email",
                type="email",
                required=True,
            ),
            FormFieldSchema(
                name="phone",
                label="Телефон",
                type="phone",
            ),
            FormFieldSchema(
                name="age",
                label="Возраст",
                type="number",
                required=True,
                min=0,
                max=120,
            ),
            FormFieldSchema(
                name="country",
                label="Страна",
                type="select",
                required=True,
                options=[
                    FormSelectOption(value="ru", label="Россия"),
                    FormSelectOption(value="kz", label="Казахстан"),
                    FormSelectOption(value="ua", label="Украина"),
                ],
            ),
            FormFieldSchema(
                name="bio",
                label="О себе",
                type="textarea",
                max_lines=5,
                max_length=400,
            ),
            FormFieldSchema(
                name="subscribe",
                label="Хочу получать уведомления",
                type="checkbox",
                helper_text="Можно будет изменить позже в настройках.",
            ),
        ],
    )

    # Alternate schema — different fields/order/types (curl: formId=feedback).
    _FEEDBACK_SCHEMA = FormSchema(
        version=1,
        fields=[
            FormFieldSchema(
                name="rating",
                label="Оценка",
                type="select",
                required=True,
                options=[
                    FormSelectOption(value="5", label="Отлично"),
                    FormSelectOption(value="4", label="Хорошо"),
                    FormSelectOption(value="3", label="Нормально"),
                    FormSelectOption(value="2", label="Плохо"),
                    FormSelectOption(value="1", label="Ужасно"),
                ],
            ),
            FormFieldSchema(
                name="comment",
                label="Комментарий",
                type="textarea",
                required=True,
                min_length=10,
                max_length=500,
                min_lines=3,
                max_lines=8,
            ),
            FormFieldSchema(
                name="contact_email",
                label="Email для ответа",
                type="email",
            ),
            FormFieldSchema(
                name="allow_contact",
                label="Можно связаться со мной",
                type="checkbox",
                initial_value=True,
            ),
        ],
    )

    _SCHEMAS: dict[str, FormSchema] = {
        "demo": _DEMO_SCHEMA,
        "feedback": _FEEDBACK_SCHEMA,
    }

    def get_schema(self, *, form_id: str) -> Optional[FormSchema]:
        return self._SCHEMAS.get(form_id)
