import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PageGrid } from "./PageGrid";

vi.mock("@/lib/api/chapters", () => ({
  deletePage: vi.fn(),
  reorderPages: vi.fn(),
}));

const samplePages = [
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

describe("PageGrid", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("confirm", vi.fn(() => true));
  });

  it("renders page thumbnails in order", () => {
    render(
      <PageGrid
        pages={[
          { ...samplePages[1] },
          { ...samplePages[0] },
        ]}
      />,
    );

    const labels = screen.getAllByText(/0[12]/);
    expect(labels[0]).toHaveTextContent("01");
    expect(labels[1]).toHaveTextContent("02");
  });

  it("opens a preview when a page is clicked", () => {
    render(<PageGrid pages={[samplePages[0]]} />);

    fireEvent.click(screen.getByRole("button", { name: "Open page 1" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("shows delete buttons when delete props are provided", async () => {
    const { deletePage } = await import("@/lib/api/chapters");
    vi.mocked(deletePage).mockResolvedValue({
      id: 1,
      project_id: 1,
      chapter_number: 1,
      title: null,
      summary: null,
      pages: [],
    });

    const onPagesChange = vi.fn();

    render(
      <PageGrid
        projectId={1}
        chapterId={1}
        pages={[samplePages[0]]}
        onPagesChange={onPagesChange}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Delete page 1" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete page" }));

    await waitFor(() => {
      expect(deletePage).toHaveBeenCalledWith(1, 1, 1);
      expect(onPagesChange).toHaveBeenCalledWith([]);
    });
  });

  it("asks for confirmation before deleting", async () => {
    const { deletePage } = await import("@/lib/api/chapters");

    render(
      <PageGrid
        projectId={1}
        chapterId={1}
        pages={[samplePages[0]]}
        onPagesChange={() => undefined}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Delete page 1" }));
    expect(
      screen.getByText(/permanently remove the page image/i),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    expect(deletePage).not.toHaveBeenCalled();
  });

  it("does not call reorder API until Save Order is clicked", async () => {
    const { reorderPages } = await import("@/lib/api/chapters");

    render(
      <PageGrid
        projectId={1}
        chapterId={1}
        pages={samplePages}
        onPagesChange={() => undefined}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Reorder" }));

    const dragHandle = screen.getByRole("button", { name: "Drag page 1" });
    const dropTarget = screen.getByRole("button", { name: "Open page 2" }).parentElement;
    expect(dropTarget).not.toBeNull();

    fireEvent.dragStart(dragHandle, {
      dataTransfer: { effectAllowed: "move", setData: vi.fn() },
    });
    fireEvent.dragOver(dropTarget!, { dataTransfer: { dropEffect: "move" } });
    fireEvent.drop(dropTarget!, { dataTransfer: { dropEffect: "move" } });

    expect(reorderPages).not.toHaveBeenCalled();
    expect(screen.getAllByText("01")[0]).toBeInTheDocument();
  });

  it("updates displayed numbers immediately in reorder mode", () => {
    render(
      <PageGrid
        projectId={1}
        chapterId={1}
        pages={samplePages}
        onPagesChange={() => undefined}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Reorder" }));

    const dragHandle = screen.getByRole("button", { name: "Drag page 2" });
    const dropTarget = screen.getByRole("button", { name: "Open page 1" }).parentElement;

    fireEvent.dragStart(dragHandle, {
      dataTransfer: { effectAllowed: "move", setData: vi.fn() },
    });
    fireEvent.drop(dropTarget!, { dataTransfer: { dropEffect: "move" } });

    const labels = screen.getAllByText(/0[12]/);
    expect(labels[0]).toHaveTextContent("01");
    expect(labels[1]).toHaveTextContent("02");
  });

  it("saves order with one API request", async () => {
    const { reorderPages } = await import("@/lib/api/chapters");
    vi.mocked(reorderPages).mockResolvedValue({
      id: 1,
      project_id: 1,
      chapter_number: 1,
      title: null,
      summary: null,
      pages: [
        { ...samplePages[1], page_number: 1 },
        { ...samplePages[0], page_number: 2 },
      ],
    });

    const onPagesChange = vi.fn();

    render(
      <PageGrid
        projectId={1}
        chapterId={1}
        pages={samplePages}
        onPagesChange={onPagesChange}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Reorder" }));

    const dragHandle = screen.getByRole("button", { name: "Drag page 2" });
    const dropTarget = screen.getByRole("button", { name: "Open page 1" }).parentElement;

    fireEvent.dragStart(dragHandle, {
      dataTransfer: { effectAllowed: "move", setData: vi.fn() },
    });
    fireEvent.drop(dropTarget!, { dataTransfer: { dropEffect: "move" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Order" }));

    await waitFor(() => {
      expect(reorderPages).toHaveBeenCalledTimes(1);
      expect(reorderPages).toHaveBeenCalledWith(1, 1, [2, 1]);
      expect(onPagesChange).toHaveBeenCalled();
    });
  });

  it("restores saved order on cancel", () => {
    render(
      <PageGrid
        projectId={1}
        chapterId={1}
        pages={samplePages}
        onPagesChange={() => undefined}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Reorder" }));

    const dragHandle = screen.getByRole("button", { name: "Drag page 2" });
    const dropTarget = screen.getByRole("button", { name: "Open page 1" }).parentElement;

    fireEvent.dragStart(dragHandle, {
      dataTransfer: { effectAllowed: "move", setData: vi.fn() },
    });
    fireEvent.drop(dropTarget!, { dataTransfer: { dropEffect: "move" } });
    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));

    expect(screen.queryByRole("button", { name: "Save Order" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Open page 1" })).toBeInTheDocument();
  });
});
