import mysql.connector
from decimal import Decimal


# =========================
# Database connection
# =========================
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",  # <-- your MySQL username
        password="Vaishnavi@8431",  # <-- your MySQL password
        database="bankdb"
    )


# =========================
# Customer and Account Functions
# =========================

# Create a new customer
def create_customer(fname, lname, email, phone, acc_type):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.callproc("AddCustomer", [fname, lname, email, phone, acc_type])
        conn.commit()
    finally:
        cursor.close()
        conn.close()


# Get all accounts
def get_accounts():
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
                       SELECT a.account_id, a.account_number, c.first_name, c.last_name, a.account_type, a.balance
                       FROM accounts a
                                JOIN customers c ON a.customer_id = c.customer_id
                       """)
        data = cursor.fetchall()
        for acc in data:
            acc['balance'] = Decimal(acc['balance'])
        return data
    finally:
        cursor.close()
        conn.close()


# Get balance of account
def get_balance(account_id):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT balance FROM accounts WHERE account_id=%s", (account_id,))
        result = cursor.fetchone()
        if result:
            return Decimal(result[0])
        return Decimal('0.0')
    finally:
        cursor.close()
        conn.close()


# Update account balance
def update_balance(account_id, new_balance):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE accounts SET balance=%s WHERE account_id=%s", (str(new_balance), account_id))
        conn.commit()
    finally:
        cursor.close()
        conn.close()


# =========================
# Transaction Functions
# =========================

def record_transaction(account_id, txn_type, amount):
    """Record a single transaction"""
    if not isinstance(txn_type, str):
        raise ValueError(f"Transaction type must be string, got {type(txn_type)}")

    txn_type = txn_type.lower().strip()
    if txn_type == 'credit':
        txn_type = 'deposit'
    elif txn_type == 'debit':
        txn_type = 'withdraw'

    if txn_type not in ['deposit', 'withdraw', 'transfer_in', 'transfer_out']:
        raise ValueError(f"Invalid transaction type: {txn_type}")

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (account_id, type, amount) VALUES (%s, %s, %s)",
            (account_id, txn_type, str(amount))
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def process_transaction(account_id, txn_type, amount):
    """
    Process deposit or withdrawal:
    - Update account balance
    - Record transaction
    """
    # Get current balance
    current_balance = get_balance(account_id)

    if txn_type.lower() == 'deposit':
        new_balance = current_balance + Decimal(amount)
    elif txn_type.lower() == 'withdraw':
        if Decimal(amount) > current_balance:
            raise Exception("Insufficient balance")
        new_balance = current_balance - Decimal(amount)
    else:
        raise Exception("Invalid transaction type")

    # Update accounts table
    update_balance(account_id, new_balance)

    # Record transaction
    record_transaction(account_id, txn_type, amount)



# =========================
# User Functions
# =========================

def authenticate_user(email, password):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
    user = cur.fetchone()
    cur.close()
    conn.close()
    return user


def get_account_by_id(account_id):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
                SELECT *
                FROM accounts a
                         JOIN customers c ON a.customer_id = c.customer_id
                WHERE a.account_id = %s
                """, (account_id,))
    acc = cur.fetchone()
    cur.close()
    conn.close()
    return acc


# =========================
# Transfer Function
# =========================

def transfer(from_account_id, to_account_id, amount):
    """Transfer money between two accounts with transaction records."""
    try:
        conn = get_connection()
        cur = conn.cursor()
        conn.start_transaction()

        cur.execute("SELECT balance FROM accounts WHERE account_id=%s", (from_account_id,))
        from_balance = cur.fetchone()
        if not from_balance:
            raise Exception("Sender account not found.")
        if Decimal(from_balance[0]) < Decimal(amount):
            raise Exception("Insufficient balance.")

        cur.execute("SELECT balance FROM accounts WHERE account_id=%s", (to_account_id,))
        to_balance = cur.fetchone()
        if not to_balance:
            raise Exception("Receiver account not found.")

        # Update balances
        new_from = Decimal(from_balance[0]) - Decimal(amount)
        new_to = Decimal(to_balance[0]) + Decimal(amount)
        cur.execute("UPDATE accounts SET balance=%s WHERE account_id=%s", (str(new_from), from_account_id))
        cur.execute("UPDATE accounts SET balance=%s WHERE account_id=%s", (str(new_to), to_account_id))

        # Record transactions
        cur.execute("INSERT INTO transactions (account_id, type, amount) VALUES (%s, %s, %s)",
                    (from_account_id, 'transfer_out', str(amount)))
        cur.execute("INSERT INTO transactions (account_id, type, amount) VALUES (%s, %s, %s)",
                    (to_account_id, 'transfer_in', str(amount)))

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()


def get_transaction_history():
    """Return all transactions with account info."""
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
                    SELECT transaction_id AS txn_id, account_id, type, amount, timestamp AS date
                    FROM transactions
                    ORDER BY timestamp DESC
                    """)
        data = cur.fetchall()
        for txn in data:
            txn['amount'] = Decimal(txn['amount'])
        return data
    finally:
        cur.close()
        conn.close()
