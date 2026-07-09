"""Test job tracking."""

import pytest
from src.orchestrator.jobs import JobStore
from src.contracts.schemas import JobStatus


class TestJobStore:
    def test_create_job(self):
        store = JobStore()
        job = store.create()
        assert job.job_id != ""
        assert job.status == JobStatus.pending

    def test_get_existing(self):
        store = JobStore()
        job = store.create()
        fetched, err = store.get(job.job_id)
        assert err is None
        assert fetched.job_id == job.job_id

    def test_get_nonexistent(self):
        store = JobStore()
        _, err = store.get("no_such_job")
        assert err is not None

    def test_update_status(self):
        store = JobStore()
        job = store.create()
        updated, err = store.set_status(job.job_id, JobStatus.running)
        assert err is None
        assert updated.status == JobStatus.running

    def test_update_with_error(self):
        store = JobStore()
        job = store.create()
        updated, err = store.set_status(job.job_id, JobStatus.failed, "ComfyUI down")
        assert err is None
        assert updated.status == JobStatus.failed
        assert updated.error_message == "ComfyUI down"
