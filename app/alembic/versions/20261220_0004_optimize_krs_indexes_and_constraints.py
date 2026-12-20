"""optimize krs indexes and add krs_detail nilai check constraint

Revision ID: 20261220_0004
Revises: 20261220_0003
Create Date: 2026-12-20 11:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261220_0004"
down_revision: Union[str, None] = "20261220_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"
    if is_sqlite:
        op.execute(sa.text("PRAGMA foreign_keys = ON;"))

    # 1. Hapus indeks prefix kiri yang redundan:
    #    - ix_krs_nim sudah terwakili oleh uq_krs_nim_semester (nim, semester)
    #    - ix_krs_detail_krs_id sudah terwakili oleh uq_krs_detail_krs_mk (krs_id, kode_mk)
    op.drop_index(op.f("ix_krs_nim"), table_name="krs")
    op.drop_index(op.f("ix_krs_detail_krs_id"), table_name="krs_detail")

    # 2. Tambah covering index pada krs_detail (krs_id, kode_mk, nilai) untuk prasyarat_belum_lulus
    op.create_index(
        op.f("ix_krs_detail_krs_mk_nilai"),
        "krs_detail",
        ["krs_id", "kode_mk", "nilai"],
        unique=False,
    )

    # 3. Tambah CHECK constraint nilai pada krs_detail agar nilai huruf tak valid/lowercase ditolak DB
    with op.batch_alter_table("krs_detail") as batch_op:
        batch_op.create_check_constraint(
            op.f("ck_krs_detail_nilai"),
            "nilai IS NULL OR nilai IN ('A', 'B', 'C', 'D', 'E')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"
    if is_sqlite:
        op.execute(sa.text("PRAGMA foreign_keys = ON;"))

    # 1. Hapus CHECK constraint nilai pada krs_detail
    with op.batch_alter_table("krs_detail") as batch_op:
        batch_op.drop_constraint(op.f("ck_krs_detail_nilai"), type_="check")

    # 2. Hapus covering index krs_detail
    op.drop_index(op.f("ix_krs_detail_krs_mk_nilai"), table_name="krs_detail")

    # 3. Pulihkan indeks sebelumnya agar state identik dengan revisi 20261220_0003
    op.create_index(op.f("ix_krs_detail_krs_id"), "krs_detail", ["krs_id"], unique=False)
    op.create_index(op.f("ix_krs_nim"), "krs", ["nim"], unique=False)
