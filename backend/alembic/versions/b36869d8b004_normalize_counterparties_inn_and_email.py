"""normalize counterparties inn and email

Revision ID: b36869d8b004
Revises: eefdfb2fa0b7
Create Date: 2026-12-12 20:21:35.930434

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b36869d8b004'
down_revision: Union[str, Sequence[str], None] = 'eefdfb2fa0b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()

    # 1. email: .test -> .com
    op.execute(sa.text("""
        UPDATE counterparties
        SET email = REPLACE(email, '@example.test', '@example.com')
        WHERE email LIKE '%@example.test'
    """))

    # 2. inn: оставить последние 10 цифр, если длина не 10 и не 12
    op.execute(sa.text("""
        UPDATE counterparties
        SET inn = RIGHT(inn, 10)
        WHERE LENGTH(inn) NOT IN (10, 12)
    """))

    # 3. kpp: оставить последние 9 цифр, если длина не 9
    op.execute(sa.text("""
        UPDATE counterparties
        SET kpp = RIGHT(kpp, 9)
        WHERE LENGTH(kpp) <> 9
    """))

    # Защита: если после нормализации остались битые строки — падаем,
    # чтобы миграция не завершилась «успешно» с плохими данными.
    bad = conn.execute(sa.text("""
        SELECT COUNT(*) FROM counterparties
        WHERE LENGTH(inn) NOT IN (10, 12)
           OR email LIKE '%@example.test'
           OR LENGTH(kpp) <> 9
    """)).scalar()

    if bad and bad > 0:
        raise RuntimeError(
            f"После нормализации осталось {bad} битых строк в counterparties. "
            f"Проверьте данные вручную."
        )


def downgrade() -> None:
    """Откат данных не имеет смысла: оригинальные (битые) значения
    не сохраняются, а возвращать 11-значные ИНН и .test-email вредно.
    Оставляем no-op, чтобы downgrade не ломался."""
    pass
