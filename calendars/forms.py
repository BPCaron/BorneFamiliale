from django import forms

from .models import CalendarCredential


class CalendarCredentialForm(forms.ModelForm):
    """Saisie d'un secret, sans jamais afficher celui qui existe."""
    # Champ hors modèle : il reçoit le secret en clair, qui est chiffré
    # dans save() et n'est jamais renvoyé au navigateur.
    new_value = forms.CharField(
        label="Nouvelle valeur",
        required=False,
        # Un mot de passe peut contenir des espaces au début ou à la fin.
        strip=False,
        widget=forms.PasswordInput(
            render_value=False,
            attrs={"autocomplete": "new-password"},
        ),
    )

    class Meta:
        model = CalendarCredential
        fields = ["name"]
        labels = {"name": "Type"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk:
            # Le type d'un secret existant ne change pas : on le supprime
            # et on en crée un autre.
            self.fields["name"].disabled = True
            self.fields["new_value"].widget.attrs["placeholder"] = (
                "Laisser vide pour conserver"
            )

    def clean_new_value(self):
        """
        Obligatoire à la création, facultatif à la modification.

        Django appelle automatiquement les méthodes nommées clean_<champ>.
        """
        value = self.cleaned_data["new_value"]

        if not value and not self.instance.pk:
            raise forms.ValidationError(
                "La valeur est obligatoire pour un nouvel identifiant."
            )

        return value

    def save(self, commit=True):
        """Chiffre la nouvelle valeur. Un champ vide conserve l'ancienne."""
        value = self.cleaned_data.get("new_value")

        if value:
            self.instance.set_value(value)

        return super().save(commit=commit)
