from django.test import SimpleTestCase
from calendars.widgets import OptionalColorInput


class OptionalColorInputTest(SimpleTestCase):

    def setUp(self):
        self.widget = OptionalColorInput()

    def test_decompress_automatic_color(self):
        self.assertEqual(
            self.widget.decompress(""),
            ["#000000", True],
        )

    def test_decompress_custom_color(self):
        self.assertEqual(
            self.widget.decompress("#CBD5E1"),
            ["#CBD5E1", False],
        )

    def test_submit_automatic_color(self):
        data = {
            "text_color_0": "#000000",
            "text_color_1": "on",
        }

        result = self.widget.value_from_datadict(
            data,
            {},
            "text_color",
        )

        self.assertEqual(result, "")


    def test_submit_custom_color(self):
        data = {
            "text_color_0": "#CBD5E1",
        }

        result = self.widget.value_from_datadict(
            data,
            {},
            "text_color",
        )

        self.assertEqual(result, "#CBD5E1")

    def test_black_color_submission(self):
        data = {
            "text_color_0": "#000000",
        }

        result = self.widget.value_from_datadict(
            data,
            {},
            "text_color",
        )

        self.assertEqual(result, "#000000")

