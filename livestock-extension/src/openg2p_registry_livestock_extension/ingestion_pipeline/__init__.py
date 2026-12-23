from .enricher_services import G2PPassThroughEnricherService

# The Celery worker lacks two things a pipeline change request needs; see pipeline_change_request.py.
from ..pipeline_change_request import install as _install_pipeline_change_request

_install_pipeline_change_request()
