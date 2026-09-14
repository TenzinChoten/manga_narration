"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api/client";
import { getChapter } from "@/lib/api/chapters";
import type { ChapterDetail } from "@/lib/types";
import { PageGrid } from "./PageGrid";

interface ChapterDetailViewProps {
  projectId: number;
  chapterId: number;
  projectName: string;
}

export function ChapterDetailView({
  projectId,
  chapterId,
  projectName,
}: ChapterDetailViewProps) {
  const [chapter, setChapter] = useState<ChapterDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadChapter() {
      try {
        const data = await getChapter(projectId, chapterId);
        if (active) {
          setChapter(data);
          setError(null);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof ApiError ? err.message : "Unable to load chapter.",
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void loadChapter();
    return () => {
      active = false;
    };
  }, [projectId, chapterId]);

  if (loading) {
    return <p className="text-sm text-stone-500">Loading chapter...</p>;
  }

  if (error || !chapter) {
    return (
      <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
        {error ?? "Chapter not found."}
      </p>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <Link
          href={`/projects/${projectId}`}
          className="text-sm text-stone-500 hover:text-stone-700"
        >
          ← {projectName}
        </Link>
        <h1 className="mt-4 text-2xl font-medium tracking-tight">
          Chapter {chapter.chapter_number}
        </h1>
        {chapter.title ? (
          <p className="mt-2 text-base text-stone-600">{chapter.title}</p>
        ) : null}
        <div className="mt-3 flex flex-wrap items-center gap-4">
          <p className="text-sm text-stone-500">
            {chapter.pages.length} page{chapter.pages.length === 1 ? "" : "s"}
          </p>
          <Link
            href={`/projects/${projectId}/chapters/${chapterId}/view`}
            className="rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white"
          >
            Check order
          </Link>
        </div>
      </div>

      <div className="border-t border-stone-200 pt-8">
        <h2 className="mb-4 text-sm font-medium uppercase tracking-wide text-stone-500">
          Pages
        </h2>
        <PageGrid
          projectId={projectId}
          chapterId={chapterId}
          pages={chapter.pages}
          onPagesChange={(pages) => setChapter({ ...chapter, pages })}
        />
      </div>
    </div>
  );
}
