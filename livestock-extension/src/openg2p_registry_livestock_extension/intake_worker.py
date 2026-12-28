"""Loaded by the Celery worker (through tasks/__init__.py, which CELERY_IMPORTS names).

ODK and the other ingested channels save intakes in the worker. Its intake service must be the API's
(awe_proxy.py), so what they submit gets the same rules as the web form: the Farmer Registry check,
the required fields, the same-submission checks that read through the save's own session (an event on the animal
the same submission registers), and the direct-approval guard. Without it none of those run for ODK.
"""
from .awe_proxy import install_intake_services

install_intake_services()
# A change request raised by ingestion needs this in every worker process, including one that
# has not transformed a message yet.
from .pipeline_change_request import hold_farmer_notices, install as install_pipeline_change_request, install_farmer_ingest

install_pipeline_change_request()
# A Farmer notice that cannot be applied yet waits instead of failing.
hold_farmer_notices()
# Submit in the worker sends the farmer-only notice through the ingest service: stored once there too.
install_farmer_ingest()
