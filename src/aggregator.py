"""Community-wide merit-order matching using midpoint prices."""

from src.market import Offer, TOLERANCE, Transaction, transfer_energy


def trade_aggregator(offers: list[Offer], hour: int) -> list[Transaction]:
    """Match every remaining surplus with every remaining shortage across the community.

    The local market is the last step before the grid. Offers always lie between the
    export and import tariffs (enforced by MarketSettings), so the bid-ask midpoint pays
    a seller at least the export tariff and costs a buyer at most the import tariff:
    every match beats the grid for both sides, even when the bid is below the ask.
    Bids and asks still set the matching order and the price.

    Returns the aggregator transactions of this hour.
    """
    buyers = sorted((o for o in offers if o.balance_kwh < -TOLERANCE),
                    key=lambda o: (-o.bid_eur_kwh, o.household_id))
    sellers = sorted((o for o in offers if o.balance_kwh > TOLERANCE),
                     key=lambda o: (o.ask_eur_kwh, o.household_id))
    transactions = []
    seller_index = 0
    for buyer in buyers:
        while buyer.balance_kwh < -TOLERANCE and seller_index < len(sellers):
            seller = sellers[seller_index]
            quantity = min(-buyer.balance_kwh, seller.balance_kwh)
            transfer_energy(buyer, seller, quantity)
            transactions.append(Transaction(
                f"agg-{hour:03d}-{len(transactions):05d}", hour, "aggregator",
                seller.household_id, buyer.household_id, quantity,
                (buyer.bid_eur_kwh + seller.ask_eur_kwh) / 2,
            ))
            if seller.balance_kwh <= TOLERANCE:
                seller_index += 1
    return transactions
