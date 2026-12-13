
"""Add model constraints and restrict deletes

Revision ID: 397d29cdccf8
Revises: 64026511559d
Create Date: 2026-12-08 20:03:39.125807

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '397d29cdccf8'
down_revision: Union[str, Sequence[str], None] = '64026511559d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Применение новых ограничений."""

    # 1. Запрещаем каскадное удаление связанных финансовых записей.

    op.drop_constraint(
        'contracts_counterparty_id_fkey',
        'contracts',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'fk_contracts_counterparty_id_counterparties',
        'contracts',
        'counterparties',
        ['counterparty_id'],
        ['id'],
        ondelete='RESTRICT'
    )

    op.drop_constraint(
        'invoices_contract_id_fkey',
        'invoices',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'fk_invoices_contract_id_contracts',
        'invoices',
        'contracts',
        ['contract_id'],
        ['id'],
        ondelete='RESTRICT'
    )

    op.drop_constraint(
        'payments_invoice_id_fkey',
        'payments',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'fk_payments_invoice_id_invoices',
        'payments',
        'invoices',
        ['invoice_id'],
        ['id'],
        ondelete='RESTRICT'
    )

    op.drop_constraint(
        'risk_scores_counterparty_id_fkey',
        'risk_scores',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'fk_risk_scores_counterparty_id_counterparties',
        'risk_scores',
        'counterparties',
        ['counterparty_id'],
        ['id'],
        ondelete='RESTRICT'
    )

    # 2. Добавляем проверки корректности сумм.

    op.create_check_constraint(
        'ck_contracts_amount_positive',
        'contracts',
        'amount > 0'
    )

    op.create_check_constraint(
        'ck_invoices_amount_positive',
        'invoices',
        'amount > 0'
    )

    op.create_check_constraint(
        'ck_payments_amount_positive',
        'payments',
        'amount > 0'
    )

    # 3. Проверяем корректность дат счёта.

    op.create_check_constraint(
        'ck_invoices_date_valid',
        'invoices',
        'due_date >= issue_date'
    )

    # 4. Проверяем диапазон и уровень риска.

    op.create_check_constraint(
        'ck_risk_score_range',
        'risk_scores',
        'score >= 0 AND score <= 100'
    )

    op.create_check_constraint(
        'ck_risk_level_valid',
        'risk_scores',
        "risk_level IN ('Низкий', 'Средний', 'Высокий')"
    )

    # 5. Переводим дату расчёта риска на хранение с часовым поясом.
    # Существующие значения интерпретируются как время UTC.

    op.alter_column(
        'risk_scores',
        'calculated_at',
        existing_type=postgresql.TIMESTAMP(timezone=False),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        postgresql_using="calculated_at AT TIME ZONE 'UTC'"
    )


def downgrade() -> None:
    """Откат изменений миграции."""

    # 1. Удаляем добавленные проверки.

    op.drop_constraint(
        'ck_risk_level_valid',
        'risk_scores',
        type_='check'
    )

    op.drop_constraint(
        'ck_risk_score_range',
        'risk_scores',
        type_='check'
    )

    op.drop_constraint(
        'ck_invoices_date_valid',
        'invoices',
        type_='check'
    )

    op.drop_constraint(
        'ck_payments_amount_positive',
        'payments',
        type_='check'
    )

    op.drop_constraint(
        'ck_invoices_amount_positive',
        'invoices',
        type_='check'
    )

    op.drop_constraint(
        'ck_contracts_amount_positive',
        'contracts',
        type_='check'
    )

    # 2. Возвращаем прежний тип даты.

    op.alter_column(
        'risk_scores',
        'calculated_at',
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(timezone=False),
        existing_nullable=False,
        postgresql_using="calculated_at AT TIME ZONE 'UTC'"
    )

    # 3. Восстанавливаем прежние внешние ключи с CASCADE.

    op.drop_constraint(
        'fk_risk_scores_counterparty_id_counterparties',
        'risk_scores',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'risk_scores_counterparty_id_fkey',
        'risk_scores',
        'counterparties',
        ['counterparty_id'],
        ['id'],
        ondelete='CASCADE'
    )

    op.drop_constraint(
        'fk_payments_invoice_id_invoices',
        'payments',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'payments_invoice_id_fkey',
        'payments',
        'invoices',
        ['invoice_id'],
        ['id'],
        ondelete='CASCADE'
    )

    op.drop_constraint(
        'fk_invoices_contract_id_contracts',
        'invoices',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'invoices_contract_id_fkey',
        'invoices',
        'contracts',
        ['contract_id'],
        ['id'],
        ondelete='CASCADE'
    )

    op.drop_constraint(
        'fk_contracts_counterparty_id_counterparties',
        'contracts',
        type_='foreignkey'
    )
    op.create_foreign_key(
        'contracts_counterparty_id_fkey',
        'contracts',
        'counterparties',
        ['counterparty_id'],
        ['id'],
        ondelete='CASCADE'
    )
