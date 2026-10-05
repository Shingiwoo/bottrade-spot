# Account Performance UI Reporting V2

Status: **SOURCE ACCEPTANCE / PRODUCTION DEPLOY PENDING**

## Tujuan

Melengkapi presentation layer Account Performance V2 tanpa mengubah accounting,
BS, READY, PAPER, Telegram, BE, atau live-order authority.

UI V2 memakai hanya endpoint /api/v2/account/performance, yang sudah dibangun
dari local SQLite daily primitives + current NAV. Browser tidak melakukan query
langsung ke Binance.

## Komponen

1. Summary Hari Ini / Minggu Ini / Bulan Ini tetap canonical dari backend.
2. Cumulative Realized PnL dari daily_trade_series.
3. Laporan Harian: date WIB, realized PnL, sell fills, daily WR, trading fees,
   deposit, cash-out/WD.
4. Laporan Mingguan: minggu berjalan, minggu sebelumnya, WoW realized-PnL
   delta, breakdown 7 hari.
5. Laporan Bulanan: kalender WIB, realized PnL per tanggal, sell-fill count.
6. Portfolio Allocation: Available Cash vs Held Assets terhadap current NAV.

## Accounting semantics

- Deposit bukan trading profit.
- Withdrawal / fiat cash-out bukan trading loss.
- Cumulative curve menjumlah net_realized_trading_result_usdt yang tersedia
  pada local daily ledger; ini bukan Binance 360-day cumulative return.
- Weekly/monthly presentation adalah local derivation dari daily primitives dan
  tidak melakukan Binance history query.
- Tanggal/periode memakai WIB.

## Binance API boundary

UI Reporting V2 tidak menambah Daily Account Snapshot. Dokumentasi Binance saat
implementasi mencatat endpoint /sapi/v1/accountSnapshot berbobot IP weight 2400
dan hanya mendukung query dalam satu bulan. Account UI tetap mengonsumsi
read-model lokal yang sudah di-refresh Account Performance V2.

## Safety

decision_authority = NONE
execution_effect = NONE
BS mutation = NO
READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO

## Validation

Required before production deployment:

- Account UI V1 regression PASS.
- Reporting V2 UI tests PASS.
- Account V2 read-model/P6 integration regression PASS.
- JavaScript syntax PASS.
- exact Git SHA deployment into a new presentation release;
- previous presentation target captured for rollback;
- /api/v2/account/performance remains V2/FRESH after Web restart.
