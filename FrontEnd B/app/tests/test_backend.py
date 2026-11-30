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

# fixture that sets up the data for a new reset backend environment for each test
@pytest.fixture
def backend():
    # reset the data for each test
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

    # for processing transactions with all inputs and error logging, so transactions can be applied to the data
    processor = MergedDailyTransactions("unused_transactions.atf", files, accounts, games, collection, log)
    processor._current_line = "unit test" # sets the transaction line: self._current_line in failed constraint log errors to "unit test" for when a test checks the failure log
    return processor

# creates a copy of the current backend data to compare with in tests that should leave data unchanged
def snapshot(backend):
    return deepcopy((backend.accounts.accounts, backend.games.games,backend.collection.collection))


class Testcases:
    def test_T01_create_newuser(self, backend):
        """
        What It Does: Creates a new user
        How It Does It: Creates a user called "newuser" with type "BS"
        and checks if the user is stored with the account with the correct information 
        Expected: The user is successfully added with the correct name, type, and 0 credits
        """
        backend.accounts.addUser("newuser", "BS") # adds a new user of BS type

        assert "newuser" in backend.accounts.accounts # checks if "newuser" is stored with the accounts
        assert backend.accounts.accounts["newuser"]["type"] == "BS" # checks if the new user's type is correct (BS)
        assert backend.accounts.accounts["newuser"]["credit"] == 0.00 # checks if the new user's credits are 0

    def test_T02_existing_user(self, backend):
        """
        What It Does: Attempts to create new user with an existing username to see if it gets rejected
        How It Does It: Creates a user with the username "buyer01"
        Expected: The new account doesn't get created, and the existing account is unmodified
        """
        
        existing_account = deepcopy(backend.accounts.accounts["buyer01"]) # gets the existing account
        backend.addUserChanges(("01", "buyer01", "SS", 0.00)) # creates the user "buyer01" with a transaction

        assert backend.accounts.accounts["buyer01"] == existing_account # checks if "buyer01" remained the same (new account wasn't created to override the existing one)
        assert backend.accounts.accounts["buyer01"]["type"] == "BS" # checks if buyer01's type reamined the same (BS)
        assert backend.accounts.accounts["buyer01"]["credit"] == 100.00 # checks if buyer01's credits remained the same (100.00) 

    def test_T03_delete_account_selling_games(self, backend):
        """
        What It Does: Deletes a seller user with games for sale and checks if their games being sold are removed too
        How It Does It: Deletes "seller01"
        Expected: The seller (seller01) and their games for sale are deleted
        """
        backend.addUserChanges(("02", "seller01", "SS", 0.00)) # deletes seller user "seller01" with a transaction

        assert "seller01" not in backend.accounts.accounts # checks if seller01 is deleted and no longer exists with the stored accounts
        assert all(game["seller"] != "seller01" for game in backend.games.games.values()) # checks if no game exists from seller01, who had just been deleted

    def test_T04_delete_nonexistent_user(self, backend):
        """
        What It Does: Attempts to delete an account that doesn't exist
        Hot It Does It: Deletes an account with the user "nonexisting", as no user exists with that name
        Expected: Nothing changes to the data and it remains the same 
        """

        before_test = snapshot(backend) # snapshot of before tests are ran for comparison
        backend.accounts.deleteUser("nonexisting") # attempts to delete a non-existing user called "nonexisting"

        assert snapshot(backend) == before_test # checks if the current snapshot is the same as the one before the delete transaction

    def test_T05_round_updated_credits(self, backend):
        """
        What It Does: Updates a user's credits with a value that has more than 2 decimal places to see if it gets rounded to 2 decimal places
        How It Does It: Updates the user buyer01's credits to 75.126 
        Expected: The credit is rounded to 2 decimal places (75.13)
        """
        backend.accounts.updateUserCredits("buyer01", 75.126) # updates the user buyer01's credit to 75.126

        assert backend.accounts.accounts["buyer01"]["credit"] == 75.13 # check if the user buyer01's credit balance is 75.13 (rounded from 75.126)

    def test_T06_update_nonexistent_user_credits(self, backend):
        """
        What It Does: Attempts to update the credits for a nonexistent user
        How It Does It: Uses the updateUserCredits function which is used when adding credits, on a user called "nonexisting" which doesn't exist
        Expected: Nothing changes to the data and it remains the same 
        """
        before_test = snapshot(backend) # snapshot of before tests are ran for comparison
        backend.accounts.updateUserCredits("nonexisting", 75.126) # attempts to update the credits of a non-existing user

        assert snapshot(backend) == before_test # checks if the current snapshot is the same as the one before attempting to update credits

    def test_T07_create_user_with_credits(self, backend):
        """
        What It Does: Uses a create user daily transaction, but with an inputted credit amount to see if the new user still starts with 0 credits
        How It Does It: Uses the function that adds changes from transactions to apply a create user transaction with a credit amount of 75
        Expected: The new user is still created with 0 credits
        """
        backend.addUserChanges(("01", "newuser", "BS", 75.00)) # applies a create user transaction with 75.00 credits

        assert "newuser" in backend.accounts.accounts # checks if the new user is added to the accounts
        assert backend.accounts.accounts["newuser"]["type"] == "BS" # checks if the type of the new user is correct (BS)
        assert backend.accounts.accounts["newuser"]["credit"] == 0.00 # checks if the new user's balance is 0.00 instead of 75.00

    def test_T08_create_existing_user_failurelog(self, backend):
        """
        What It Does: Attempts to create an existing user and see if the failed constraint error is logged
        How It Does It: Applies a create user daily transaction called "buyer01", which already exists then checks if its logged 
        Expected: The existing user's account data stays the same, and the failed constraint error is logged 
        """
        existing_user = deepcopy(backend.accounts.accounts["buyer01"]) # gets a copy of the existing user for comparisons to see if it remains unchanged
        backend.addUserChanges(("01", "buyer01", "SS", 0.00)) # attempts to apply a create user daily transaction

        assert backend.accounts.accounts["buyer01"] == existing_user # checks if the account and its data is the same as before attempting to create the user
        assert any("ERROR: Creating user that already exists (unit test)" in error for error in backend.log.constraint_errors) # checks if the failed constraint log exists
    
    def test_T09_negative_balance(self, backend):
        """
        What It Does: Checks if a negative account balance is detected for rejection
        How It Does It: Sets buyer01's balance to a negative credit amount, and then checks if isNegativeBalance detects it
        Expected: The constraint function detects the negative balance
        """

        backend.accounts.accounts["buyer01"]["credit"] = -10.00 # sets buyer01's credits to -10.00
        assert backend.log.isNegativeBalance("buyer01", backend.accounts.accounts) is True # checks if the constraint check returns True

    def test_T10_addcredit_existing_user(self, backend):
        """
        What It Does: Adds credit to an existing user then check if updates their balance correctly
        How It Does It: Applies an add credit daily transaction of 25.00 credit to the user buyer01
        Expected: THe user buyer01's credit updates to 125.00 from 100.
        """

        backend.addUserChanges(("06", "buyer01", "BS", 25.00)) # applies a daily transaction of adding 25.00 credits to buyer01
        assert backend.accounts.accounts["buyer01"]["credit"] == 125.00 # checks if buyer01's credit is now 125.00

    def test_T11_addcredit_nonexistent_user_failurelog(self, backend):
        """
        What It Does: Attempts to add credits to a non existing user to checks if the failed constraint error is logged
        How It Does It: Attempts to add 25.00 credits to a user called "nolonger"
        Expected: Accounts remain unchanged and an error is logged.
        """

        before_test = snapshot(backend) # snapshot of before tests are ran for comparison
        backend.addUserChanges(("06", "nolonger", "BS", 25.00)) # attempts to update the credits of a non-existing user

        assert snapshot(backend) == before_test # checks if the current snapshot of data is the same as the one before attempting to update credits
        assert any("ERROR: Adding credit to a non-existent user (unit test)" in error for error in backend.log.constraint_errors) # checks if the failed constraint log exists

    def test_T12_invalid_transaction_code(self, backend, tmp_path):
        """
        What It Does: Attempst to apply changes from a transaction with an invalid transaction code
        How It Does It: Attempts to apply a daily transaction with a transaction code of 99
        Expected: 
        """

        transaction_file = tmp_path / "transactions.atf" # temp transaction file for test
        transaction_file.write_text("99 accountManager  AM 000500.00") # adds a transaction with an invalid code of 99

        backend.path = str(transaction_file) # uses it as the backend
        before_test = snapshot(backend) # data before tests
        result = backend.run() # runs the processing of transactions  

        assert result is False # check if backend process is false
        assert snapshot(backend) == before_test # check if data remains unchanged
        assert backend.file_handler.fatal_errors # checks if a fatal error was logged
        assert 'Invalid transaction code "99"' in backend.file_handler.fatal_errors[0] # check if the specific fatal input error was logged

    def test_T13_new_game_price_rounded(self, backend):
        """
        What It Does: Checks if a game being sold's price was that was inputted with more than 2 decimal places is rounded to 2 decimal places
        How It Does It: Puts "NewGame" for sale from the user seller01 at a price of 12.346
        Expected: Spiderman is published with a price of 12.35
        """

        backend.games.addGame("NewGame", "seller01", 12.346) # publishes Spiderman from seller01 for 12.346 credits

        assert "NewGame" in backend.games.games # checks if Spiderman exists as a game
        assert backend.games.games["NewGame"]["seller"] == "seller01" # checks if the seller is correct (seller01)
        assert backend.games.games["NewGame"]["price"] == 12.35 # checks if the price is the rounded value


    def test_T14_existing_game_title_not_overwritten(self, backend):
        """
        What It Does: Checks if an existing game title can be overwritten when .
        How It Does It: Attempts to add Spiderman again under admin01.
        Expected: The original Spiderman listing remains unchanged.
        """

        game_before_test = backend.games.games["Spiderman"].copy() # saves the game before the test for comparisons
        backend.games.addGame("Spiderman", "admin01", 20.00) # admin01 attempts to add an existing game "Spiderman" that is currently being sold by another user

        assert backend.games.games["Spiderman"] == game_before_test # checks if the game remained the same (orginal seller and price)

    def test_T15_delete_existing_game(self, backend):
        """
        What It Does: Checks if a deleted game is removed from the available games
        How: Delete the game "Spiderman" using a backend function and checking if it was removed from the games
        Expected: Spiderman isn't found in the available games
        """

        backend.games.deleteAvaliableGames("Spiderman") # deletes the game Spiderman
        assert "Spiderman" not in backend.games.games # checks if the game "Spiderman" doesn't exist within the games

    def test_T16_delete_missing_game(self, backend):
        """
        What It Does: Checks if deelting a non existing game doesn't crash anything
        How It Does It: Attempts to delete a non existing game called "Missing" and compares it with the original backend snapshot as nothing should change
        Expected: Data is unchanged and no exception occurs
        """

        before = snapshot(backend) # original backend snapshot
        backend.games.deleteAvaliableGames("Missing") # attempts to delete a game called "Missing"

        assert snapshot(backend) == before # checks if nothign changed and the data is the same

    def test_T17_sell_adds_listing(self, backend):
        """
        What It Does: Checks if selling a game successfully publishes it Spiderman at 30.00.
        How It Does It: Adds a game called "NewGame" with a price of 30 credits and checks if it successfully added
        Expected: Spiderman is added balances and ownership are unchanged.
        """

        backend.addAvailableGames(("03", "NewGame", "seller01", 30.00)) # publishes a new game called "NewGame" for 30 credits

        assert "NewGame" in backend.games.games # checks if the new game was successfully added
        assert backend.games.games["NewGame"]["seller"] == "seller01" # checks if the seller for the new game is correct (seller01)
        assert backend.games.games["NewGame"]["price"] == 30.00 # checks if the price of the new game is correct (30.00)

    def test_T18_remove_only_seller_listings(self, backend):
        """
        What It Does: Checks if deleting a seller only deletes their games and not others
        How It Does It: Deletes the available games from a seller (seller01) when deleting their account
        Expected: seller01's games are removed, but other sellers games' are still available
        """
        backend.addUserChanges(("02", "seller01", "SS", 0.00)) # deletes seller01

        # checks if seller01 and their games are deleted, but other seller's games are still available
        assert "seller01" not in backend.accounts.accounts
        assert "Spiderman" not in backend.games.games
        assert "Hades" not in backend.games.games
        assert "Celeste" in backend.games.games
        assert "Minecraft" in backend.games.games
        assert "GTA V" in backend.games.games

    def test_T19_transaction_ignores_unrelated_code(self, backend):
        """
        What It Does: Checks if unrelated transaction codes are ignored
        How It Does It: Attempts to apply a transaction with the code 06 for adding a game and checks the error log
        Expected: Transaction is ignored, so game listings and accounts unchanged with no error logged
        """

        before = snapshot(backend) # snapshot of backend before tests
        backend.addAvailableGames(("06", "buyer01", "BS", 25.00)) # attempts to apply a trasnaction with code 06 for adding a game

        assert snapshot(backend) == before # compares data before and after the tests
        assert backend.log.constraint_errors == [] # checks if error aren't logged since it isn't a constraint error

    def test_T20_add_owned_game(self, backend):
        """
        What It Does: Adds a game to a user and checks if they own it without affecting other ownership of games
        How It Does It: Adds ownership of the game "Spiderman" for buyer01
        Expected: Spiderman/buyer01 is added and Celeste/fulluser remains
        """
        assert ("Spiderman", "buyer01") not in backend.collection.collection # checks if buyer01 doesn't own Spiderman

        backend.collection.addOwnedGame("buyer01", "Spiderman") # adds Spiderman to buyer01's owned games

        assert backend.collection.collection == {("Celeste", "fulluser"), ("Spiderman", "buyer01")} # checks if ownership was updated, and previous ownership wasn't affected

    def test_T21_user_owns_game(self, backend):
        """
        What It Does: Checks if existing ownership of games can be succesffully checked
        How It Does It: Adds Spiderman to buyer01's game collection, then checks if they own it
        Expected: True is returned and the collection is unchanged since the user owns the game
        """
        # This precondition is added for the sake of the test.
        backend.collection.collection.add(("Spiderman", "buyer01")) # add Spiderman to buyer01's collection
        before = backend.collection.collection.copy() # copy of the collection

        result = backend.collection.ownsGame("buyer01", "Spiderman") # check if buyer01 owns the game Spiderman

        assert result is True # check if the owned game check returned True
        assert backend.collection.collection == before # check if the ownsGame check didn't modify the collection

    def test_T22_user_does_not_own_game(self, backend):
        """
        What It Does: Checks if nonexisting ownership of games can be succesffully checked
        How It Does It: Look up Minecraft for buyer01 in the fresh collection
        Expected: False is returned and the collection is unchanged, since the user didn't own the game
        """

        before = backend.collection.collection.copy() # copy of the collection before tests
        result = backend.collection.ownsGame("buyer01", "Minecraft") # checks if buyer01 owns Minecraft

        assert result is False # check if the owned game check returned False
        assert backend.collection.collection == before # checks if the ownsGame check didn't modify the colelction

    def test_T23_remove_user_games(self, backend):
        """
        What It Does: Checks if removes a user's games don't affect another user's games
        How It Does It: Remove buyer01's games, and then check if full user still owns Celeste
        Expected: Spiderman/buyer01 removed Celeste/fulluser retained
        """
        backend.collection.collection.add(("Spiderman", "buyer01")) # adds Spiderman to buyer01's game collection for testi
        backend.collection.removeUserGames("buyer01") # removes buyer01's games

        assert backend.collection.collection == {("Celeste", "fulluser")} # checks if another user still owns their game

    def test_T24_buy_adds_ownership_only(self, backend):
        """
        What It Does: Check if buying a game adds ownership without changing credit or listings
        How It Does It: Passes the table's buy tuple directly to addCollectionChanges
        Expected: Spiderman/buyer01 added balances and listings unchanged
        """
        accounts_before, games_before, _ = snapshot(backend) # snapshot of accounts and games before the test
        assert ("Spiderman", "buyer01") not in backend.collection.collection # check is Spiderman isn't owned by buyer01

        backend.addCollectionChanges(("04", "Spiderman", "seller01", "buyer01", 20.00)) # adds Spiderman to buyer01's game collection

        assert backend.collection.collection == {("Celeste", "fulluser"), ("Spiderman", "buyer01")} # checks if the collection was updated without affecting the original collection
        assert backend.accounts.accounts == accounts_before # check if accounts weren't modified
        assert backend.games.games == games_before # checks if available games weren't modified

    def test_T25_collection_handler_ignores_non_buy_code(self, backend):
        """
        What It Does: Checks if a non-buy transaction code does not change ownership
        How It Does It: pass the Minecraft/fulluser sell tuple to the collection handler.
        Expected: All data remains unchanged
        """

        before = snapshot(backend) # backend snapshot beforethe test
        backend.addCollectionChanges(("03", "Minecraft", "fulluser", 30.00)) # uses function to add to a collection with the incorrect code
        assert snapshot(backend) == before # check if data wasn't modified

    def test_T26_valid_refund(self, backend):
        """
        What It Does: Checks if credits are sucessfully transfered from refunds transfer a 20.00 refund from seller01 to buyer01.
        How It Does It: call the refund handler with both accounts present at 100/50.
        Expected: buyer01 becomes 120.00 seller01 becomes 30.00 others unchanged.
        """
        expected_accounts, games_before, collection_before = snapshot(backend) # snapshot of accounts, games, and collection before the test
        expected_accounts["buyer01"]["credit"] = 120.00 # sets buyer01's credits
        expected_accounts["seller01"]["credit"] = 30.00 # sets seller01's credits

        backend.addRefundChanges(("05", "buyer01", "seller01", 20.00)) # process the refund between seller01 and buyer01 for 20 credits

        assert backend.accounts.accounts == expected_accounts # check if accounts weren't unmodified
        assert backend.games.games == games_before # check if available games weren't modified
        assert backend.collection.collection == collection_before # check if game collection
        assert backend.log.constraint_errors == [] # checks if errors weren't logged

    def test_T27_refund_missing_buyer(self, backend):
        """
        What It Does: Checks if refunds are rejected when the buyer is missing
        How It Does It: Use "nolonger" as buyer compare state and the stored error
        Expected: No data changes one missing user constraint error is logged
        """

        before = snapshot(backend) # snapshot of backend before test

        backend.addRefundChanges(("05", "nolonger", "seller01", 20.00)) # perform refund with "nolonger" as the buyer

        assert snapshot(backend) == before # check if data remained the same
        assert backend.log.constraint_errors == ["ERROR: Refund refers to a user that does not exist (unit test)"] # check if constraint error is logged

    def test_T28_refund_missing_seller(self, backend):
        """
        What It Does: Checks if a refund is rejected when the seller is missing
        How It Does It: Uses nolonger as seller compare state and the stored error
        Expected: No data changes one missinguser constraint error is logged
        """
        before = snapshot(backend) # snapshot of backend before test

        backend.addRefundChanges(("05", "buyer01", "nolonger", 20.00)) # perform refund with "nolonger" as the seller

        assert snapshot(backend) == before # check if data remained the same
        assert backend.log.constraint_errors == ["ERROR: Refund refers to a user that does not exist (unit test)"] # check if constraint error is logged

    def test_T29_refund_handler_ignores_unrelated_code(self, backend):
        """
        What It Does: Checks if a nonrefund code takes the early return path
        How It Does It: Passes buyer01's code 06 tuple to addRefundChanges
        Expected: balances and other data unchanged no error logged.
        """
        before = snapshot(backend) # snapshot of backend before test

        backend.addRefundChanges(("06", "buyer01", "BS", 25.00)) # attempts to refund with the wrong transaction code

        assert snapshot(backend) == before # check if the data is unchanged
        assert backend.log.constraint_errors == [] # check if an error isn't logged

    def test_T30_invalid_transaction_code(self, backend):
        """
        What It Does: reject unsupported code 99 in the parser.
        How It Does It: call _fields inside pytest.raises and match the error message.
        Expected: ValueError with message 'Invalid transaction code "99"'.
        """
        with pytest.raises(ValueError, match=r'^Invalid transaction code "99"$'):
            backend._fields("99 bad")

    def test_T41_addcredit_negative_error_logged(self, backend):
        """
        What It Does: Checks if adding a negative credit amount to a user is rejected and logs a constraint error
        How It Does It: Attempts to add -20.00 credit to buyer01
        Expected: A constraint error is logged and the account balance remains unchanged
        """

        credit_before_test = backend.accounts.accounts["buyer01"]["credit"] # gets buyer01's credit before the test
        backend.addUserChanges(("06", "buyer01", "BS", -20.00)) # attempts to add a negative credit amount to buyer01

        assert backend.accounts.accounts["buyer01"]["credit"] == credit_before_test # checks if buyer01's balance remained the same to see if the transaction was prevented 
        assert backend.log.constraint_errors # check if the constraint error was logged
