"""A worker process that only runs CELERY_IMPORTS can raise a change request from ingestion."""
import os
import subprocess
import sys

import pytest

pytest.importorskip("openg2p_registry_core")

PACKAGE = "openg2p_registry_livestock_extension"
SCRIPT = f"""
import importlib.util, sys
sys.modules['openg2p_registry_extensions'] = importlib.import_module('{PACKAGE}')
if importlib.util.find_spec('openg2p_registry_celery_worker'):  # as the worker's main does, first
    importlib.import_module('openg2p_registry_celery_worker.app')
importlib.import_module('{PACKAGE}.intake_worker')
from openg2p_registry_core.services import G2PChangeRequestSectionPayloadService
from openg2p_registry_core.services.g2p_change_request_worker_service import G2PChangeRequestWorkerService
assert type(G2PChangeRequestWorkerService.get_component()).__name__ == 'PipelineChangeRequestWorkerService'
assert G2PChangeRequestSectionPayloadService.get_component() is not None
from openg2p_registry_core.services import G2PIngestService
assert type(G2PIngestService.get_component()).__name__ == 'FarmerIngestService'
if importlib.util.find_spec('openg2p_registry_celery_worker'):
    worker = importlib.import_module('openg2p_registry_celery_worker.tasks.change_request_ingest_worker')
    assert worker._process_change_request_ingest_async.__name__ == 'held'
"""


def test_intake_worker_alone_installs_the_pipeline_change_request_fix():
    result = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True, env=os.environ.copy())
    assert result.returncode == 0, result.stderr[-2000:]
