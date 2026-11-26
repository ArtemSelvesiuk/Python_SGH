import math       # to catch NaN and inf
from datetime import datetime, date

# --- Exception -------------------------------------------------------------------------------------


class BankException(Exception):
    pass

class InvalidAmountException(BankException):
    pass

class InsufficientFundsException(BankException):
    def __init__(self, message, amount_req, amount_avl):
        super().__init__(message)
        self.amount_req = amount_req
        self.amount_avl = amount_avl

class CurrencyMismatchException(BankException):
    pass

class AccountNotFoundException(BankException):
    pass

class InvalidTransferException(BankException):
   pass

# --- Customer -------------------------------------------------------------------------------------


class Customer:
    last_id = 0

    def __init__(self, first_name, last_name):
        self.first_name = first_name
        self.last_name = last_name
        Customer.last_id += 1
        self.id = Customer.last_id

    def __repr__(self):
        return f"C[{self.id}, {self.first_name}, {self.last_name}]"

# --- Account Transaction -------------------------------------------------------------------------------------

class AccountTransaction:
    last_id = 0

    # allowed operation types
    DEPOSIT = 'DEPOSIT'
    WITHDRAW = 'WITHDRAW'
    TRANSFER_IN = 'TRANSFER_IN'
    TRANSFER_OUT = 'TRANSFER_OUT'
    INTEREST = 'INTEREST'
    ALLOWED_TYPES = (DEPOSIT, WITHDRAW, TRANSFER_IN, TRANSFER_OUT, INTEREST)

    def __init__(self, account_id, trans_type, amount, balance_after, currency, description=''):
        if trans_type not in AccountTransaction.ALLOWED_TYPES:       # check for trans type
            raise ValueError(f"Unknown transaction type {trans_type!r}")
        AccountTransaction.last_id += 1
        self.id = AccountTransaction.last_id
        self.account_id = account_id
        self.trans_type = trans_type
        self.amount = amount                  # if + in, if - out
        self.balance_after = balance_after    # balance after operation
        self.currency = currency
        self.description = description
        self.timestamp = datetime.now()       # exact date and time

    def __repr__(self):
        return (f"T[{self.id}, acc {self.account_id}, {self.trans_type}, "
                f"{self.amount:+.2f} {self.currency}]")

    def to_report_line(self):
        time_str = self.timestamp.strftime('%Y-%m-%d %H:%M:%S.%f')
        return (f"{self.id:>4} | {time_str} | {self.trans_type:<12} | "
                f"{self.amount:>+12.2f} | {self.balance_after:>12.2f} {self.currency} | "
                f"{self.description}")

# --- Account -------------------------------------------------------------------------------------

class Account:
    last_id = 1000
    yearly_interest_rate = 0.02  # 2% per year, used by apply_daily_interest()

    def __init__(self, customer, currency='USD'):
        self.customer = customer
        self.currency = currency
        Account.last_id += 1
        self.id = Account.last_id
        self.__balance = 0
        self.transactions = []  # history of all AccountTransaction objects

    def get_balance(self):
        return self.__balance

    # --- validation --------------------------------------------------------------------------------------
    def _validate_amount(self, amount, currency=None):
        #1 Is it True/False, int or float?
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise InvalidAmountException(f"Amount must be a number, got {amount!r}")
        #2 Is it NaN or infinity?
        if math.isnan(amount) or math.isinf(amount):
            raise InvalidAmountException(f"Invalid value {amount}")
        #3 Is it positive or negative?
        if amount <= 0:
            raise InvalidAmountException(f"Amount must be greater than 0, got {amount}")
        #4 Should not have more than 2 decimal points.
        if round(amount, 2) != amount:
            raise InvalidAmountException(f"Amount can have at most 2 decimal places, got {amount}")
        #5 Check for the currency.
        if currency is not None and currency != self.currency:
            raise CurrencyMismatchException(
                f"Currency mismatch: operation in {currency}, account {self.id} is in {self.currency}")

    def _change_balance(self, amount, trans_type, description=''):
        # amount > 0 adds money, amount < 0 takes money away
        self.__balance = round(self.__balance + amount, 2)      #round to avoid error
        transaction = AccountTransaction(self.id, trans_type, amount,
                                         self.__balance, self.currency, description)
        self.transactions.append(transaction)
        return transaction


    # --- public operations --------------------------------------------------------------------------------------
    def deposit(self, amount, currency=None):
        self._validate_amount(amount, currency)
        self._change_balance(amount, AccountTransaction.DEPOSIT, 'Cash deposit')

    def withdraw(self, amount, currency=None):
        self._validate_amount(amount, currency)
        if amount > self.__balance:
            raise InsufficientFundsException(
                f"Insufficient funds requested/available {amount}/{self.__balance}",
                amount, self.__balance)
        self._change_balance(-amount, AccountTransaction.WITHDRAW, 'Cash withdrawal')

    def apply_daily_interest(self, for_date=None):
        if self.__balance <= 0:
            return 0
        interest = round(self.__balance * Account.yearly_interest_rate / 365, 2)
        if interest > 0:
            self._change_balance(interest, AccountTransaction.INTEREST,
                                 f"Daily interest {Account.yearly_interest_rate:.2%}/365 for {for_date}")
        return interest


    # --- report --------------------------------------------------------------------------------------
    def get_history_report(self):
        lines = [f"History of account {self.id} ({self.customer.first_name} "
                 f"{self.customer.last_name}, {self.currency})",
                 "  ID | Date and time              | Type         |       Amount |    Balance after | Description",
                 "-" * 105]
        for t in self.transactions:
            lines.append(t.to_report_line())
        lines.append("-" * 105)
        lines.append(f"Current balance: {self.__balance:.2f} {self.currency}, "
                     f"number of operations: {len(self.transactions)}")
        return "\n".join(lines)

    def __repr__(self):
        return f"A[{self.id}, {self.customer.last_name}, {self.__balance} {self.currency}]"

 # --- Bank --------------------------------------------------------------------------------------

class Bank:
    def __init__(self, name):
        self.name = name
        self.cust_list = []
        self.acc_list = []
        self.last_interest_date = None   # protects against running the updater twice a day

    def create_customer(self, first_name, last_name):
        customer = Customer(first_name, last_name)
        self.cust_list.append(customer)
        return customer

    def create_account(self, customer, currency='USD'):
        account = Account(customer, currency)
        self.acc_list.append(account)
        return account

    def find_account(self, account_id):
        if isinstance(account_id, bool) or not isinstance(account_id, int):
            raise AccountNotFoundException(f"Account id must be an integer, got {account_id!r}")
        for acc in self.acc_list:
            if acc.id == account_id:
                return acc
        raise AccountNotFoundException(f"Account {account_id} does not exist in bank {self.name}")

    def transfer_money(self, from_account_id, to_account_id, amount):
        #1  find both accounts
        from_acc = self.find_account(from_account_id)
        to_acc = self.find_account(to_account_id)
        #2  cannot transfer to the same account
        if from_acc.id == to_acc.id:
            raise InvalidTransferException("Cannot transfer money to the same account")
        #3 both accounts must use the same currency
        if from_acc.currency != to_acc.currency:
            raise CurrencyMismatchException(
                f"Cannot transfer {from_acc.currency} -> {to_acc.currency} (no currency exchange)")
        #4  amount must be valid
        from_acc._validate_amount(amount)
        #5  enough money on the source account
        if amount > from_acc.get_balance():
            raise InsufficientFundsException(
                f"Insufficient funds requested/available {amount}/{from_acc.get_balance()}",
                amount, from_acc.get_balance())
        #6 change both balances
        from_acc._change_balance(-amount, AccountTransaction.TRANSFER_OUT,
                                 f"Transfer to account {to_acc.id}")
        to_acc._change_balance(amount, AccountTransaction.TRANSFER_IN,
                               f"Transfer from account {from_acc.id}")

    def run_daily_interest_updater(self, run_date=None):
        # run_date lets us simulate several days in the demo; normally it is today
        if run_date is None:
            run_date = date.today()
        if self.last_interest_date is not None and run_date <= self.last_interest_date:
            raise BankException(f"Interest for {run_date} was already calculated "
                                f"(last run: {self.last_interest_date})")
        total = 0
        for acc in self.acc_list:
            total += acc.apply_daily_interest(run_date)
        self.last_interest_date = run_date
        return round(total, 2)

    def __repr__(self):
        return f'{self.name} bank[\n{self.cust_list}\n{self.acc_list}]'


# --- Demo --------------------------------------------------------------------------------------

if __name__ == '__main__':
    bank = Bank('Bank of Bruce Wayne')
    c1 = bank.create_customer('John', 'Wick')
    c2 = bank.create_customer('Tony', 'Stark')
    a1 = bank.create_account(c1)                   # 1001, USD
    a2 = bank.create_account(c1, currency='EUR')   # 1002, EUR
    a3 = bank.create_account(c2)                   # 1003, USD
    print(bank)

    print('\n---- 1. deposit / withdraw (correct use) ----')
    a1.deposit(1000)
    a1.deposit(250.50, 'USD')     # currency given explicitly and it matches
    a1.withdraw(100)
    a2.deposit(500)
    print(a1, a2)

    print('\n---- 1. deposit / withdraw (misuse is blocked) ----')
    def try_operation(operation, amount, currency=None):
        try:
            operation(amount, currency)
            print(f'{operation.__name__}({amount!r}, {currency!r}) -> OK')
        except BankException as e:
            print(f'{operation.__name__}({amount!r}, {currency!r}) -> {type(e).__name__}: {e}')

    try_operation(a1.deposit, -50)             # negative
    try_operation(a1.deposit, 0)               # zero
    try_operation(a1.deposit, '100')           # text instead of a number
    try_operation(a1.deposit, True)            # bool (True == 1 in Python!)
    try_operation(a1.deposit, float('inf'))    # infinity
    try_operation(a1.deposit, 10.555)          # 3 decimal places
    try_operation(a1.deposit, 100, 'EUR')      # wrong currency
    try_operation(a1.withdraw, 1000000)        # not enough money
    print('Balance of a1 is unchanged:', a1.get_balance())

    # the private balance cannot be overwritten from outside by accident
    a1.__balance = 999999          # this only creates a NEW attribute, not the real balance
    print('After a1.__balance = 999999, get_balance() is still:', a1.get_balance())

    print('\n---- 2. transfer_money ----')
    bank.transfer_money(1001, 1003, 300)
    print('After transfer 300 USD 1001 -> 1003:', a1, a3)
    bad_transfers = [
        (1001, 9999, 10),     # account does not exist
        (1001, 1001, 10),     # same account
        (1001, 1002, 10),     # USD -> EUR
        (1001, 1003, -10),    # negative amount
        (1003, 1001, 5000),   # insufficient funds
        ('1001', 1003, 10),   # id is a string
    ]
    for from_id, to_id, amount in bad_transfers:
        try:
            bank.transfer_money(from_id, to_id, amount)
        except BankException as e:
            print(f'transfer({from_id!r}, {to_id!r}, {amount}) -> {type(e).__name__}: {e}')

    print('\n---- 3. run_daily_interest_updater (3 simulated days) ----')
    for day in [date(2026, 11, 24), date(2026, 11, 25), date(2026, 11, 26)]:
        total = bank.run_daily_interest_updater(day)
        print(f'{day}: interest paid in total = {total}, accounts: {bank.acc_list}')
    try:
        bank.run_daily_interest_updater(date(2026, 11, 26))   # same day again
    except BankException as e:
        print('Second run on the same day ->', e)

    print('\n---- 4. AccountTransaction history reports ----')
    print(a1.get_history_report())
    print()
    print(a3.get_history_report())
    print()
    print('Raw transaction objects of a2:', a2.transactions)