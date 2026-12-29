import { describe, it, expect } from "vitest";
import { getContrastColor } from "./colors";

describe("getContrastColor", () => {

    it.each([
        ["#000000", "#FFFFFF"],
        ["#FFFFFF", "#000000"],
        ["#FF0000", "#000000"],
        ["#00FF00", "#000000"],
        ["#0000FF", "#FFFFFF"],
        ["#CBD5E1", "#000000"],
    ])("pour un fond %s, retourne %s", (background, expected) => {

        expect(getContrastColor(background)).toBe(expected);

    });

});