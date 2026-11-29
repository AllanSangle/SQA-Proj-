"""Pytest cases T1-T30 for the backend.
From the app directory: python -m pytest tests/test_backend.py -v
"""

from copy import deepcopy

import pytest

from backend import (
    FileHandler,
    FailedConstraintLog,
    UserAccountsFile,
    AvailableGamesFile,
    GameCollectionFile,
    MergedDailyTransactions,
)


@pytest.fixture
def backend():
    """Reset data before each test use 100/50 starting credit for T26."""
    files = FileHandler()
    log = FailedConstraintLog()
    accounts = UserAccountsFile("unused_accounts.txt", files)
    games = AvailableGamesFile("unused_games.txt", files)
    collection = GameCollectionFile("unused_collection.txt", files)

    # Snapshot of data/currentaccounts.txt.
    accounts.accounts = {
        "admin01": {"type": "AA", "credit": 500.00},
        "fulluser": {"type": "FS", "credit": 100.00},
        "buyer01": {"type": "BS", "credit": 100.00},
        "seller01": {"type": "SS", "credit": 50.00},
        "pooruser": {"type": "BS", "credit": 10.00},
        "deleteme": {"type": "FS", "credit": 20.00},
        "sysadmin": {"type": "AA", "credit": 900.00},
        "Actmgr": {"type": "AM", "credit": 500.00},
    }
    # Snapshot of data/availablegames.txt.
    games.games = {
        "Spiderman": {"seller": "seller01", "price": 15.00},
        "Hades": {"seller": "seller01", "price": 24.99},
        "Celeste": {"seller": "admin01", "price": 19.99},
        "Minecraft": {"seller": "fulluser", "price": 20.00},
        "GTA V": {"seller": "deleteme", "price": 60.00},
    }
    # Snapshot of data/gamescollection.txt.
    collection.collection = {("Celeste", "fulluser")}

    processor = MergedDailyTransactions(
        "unused_transactions.atf", files, accounts, games, collection, log
    )
    processor._current_line = "unit test"
    return processor


def snapshot(backend):
    """Make independent copies for assertions that data remains unchanged."""
    return deepcopy(
        (
            backend.accounts.accounts,
            backend.games.games,
            backend.collection.collection,
        )
    )


class Testcases:
    def test_T15_delete_existing_game(self, backend):
        """What: remove a specific listing.
        How: delete Spiderman and compare all remaining listings.
        Expected: Spiderman is absent every other listing is unchanged.
        """
        expected_games = deepcopy(backend.games.games)
        del expected_games["Spiderman"]

        backend.games.deleteAvaliableGames("Spiderman")

        assert backend.games.games == expected_games

    def test_T16_delete_missing_game(self, backend):
        """What: deleting a missing listing is harmless.
        How: pass Missing and compare the state snapshot.
        Expected: data is unchanged and no exception occurs.
        """
        before = snapshot(backend)

        backend.games.deleteAvaliableGames("Missing")

        assert snapshot(backend) == before

    def test_T17_sell_adds_listing(self, backend):
        """What: publish Spiderman at 30.00.
        How: start without its listing and call the sell handler directly.
        Expected: Spiderman is added balances and ownership are unchanged.
        """
        # Establish a new listing rather than overwriting the baseline listing.
        del backend.games.games["Spiderman"]
        accounts_before, expected_games, collection_before = snapshot(backend)
        expected_games["Spiderman"] = {"seller": "seller01", "price": 30.00}

        backend.addAvailableGames(("03", "Spiderman", "seller01", 30.00))

        assert backend.games.games == expected_games
        assert backend.accounts.accounts == accounts_before
        assert backend.collection.collection == collection_before

    def test_T18_remove_seller_listings(self, backend):
        """What: remove all listings belonging to seller01.
        How: pass code 02 with seller01 as the username in tuple[1].
        Expected: Spiderman and Hades removed other listings, accounts,
        and ownership unchanged. The seller01 account remains.

        Update the PDF's T18 input and expected result to match this case.
        Removing just one title is already covered by T15.
        """
        accounts_before, expected_games, collection_before = snapshot(backend)
        del expected_games["Spiderman"]
        del expected_games["Hades"]

        backend.addAvailableGames(("02", "seller01", "SS", 0.00))

        assert backend.accounts.accounts == accounts_before
        assert backend.collection.collection == collection_before
        assert backend.games.games == expected_games

    def test_T19_listing_handler_ignores_unrelated_code(self, backend):
        """What: the listing handler ignores an addcredit code.
        How: pass code 06 and compare the state and error log.
        Expected: listings and accounts unchanged no error logged.
        """
        before = snapshot(backend)

        backend.addAvailableGames(("06", "buyer01", "BS", 25.00))

        assert snapshot(backend) == before
        assert backend.log.constraint_errors == []

    def test_T20_add_owned_game(self, backend):
        """What: add Spiderman ownership for buyer01.
        How: call addOwnedGame with a pair absent from the baseline.
        Expected: Spiderman/buyer01 is added Celeste/fulluser remains.
        """
        assert ("Spiderman", "buyer01") not in backend.collection.collection

        backend.collection.addOwnedGame("buyer01", "Spiderman")

        assert backend.collection.collection == {
            ("Celeste", "fulluser"), ("Spiderman", "buyer01")
        }

    def test_T21_user_owns_game(self, backend):
        """What: return True for existing ownership.
        How: establish Spiderman/buyer01, then perform the lookup.
        Expected: True is returned and the collection is unchanged.
        """
        # This precondition is added for the sake of the test.
        backend.collection.collection.add(("Spiderman", "buyer01"))
        before = backend.collection.collection.copy()

        result = backend.collection.ownsGame("buyer01", "Spiderman")

        assert result is True
        assert backend.collection.collection == before

    def test_T22_user_does_not_own_game(self, backend):
        """What: return False for a game the buyer does not own.
        How: look up Minecraft for buyer01 in the fresh collection.
        Expected: False is returned and the collection is unchanged.
        """
        before = backend.collection.collection.copy()

        result = backend.collection.ownsGame("buyer01", "Minecraft")

        assert result is False
        assert backend.collection.collection == before

    def test_T23_remove_user_games(self, backend):
        """What: remove buyer01's games and preserve another user's games.
        How: establish Spiderman/buyer01, then remove buyer01's ownership.
        Expected: Spiderman/buyer01 removed Celeste/fulluser retained.
        """
        backend.collection.collection.add(("Spiderman", "buyer01"))

        backend.collection.removeUserGames("buyer01")

        assert backend.collection.collection == {("Celeste", "fulluser")}

    def test_T24_buy_adds_ownership_only(self, backend):
        """What: buying adds ownership without changing credit or listings.
        How: pass the table's buy tuple directly to addCollectionChanges.
        Expected: Spiderman/buyer01 added balances and listings unchanged.
        """
        accounts_before, games_before, _ = snapshot(backend)
        assert ("Spiderman", "buyer01") not in backend.collection.collection

        backend.addCollectionChanges(
            ("04", "Spiderman", "seller01", "buyer01", 20.00)
        )

        assert backend.collection.collection == {
            ("Celeste", "fulluser"), ("Spiderman", "buyer01")
        }
        assert backend.accounts.accounts == accounts_before
        assert backend.games.games == games_before

    def test_T25_collection_handler_ignores_non_buy_code(self, backend):
        """What: a non buy code does not change ownership.
        How: pass the Minecraft/fulluser sell tuple to the collection handler.
        Expected: all data remains unchanged.
        """
        before = snapshot(backend)

        backend.addCollectionChanges(("03", "Minecraft", "fulluser", 30.00))

        assert snapshot(backend) == before

    def test_T26_valid_refund(self, backend):
        """What: transfer a 20.00 refund from seller01 to buyer01.
        How: call the refund handler with both accounts present at 100/50.
        Expected: buyer01 becomes 120.00 seller01 becomes 30.00 others unchanged.
        """
        expected_accounts, games_before, collection_before = snapshot(backend)
        expected_accounts["buyer01"]["credit"] = 120.00
        expected_accounts["seller01"]["credit"] = 30.00

        backend.addRefundChanges(("05", "buyer01", "seller01", 20.00))

        assert backend.accounts.accounts == expected_accounts
        assert backend.games.games == games_before
        assert backend.collection.collection == collection_before
        assert backend.log.constraint_errors == []

    def test_T27_refund_missing_buyer(self, backend):
        """What: reject a refund when the buyer is missing.
        How: use nolonger as buyer compare state and the stored error.
        Expected: no data changes one missing user constraint error is logged.
        """
        before = snapshot(backend)

        backend.addRefundChanges(("05", "nolonger", "seller01", 20.00))

        assert snapshot(backend) == before
        assert backend.log.constraint_errors == [
            "ERROR: Refund refers to a user that does not exist (unit test)"
        ]

    def test_T28_refund_missing_seller(self, backend):
        """What: reject a refund when the seller is missing.
        How: use nolonger as seller compare state and the stored error.
        Expected: no data changes one missinguser constraint error is logged.
        """
        before = snapshot(backend)

        backend.addRefundChanges(("05", "buyer01", "nolonger", 20.00))

        assert snapshot(backend) == before
        assert backend.log.constraint_errors == [
            "ERROR: Refund refers to a user that does not exist (unit test)"
        ]

    def test_T29_refund_handler_ignores_unrelated_code(self, backend):
        """What: a nonrefund code takes the early return path.
        How: pass buyer01's code 06 tuple to addRefundChanges.
        Expected: balances and other data unchanged no error logged.
        """
        before = snapshot(backend)

        backend.addRefundChanges(("06", "buyer01", "BS", 25.00))

        assert snapshot(backend) == before
        assert backend.log.constraint_errors == []

    def test_T30_invalid_transaction_code(self, backend):
        """What: reject unsupported code 99 in the parser.
        How: call _fields inside pytest.raises and match the error message.
        Expected: ValueError with message 'Invalid transaction code "99"'.
        """
        with pytest.raises(ValueError, match=r'^Invalid transaction code "99"$'):
            backend._fields("99 bad")

