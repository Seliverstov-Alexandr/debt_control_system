from decimal import Decimal
import pytest
from backend.app.services.scoring_service import (
    get_duration_score,
    get_overdue_share_score,
    calculate_risk_score,
)

## Проверка оценки риска по количеству дней просрочки
@pytest.mark.parametrize(
    "days, expected",
    [
        (0, 0),
        (1, 25),
        (30, 25),
        (31, 50),
        (60, 50),
        (61, 75),
        (90, 75),
        (91, 100),
    ],
)
def test_get_duration_score(days, expected):
    assert get_duration_score(days) == expected

## Проверка оценки риска по доле просроченной задолженности
@pytest.mark.parametrize(
    "share, expected",
    [
        (Decimal("0"), 0),
        (Decimal("1"), 25),
        (Decimal("25"), 25),
        (Decimal("26"), 50),
        (Decimal("50"), 50),
        (Decimal("51"), 75),
        (Decimal("75"), 75),
        (Decimal("76"), 100),
        (Decimal("100"), 100),
    ],
)
def test_get_overdue_share_score(share, expected):
    assert get_overdue_share_score(share) == expected

# Проверка итогового расчёта риска
def test_calculate_risk_score():
    result = calculate_risk_score(
        overdue_share=Decimal("100"),
        max_overdue_days=6,
    )

    assert result == 55

## Проверка обработки отрицательного количества дней
def test_get_duration_score_negative():
    with pytest.raises(ValueError):
        get_duration_score(-1)

## Проверка обработки недопустимой доли просрочки
@pytest.mark.parametrize(
    "share",
    [
        Decimal("-1"),
        Decimal("101"),
    ],
)
def test_get_overdue_share_score_invalid(share):
    with pytest.raises(ValueError):
        get_overdue_share_score(share)
