"""One proof-of-stake block per hour, proposed by a stake-weighted validator and approved by the others."""

import hashlib
import json
from dataclasses import asdict, dataclass, field
from math import isfinite
from random import Random

from src.config import BlockchainSettings
from src.forecasting import parse_timestamp
from src.market import Transaction

# A block is final when validators holding at least two thirds of the total stake approve it.
APPROVAL_THRESHOLD = 2 / 3


@dataclass
class Block:
    hour: int
    timestamp: str
    previous_hash: str
    transactions: list[dict]
    validator_id: str
    attempt: int
    approvals: list[str] = field(default_factory=list)
    hash: str = ""

    def calculate_hash(self) -> str:
        """Hash every field except the hash itself and the approvals, which are given after hashing."""
        payload = {"hour": self.hour, "timestamp": self.timestamp, "previous_hash": self.previous_hash,
                   "transactions": self.transactions, "validator_id": self.validator_id, "attempt": self.attempt}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        return hashlib.sha256(encoded).hexdigest()


def valid_transaction(record: dict, hour: int) -> bool:
    expected_keys = set(Transaction.__dataclass_fields__)
    if set(record) != expected_keys:
        return False
    return (
        record["hour"] == hour and record["market"] in {"p2p", "aggregator"}
        and all(isinstance(record[key], str) and record[key] for key in
                ("transaction_id", "buyer_id", "seller_id"))
        and record["buyer_id"] != record["seller_id"]
        and "external_grid" not in (record["buyer_id"], record["seller_id"])
        and all(isinstance(record[key], (int, float)) and isfinite(record[key]) for key in
                ("quantity_kwh", "price_eur_kwh", "reward_eur"))
        and record["quantity_kwh"] > 0 and record["price_eur_kwh"] >= 0 and record["reward_eur"] >= 0
        and (record["market"] == "p2p" or record["reward_eur"] == 0)
    )


class Blockchain:
    def __init__(self, settings: BlockchainSettings | None = None):
        self.settings = settings or BlockchainSettings()
        count = self.settings.validator_count
        self.validator_ids = [f"validator-{index + 1:02d}" for index in range(count)]
        # Stakes decrease linearly from the first validator (largest) to the last (smallest).
        step = (self.settings.stake_max_eur - self.settings.stake_min_eur) / (count - 1)
        self.initial_stakes = {validator: self.settings.stake_max_eur - step * index
                               for index, validator in enumerate(self.validator_ids)}
        self.stakes = dict(self.initial_stakes)
        self.slashing_events: list[dict] = []
        self.blocks: list[Block] = []

    def select_validator(self, previous_hash: str, hour: int, attempt: int, stakes: dict[str, float]) -> str:
        """Draw the proposer with probability proportional to stake.

        The draw is seeded by the previous block hash, the hour and the attempt number,
        so every validator can recompute it and check that the right proposer was chosen.
        """
        seed_text = f"{previous_hash}:{hour}:{attempt}"
        seed = int(hashlib.sha256(seed_text.encode()).hexdigest(), 16)
        weights = [stakes[validator] for validator in self.validator_ids]
        chosen = Random(seed).choices(self.validator_ids, weights=weights)[0]
        return chosen

    def propose(self, hour: int, timestamp: str, records: list[dict], attempt: int) -> Block:
        """Build the proposer's block for this hour."""
        previous_hash = self.blocks[-1].hash if self.blocks else "0" * 64
        proposer = self.select_validator(previous_hash, hour, attempt, self.stakes)
        block = Block(hour, timestamp, previous_hash, records, proposer, attempt)
        block.hash = block.calculate_hash()
        return block

    def verify_proposal(self, block: Block, agreed_records: list[dict]) -> bool:
        """Checks each validator runs before approving: correct proposer, link, hash and trades.

        ``agreed_records`` are the trades both parties agreed in the market this hour;
        a proposal that adds, drops or changes any of them is refused.
        """
        previous_hash = self.blocks[-1].hash if self.blocks else "0" * 64
        expected_proposer = self.select_validator(previous_hash, block.hour, block.attempt, self.stakes)
        if block.validator_id != expected_proposer:
            return False
        if block.previous_hash != previous_hash:
            return False
        if block.hash != block.calculate_hash():
            return False
        if block.transactions != agreed_records:
            return False
        return True

    def mint_hour(self, hour: int, timestamp: str, transactions: list[Transaction]) -> Block:
        """Propose, approve and append this hour's block; slash proposers whose block is refused."""
        if hour != len(self.blocks):
            raise ValueError("Blocks must represent consecutive hours starting from zero.")
        parse_timestamp(timestamp)
        records = [transaction.as_dict() for transaction in transactions]
        if any(not valid_transaction(record, hour) for record in records):
            raise ValueError("Invalid internal-market transaction.")
        existing_ids = {t["transaction_id"] for b in self.blocks for t in b.transactions}
        new_ids = [t["transaction_id"] for t in records]
        if len(new_ids) != len(set(new_ids)) or existing_ids.intersection(new_ids):
            raise ValueError("Duplicate on-chain transaction ID.")
        for attempt in range(len(self.validator_ids)):
            block = self.propose(hour, timestamp, records, attempt)
            # The proposer signs its own block; every other validator checks it independently.
            approvals = [block.validator_id]
            for validator in self.validator_ids:
                if validator != block.validator_id and self.verify_proposal(block, records):
                    approvals.append(validator)
            approving_stake = sum(self.stakes[validator] for validator in approvals)
            if approving_stake >= APPROVAL_THRESHOLD * sum(self.stakes.values()):
                block.approvals = approvals
                self.blocks.append(block)
                return block
            # Refused proposal: the proposer loses part of its stake and a new proposer is drawn.
            penalty = self.stakes[block.validator_id] * self.settings.slash_fraction
            self.stakes[block.validator_id] -= penalty
            self.slashing_events.append({"hour": hour, "attempt": attempt,
                                         "validator_id": block.validator_id, "amount_eur": penalty})
        raise RuntimeError("No proposal reached the approval threshold; no block was appended.")

    def validate(self, expected_transactions: list[Transaction] | None = None,
                 expected_hours: int | None = None) -> bool:
        """Replay the whole chain: proposer draws, slashing, approvals, hashes, links and trades."""
        try:
            if expected_hours is not None and len(self.blocks) != expected_hours:
                return False
            previous_hash, previous_time = "0" * 64, None
            stakes = dict(self.initial_stakes)
            recorded = {}
            for hour, block in enumerate(self.blocks):
                # Refused proposals of this hour, in order, each slashed the proposer drawn at that attempt.
                hour_events = [e for e in self.slashing_events if e["hour"] == hour]
                for attempt, event in enumerate(hour_events):
                    if event["attempt"] != attempt:
                        return False
                    if event["validator_id"] != self.select_validator(previous_hash, hour, attempt, stakes):
                        return False
                    stakes[event["validator_id"]] -= stakes[event["validator_id"]] * self.settings.slash_fraction
                timestamp = parse_timestamp(block.timestamp)
                if block.hour != hour or block.previous_hash != previous_hash:
                    return False
                if previous_time is not None and timestamp <= previous_time:
                    return False
                if block.attempt != len(hour_events):
                    return False
                if block.validator_id != self.select_validator(previous_hash, hour, block.attempt, stakes):
                    return False
                if block.hash != block.calculate_hash():
                    return False
                approvals = set(block.approvals)
                if len(approvals) != len(block.approvals) or not approvals <= set(self.validator_ids):
                    return False
                if block.validator_id not in approvals:
                    return False
                if sum(stakes[v] for v in approvals) < APPROVAL_THRESHOLD * sum(stakes.values()):
                    return False
                for record in block.transactions:
                    if not valid_transaction(record, hour) or record["transaction_id"] in recorded:
                        return False
                    recorded[record["transaction_id"]] = record
                previous_hash, previous_time = block.hash, timestamp
            if expected_transactions is not None:
                internal = [t for t in expected_transactions if t.market in {"p2p", "aggregator"}]
                expected = {t.transaction_id: t.as_dict() for t in internal}
                if len(expected) != len(internal) or recorded != expected:
                    return False
            return True
        except (ValueError, TypeError, KeyError, AttributeError, IndexError):
            return False

    def as_dict(self) -> dict:
        return {"settings": asdict(self.settings), "validator_ids": self.validator_ids,
                "initial_stakes": self.initial_stakes, "final_stakes": self.stakes,
                "slashing_events": self.slashing_events,
                "blocks": [asdict(block) for block in self.blocks]}
