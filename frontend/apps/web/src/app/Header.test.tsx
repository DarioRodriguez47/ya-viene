import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, test } from "vitest";
import { Header } from "./Header";

afterEach(cleanup);

test.each([
  ["/linea/trole-c1", "Operación", "/operacion"],
  ["/operacion", "Ver las líneas", "/"],
])("on %s the header links to %s", (path, name, href) => {
  render(
    <MemoryRouter initialEntries={[path]}>
      <Header />
    </MemoryRouter>,
  );
  expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(href);
  expect(screen.getByText(/Buses simulados.*OpenStreetMap/)).toBeTruthy();
});
