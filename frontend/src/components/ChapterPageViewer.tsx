"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api/client";
import { getChapter } from "@/lib/api/chapters";
import { getProject } from "@/lib/api/projects";
import type { ChapterDetail } from "@/lib/types";
import { PageViewer } from "./PageViewer";

interface ChapterPageViewerProps {
  projectId: number;
  chapterId: number;
}

export function ChapterPageViewer({ projectId, chapterId }: ChapterPageViewerProps) {
  const [projectName, setProjectName] = useState("Project");
  const [chapter, setChapter] = useState<ChapterDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;

    async function loadData() {
      try {
        const [project, chapterData] = await Promise.all([
          getProject(projectId),
          getChapter(projectId, chapterId),
        ]);
        if (active) {
          setProjectName(project.name);
          setChapter(chapterData);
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

    void loadData();
    return () => {
      active = false;
    };
  }, [projectId, chapterId]);

  if (loading) {
    return <p className="text-sm text-stone-500">Loading pages...</p>;
  }

  if (error || !chapter) {
    return (
      <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
        {error ?? "Chapter not found."}
      </p>
    );
  }

  return (
    <PageViewer
      projectId={projectId}
      chapterId={chapterId}
      projectName={projectName}
      chapterNumber={chapter.chapter_number}
      chapterTitle={chapter.title}
      pages={chapter.pages}
      onPagesChange={(pages) => setChapter({ ...chapter, pages })}
    />
  );
}
