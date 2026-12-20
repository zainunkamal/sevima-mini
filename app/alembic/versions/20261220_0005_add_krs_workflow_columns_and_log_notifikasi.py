"""add krs workflow columns, optimistic locking, krs_log, and notifikasi

Revision ID: 20261220_0005
Revises: 20261220_0004
Create Date: 2026-12-20 16:45:00.000000

"""
from contextlib import contextmanager
from typing import Iterator, Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261220_0005"
down_revision: Union[str, None] = "20261220_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


@contextmanager
def _sqlite_disable_fk_for_batch() -> Iterator[bool]:
    """Menonaktifkan PRAGMA foreign_keys sementara di SQLite saat batch copy-and-move.

    Tanpa ini, DROP TABLE krs oleh Alembic saat batch_alter_table akan memicu
    ON DELETE CASCADE pada krs_detail dan menghapus seluruh data anak.
    Di luar SQLite (mis. MySQL), helper ini menjadi no-op.
    """
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"
    if not is_sqlite:
        yield False
        return

    is_offline = op.get_context().as_sql
    if is_offline:
        op.execute(sa.text("PRAGMA foreign_keys = OFF;"))
        try:
            yield True
        finally:
            op.execute(sa.text("PRAGMA foreign_keys = ON;"))
        return

    # SQLite mengabaikan PRAGMA foreign_keys jika dijalankan di dalam transaksi aktif.
    bind.commit()
    bind.exec_driver_sql("PRAGMA foreign_keys = OFF")
    try:
        yield True
    finally:
        bind.commit()
        bind.exec_driver_sql("PRAGMA foreign_keys = ON")
        violations = bind.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise RuntimeError(
                f"Pelanggaran integritas foreign key setelah migrasi krs: {violations}"
            )


def upgrade() -> None:
    # 1. Tambah kolom penguncian optimis & audit workflow pada tabel krs.
    #    Di SQLite, ALTER TABLE ADD COLUMN menolak default non-konstan (CURRENT_TIMESTAMP),
    #    sehingga recreate="always" menggunakan mekanisme batch copy-and-move milik Alembic
    #    dengan PRAGMA foreign_keys dimatikan sementara agar data krs_detail tidak terhapus.
    with _sqlite_disable_fk_for_batch() as is_sqlite:
        with op.batch_alter_table(
            "krs",
            recreate="always" if is_sqlite else "auto",
        ) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "version", sa.Integer(), server_default=sa.text("1"), nullable=False
                )
            )
            batch_op.add_column(
                sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True)
            )
            batch_op.add_column(
                sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True)
            )
            batch_op.add_column(
                sa.Column(
                    "diubah_pada",
                    sa.DateTime(timezone=True),
                    server_default=sa.func.current_timestamp(),
                    nullable=False,
                )
            )
            batch_op.add_column(sa.Column("catatan_revisi", sa.Text(), nullable=True))

    # 2. Buat tabel krs_log (riwayat audit transisi KRS, merujuk ke krs.id)
    op.create_table(
        "krs_log",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("krs_id", sa.Integer(), nullable=False),
        sa.Column("aksi", sa.String(length=30), nullable=False),
        sa.Column("oleh", sa.String(length=50), nullable=False),
        sa.Column("catatan", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["krs_id"],
            ["krs.id"],
            name=op.f("fk_krs_log_krs_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_krs_log")),
    )
    op.create_index(op.f("ix_krs_log_krs_id"), "krs_log", ["krs_id"], unique=False)

    # 3. Buat tabel notifikasi (notifikasi ke mahasiswa, merujuk ke calon_mahasiswa.nim)
    op.create_table(
        "notifikasi",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nim", sa.String(length=20), nullable=False),
        sa.Column("pesan", sa.Text(), nullable=False),
        sa.Column(
            "dibaca",
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.current_timestamp(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["nim"],
            ["calon_mahasiswa.nim"],
            name=op.f("fk_notifikasi_nim"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifikasi")),
    )
    op.create_index(op.f("ix_notifikasi_nim"), "notifikasi", ["nim"], unique=False)


def downgrade() -> None:
    # 1. Hapus tabel child terlebih dahulu (tanpa drop_index terpisah pada kolom FK
    #    agar aman di MySQL InnoDB maupun SQLite).
    op.drop_table("notifikasi")
    op.drop_table("krs_log")

    # 2. Hapus kolom-kolom baru dari tabel krs secara aman di SQLite (render_as_batch) & MySQL
    with _sqlite_disable_fk_for_batch() as is_sqlite:
        with op.batch_alter_table(
            "krs",
            recreate="always" if is_sqlite else "auto",
        ) as batch_op:
            batch_op.drop_column("catatan_revisi")
            batch_op.drop_column("diubah_pada")
            batch_op.drop_column("approved_at")
            batch_op.drop_column("submitted_at")
            batch_op.drop_column("version")
