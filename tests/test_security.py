"""Security regression checks; no real database or credentials required."""
import importlib
import os
import sys
import unittest
from unittest.mock import MagicMock, patch


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["FLASK_SECRET_KEY"] = "test-secret-for-ci-only-not-production"
        os.environ["MYSQL_USER"] = "test_user"
        os.environ["MYSQL_PASSWORD"] = "test-password-not-used"
        os.environ["FLASK_COOKIE_SECURE"] = "false"
        cls.module = importlib.import_module("app")
        cls.module.app.config["TESTING"] = True

    def setUp(self):
        self.client = self.module.app.test_client()

    def test_health_home(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_user_listing_unavailable(self):
        self.assertEqual(self.client.get("/user").status_code, 404)

    def test_protected_page_requires_login(self):
        response = self.client.get("/new/loginlandingpage")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_new_passwords_are_hashed(self):
        conn = MagicMock()
        with patch.object(self.module, "mysql") as fake_mysql:
            fake_mysql.connection = conn
            self.module.create_user(" EXAMPLE@EXAMPLE.COM ", "a-long-test-password")
        arguments = conn.cursor.return_value.execute.call_args.args[1]
        self.assertEqual(arguments[0], "example@example.com")
        self.assertNotEqual(arguments[1], "a-long-test-password")
        self.assertTrue(arguments[1].startswith(("scrypt:", "pbkdf2:")))

    def test_short_password_rejected(self):
        with self.assertRaises(Exception) as caught:
            self.module.create_user("example@example.com", "short")
        self.assertEqual(caught.exception.code, 400)

    def test_old_secret_not_hardcoded(self):
        with open("app.py", encoding="utf-8") as file:
            content = file.read()
        self.assertIn('os.environ.get("FLASK_SECRET_KEY")', content)
        self.assertNotIn("debug=True", content)
        self.assertNotIn("yaml.load(", content)

    def test_no_password_echo(self):
        with open("templates/formOutput.html", encoding="utf-8") as file:
            content = file.read()
        self.assertNotIn("{{password}}", content)
        self.assertNotIn("{{ password }}", content)


if __name__ == "__main__":
    unittest.main()
