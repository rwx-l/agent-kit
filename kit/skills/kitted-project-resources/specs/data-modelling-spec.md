# Data Modelling Spec

Consolidated reference for relational data modelling, schema migrations, and
Python persistence. Organized by concern; each section is self-contained.

Targets PostgreSQL. Persistence is SQLAlchemy 2 + Alembic (set up in §3 of
this spec; the rest of the app follows **python-backend-spec.md**).

**Sources:** template-fastapi / template-python (SQLAlchemy + Alembic).

**Scope:** sections 1–2 apply to every table the project owns. Tables whose
shape is dictated by a library (for example better-auth's `user`, `session`,
`account`, `verification`) keep the library's schema; do not retrofit these
conventions onto them.

---

## Versions

Project configuration and lockfiles define versions. Examples are illustrative.

- PostgreSQL 18+ (examples use the built-in `uuidv7()`). Run the same major
  version in local development, CI, and production.
- SQLAlchemy 2.x with native typing (no mypy plugin), Alembic 1.12+, asyncpg.

---

## 1. Modelling conventions

### 1.1 Naming

| Thing | Convention | Example |
| --- | --- | --- |
| Table | `snake_case`, singular | `invoice`, `invoice_line` |
| Column | `snake_case` | `customer_id`, `created_at` |
| Foreign key column | `<referenced_entity>_id` | `invoice_id` |
| Boolean | `is_` / `has_` prefix | `is_active` |
| Instant | `_at` suffix | `placed_at` |
| Calendar date | `_on` suffix | `due_on` |
| Enum type | `snake_case` | `invoice_status` |

- SQLAlchemy: attribute names equal column names. Constraint names come from
  the metadata naming convention (§3.3) so Alembic can drop them later.
- Avoid SQL reserved words as table names (`order`, `group`, `user` for new
  tables) — they force quoting in every raw query.

### 1.2 Primary keys

- Every table has a single-column surrogate primary key `id`, type `uuid`,
  generated as **UUIDv7**. UUIDv7 is time-ordered, so inserts stay index-local
  and `id` doubles as a stable keyset-pagination cursor.
- Natural keys (email, SKU, external reference) get a `UNIQUE` constraint, not
  primary-key status — they change.
- Pure join tables may use a composite primary key of their two foreign keys
  when they carry no other data.
- Never expose sequential integers in URLs or APIs.

### 1.3 Time

- Instants are `timestamptz`, written and read in UTC. Never `timestamp`
  without time zone for instants.
- Calendar facts (birthday, due date, billing day) are `date` — not midnight
  timestamps.
- Future local-time events (a 09:00 meeting in Singapore) store the local
  date-time **plus** an IANA zone name (`Asia/Singapore`); compute the instant
  when needed, because zone rules change.
- Every owned table has `created_at` and `updated_at`, both `NOT NULL` with a
  database default of `now()`. `updated_at` is maintained by the ORM on update.

### 1.4 Constraints enforce invariants

The database is the last line of defence. Rules that must always hold live in
the schema, not only in application code.

- Columns are `NOT NULL` unless absence is a real, distinct state. Prefer an
  empty collection or a separate table over a nullable column with special
  meaning.
- Uniqueness is a `UNIQUE` constraint or unique index — never a
  check-then-insert in application code (it races). Catch the unique violation
  and map it to a conflict error.
- Value rules (`quantity > 0`, currency is 3 letters, `ends_at > starts_at`)
  are `CHECK` constraints.
- Case-insensitive uniqueness (email) is a unique index on `lower(email)`.

### 1.5 Relationships and deletes

- Every reference is a declared foreign key.
- PostgreSQL does **not** index foreign key columns automatically. Index every
  FK column, or make it the leading column of a composite index.
- State `ON DELETE` explicitly on every FK:
  - `CASCADE` — the child is owned by the parent and meaningless without it
    (`invoice_line` → `invoice`).
  - `RESTRICT` — the child references something it does not own
    (`invoice` → `customer`). This is the default choice.
  - `SET NULL` — only when the column is nullable and "no longer linked" is a
    valid state.
- Many-to-many uses an explicit join table, so it can gain columns later.
- **Capability ownership:** each table belongs to exactly one capability
  (python-backend-spec.md §13). Other
  capabilities read it through that capability's public interface, not by
  querying or joining its tables directly. Cross-capability foreign keys are
  fine; cross-capability queries are not.

### 1.6 Indexes

- Index for actual query patterns: every `WHERE`, `JOIN`, and `ORDER BY` used
  by a list endpoint or job. Column order is equality columns first, then the
  range/sort column: `(customer_id, id)` serves "this customer's invoices,
  paged by id".
- A composite index whose leading column is the FK also covers that FK —
  don't add a redundant single-column index.
- Don't index speculatively; every index costs writes. Check with
  `EXPLAIN (ANALYZE, BUFFERS)` against realistic data volumes.
- On existing tables, create indexes concurrently (§2.2).

### 1.7 Money and exact numbers

- Never use floating-point types (`real`, `double precision`, JS `number`
  arithmetic, Python `float`) for money or any value that must be exact.
- Store money as `numeric(19, 4)` plus a `currency` column (ISO 4217, 3
  letters, `CHECK`). Python: `Decimal` with `Numeric(19, 4)`.
- Serialize exact decimals as strings in the API (`"14.2000"`), so JSON
  clients never round them through a float.
- Percentages and rates are `numeric` with explicit precision.

### 1.8 Enums and lookup values

- **Closed set that only grows** (status, type): native PostgreSQL enum. Adding
  a value is cheap; renaming or removing one requires expand/contract (§2.2).
- **Set users or admins manage**, or that carries attributes (label, sort
  order, active flag): a lookup table with a foreign key.
- Store the machine value (`placed`), never the display label.

### 1.9 Deletion, history, retention

- Default to hard deletes. They keep queries simple and honour data-erasure
  requests.
- Need "undo" or "hidden but kept"? Model it as an explicit state
  (`status = 'archived'`, `archived_at`) that the domain understands.
- If a table truly needs soft delete (`deleted_at`), every unique constraint
  becomes a partial unique index `WHERE deleted_at IS NULL`, and every query
  must filter it — budget for that.
- Need an audit trail (who changed what, when)? Write to a separate
  append-only history table in the same transaction. `updated_by` on the row
  only records the last writer.
- Every table holding personal data has a documented retention period and a
  scheduled purge or anonymization job. Note the table's classification
  (public / internal / personal / sensitive) in the model's docstring or
  schema comment.

### 1.10 JSON columns

- Use `jsonb` only for data the application stores and returns as a whole and
  never filters, joins, or constrains on — external payloads, user-defined
  form answers, settings blobs.
- Anything queried, constrained, or referenced becomes a real column.
- Validate `jsonb` contents at the boundary with a schema (Pydantic / Zod)
  before writing.

### 1.11 Concurrency

- Transactions are owned by the service layer: one use case, one transaction.
  Repositories/DAOs never commit.
- For read-modify-write over user edits (two people editing the same record),
  use optimistic locking: a `version integer NOT NULL DEFAULT 0` column,
  `UPDATE ... SET version = version + 1 WHERE id = $1 AND version = $2`, and a
  conflict error when zero rows are updated. SQLAlchemy: `version_id_col`
  mapper option.
- For counters and balances, update in SQL (`SET stock = stock - 1 WHERE stock
  > 0`) rather than reading, changing, and writing back.

### 1.12 Pagination

- List endpoints use keyset (cursor) pagination ordered by a unique key, e.g.
  `WHERE customer_id = $1 AND id > $cursor ORDER BY id LIMIT $n`, backed by a
  matching composite index. UUIDv7 ids sort by creation time.
- `OFFSET` pagination is acceptable only for small, bounded admin tables.
- Always cap the page size server-side.

### 1.13 Worked example

An invoice with owned lines, referencing a customer (defined elsewhere). See
§3.4 for the SQLAlchemy model.

---

For model lifecycle and nearby explanations, read [Auth/DB lifecycle](auth-db-design-spec.md#req-3-separate-database-and-process-lifecycles) and [model comments](auth-db-design-spec.md#req-4-explain-fields-representations-constraints-and-consequences).

## 2. Migrations

### 2.1 Rules

- Commit schema changes as migrations; never edit shared migration history or run
  manual DDL against shared databases. Review generated SQL, locks and backfills.
- Default to expand-contract when old/new versions overlap. State code/schema
  deployment order; do not drop structures while old readers or writers need them.
  No universal separate-MR sequence is required.
- An explicitly adopted maintenance window may coordinate incompatible changes:
  stop old readers/writers/workers, verify recovery, migrate, start compatible code
  and check readiness. Preparing code does not authorize changing a live database.
- State reversible downgrade versus forward recovery versus destructive removal.
  Test upgrade, relevant account/identity/session preservation and promised recovery
  on a disposable database. A promised reversible downgrade must work. Never
  fabricate deleted values; reject unsupported destructive downgrades clearly and
  document recovery retention/privacy implications.

### 2.2 Safe change recipes

These recipes assume overlapping versions; an explicitly adopted maintenance
window may coordinate incompatible changes under §2.1.

Locks matter more than duration: most `ALTER TABLE` forms take an
`ACCESS EXCLUSIVE` lock, which also queues every read behind it.

| Change | Safe approach |
| --- | --- |
| Add nullable column | One migration. |
| Add column with a constant default | One migration (no table rewrite since PG 11). |
| Add column with a volatile default (`now()`, `uuidv7()`) | Add nullable → backfill → set default and `NOT NULL`. |
| Make a column `NOT NULL` | `ADD CONSTRAINT ... CHECK (col IS NOT NULL) NOT VALID` → `VALIDATE CONSTRAINT` → `SET NOT NULL` (uses the validated check, no scan) → drop the check. |
| Add foreign key or `CHECK` on an existing table | `ADD CONSTRAINT ... NOT VALID`, then `VALIDATE CONSTRAINT` in a later migration. |
| Add index on an existing table | `CREATE INDEX CONCURRENTLY`, alone in its own migration. |
| Add unique constraint on an existing table | `CREATE UNIQUE INDEX CONCURRENTLY`, then `ADD CONSTRAINT ... UNIQUE USING INDEX`. |
| Rename a column or table | Expand/contract: add new → write both → backfill → read new → stop writing old → drop old. Never a single `RENAME` while old code runs. |
| Drop a column | Release 1: code stops reading and writing it (column must be nullable or defaulted). Release 2: migration drops it. |
| Change a column type | Add a new column of the new type, then treat it as a rename. |
| Add an enum value | `ALTER TYPE ... ADD VALUE` in its own migration; deploy code that writes it afterwards. |
| Remove or rename an enum value | Expand/contract through a new enum type or a text column. |

Expand/contract in release terms:

```
Release 1 (expand)    add new column/table; code writes both, reads old
Backfill job          copy existing rows old → new
Release 2 (switch)    code reads new, still writes both
Release 3 (contract)  code stops writing old; migration drops old
```

### 2.3 Lock timeouts

Set a lock timeout so a migration waiting behind a long transaction fails fast
instead of blocking all traffic. Retry the deploy rather than raising the
timeout.

- Alembic: set it once in `env.py` (§3.6).

### 2.4 Backfills

- Run as an idempotent script or job, separate from the schema migration.
- Process in batches by primary-key range (1k–10k rows), committing each batch,
  so locks stay short and the job can resume.
- Throttle on large tables; watch replication lag if replicas exist.
- Small reference-data inserts (seeding a lookup table with a few rows) may
  live in a migration.

### 2.5 Running migrations in deployment

- Apply migrations as a separate, one-off step **before** rolling out the new
  app version: a Kubernetes Job or Helm pre-upgrade hook, or a CI deploy job,
  using the same image as the app.
- Never run migrations on app startup — multiple replicas race, and a failed
  migration crash-loops the service.
- Command: `alembic upgrade head`.
- The migration role may own the schema; the app's runtime role gets only
  `SELECT/INSERT/UPDATE/DELETE` on its tables.

### 2.6 CI checks

Run against a throwaway PostgreSQL service of the production major version:

1. **Apply from empty:** run all migrations on a fresh database.
2. **Drift check:** fail if the schema/models differ from the migrations —
   `alembic check` after `alembic upgrade head`.
3. **Integration tests** against the migrated database (§3.8), not SQLite or
   mocks.
4. Optional: lint migration SQL for locking hazards with
   [squawk](https://squawkhq.com/).

### 2.7 Alembic workflow

```bash
uv run alembic revision --autogenerate -m "add invoice"  # generate, then review
uv run alembic upgrade head                              # apply
uv run alembic check                                     # fail if models ≠ migrations
```

Autogenerate does **not** detect: table or column renames (emits drop + add),
enum value changes, `CHECK` constraint changes, or changes to server defaults
on existing columns. Write those operations by hand.

Concurrent index in Alembic:

```python
def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.create_index(
            "ix_invoice_status",
            "invoice",
            ["status"],
            postgresql_concurrently=True,
            if_not_exists=True,
        )
```

---

## 3. Python persistence (SQLAlchemy + Alembic)

Replaces the in-memory repository in python-backend-spec.md §13 when the
service needs a database. The capability layout is unchanged:
`models.py` holds SQLAlchemy-mapped dataclasses, so they remain the domain
model and `UserResponse`-style schemas with `from_attributes=True` keep
working.

### 3.1 Dependencies

```bash
uv add "sqlalchemy[asyncio]" asyncpg alembic
uv add --dev "testcontainers[postgres]"
```

Settings additions (python-backend-spec.md §7):

```python
    # Database
    database_url: PostgresDsn  # postgresql+asyncpg://user:pass@host:5432/db
    database_pool_size: int = 5
    database_max_overflow: int = 5
```

`.env.example`:

```bash
DATABASE_URL=postgresql+asyncpg://app:app@localhost:5432/app
```

### 3.2 Layout

```text
alembic.ini
migrations/
  env.py
  script.py.mako
  versions/
    20261017_0930_3f2a1c_add_invoice.py
src/app/
  core/
    db.py                  # Base, engine, session dependency
  db_models.py             # imports every capability's models for Alembic
  invoices/
    models.py              # mapped dataclasses
    repository.py          # queries; never commits
    service.py             # owns the transaction
    dependencies.py
```

`db_models.py` lives at the app level (like `main.py` assembling routers), so
`core/` never imports capabilities.

### 3.3 Engine, session, base

```python
# src/app/core/db.py
from collections.abc import AsyncIterator
from functools import lru_cache
from typing import Annotated, Any, ClassVar

from fastapi import Depends
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass

from app.core.config import get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(MappedAsDataclass, DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    # Fetch server-generated values (id, timestamps) via RETURNING; async
    # sessions cannot lazy-load expired attributes.
    __mapper_args__: ClassVar[dict[str, Any]] = {"eager_defaults": True}


@lru_cache
def get_engine() -> AsyncEngine:
    settings = get_settings()
    return create_async_engine(
        str(settings.database_url),
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=True,
    )


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with get_sessionmaker()() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
```

Dispose the pool on shutdown in the app factory's lifespan
(python-backend-spec.md §12):

```python
    yield
    await get_engine().dispose()
```

Key decisions:

- One `AsyncSession` per request, closed by the dependency. The dependency
  does **not** commit — the service does (§3.5).
- `expire_on_commit=False` so returned objects stay readable after commit
  without another round trip.
- The naming convention gives every constraint a deterministic name, which
  Alembic needs to alter or drop it later.

### 3.4 Models

```python
# src/app/invoices/models.py
import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, Numeric, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class InvoiceStatus(StrEnum):
    DRAFT = "draft"
    ISSUED = "issued"
    VOID = "void"


class Invoice(Base):
    __tablename__ = "invoice"
    __table_args__ = (
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="currency_iso"),
        Index("ix_invoice_customer_id_id", "customer_id", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("uuidv7()"), init=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("customer.id", ondelete="RESTRICT"))
    currency: Mapped[str]
    status: Mapped[InvoiceStatus] = mapped_column(
        Enum(InvoiceStatus, name="invoice_status", values_callable=lambda e: [m.value for m in e]),
        default=InvoiceStatus.DRAFT,
    )
    lines: Mapped[list["InvoiceLine"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="raise",
        default_factory=list,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), init=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), init=False
    )


class InvoiceLine(Base):
    __tablename__ = "invoice_line"
    __table_args__ = (CheckConstraint("quantity > 0", name="quantity_positive"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, server_default=text("uuidv7()"), init=False)
    invoice_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invoice.id", ondelete="CASCADE"), index=True, init=False
    )
    invoice: Mapped[Invoice] = relationship(back_populates="lines", lazy="raise", init=False)
    description: Mapped[str]
    quantity: Mapped[int]
    unit_amount: Mapped[Decimal] = mapped_column(Numeric(19, 4))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), init=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), init=False
    )
```

Key decisions:

- `Mapped[str]` without `| None` produces `NOT NULL`; nullability is visible
  in the type.
- Database-generated columns are `init=False`, so constructors only accept
  what the caller should supply.
- Relationships use `lazy="raise"`. Implicit lazy loading performs I/O on
  attribute access, which fails under asyncio; load explicitly with
  `selectinload()` in the repository.
- `passive_deletes=True` lets the database `ON DELETE CASCADE` remove children
  instead of the ORM loading them first.

### 3.5 Repository and service

```python
# src/app/invoices/repository.py
import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.invoices.models import Invoice


class InvoiceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, invoice_id: uuid.UUID) -> Invoice | None:
        stmt = select(Invoice).where(Invoice.id == invoice_id).options(selectinload(Invoice.lines))
        return await self.session.scalar(stmt)

    async def list_for_customer(
        self, customer_id: uuid.UUID, after: uuid.UUID | None, limit: int
    ) -> Sequence[Invoice]:
        stmt = select(Invoice).where(Invoice.customer_id == customer_id).order_by(Invoice.id).limit(limit)
        if after is not None:
            stmt = stmt.where(Invoice.id > after)
        return (await self.session.scalars(stmt)).all()

    async def add(self, invoice: Invoice) -> Invoice:
        self.session.add(invoice)
        await self.session.flush()
        return invoice
```

```python
# src/app/invoices/service.py
from sqlalchemy.ext.asyncio import AsyncSession

from app.invoices.models import Invoice, InvoiceLine
from app.invoices.repository import InvoiceRepository
from app.invoices.schemas import InvoiceCreate


class InvoiceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.invoices = InvoiceRepository(session)

    async def create_invoice(self, data: InvoiceCreate) -> Invoice:
        async with self.session.begin():
            invoice = Invoice(
                customer_id=data.customer_id,
                currency=data.currency,
                lines=[
                    InvoiceLine(description=line.description, quantity=line.quantity, unit_amount=line.unit_amount)
                    for line in data.lines
                ],
            )
            return await self.invoices.add(invoice)
```

- Each service method that touches the database opens its transaction with
  `async with self.session.begin():` **before** the first query; it commits on
  success and rolls back on exception.
- Repositories `flush()` when they need generated values; they never
  `commit()`.
- Map `sqlalchemy.exc.IntegrityError` on a unique violation to the
  `ConflictError` from python-backend-spec.md §14 in the service — don't
  pre-check with a `SELECT`.

```python
# src/app/invoices/dependencies.py
from typing import Annotated

from fastapi import Depends

from app.core.db import SessionDep
from app.invoices.service import InvoiceService


def get_invoice_service(session: SessionDep) -> InvoiceService:
    return InvoiceService(session)


InvoiceServiceDep = Annotated[InvoiceService, Depends(get_invoice_service)]
```

### 3.6 Alembic setup

```bash
uv run alembic init -t async migrations
```

`alembic.ini` — sortable file names and auto-formatting:

```ini
[alembic]
script_location = %(here)s/migrations
prepend_sys_path = src
file_template = %%(year)d%%(month).2d%%(day).2d_%%(hour).2d%%(minute).2d_%%(rev)s_%%(slug)s
# sqlalchemy.url is set from app settings in env.py — never commit credentials here

[post_write_hooks]
hooks = ruff
ruff.type = exec
ruff.executable = %(here)s/.venv/bin/ruff
ruff.options = format REVISION_SCRIPT_FILENAME
```

```python
# src/app/db_models.py
from app.invoices import models as invoices  # noqa: F401
```

Edits to the generated `migrations/env.py`:

```python
from sqlalchemy import text

import app.db_models  # noqa: F401  registers every table on Base.metadata
from app.core.config import get_settings
from app.core.db import Base

config.set_main_option("sqlalchemy.url", str(get_settings().database_url))
target_metadata = Base.metadata


def do_run_migrations(connection: Connection) -> None:
    connection.execute(text("SET lock_timeout = '5s'"))
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()
```

### 3.7 Makefile, Compose, Container image

Makefile additions (python-backend-spec.md §6):

```makefile
##@ Database

.PHONY: db-up
db-up: ## Start local PostgreSQL
	podman compose up -d --wait postgres

.PHONY: db-migrate
db-migrate: ## Apply migrations
	uv run alembic upgrade head

.PHONY: db-revision
db-revision: ## Generate a migration: make db-revision m="add invoice"
	uv run alembic revision --autogenerate -m "$(m)"

.PHONY: db-check
db-check: ## Fail if models and migrations differ
	uv run alembic check
```

Compose — migrations run as their own service before the app, mirroring
production (§2.5). Set `DHI_POSTGRES_IMAGE` to a verified, digest-pinned `dhi.io/postgres` image compatible with PostgreSQL 18 (or a documented exception). Authenticate before Compose and test runs. Use the same value in both. Check the chosen image's initialization variables, volume path, `pg_isready` availability, and non-root volume permissions; adapt the service definition to its documented layout. See the [container image policy](../references/container-images.md):

```yaml
services:
  postgres:
    image: ${DHI_POSTGRES_IMAGE:?Set a verified digest-pinned DHI PostgreSQL image}
    environment:
      POSTGRES_DB: app
      POSTGRES_USER: app
      POSTGRES_PASSWORD: app
    ports:
      - 5432:5432
    volumes:
      - postgres:/var/lib/postgresql
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "app", "-d", "app"]
      interval: 2s
      retries: 15
  migrate:
    build: .
    command: ["alembic", "upgrade", "head"]
    environment:
      DATABASE_URL: postgresql+asyncpg://app:app@postgres:5432/app
    depends_on:
      postgres:
        condition: service_healthy
  app:
    build: .
    environment:
      DATABASE_URL: postgresql+asyncpg://app:app@postgres:5432/app
    depends_on:
      migrate:
        condition: service_completed_successfully

volumes:
  postgres:
```

Containerfile runner stage (python-backend-spec.md §17) — ship migrations with
the image so the migration job uses the exact same build:

```dockerfile
COPY --chown=65532:65532 alembic.ini ./
COPY --chown=65532:65532 migrations/ ./migrations/
```

### 3.8 Integration tests against PostgreSQL

Tests run against real PostgreSQL with migrations applied — the same path as
production. Each test runs inside a transaction that is rolled back, so tests
don't interfere and need no cleanup.

```python
# tests/integration/conftest.py
import os
from collections.abc import AsyncIterator, Iterator

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

from app.core.config import get_settings
from app.core.db import get_session
from app.main import create_app


@pytest.fixture(scope="session")
def database_url(monkeypatch_session: pytest.MonkeyPatch) -> Iterator[str]:
    with PostgresContainer(os.environ["DHI_POSTGRES_IMAGE"], driver="asyncpg") as pg:
        url = pg.get_connection_url()
        monkeypatch_session.setenv("DATABASE_URL", url)
        get_settings.cache_clear()
        command.upgrade(Config("alembic.ini"), "head")
        yield url


@pytest.fixture(scope="session")
def monkeypatch_session() -> Iterator[pytest.MonkeyPatch]:
    with pytest.MonkeyPatch.context() as mp:
        yield mp


@pytest.fixture
async def session(database_url: str) -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(database_url, poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.begin()
        session = AsyncSession(
            bind=connection,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        yield session
        await session.close()
        await connection.rollback()
    await engine.dispose()


@pytest.fixture
async def async_client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
```

- `join_transaction_mode="create_savepoint"` turns the service's
  `session.begin()` into a savepoint inside the test's outer transaction, so
  service commits are still rolled back at the end of the test.
- Use `async_client` for database tests. The sync `TestClient` runs the app on
  a different event loop, which an asyncpg connection cannot cross.
- Unit tests of domain logic construct model instances directly and need no
  database.
- In CI, if rootless Podman is unavailable, run PostgreSQL as a CI service
  and point `DATABASE_URL` at it instead of starting a container.

---

## Quick-start recipes

### New table in an existing service

§1.1–1.6 for the shape, §2.1 and §2.7 for the migration.

### Changing a table that has production data

§2.1–2.5. Check the change against the recipe table in §2.2 before writing it.

### Adding a database to a Python service

§3 in order, then §2.5–2.6 for deployment and CI.
