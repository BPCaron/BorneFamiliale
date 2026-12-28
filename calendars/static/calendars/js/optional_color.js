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

function handleColorChange(event) {
    const picker = event.target;

    if (!picker.matches(
        ".optional-color-widget input[type='color']"
    )) {
        return;
    }

    const container = picker.closest(".optional-color-widget");

    const checkbox = container.querySelector(
        "input[type='checkbox']"
    );

    if (checkbox) {
        checkbox.checked = false;
    }
}

document.addEventListener("input", handleColorChange);
document.addEventListener("change", handleColorChange);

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