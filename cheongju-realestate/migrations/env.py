"""Alembic 환경. DB URL 은 app 설정(effective_database_url)에서 가져오고,
target_metadata 는 app.models 의 Base.metadata 를 사용(자동생성 autogenerate 지원).
로컬은 SQLite, 운영은 PostgreSQL — 같은 모델로 동작."""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import get_settings
from app.db.session import Base
import app.models  # noqa: F401  (모든 모델 등록)

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# app 설정의 DB URL 주입(정규화된 값)
config.set_main_option("sqlalchemy.url", get_settings().effective_database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata,
                      literal_binds=True, compare_type=True,
                      render_as_batch=url.startswith("sqlite"))
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        is_sqlite = connection.dialect.name == "sqlite"
        context.configure(connection=connection, target_metadata=target_metadata,
                          compare_type=True, render_as_batch=is_sqlite)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
