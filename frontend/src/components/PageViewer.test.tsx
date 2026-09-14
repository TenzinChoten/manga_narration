import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PageViewer } from "./PageViewer";

const pages = [
  {
    id: 1,
    page_number: 1,
    width: 100,
    height: 200,
    image_path: "projects/1/chapters/1/pages/001.jpg",
  },
  {
    id: 2,
    page_number: 2,
    width: 100,
    height: 200,
    image_path: "projects/1/chapters/1/pages/002.jpg",
  },
];

describe("PageViewer", () => {
  it("shows pages one at a time in order", () => {
    render(
      <PageViewer
        projectId={1}
        chapterId={1}
        projectName="My Manga"
        chapterNumber={1}
        chapterTitle={null}
        pages={pages}
        onPagesChange={() => undefined}
      />,
    );

    expect(screen.getByAltText("Page 1")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next →" }));
    expect(screen.getByAltText("Page 2")).toBeInTheDocument();
  });

  it("supports arrow key navigation", () => {
    render(
      <PageViewer
        projectId={1}
        chapterId={1}
        projectName="My Manga"
        chapterNumber={1}
        chapterTitle={null}
        pages={pages}
        onPagesChange={() => undefined}
      />,
    );

    fireEvent.keyDown(window, { key: "ArrowRight" });
    expect(screen.getByAltText("Page 2")).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "ArrowLeft" });
    expect(screen.getByAltText("Page 1")).toBeInTheDocument();
  });
});
