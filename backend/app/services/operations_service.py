import csv
import io
import math
from datetime import datetime

from sqlalchemy import and_, asc, desc, func
from sqlmodel import Session, select

from app.models.operation import Operation


def _sanitize_csv_cell(value: str) -> str:
    if value and value[0] in ("=", "+", "-", "@"):
        return f"'{value}"
    return value


def _build_filters(
    *,
    user_id: int,
    start_date: datetime | None,
    end_date: datetime | None,
    asset: str | None,
    market: str | None,
    result: str | None,
):
    predicates = [Operation.user_id == user_id]
    if start_date is not None:
        predicates.append(Operation.occurred_at >= start_date)
    if end_date is not None:
        predicates.append(Operation.occurred_at <= end_date)
    if asset:
        predicates.append(func.lower(Operation.asset) == asset.lower())
    if market:
        predicates.append(Operation.market == market)
    if result == "lucro":
        predicates.append(Operation.result_amount > 0)
    if result == "prejuizo":
        predicates.append(Operation.result_amount < 0)
    return and_(*predicates)


def list_operations(
    *,
    session: Session,
    user_id: int,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    asset: str | None = None,
    market: str | None = None,
    result: str | None = None,
    sort_by: str = "date",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> dict:
    where_clause = _build_filters(
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        asset=asset,
        market=market,
        result=result,
    )

    sort_columns = {
        "date": Operation.occurred_at,
        "asset": Operation.asset,
        "market": Operation.market,
        "result": Operation.result_amount,
    }
    sort_column = sort_columns.get(sort_by, Operation.occurred_at)
    ordering = asc(sort_column) if sort_order == "asc" else desc(sort_column)

    total = session.exec(select(func.count()).select_from(Operation).where(where_clause)).one()
    total_pages = max(math.ceil(total / page_size), 1)
    offset = (page - 1) * page_size

    rows = session.exec(
        select(Operation)
        .where(where_clause)
        .order_by(ordering, desc(Operation.id))
        .offset(offset)
        .limit(page_size)
    ).all()

    items = [
        {
            "id": row.id,
            "userId": row.user_id,
            "date": row.occurred_at.isoformat(),
            "asset": row.asset,
            "market": row.market,
            "type": row.operation_type,
            "entry": row.entry_price,
            "exit": row.exit_price,
            "result": row.result_amount,
            "agentResponsible": row.agent_responsible,
            "agentRecommendation": row.agent_recommendation,
        }
        for row in rows
    ]

    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
    }


def export_operations_csv(
    *,
    session: Session,
    user_id: int,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    asset: str | None = None,
    market: str | None = None,
    result: str | None = None,
    sort_by: str = "date",
    sort_order: str = "desc",
) -> str:
    data = list_operations(
        session=session,
        user_id=user_id,
        start_date=start_date,
        end_date=end_date,
        asset=asset,
        market=market,
        result=result,
        sort_by=sort_by,
        sort_order=sort_order,
        page=1,
        page_size=10000,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "date",
            "asset",
            "market",
            "type",
            "entry",
            "exit",
            "result",
            "agent_responsible",
            "agent_recommendation",
        ]
    )

    for item in data["items"]:
        writer.writerow(
            [
                item["date"],
                _sanitize_csv_cell(str(item["asset"])),
                _sanitize_csv_cell(str(item["market"])),
                _sanitize_csv_cell(str(item["type"])),
                item["entry"],
                item["exit"],
                item["result"],
                _sanitize_csv_cell(str(item["agentResponsible"] or "")),
                _sanitize_csv_cell(str(item["agentRecommendation"] or "")),
            ]
        )

    return output.getvalue()
