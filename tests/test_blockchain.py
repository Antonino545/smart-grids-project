from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from config.settings import BlockchainSettings
from src.blockchain import Blockchain
from src.market import Transaction


def test_ten_validators_pos_linkage_exact_coverage_and_tamper_detection():
    chain = Blockchain()
    assert len(chain.validator_ids) == 10
    trades = [Transaction("t1", 0, "p2p", "S", "B", 2, .15, .02)]
    chain.mint_hour(0, "2026-06-15T00:00:00+02:00", trades)
    chain.mint_hour(1, "2026-06-15T01:00:00+02:00", [])
    assert chain.blocks[1].previous_hash == chain.blocks[0].hash
    # Every honest validator approves the proposal.
    assert all(sorted(b.approvals) == sorted(chain.validator_ids) for b in chain.blocks)
    assert chain.validate(trades, 2)
    altered = deepcopy(chain)
    altered.blocks[0].transactions[0]["quantity_kwh"] += 1
    assert not altered.validate(trades, 2)
    assert not chain.validate([], 2)
    with pytest.raises(ValueError, match="Duplicate"):
        Blockchain().mint_hour(0, chain.blocks[0].timestamp, trades + trades)


def test_wrong_proposer_or_missing_approvals_are_rejected():
    chain = Blockchain()
    chain.mint_hour(0, "2026-06-15T00:00:00+02:00", [])
    wrong_proposer = deepcopy(chain)
    block = wrong_proposer.blocks[0]
    block.validator_id = next(v for v in wrong_proposer.validator_ids if v != block.validator_id)
    block.hash = block.calculate_hash()
    assert not wrong_proposer.validate([], 1)
    too_few = deepcopy(chain)
    too_few.blocks[0].approvals = too_few.blocks[0].approvals[:3]
    assert not too_few.validate([], 1)


def test_stakes_decrease_linearly_and_weight_the_proposer_draw():
    chain = Blockchain(BlockchainSettings(validator_count=10, stake_min_eur=10, stake_max_eur=100))
    stakes = [chain.initial_stakes[v] for v in chain.validator_ids]
    assert stakes == pytest.approx([100, 90, 80, 70, 60, 50, 40, 30, 20, 10])
    draws = Counter(chain.select_validator("0" * 64, hour, 0, chain.initial_stakes) for hour in range(5000))
    assert draws["validator-01"] > 3 * draws["validator-10"]


def test_24_hour_chain_and_structural_validation():
    chain = Blockchain()
    start = datetime(2026, 6, 15, tzinfo=timezone.utc)
    for hour in range(24):
        chain.mint_hour(hour, (start + timedelta(hours=hour)).isoformat(), [])
    assert chain.validate([], 24)
    assert len({b.validator_id for b in chain.blocks}) > 1
    chain.blocks[-1].previous_hash = "f" * 64
    assert not chain.validate([], 24)


def test_dishonest_proposer_is_slashed_and_another_validator_mints_the_block():
    chain = Blockchain()
    trades = [Transaction("t1", 0, "p2p", "S", "B", 2, .15, .02)]
    honest_propose = chain.propose

    def tampering_propose(hour, timestamp, records, attempt):
        block = honest_propose(hour, timestamp, records, attempt)
        if attempt == 0:
            # The first proposer inflates a trade; the other validators must refuse it.
            block.transactions = deepcopy(block.transactions)
            block.transactions[0]["quantity_kwh"] *= 10
            block.hash = block.calculate_hash()
        return block

    chain.propose = tampering_propose
    chain.mint_hour(0, "2026-06-15T00:00:00+02:00", trades)
    assert len(chain.slashing_events) == 1
    cheater = chain.slashing_events[0]["validator_id"]
    assert chain.stakes[cheater] == pytest.approx(chain.initial_stakes[cheater] * 0.5)
    assert chain.blocks[0].attempt == 1
    assert chain.blocks[0].transactions[0]["quantity_kwh"] == 2
    assert chain.validate(trades, 1)
