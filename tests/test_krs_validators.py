"""Unit test untuk Chain of Responsibility validator KRS (app/services/krs_validators.py)."""

import ast
import unittest
from dataclasses import FrozenInstanceError
from datetime import time
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.krs import KRS, KRSDetail, KRSStatus, MataKuliah, SkalaNilai
from app.models.pmb import CalonMahasiswa, ProgramStudi
from app.services.krs_validators import (
    MAX_SKS,
    ConflictValidator,
    DuplicateValidator,
    KRSContext,
    PrerequisiteValidator,
    SKSValidator,
    ValidationResult,
    Validator,
    build_chain,
    create_default_krs_validators,
)


def _make_mk(
    kode_mk: str,
    nama: str,
    sks: int = 3,
    hari: int = 1,
    jam_mulai: time = time(8, 0),
    jam_selesai: time = time(10, 30),
) -> MataKuliah:
    return MataKuliah(
        kode_mk=kode_mk,
        nama=nama,
        sks=sks,
        hari=hari,
        jam_mulai=jam_mulai,
        jam_selesai=jam_selesai,
    )


class TestKRSValidators(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite:///:memory:")

        @event.listens_for(self.engine, "connect")
        def _enable_fk(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()

        self.query_log: list[str] = []

        @event.listens_for(self.engine, "before_cursor_execute")
        def _log_sql(_conn, _cursor, statement, _params, _context, _executemany):
            self.query_log.append(statement)

        self._seed_base_data()
        self.query_log.clear()

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def _seed_base_data(self) -> None:
        self.db.add_all(
            [
                SkalaNilai(huruf="A", bobot=4),
                SkalaNilai(huruf="B", bobot=3),
                SkalaNilai(huruf="C", bobot=2),
                SkalaNilai(huruf="D", bobot=1),
                SkalaNilai(huruf="E", bobot=0),
            ]
        )
        prodi = ProgramStudi(kode="001", nama="Teknik Informatika", fakultas="FTI")
        self.db.add(prodi)
        self.db.flush()

        self.mhs = CalonMahasiswa(
            nama_lengkap="Budi Santoso",
            email="budi@example.com",
            phone="081234567890",
            program_studi_id=prodi.id,
            status="approved",
            nim="20240010001",
        )
        self.db.add(self.mhs)

        self.mk_algo = _make_mk("IF101", "Algoritma", 3, 1, time(8, 0), time(10, 30))
        self.mk_sd = _make_mk("IF201", "Struktur Data", 3, 2, time(8, 0), time(10, 30))
        self.mk_kal1 = _make_mk("MT101", "Kalkulus 1", 3, 1, time(10, 30), time(12, 30))
        self.mk_kal2 = _make_mk("MT201", "Kalkulus 2", 3, 3, time(13, 0), time(15, 30))
        self.mk_bd = _make_mk("IF202", "Basis Data", 3, 4, time(10, 0), time(11, 30))
        self.mk_stat = _make_mk("MT202", "Statistika", 2, 4, time(11, 30), time(13, 10))
        self.mk_overlap = _make_mk("IF203", "Jaringan Komputer", 3, 1, time(9, 30), time(11, 30))

        self.db.add_all(
            [
                self.mk_algo,
                self.mk_sd,
                self.mk_kal1,
                self.mk_kal2,
                self.mk_bd,
                self.mk_stat,
                self.mk_overlap,
            ]
        )
        self.db.flush()

        self.mk_sd.prasyarat.append(self.mk_algo)
        self.mk_kal2.prasyarat.append(self.mk_kal1)
        self.db.commit()

    def _ctx(self, existing: list[MataKuliah], new_course: MataKuliah, semester: str = "20251") -> KRSContext:
        return KRSContext(
            nim=self.mhs.nim,
            semester=semester,
            existing=existing,
            new_course=new_course,
            db=self.db,
        )

    # ------------------------------------------------------------------
    # 1. Struktur dasar, immutability, konstanta, & bebas FastAPI
    # ------------------------------------------------------------------
    def test_validation_result_is_frozen_and_default_message(self) -> None:
        res = ValidationResult(ok=True)
        self.assertTrue(res.ok)
        self.assertEqual(res.message, "")
        with self.assertRaises(FrozenInstanceError):
            res.ok = False  # type: ignore[misc]

    def test_max_sks_constant_and_no_fastapi_dependency(self) -> None:
        self.assertEqual(MAX_SKS, 24)
        source = Path("app/services/krs_validators.py").read_text(encoding="utf-8")
        tree = ast.parse(source)

        # Pastikan tidak ada import fastapi/starlette/http
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn("fastapi", alias.name.lower())
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotIn("fastapi", node.module.lower())

        # Pastikan angka literal 24 hanya muncul 1 kali (di konstanta MAX_SKS)
        literal_24_count = sum(
            1
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and node.value == 24 and not isinstance(node.value, bool)
        )
        self.assertEqual(literal_24_count, 1)

    # ------------------------------------------------------------------
    # 2. DuplicateValidator
    # ------------------------------------------------------------------
    def test_duplicate_validator_rejects_existing_course(self) -> None:
        v = DuplicateValidator()
        res = v.validate(self._ctx([self.mk_algo], self.mk_algo))
        self.assertFalse(res.ok)
        self.assertIn("Algoritma", res.message)
        self.assertIn("IF101", res.message)
        self.assertIn("sudah ada di KRS", res.message)
        self.assertEqual(len(self.query_log), 0)

    def test_duplicate_validator_allows_new_course(self) -> None:
        v = DuplicateValidator()
        res = v.validate(self._ctx([self.mk_algo], self.mk_bd))
        self.assertTrue(res.ok)
        self.assertEqual(len(self.query_log), 0)

    # ------------------------------------------------------------------
    # 3. SKSValidator
    # ------------------------------------------------------------------
    def test_sks_validator_allows_exact_max_sks(self) -> None:
        # 7 MK x 3 SKS = 21 SKS + 3 SKS = tepat 24 SKS -> diizinkan
        existing = [_make_mk(f"MK{i:02d}", f"MK {i}", sks=3, hari=(i % 6) + 1) for i in range(7)]
        v = SKSValidator()
        res = v.validate(self._ctx(existing, self.mk_bd))
        self.assertTrue(res.ok)
        self.assertEqual(len(self.query_log), 0)

    def test_sks_validator_rejects_above_max_sks(self) -> None:
        # 8 MK x 3 SKS = 24 SKS + 3 SKS = 27 SKS > 24 -> ditolak
        existing = [_make_mk(f"MK{i:02d}", f"MK {i}", sks=3, hari=(i % 6) + 1) for i in range(8)]
        v = SKSValidator()
        res = v.validate(self._ctx(existing, self.mk_bd))
        self.assertFalse(res.ok)
        self.assertIn("27", res.message)
        self.assertIn(str(MAX_SKS), res.message)
        self.assertEqual(len(self.query_log), 0)

    # ------------------------------------------------------------------
    # 4. PrerequisiteValidator
    # ------------------------------------------------------------------
    def test_prerequisite_validator_rejects_unmet_prerequisite_in_single_query(self) -> None:
        v = PrerequisiteValidator()
        self.query_log.clear()
        res = v.validate(self._ctx([], self.mk_sd, semester="20251"))
        self.assertFalse(res.ok)
        self.assertIn("Prasyarat tidak terpenuhi", res.message)
        self.assertIn("Algoritma", res.message)
        self.assertEqual(len(self.query_log), 1)

    def test_prerequisite_validator_allows_when_passed_in_prior_semester(self) -> None:
        krs_lama = KRS(nim=self.mhs.nim, semester="20242", status=KRSStatus.APPROVED)
        krs_lama.details.append(KRSDetail(kode_mk="IF101", nilai="C"))
        self.db.add(krs_lama)
        self.db.commit()

        v = PrerequisiteValidator()
        self.query_log.clear()
        res = v.validate(self._ctx([], self.mk_sd, semester="20251"))
        self.assertTrue(res.ok)
        self.assertEqual(len(self.query_log), 1)

    # ------------------------------------------------------------------
    # 5. ConflictValidator
    # ------------------------------------------------------------------
    def test_conflict_validator_detects_overlapping_schedule_same_day(self) -> None:
        v = ConflictValidator()
        res = v.validate(self._ctx([self.mk_algo], self.mk_overlap))
        self.assertFalse(res.ok)
        self.assertIn("Senin", res.message)
        self.assertIn("Algoritma", res.message)
        self.assertIn("Jaringan Komputer", res.message)
        self.assertEqual(len(self.query_log), 0)

    def test_conflict_validator_allows_contiguous_schedule_exact_boundary(self) -> None:
        # Basis Data selesai 11:30, Statistika mulai 11:30 pada hari Kamis (4) -> TIDAK bentrok
        v = ConflictValidator()
        res_forward = v.validate(self._ctx([self.mk_bd], self.mk_stat))
        res_reverse = v.validate(self._ctx([self.mk_stat], self.mk_bd))
        self.assertTrue(res_forward.ok)
        self.assertTrue(res_reverse.ok)
        self.assertEqual(len(self.query_log), 0)

    def test_conflict_validator_allows_same_time_different_day(self) -> None:
        # Algoritma Senin 08:00-10:30, Struktur Data Selasa 08:00-10:30 -> TIDAK bentrok
        v = ConflictValidator()
        res = v.validate(self._ctx([self.mk_algo], self.mk_sd))
        self.assertTrue(res.ok)

    # ------------------------------------------------------------------
    # 6. build_chain, create_default_krs_validators, & Fail-Fast order
    # ------------------------------------------------------------------
    def test_build_chain_empty_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_chain([])

    def test_default_validator_order(self) -> None:
        validators = create_default_krs_validators()
        self.assertEqual(
            [type(v) for v in validators],
            [DuplicateValidator, SKSValidator, PrerequisiteValidator, ConflictValidator],
        )

    def test_chain_fail_fast_stops_at_duplicate_with_zero_db_queries(self) -> None:
        # Melanggar Duplicate + SKS (>24) + Prerequisite + Conflict sekaligus
        existing = [
            self.mk_sd,
            *[_make_mk(f"EX{i}", f"Extra {i}", sks=4, hari=6) for i in range(6)],
        ]  # total 27 + 3 = 30 SKS, duplikat IF201, belum lulus IF101, bentrok hari/jam
        chain = build_chain(create_default_krs_validators())
        self.query_log.clear()
        res = chain.validate(self._ctx(existing, self.mk_sd))
        self.assertFalse(res.ok)
        self.assertIn("sudah ada di KRS", res.message)
        self.assertEqual(len(self.query_log), 0)

    def test_chain_fail_fast_stops_at_sks_with_zero_db_queries(self) -> None:
        # Bukan duplikat, tapi SKS 24 + 3 = 27 > 24, sekaligus prasyarat belum lulus
        existing = [_make_mk(f"EX{i}", f"Extra {i}", sks=4, hari=(i % 6) + 1) for i in range(6)]
        chain = build_chain(create_default_krs_validators())
        self.query_log.clear()
        res = chain.validate(self._ctx(existing, self.mk_sd))
        self.assertFalse(res.ok)
        self.assertIn("Total SKS 27 melebihi batas 24", res.message)
        self.assertEqual(len(self.query_log), 0)

    def test_chain_fail_fast_stops_at_prerequisite_before_conflict(self) -> None:
        # Bukan duplikat, SKS aman, tapi prasyarat belum lulus DAN jadwal bentrok pada hari Selasa 08:00-10:30
        bentrok_selasa = _make_mk("XX99", "MK Bentrok Selasa", 3, 2, time(8, 30), time(10, 0))
        chain = build_chain(create_default_krs_validators())
        self.query_log.clear()
        res = chain.validate(self._ctx([bentrok_selasa], self.mk_sd))
        self.assertFalse(res.ok)
        self.assertIn("Prasyarat tidak terpenuhi: Algoritma", res.message)
        self.assertEqual(len(self.query_log), 1)

    def test_chain_reaches_conflict_when_first_three_pass(self) -> None:
        # Lulus Algoritma di semester sebelumnya, tapi jadwal Struktur Data bentrok di Selasa
        krs_lama = KRS(nim=self.mhs.nim, semester="20242", status=KRSStatus.APPROVED)
        krs_lama.details.append(KRSDetail(kode_mk="IF101", nilai="A"))
        self.db.add(krs_lama)
        self.db.commit()

        bentrok_selasa = _make_mk("XX99", "MK Bentrok Selasa", 3, 2, time(8, 30), time(10, 0))
        chain = build_chain(create_default_krs_validators())
        self.query_log.clear()
        res = chain.validate(self._ctx([bentrok_selasa], self.mk_sd))
        self.assertFalse(res.ok)
        self.assertIn("Jadwal bentrok pada hari Selasa", res.message)
        self.assertIn("Struktur Data", res.message)
        self.assertIn("MK Bentrok Selasa", res.message)
        self.assertEqual(len(self.query_log), 1)

    def test_chain_passes_when_all_four_rules_satisfied(self) -> None:
        krs_lama = KRS(nim=self.mhs.nim, semester="20242", status=KRSStatus.APPROVED)
        krs_lama.details.append(KRSDetail(kode_mk="IF101", nilai="B"))
        self.db.add(krs_lama)
        self.db.commit()

        chain = build_chain(create_default_krs_validators())
        self.query_log.clear()
        res = chain.validate(self._ctx([self.mk_bd, self.mk_stat], self.mk_sd))
        self.assertTrue(res.ok)
        self.assertEqual(res.message, "")
        self.assertEqual(len(self.query_log), 1)

    def test_set_next_returns_next_validator_for_fluent_chaining(self) -> None:
        class PassValidator(Validator):
            def _check(self, ctx: KRSContext) -> ValidationResult:
                return ValidationResult(ok=True)

        v1, v2, v3 = PassValidator(), PassValidator(), PassValidator()
        returned = v1.set_next(v2)
        self.assertIs(returned, v2)
        returned2 = returned.set_next(v3)
        self.assertIs(returned2, v3)


if __name__ == "__main__":
    unittest.main()
