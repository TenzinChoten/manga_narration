import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ChapterUpload } from "./ChapterUpload";

describe("ChapterUpload", () => {
  it("renders upload form fields", () => {
    render(<ChapterUpload projectId={1} projectName="My Manga" />);

    expect(screen.getByLabelText("Chapter number")).toBeInTheDocument();
    expect(screen.getByLabelText("Title (optional)")).toBeInTheDocument();
    expect(screen.getByText("Upload chapter")).toBeInTheDocument();
  });

  it("shows validation error for invalid chapter number", () => {
    render(<ChapterUpload projectId={1} projectName="My Manga" />);

    fireEvent.change(screen.getByLabelText("Chapter number"), {
      target: { value: "0" },
    });
    fireEvent.submit(screen.getByRole("button", { name: "Upload Chapter" }).closest("form")!);

    expect(screen.getByText("Enter a valid chapter number.")).toBeInTheDocument();
  });
});
