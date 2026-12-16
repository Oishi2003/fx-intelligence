import os
import psycopg2

def connect():
    return psycopg2.connect(host=os.getenv("DB_HOST","localhost"), dbname="fx", user="fx", password=os.environ["POSTGRES_PASSWORD"])

def load(rows):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS fx_rates (
            day date, base text, currency text, rate double precision,
            daily_return double precision, volatility double precision, anomaly boolean,
            PRIMARY KEY(day,base,currency))""")
        cur.executemany("""INSERT INTO fx_rates VALUES (%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT(day,base,currency) DO UPDATE SET rate=EXCLUDED.rate,
            daily_return=EXCLUDED.daily_return, volatility=EXCLUDED.volatility, anomaly=EXCLUDED.anomaly""",
            [(r.day,r.base,r.currency,r.rate,r.daily_return,r.volatility,r.anomaly) for r in rows])
