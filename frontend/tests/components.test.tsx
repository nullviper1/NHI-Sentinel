import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, it, expect } from "vitest";
import { Table } from "../src/components";
describe("Evidence table", () => {
  it("identifies an empty result", () =>
    expect(
      renderToStaticMarkup(<Table rows={[]} columns={["name"]} />),
    ).toContain("No records match"));
  it("preserves unknown values and escapes supplied names", () => {
    const html = renderToStaticMarkup(
      <Table
        rows={[{ name: "<job>", owner: null }]}
        columns={["name", "owner"]}
      />,
    );
    expect(html).toContain("&lt;job&gt;");
    expect(html).toContain("Unknown");
  });
});
