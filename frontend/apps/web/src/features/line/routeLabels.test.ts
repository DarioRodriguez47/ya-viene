import { describe, expect, it } from "vitest";
import { wrapLabel } from "./routeLabels";

describe("labels of the route", () => {
  it("keeps a label on one line when it fits", () => {
    expect(wrapLabel("La Colón", 300, 28)).toEqual(["La Colón"]);
  });

  it("splits a long name into two even lines, losing nothing", () => {
    expect(wrapLabel("Estación Multimodal El Labrador", 340, 28)).toEqual([
      "Estación Multimodal",
      "El Labrador",
    ]);
  });
});
