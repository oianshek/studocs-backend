from datetime import date, datetime, timedelta
from typing import Any, Optional


def _parse_date(value: Any) -> Optional[date]:
    for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    return None


def issue_date(fields_schema: Optional[dict], fields: Optional[dict]) -> Optional[date]:
    """Issue date typed by the student: the `issue_date` field, or a date field labelled "…выдачи"."""
    fields = fields or {}
    keys = ["issue_date"] + [
        spec.get("key")
        for spec in (fields_schema or {}).get("fields", [])
        if spec.get("type") == "date" and "выдач" in str(spec.get("label", "")).lower()
    ]
    for key in keys:
        if key and fields.get(key):
            parsed = _parse_date(fields[key])
            if parsed:
                return parsed
    return None


def valid_until(
    validity_days: Optional[int],
    fields_schema: Optional[dict],
    fields: Optional[dict],
    reviewed_at: Optional[datetime],
) -> Optional[date]:
    """Validity counts from the issue date when known, otherwise from the review date.

    A date in the future cannot be an issue date, so it is ignored.
    """
    if not validity_days or reviewed_at is None:
        return None
    issued = issue_date(fields_schema, fields)
    if issued is None or issued > date.today():
        issued = reviewed_at.date()
    return issued + timedelta(days=validity_days)
