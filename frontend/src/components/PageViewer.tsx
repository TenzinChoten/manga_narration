"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api/client";
import { deletePage } from "@/lib/api/chapters";
import { getMediaUrl } from "@/lib/api/client";
import type { Page } from "@/lib/types";
import {
  DeletePageConfirmDialog,
  TrashIcon,
} from "./DeletePageConfirmDialog";

interface PageViewerProps {
  projectId: number;
  chapterId: number;
  projectName: string;
  chapterNumber: number;
  chapterTitle: string | null;
  pages: Page[];
  onPagesChange: (pages: Page[]) => void;
}

export function PageViewer({
  projectId,
  chapterId,
  projectName,
  chapterNumber,
  chapterTitle,
  pages,
  onPagesChange,
}: PageViewerProps) {
  const sortedPages = useMemo(
    () => [...pages].sort((a, b) => a.page_number - b.page_number),
    [pages],
  );
  const [index, setIndex] = useState(0);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const currentPage = sortedPages[index];
  const total = sortedPages.length;

  useEffect(() => {
    if (index >= total && total > 0) {
      setIndex(total - 1);
    }
  }, [index, total]);

  const goPrevious = useCallback(() => {
    setIndex((current) => Math.max(0, current - 1));
  }, []);

  const goNext = useCallback(() => {
    setIndex((current) => Math.min(total - 1, current + 1));
  }, [total]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = 0;
    }
  }, [index, currentPage?.id]);

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "ArrowLeft") {
        goPrevious();
      }
      if (event.key === "ArrowRight") {
        goNext();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [goNext, goPrevious]);

  async function handleDeleteCurrentPage() {
    if (!currentPage || busy) {
      return;
    }

    setBusy(true);
    setError(null);

    try {
      const updated = await deletePage(projectId, chapterId, currentPage.id);
      const ordered = [...updated.pages].sort(
        (a, b) => a.page_number - b.page_number,
      );
      onPagesChange(ordered);
      setIndex((current) => Math.min(current, Math.max(ordered.length - 1, 0)));
      setConfirmDelete(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to delete page.");
    } finally {
      setBusy(false);
    }
  }

  if (!currentPage) {
    return (
      <div className="space-y-4">
        <p className="text-sm text-stone-500">No pages to display.</p>
        <Link
          href={`/projects/${projectId}/chapters/${chapterId}`}
          className="text-sm text-stone-600 underline"
        >
          Manage pages
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            href={`/projects/${projectId}`}
            className="text-sm text-stone-500 hover:text-stone-700"
          >
            ← {projectName}
          </Link>
          <h1 className="mt-2 text-xl font-medium tracking-tight">
            Chapter {chapterNumber}
            {chapterTitle ? ` · ${chapterTitle}` : ""}
          </h1>
          <p className="mt-1 text-sm text-stone-500">
            Page {currentPage.page_number} of {total} (position {index + 1} in
            order)
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Link
            href={`/projects/${projectId}/chapters/${chapterId}`}
            className="text-sm text-stone-600 underline"
          >
            Reorder pages
          </Link>
        </div>
      </div>

      <div className="rounded-lg border border-stone-200 bg-white p-4">
        <div
          ref={scrollRef}
          className="max-h-[75vh] overflow-x-hidden overflow-y-auto rounded-md bg-stone-50"
        >
          <img
            key={currentPage.id}
            src={getMediaUrl(currentPage.image_path)}
            alt={`Page ${currentPage.page_number}`}
            className="block h-auto w-full"
          />
        </div>
      </div>

      {error ? (
        <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center justify-between gap-4">
        <button
          type="button"
          onClick={goPrevious}
          disabled={index === 0 || busy}
          className="rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium disabled:opacity-40"
        >
          ← Previous
        </button>
        <span className="text-sm text-stone-500">
          {index + 1} / {total}
        </span>
        <button
          type="button"
          onClick={() => setConfirmDelete(true)}
          disabled={busy}
          className="inline-flex items-center gap-2 rounded-md border border-red-200 bg-white px-4 py-2 text-sm font-medium text-red-700 disabled:opacity-40"
        >
          <TrashIcon className="h-4 w-4" />
          Delete page
        </button>
        <button
          type="button"
          onClick={goNext}
          disabled={index >= total - 1 || busy}
          className="rounded-md border border-stone-300 bg-white px-4 py-2 text-sm font-medium disabled:opacity-40"
        >
          Next →
        </button>
      </div>

      <p className="text-center text-xs text-stone-400">
        Scroll to read tall pages · Use ← → to change pages
      </p>

      <DeletePageConfirmDialog
        pageNumber={currentPage.page_number}
        open={confirmDelete}
        busy={busy}
        onCancel={() => {
          if (!busy) {
            setConfirmDelete(false);
          }
        }}
        onConfirm={() => void handleDeleteCurrentPage()}
      />
    </div>
  );
}
