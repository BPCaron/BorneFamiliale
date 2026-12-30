/*
 * Comportement du champ OptionalColorInput dans l'admin (widgets.py).
 * - Choisir une couleur décoche « Auto ».
 * - Cocher « Auto » remet le sélecteur à noir.
 *
 * Les écouteurs sont posés sur le document entier, et non sur chaque champ :
 * ils fonctionnent ainsi pour toutes les lignes de la liste.
 */

document.addEventListener("input", (event) => {
    const picker = event.target;

    if (!picker.matches(
        ".optional-color-widget input[type='color']"
    )) {
        return;
    }

    const container = picker.closest(".optional-color-widget");
    const checkbox = container.querySelector("input[type='checkbox']");

    checkbox.checked = false;
});

// Une couleur choisie à la main désactive le mode automatique.
function handleColorChange(event) {
    const picker = event.target;

    if (!picker.matches(
        ".optional-color-widget input[type='color']"
    )) {
        return;
    }

    // Remonte au conteneur pour agir seulement sur la case de ce champ.
    const container = picker.closest(".optional-color-widget");

    const checkbox = container.querySelector(
        "input[type='checkbox']"
    );

    if (checkbox) {
        checkbox.checked = false;
    }
}

// "input" suit chaque mouvement du sélecteur, "change" sa fermeture.
document.addEventListener("input", handleColorChange);
document.addEventListener("change", handleColorChange);

// Le noir n'est qu'un repère visuel : si « Auto » est cochée, le serveur
// enregistre une valeur vide.
function handleAutomaticChange(event) {
    const checkbox = event.target;

    if (!checkbox.matches(
        ".optional-color-widget input[type='checkbox']"
    )) {
        return;
    }

    if (checkbox.checked) {
        const container = checkbox.closest(
            ".optional-color-widget"
        );

        const picker = container.querySelector(
            "input[type='color']"
        );

        if (picker) {
            picker.value = "#000000";
        }
    }
}

document.addEventListener("change", handleAutomaticChange);