import asyncio

import app.models.entities  # noqa: F401
from app.db.base import Base
from app.db.session import SessionFactory
from scripts.seed_demo import ORG_ID, seed


async def reset() -> None:
    async with SessionFactory() as session:
        # Delete the demo tenant from leaves to roots while preserving all other tenants.
        users = Base.metadata.tables["users"]
        refresh_tokens = Base.metadata.tables["refresh_tokens"]
        automation_runs = Base.metadata.tables["automation_runs"]
        automation_nodes = Base.metadata.tables["automation_node_runs"]
        calls = Base.metadata.tables["calls"]
        transcript_segments = Base.metadata.tables["call_transcript_segments"]
        user_ids = (await session.execute(users.select().with_only_columns(users.c.id).where(users.c.organization_id == ORG_ID))).scalars().all()
        run_ids = (await session.execute(automation_runs.select().with_only_columns(automation_runs.c.id).where(automation_runs.c.organization_id == ORG_ID))).scalars().all()
        call_ids = (await session.execute(calls.select().with_only_columns(calls.c.id).where(calls.c.organization_id == ORG_ID))).scalars().all()
        if user_ids:
            await session.execute(refresh_tokens.delete().where(refresh_tokens.c.user_id.in_(user_ids)))
        if run_ids:
            await session.execute(automation_nodes.delete().where(automation_nodes.c.automation_run_id.in_(run_ids)))
        if call_ids:
            await session.execute(transcript_segments.delete().where(transcript_segments.c.call_id.in_(call_ids)))
        for table in reversed(Base.metadata.sorted_tables):
            if "organization_id" in table.c:
                await session.execute(table.delete().where(table.c.organization_id == ORG_ID))
        organizations = Base.metadata.tables["organizations"]
        await session.execute(users.delete().where(users.c.organization_id == ORG_ID))
        await session.execute(organizations.delete().where(organizations.c.id == ORG_ID))
        await session.commit()
    await seed()


if __name__ == "__main__":
    asyncio.run(reset())
