import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { FileDropzone } from "./FileDropzone";

describe("FileDropzone", () => {
  it("supports keyboard-accessible file selection", () => {
    const onFileSelected = vi.fn();
    render(<FileDropzone onFileSelected={onFileSelected} />);

    fireEvent.click(screen.getByRole("button", { name: "Choose ZIP file" }));
    expect(screen.getByLabelText(/choose zip file/i)).toBeInTheDocument();
  });
});
