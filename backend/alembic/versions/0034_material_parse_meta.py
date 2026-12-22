"""meeting_materials.parse_meta (图片识别元信息)

材料解析新增图片识别（阶段一 BYOK 多模态），结果需要落库以便前端提示
「已识别 N 张图片」并支持排查。结构示例：

    {"vision_ocr": {"status": "ok", "found": 3, "recognized": 2,
                    "skipped": 1, "error": null}}

列可空：存量材料与未开启图片识别时为 NULL，前端按「无提示」处理。

Revision ID: 0034_material_parse_meta
Revises: 0033_agent_pending_unique
Create Date: 2026-12-22

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0034_material_parse_meta"
down_revision: str | None = "0033_agent_pending_unique"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "meeting_materials",
        sa.Column(
            "parse_meta",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("meeting_materials", "parse_meta")
