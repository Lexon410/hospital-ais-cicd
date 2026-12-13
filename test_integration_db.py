import os
import unittest
import psycopg2


class TestDatabaseIntegration(unittest.TestCase):
    def setUp(self):
        self.conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            database=os.getenv("DB_NAME", "postgres"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),
        )
        self.conn.autocommit = True
        with self.conn.cursor() as cur:
            cur.execute("SET search_path TO hospital, public;")

    def tearDown(self):
        self.conn.close()

    def test_admin_exists(self):
        with self.conn.cursor() as cur:
            cur.execute("SELECT роль FROM учетная_запись WHERE логин='admin' AND активна=1;")
            row = cur.fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row[0], "admin")

    def test_female_report_function(self):
        with self.conn.cursor() as cur:
            cur.execute("SELECT * FROM list_female_patients_by_age(30);")
            rows = cur.fetchall()
            self.assertTrue(len(rows) >= 1)


if __name__ == "__main__":
    unittest.main()