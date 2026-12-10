"""Loaded by the Celery worker (through tasks/__init__.py, which CELERY_IMPORTS names).

ODK and the other ingested channels save intakes in the worker. Its intake service must be the API's
(farmer_reference/runtime.py), so what they submit gets the same rules as the web form: the Farmer Registry check,
the required fields, the same-submission checks that read through the save's own session (an event on the animal
the same submission registers), and the direct-approval guard. Without it none of those run for ODK.
"""
from .farmer_reference.runtime import install

install()
