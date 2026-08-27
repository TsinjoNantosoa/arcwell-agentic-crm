import hashlib
import json
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.base import new_id
from app.integrations.crm.connector import get_crm_connector
from app.models.entities import Account, ExternalCRMMapping, SyncRun


async def execute_sync_run(session: AsyncSession, run_id: str) -> SyncRun:
    run = await session.get(SyncRun, run_id)
    if run is None:
        raise ValueError("Sync run not found")
    started = datetime.now(UTC)
    run.status = "RUNNING"
    connector = get_crm_connector(session, run.organization_id, run.request_id, run.correlation_id)
    provider = get_settings().crm_provider
    try:
        accounts = [] if provider == "mock" else await connector.list_accounts()
        run.records_read = len(accounts)
        if provider == "local":
            run.records_skipped = len(accounts)
            run.status = "SUCCESS"
            run.finished_at = datetime.now(UTC)
            run.duration_ms = int((run.finished_at - started).total_seconds() * 1000)
            await session.commit()
            return cast(SyncRun, run)
        for external in accounts:
            try:
                serialized = external.model_dump(mode="json")
                checksum = hashlib.sha256(json.dumps(serialized, sort_keys=True).encode()).hexdigest()
                mapping = await session.scalar(select(ExternalCRMMapping).where(ExternalCRMMapping.organization_id == run.organization_id, ExternalCRMMapping.provider == provider, ExternalCRMMapping.resource_type == "Account", ExternalCRMMapping.external_id == external.id))
                if mapping is not None and mapping.payload_checksum == checksum:
                    run.records_skipped += 1
                    continue
                if mapping is None:
                    local = Account(id=new_id(), organization_id=run.organization_id, name=external.name, industry=external.industry or "Unknown", website="", location="", employees=0, status="Prospect", pipeline_value=0, score=0, last_activity="Synced", description="")
                    session.add(local)
                    await session.flush()
                    mapping = ExternalCRMMapping(id=new_id(), organization_id=run.organization_id, provider=provider, resource_type="Account", external_id=external.id, local_id=local.id, payload_checksum=checksum)
                    session.add(mapping)
                    run.records_created += 1
                else:
                    local = await session.scalar(select(Account).where(Account.id == mapping.local_id, Account.organization_id == run.organization_id))
                    if local is None:
                        raise ValueError("External mapping points to a missing account")
                    local.name = external.name
                    local.industry = external.industry or "Unknown"
                    mapping.payload_checksum = checksum
                    run.records_updated += 1
                run.records_written += 1
            except Exception:
                run.records_failed += 1
        run.status = "SUCCESS" if run.records_failed == 0 else "PARTIAL_SUCCESS"
    except Exception as exc:
        run.status = "FAILED"
        run.error = f"{type(exc).__name__}: {exc}"[:1000]
    run.finished_at = datetime.now(UTC)
    run.duration_ms = int((run.finished_at - started).total_seconds() * 1000)
    await session.commit()
    return cast(SyncRun, run)
