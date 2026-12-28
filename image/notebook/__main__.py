"""The platform runs the image without arguments: the environment tells whether this is a job or the service."""

import logging
import os

from . import job
from . import service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
if "DEVOPS_JOB_RUN_ID" in os.environ:
    job.main()
else:
    service.main()
