"""In-memory job store for tracking poster generation jobs."""

import uuid
from datetime import datetime
from typing import Dict, Optional
from src.contracts.schemas import JobRecord, JobStatus
from src.contracts.errors import ErrorCode


class JobStore:
    """Thread-safe (for single-threaded Flask) job tracker."""

    def __init__(self):
        self._jobs: Dict[str, JobRecord] = {}

    def create(self) -> JobRecord:
        """Create a new job with pending status."""
        job_id = str(uuid.uuid4())[:12]
        now = datetime.now().isoformat()
        record = JobRecord(
            job_id=job_id,
            status=JobStatus.pending,
            created_at=now,
            updated_at=now,
        )
        self._jobs[job_id] = record
        return record

    def get(self, job_id: str) -> tuple[Optional[JobRecord], Optional[str]]:
        """Get job by ID. Returns (record, error_or_none)."""
        rec = self._jobs.get(job_id)
        if rec is None:
            return None, ErrorCode.JOB_NOT_FOUND.value
        return rec, None

    def update(self, job_id: str, **kwargs) -> tuple[Optional[JobRecord], Optional[str]]:
        """Update job fields. Returns (updated_record, error_or_none)."""
        rec, err = self.get(job_id)
        if err:
            return None, err

        for k, v in kwargs.items():
            if hasattr(rec, k):
                setattr(rec, k, v)

        rec.updated_at = datetime.now().isoformat()
        return rec, None

    def set_status(self, job_id: str, status: JobStatus, error: str = "") -> tuple[Optional[JobRecord], Optional[str]]:
        """Set job status and optional error message."""

        return self.update(job_id, status=status, error_message=error)

    def _store_extraction_meta(self, job_id: str, extraction) -> None:
        """Store extraction metadata on job (non-blocking)."""
        rec = self._jobs.get(job_id)
        if rec:
            rec.error_message = (
                f"extraction_status={extraction.status.value} "
                f"source={extraction.source} "
                f"schema_valid={extraction.schema_valid}"
            )
