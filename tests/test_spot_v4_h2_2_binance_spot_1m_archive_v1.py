from __future__ import annotations

from datetime import date
import importlib.util
import pathlib
import sys
import tempfile
import zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
P=ROOT/"scripts"/"spot_v4_h2_2_binance_spot_1m_archive_v1.py"
spec=importlib.util.spec_from_file_location("h22_downloader_tested",P)
assert spec and spec.loader
MOD=importlib.util.module_from_spec(spec); sys.modules[spec.name]=MOD; spec.loader.exec_module(MOD)


def test_checksum_parser_accepts_official_shape():
    raw=b"a"*64+b"  BTCUSDT-1m-2024-01.zip\n"
    assert MOD._parse_checksum(raw,"BTCUSDT-1m-2024-01.zip")=="a"*64


def test_checksum_parser_rejects_filename_mismatch():
    raw=b"b"*64+b"  OTHER.zip\n"
    try:
        MOD._parse_checksum(raw,"BTCUSDT-1m-2024-01.zip")
    except RuntimeError as exc:
        assert "CHECKSUM_FILENAME_MISMATCH" in str(exc)
    else:
        raise AssertionError("checksum filename mismatch must fail")


def test_archive_plan_prefers_monthly_for_full_month_and_daily_for_partial(monkeypatch=None):
    mapping={
      "data/spot/monthly/klines/AAAUSDT/1m/":[
        "data/spot/monthly/klines/AAAUSDT/1m/AAAUSDT-1m-2024-01.zip",
        "data/spot/monthly/klines/AAAUSDT/1m/AAAUSDT-1m-2024-01.zip.CHECKSUM",
        "data/spot/monthly/klines/AAAUSDT/1m/AAAUSDT-1m-2024-02.zip",
      ],
      "data/spot/daily/klines/AAAUSDT/1m/":[
        "data/spot/daily/klines/AAAUSDT/1m/AAAUSDT-1m-2024-01-01.zip",
        "data/spot/daily/klines/AAAUSDT/1m/AAAUSDT-1m-2024-02-01.zip",
        "data/spot/daily/klines/AAAUSDT/1m/AAAUSDT-1m-2024-02-02.zip",
      ],
    }
    old=MOD._list_s3
    MOD._list_s3=lambda *,prefix,delimiter=None,timeout=15,retries=4:(mapping.get(prefix,[]),[])
    try:
        items=MOD._archive_items_for_symbol("AAAUSDT",start=date(2024,1,1),end=date(2024,2,2),timeout=1,retries=1)
    finally:
        MOD._list_s3=old
    assert [(x.cadence,x.period) for x in items]==[
      ("monthly","2024-01"),
      ("daily","2024-02-01"),
      ("daily","2024-02-02"),
    ]


def test_prelisting_absence_does_not_generate_fake_files():
    old=MOD._list_s3
    MOD._list_s3=lambda **kwargs:([],[])
    try:
        items=MOD._archive_items_for_symbol("NEWUSDT",start=date(2024,1,1),end=date(2024,12,31),timeout=1,retries=1)
    finally:
        MOD._list_s3=old
    assert items==[]


def test_archive_item_layout_keeps_year_symbol_and_cadence():
    x=MOD.ArchiveItem(
      "BTCUSDT","monthly","2024-01",2024,
      "data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2024-01.zip",
      "data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-2024-01.zip.CHECKSUM",
      "BTCUSDT-1m-2024-01.zip",
    )
    assert str(x.local_relpath())=="market/binance/spot/raw/klines/1m/2024/BTCUSDT/monthly/BTCUSDT-1m-2024-01.zip"


def test_zip_verifier_accepts_valid_zip_and_rejects_invalid():
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td)
        good=root/"good.zip"
        with zipfile.ZipFile(good,"w") as z:
            z.writestr("x.csv","1,2,3\n")
        MOD._verify_zip(good)
        bad=root/"bad.zip"; bad.write_bytes(b"not-a-zip")
        try:
            MOD._verify_zip(bad)
        except RuntimeError as exc:
            assert "ZIP_INVALID" in str(exc)
        else:
            raise AssertionError("bad zip must fail")
