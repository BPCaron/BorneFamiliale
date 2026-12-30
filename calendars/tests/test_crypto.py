from cryptography.fernet import Fernet, InvalidToken
from django.test import SimpleTestCase, override_settings

from calendars.services.crypto import encrypt, decrypt


@override_settings(
    CALENDAR_ENCRYPTION_KEY=Fernet.generate_key().decode()
)
class CryptoTest(SimpleTestCase):

    def test_encrypt_returns_string(self):
        value = "test-password"

        encrypted = encrypt(value)

        self.assertIsInstance(encrypted, str)
        self.assertNotEqual(encrypted, value)

    def test_encrypt_decrypt_roundtrip(self):
        value = "test-password"

        encrypted = encrypt(value)

        self.assertEqual(decrypt(encrypted), value)

    def test_unicode_value(self):
        value = "Mot de passe québécois été 2027"

        self.assertEqual(decrypt(encrypt(value)), value)

    def test_empty_value(self):
        self.assertEqual(decrypt(encrypt("")), "")

    def test_encrypt_generates_different_tokens(self):
        value = "test-password"

        encrypted_1 = encrypt(value)
        encrypted_2 = encrypt(value)

        self.assertNotEqual(encrypted_1, encrypted_2)
        self.assertEqual(decrypt(encrypted_1), value)
        self.assertEqual(decrypt(encrypted_2), value)

    def test_decrypt_invalid_token(self):
        with self.assertRaises(InvalidToken):
            decrypt("invalid-token")

    def test_decrypt_with_wrong_key(self):
        encrypted = encrypt("test-password")

        with override_settings(
            CALENDAR_ENCRYPTION_KEY=Fernet.generate_key().decode()
        ):
            with self.assertRaises(InvalidToken):
                decrypt(encrypted)