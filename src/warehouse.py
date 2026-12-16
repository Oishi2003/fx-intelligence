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


def start_audit():
    with connect() as conn, conn.cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS fx_etl_audit (
            run_id bigserial PRIMARY KEY, start_time timestamptz NOT NULL DEFAULT now(),
            end_time timestamptz, source_start_date date, source_end_date date,
            source_record_count integer, valid_record_count integer,
            warehouse_record_count integer, status text NOT NULL,
            error_message text, watermark date)""")
        cur.execute("INSERT INTO fx_etl_audit(status) VALUES ('RUNNING') RETURNING run_id")
        return cur.fetchone()[0]

def last_watermark():
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT max(watermark) FROM fx_etl_audit WHERE status='SUCCESS'")
        return cur.fetchone()[0]

def finish_audit(run_id, start, end, source, valid, loaded, status, error=None, watermark=None):
    with connect() as conn, conn.cursor() as cur:
        cur.execute("""UPDATE fx_etl_audit SET end_time=now(), source_start_date=%s,
            source_end_date=%s, source_record_count=%s, valid_record_count=%s,
            warehouse_record_count=%s, status=%s, error_message=%s, watermark=%s
            WHERE run_id=%s""", (start,end,source,valid,loaded,status,error,watermark,run_id))
