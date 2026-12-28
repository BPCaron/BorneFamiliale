from django import forms


class ColorInput(forms.TextInput):
    input_type = "color"


class OptionalColorInput(forms.MultiWidget):
    template_name = "calendars/widgets/optional_color.html"

    def __init__(self, attrs=None):
        widgets = [
            ColorInput(),
            forms.CheckboxInput(),
        ]

        super().__init__(widgets, attrs)

    def decompress(self, value):
        return [
            value or "#000000",
            not bool(value),
        ]

    def value_from_datadict(self, data, files, name):
        color, automatic = super().value_from_datadict(
            data, files, name
        )

        return "" if automatic else color

    class Media:
        js = ("calendars/js/optional_color.js",)