# Audit — testnet-grinder (PHANTOM)

Lokasi sumber: `apps/testnet-grinder/`
Audit & refactor: 2026-05-21 (input zip stamp 2026-05-20)

Dokumen audit lengkap + changelog hidup bersama kode:

- @apps/testnet-grinder/AUDIT.md — temuan v2.0 + alasan setiap perubahan
- @apps/testnet-grinder/CHANGELOG.md — daftar konkret apa yang berubah
- @apps/testnet-grinder/README.md — quick start v2.1

Halaman ini hanya pointer + ringkasan satu paragraf.

## Ringkasan

PHANTOM v2.0 dirilis dengan dua codebase paralel (stack lama `daemon.py + src/{core,browser,wallet,game,social,monitor,notify}` + stack baru `main.py + src/{agents,orchestrator,tools,utils,memory,strategy,llm}`). v2.1 menghapus stack lama, mengarsipkan 30+ script eksplorasi root-level, dan menambah enam komponen baru: multi-provider LLM client (`src/llm/providers.py`), encrypted wallet keystore (`src/utils/wallet_security.py`), structured error hierarchy (`src/utils/errors.py`), async retry decorator (`src/utils/retry.py`), x1-style self-audit (`src/strategy/audit.py`), x3-style debug payload (`src/utils/debug.py`), dan SUPERAGENT 3-block cycle log format (`src/utils/cycle_format.py`). Suite test naik dari ~35 → 71, semua lulus. Tidak ada perubahan pada strategy engine, SQLite schema, agent lifecycle, atau selector logic.
