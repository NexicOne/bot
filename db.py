import sqlite3
import time

DB = "casino.db"


def connect():
    return sqlite3.connect(DB)


def init_db(start_sum):
    """Создаёт таблицы и стартовую запись банка. Безопасно запускать повторно."""
    conn = connect()
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id INTEGER PRIMARY KEY,
                    name TEXT,
                    net_result INTEGER NOT NULL DEFAULT 0
                )""")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bank (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    amount INTEGER NOT NULL,
                    last_topup INTEGER NOT NULL
                )""")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    choice TEXT NOT NULL,
                    bet INTEGER NOT NULL,
                    rolled INTEGER NOT NULL,
                    win INTEGER NOT NULL,
                    delta INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )""")
            conn.execute(
                "INSERT OR IGNORE INTO bank (id, amount, last_topup) VALUES (1, ?, ?)",
                (start_sum, int(time.time())),
            )
    finally:
        conn.close()


def get_bank():
    conn = connect()
    try:
        return conn.execute("SELECT amount FROM bank WHERE id = 1").fetchone()[0]
    finally:
        conn.close()


def record_round(user_id, name, choice, bet, rolled, win):
    """Один раунд: игрок, банк и лог меняются одной транзакцией."""
    delta = bet if win else -bet
    conn = connect()
    try:
        with conn:  # commit при успехе, откат при исключении
            conn.execute(
                "INSERT OR IGNORE INTO players (id, name) VALUES (?, ?)",
                (user_id, name),
            )
            conn.execute(
                "UPDATE players SET name = ?, net_result = net_result + ? WHERE id = ?",
                (name, delta, user_id),
            )
            conn.execute(
                "UPDATE bank SET amount = amount + ? WHERE id = 1",
                (delta,),
            )
            conn.execute(
                "INSERT INTO log (user_id, choice, bet, rolled, win, delta) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (user_id, choice, bet, rolled, int(win), delta),
            )
    finally:
        conn.close()


def get_top(n=10):
    conn = connect()
    try:
        return conn.execute(
            "SELECT name, net_result FROM players ORDER BY net_result DESC, id LIMIT ?",
            (n,),
        ).fetchall()
    finally:
        conn.close()


def get_rank(user_id):
    """Место игрока (1 = лучший) и его результат, или None, если игрока нет в базе."""
    conn = connect()
    try:
        row = conn.execute(
            "SELECT net_result FROM players WHERE id = ?", (user_id,)
        ).fetchone()
        if row is None:
            return None
        better = conn.execute(
            "SELECT COUNT(*) FROM players WHERE net_result > ?", (row[0],)
        ).fetchone()[0]
        return better + 1, row[0]
    finally:
        conn.close()

def apply_topup(period, per_player):
    """Начисляет пополнение за все полные периоды с last_topup.
    Возвращает добавленную сумму (0, если пока рано)."""
    now = int(time.time())
    conn = connect()
    try:
        with conn:
            last = conn.execute(
                "SELECT last_topup FROM bank WHERE id = 1"
            ).fetchone()[0]
            periods = (now - last) // period
            if periods <= 0:
                return 0
            players = conn.execute("SELECT COUNT(*) FROM players").fetchone()[0]
            added = periods * players * per_player
            conn.execute(
                "UPDATE bank SET amount = amount + ?, last_topup = last_topup + ? "
                "WHERE id = 1",
                (added, periods * period),
            )
            return added
    finally:
        conn.close()

def get_time():
    now = int(time.time())
    conn = connect()
    try:
        with conn:
            last = conn.execute(
                "SELECT last_topup FROM bank WHERE id = 1"
            ).fetchone()[0]
            t = last+10800 - int(time.time())
            t = int(t)
            h = t // 3600
            m = t % 3600 // 60
            s = t % 60 % 60
            return h, m, s
    finally:
        conn.close()

def get_stats():
    conn = connect()
    try:
        row = conn.execute("""
            SELECT
                COUNT(*) AS rounds,
                COALESCE(SUM(bet), 0) AS total_bets,

                COALESCE(SUM(
                    CASE WHEN delta < 0 THEN -delta ELSE 0 END
                ), 0) AS casino_winnings,

                COALESCE(SUM(
                    CASE WHEN delta > 0 THEN delta ELSE 0 END
                ), 0) AS casino_payouts,

                COALESCE(SUM(delta), 0) AS players_profit,

                COALESCE(SUM(win), 0) AS player_wins,

                COALESCE(AVG(bet), 0) AS avg_bet

            FROM log
        """).fetchone()

        return {
            "rounds": row[0],
            "total_bets": row[1],
            "casino_winnings": row[2],
            "casino_payouts": row[3],
            "casino_profit": -row[4],
            "player_wins": row[5],
            "avg_bet": row[6],
            "bank": get_bank()
        }

    finally:
        conn.close()