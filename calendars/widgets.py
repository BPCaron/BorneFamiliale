from django import forms


class ColorInput(forms.TextInput):
    """Sélecteur de couleur natif du navigateur."""
    input_type = "color"


class OptionalColorInput(forms.MultiWidget):
    """
    Sélecteur de couleur avec une case « Auto ».

    Un champ HTML de type color ne peut pas être vide. La case sert donc à
    dire « aucune couleur choisie », enregistré comme un texte vide.
    """
    template_name = "calendars/widgets/optional_color.html"

    def __init__(self, attrs=None):
        widgets = [
            ColorInput(),
            forms.CheckboxInput(),
        ]

        super().__init__(widgets, attrs)

    def decompress(self, value):
        """Base → écran : une valeur devient [couleur, case cochée]."""
        return [
            value or "#000000",
            not bool(value),
        ]

    def value_from_datadict(self, data, files, name):
        """Écran → base : vide si « Auto » est cochée, sinon la couleur."""
        color, automatic = super().value_from_datadict(
            data, files, name
        )

        return "" if automatic else color

    # Script chargé automatiquement par l'admin avec ce champ.
    class Media:
        js = ("calendars/js/optional_color.js",)