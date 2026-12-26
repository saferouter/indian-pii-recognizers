import re

from ..registry import RecognizerSpec, register_recognizer

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

register_recognizer(
    RecognizerSpec(
        id="email",
        entity_type="EMAIL_ADDRESS",
        category="contact",
        region="GLOBAL",
        countries=(),
        sensitivity="medium",
        description="Email address",
        regex=_EMAIL,
        placeholder="<EMAIL_ADDRESS>",
        priority=10,
        requires_at=True,
        canonicalizer=lambda raw: raw.lower(),
    )
)
