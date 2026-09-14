"use client";

import { useEffect, useMemo, useState, type DragEvent } from "react";
import { ApiError, getMediaUrl } from "@/lib/api/client";
import { deletePage, reorderPages } from "@/lib/api/chapters";
import type { Page } from "@/lib/types";
import {
  DeletePageConfirmDialog,
  TrashIcon,
} from "./DeletePageConfirmDialog";
import { PagePreview } from "./PagePreview";

interface PageGridProps {
  pages: Page[];
  projectId?: number;
  chapterId?: number;
  onPagesChange?: (pages: Page[]) => void;
}

function sortByPageNumber(pages: Page[]): Page[] {
  return [...pages].sort((a, b) => a.page_number - b.page_number);
}

function sameOrder(left: Page[], right: Page[]): boolean {
  if (left.length !== right.length) {
    return false;
  }
  return left.every((page, index) => page.id === right[index]?.id);
}

export function PageGrid({
  pages,
  projectId,
  chapterId,
  onPagesChange,
}: PageGridProps) {
  const savedPages = useMemo(() => sortByPageNumber(pages), [pages]);
  const [reorderMode, setReorderMode] = useState(false);
  const [workingPages, setWorkingPages] = useState<Page[]>(savedPages);
  const [activePage, setActivePage] = useState<Page | null>(null);
  const [pendingDelete, setPendingDelete] = useState<Page | null>(null);
  const [dragIndex, setDragIndex] = useState<number | null>(null);
  const [busyPageId, setBusyPageId] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [warning, setWarning] = useState<string | null>(null);

  const canManage =
    projectId !== undefined &&
    chapterId !== undefined &&
    onPagesChange !== undefined;
  const displayPages = reorderMode ? workingPages : savedPages;
  const hasUnsavedOrder = reorderMode && !sameOrder(workingPages, savedPages);
  const busy = busyPageId !== null || saving;

  useEffect(() => {
    if (!reorderMode) {
      setWorkingPages(savedPages);
    }
  }, [savedPages, reorderMode]);

  function syncPages(nextPages: Page[]) {
    onPagesChange?.(sortByPageNumber(nextPages));
  }

  function enterReorderMode() {
    setError(null);
    setWorkingPages(savedPages);
    setReorderMode(true);
  }

  function exitReorderMode() {
    setReorderMode(false);
    setWorkingPages(savedPages);
    setDragIndex(null);
  }

  function handleCancelReorder() {
    if (busy) {
      return;
    }

    if (
      hasUnsavedOrder &&
      !window.confirm("Discard unsaved page order changes?")
    ) {
      return;
    }

    exitReorderMode();
    setError(null);
  }

  async function handleSaveOrder() {
    if (!canManage || saving || !reorderMode) {
      return;
    }

    setSaving(true);
    setError(null);

    try {
      const updated = await reorderPages(
        projectId,
        chapterId,
        workingPages.map((page) => page.id),
      );
      syncPages(updated.pages);
      setReorderMode(false);
      setDragIndex(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to save page order.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(page: Page) {
    if (!canManage || busyPageId !== null || reorderMode) {
      return;
    }

    setBusyPageId(page.id);
    setError(null);
    setWarning(null);

    try {
      const updated = await deletePage(projectId, chapterId, page.id);
      syncPages(updated.pages);
      if (updated.warnings?.length) {
        setWarning(updated.warnings.join(" "));
      }
      setActivePage((current) =>
        current?.id === page.id ? null : current,
      );
      setPendingDelete(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to delete page.");
    } finally {
      setBusyPageId(null);
    }
  }

  function handleDrop(targetIndex: number) {
    if (!reorderMode || dragIndex === null || dragIndex === targetIndex || busy) {
      return;
    }

    const nextItems = [...workingPages];
    const [moved] = nextItems.splice(dragIndex, 1);
    nextItems.splice(targetIndex, 0, moved);
    setDragIndex(null);
    setWorkingPages(nextItems);
  }

  function handleDragStart(index: number, event: DragEvent<HTMLButtonElement>) {
    if (!reorderMode || busy) {
      event.preventDefault();
      return;
    }

    setDragIndex(index);
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", String(index));
  }

  return (
    <>
      {canManage ? (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          {reorderMode ? (
            <p className="text-sm font-medium text-stone-700">Reorder pages</p>
          ) : (
            <p className="text-sm text-stone-500">
              Click a page to preview. Use Reorder to change page order.
            </p>
          )}
          {!reorderMode ? (
            <button
              type="button"
              onClick={enterReorderMode}
              disabled={savedPages.length < 2 || busy}
              className="rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium disabled:opacity-50"
            >
              Reorder
            </button>
          ) : null}
        </div>
      ) : null}

      {warning ? (
        <p className="mb-4 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          {warning}
        </p>
      ) : null}

      {error ? (
        <p className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      ) : null}

      <div
        className={`grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 ${
          reorderMode ? "rounded-lg border-2 border-dashed border-stone-300 bg-stone-50 p-3" : ""
        }`}
      >
        {displayPages.map((page, index) => {
          const displayNumber = reorderMode ? index + 1 : page.page_number;

          return (
            <div
              key={page.id}
              onDragOver={
                reorderMode
                  ? (event) => {
                      event.preventDefault();
                      event.dataTransfer.dropEffect = "move";
                    }
                  : undefined
              }
              onDrop={
                reorderMode
                  ? (event) => {
                      event.preventDefault();
                      handleDrop(index);
                    }
                  : undefined
              }
              className={`relative overflow-hidden rounded-md border bg-white transition-colors ${
                reorderMode && dragIndex === index
                  ? "border-stone-400 opacity-70"
                  : "border-stone-200 hover:border-stone-300"
              }`}
            >
              {canManage && reorderMode ? (
                <button
                  type="button"
                  draggable={!busy}
                  aria-label={`Drag page ${displayNumber}`}
                  disabled={busy}
                  onDragStart={(event) => handleDragStart(index, event)}
                  onDragEnd={() => setDragIndex(null)}
                  className="absolute left-1 top-1 z-10 cursor-grab rounded-md border border-stone-200 bg-white/95 px-1 py-0.5 text-xs text-stone-500 shadow-sm active:cursor-grabbing disabled:opacity-50"
                >
                  ⋮⋮
                </button>
              ) : null}

              {canManage && !reorderMode ? (
                <button
                  type="button"
                  aria-label={`Delete page ${page.page_number}`}
                  disabled={busy}
                  onClick={(event) => {
                    event.stopPropagation();
                    setPendingDelete(page);
                  }}
                  className="absolute right-1 top-1 z-10 rounded-md border border-red-200 bg-white/95 p-1 text-red-700 shadow-sm disabled:opacity-50"
                >
                  <TrashIcon className="h-3.5 w-3.5" />
                </button>
              ) : null}

              <button
                type="button"
                aria-label={`Open page ${displayNumber}`}
                disabled={busyPageId === page.id || reorderMode}
                className="block w-full text-left disabled:opacity-50"
                onClick={() => {
                  if (!reorderMode) {
                    setActivePage(page);
                  }
                }}
              >
                <div className="aspect-[2/3] bg-stone-100">
                  <img
                    src={getMediaUrl(page.image_path)}
                    alt={`Page ${displayNumber}`}
                    loading="lazy"
                    draggable={false}
                    className="h-full w-full object-cover"
                  />
                </div>
                <p className="px-2 py-2 text-xs text-stone-500">
                  {String(displayNumber).padStart(2, "0")}
                </p>
              </button>
            </div>
          );
        })}
      </div>

      {reorderMode ? (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={handleCancelReorder}
            disabled={busy}
            className="rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => void handleSaveOrder()}
            disabled={busy || !hasUnsavedOrder}
            className="rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Order"}
          </button>
        </div>
      ) : null}

      {activePage ? (
        <PagePreview page={activePage} onClose={() => setActivePage(null)} />
      ) : null}

      <DeletePageConfirmDialog
        pageNumber={pendingDelete?.page_number ?? 0}
        open={pendingDelete !== null}
        busy={busyPageId === pendingDelete?.id}
        onCancel={() => {
          if (busyPageId === null) {
            setPendingDelete(null);
          }
        }}
        onConfirm={() => {
          if (pendingDelete) {
            void handleDelete(pendingDelete);
          }
        }}
      />
    </>
  );
}
