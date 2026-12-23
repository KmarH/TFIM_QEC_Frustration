"""FROZEN test spec (written 2026-10-28 BEFORE config.q3_scaling.rerun_extension existed) for the
declared extension of the (20, 0.5, 3) re-run by 20 more shards. DECIDED-10 says a cell gets one
re-run, final, no optional stopping; the project lead asked for this extension (2026-10-28), so it
is pre-declared here with a fixed shard count, and is reported as an extension, never as a fix.

SPEC
 X1 `rerun_extension` maps cells to a number of EXTRA shards; only (20, 0.5, 3) -> 20.
 X2 Extension cells are in `rerun` and keep the per-shard budget unchanged (same batch_ice,
    batch_bare, window), so extra shards are the same experiment with fresh seeds.
 X3 `resolve_settings` accepts shards 0..rerun_shards+ext-1 for an extension cell and refuses
    shard rerun_shards+ext; a cell without extension still refuses shard rerun_shards.
 X4 The queue lists the extension shards after the base shards.
"""
import pytest

from config import CONFIG
from scripts import q3_queue
from scripts.run_q3_sweep import resolve_settings

QS = CONFIG.q3_scaling
CELL = (20, 0.5, 3)


def test_x1_declared_extension():
    assert QS.rerun_extension == {CELL: 20}


def test_x2_same_per_shard_budget():
    assert CELL in QS.rerun
    st, _ = resolve_settings(*CELL, {}, None, shard=0)
    st_ext, _ = resolve_settings(*CELL, {}, None, shard=QS.rerun_shards)
    assert st == st_ext
    assert st["traj_ice"] == QS.rerun[CELL]["batch_ice"] and st["batches"] == 1


def test_x3_shard_range():
    last = QS.rerun_shards + QS.rerun_extension[CELL] - 1
    resolve_settings(*CELL, {}, None, shard=last)
    with pytest.raises(ValueError):
        resolve_settings(*CELL, {}, None, shard=last + 1)
    with pytest.raises(ValueError):
        resolve_settings(20, 0.3, 1, {}, None, shard=QS.rerun_shards)


def test_x4_queue_lists_extension():
    jobs = q3_queue.all_jobs()
    c = "20:0.5:3"
    assert f"{c}/s{QS.rerun_shards + 19}" in jobs
    assert f"{c}/s{QS.rerun_shards + 20}" not in jobs
