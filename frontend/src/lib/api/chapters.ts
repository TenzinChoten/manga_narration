import { apiRequest, uploadWithProgress } from "./client";
import type {
  ChapterDetail,
  ChapterIngestionResult,
  ChapterSummary,
} from "../types";

export async function listChapters(projectId: number): Promise<ChapterSummary[]> {
  return apiRequest<ChapterSummary[]>(`/api/projects/${projectId}/chapters`);
}

export async function getChapter(
  projectId: number,
  chapterId: number,
): Promise<ChapterDetail> {
  return apiRequest<ChapterDetail>(
    `/api/projects/${projectId}/chapters/${chapterId}`,
  );
}

export async function deletePage(
  projectId: number,
  chapterId: number,
  pageId: number,
): Promise<ChapterDetail> {
  return apiRequest<ChapterDetail>(
    `/api/projects/${projectId}/chapters/${chapterId}/pages/${pageId}`,
    { method: "DELETE" },
  );
}

export async function reorderPages(
  projectId: number,
  chapterId: number,
  pageIds: number[],
): Promise<ChapterDetail> {
  return apiRequest<ChapterDetail>(
    `/api/projects/${projectId}/chapters/${chapterId}/pages/reorder`,
    {
      method: "PUT",
      body: JSON.stringify({ page_ids: pageIds }),
    },
  );
}

export async function uploadChapterZip(
  projectId: number,
  params: {
    chapterNumber: number;
    title?: string;
    file: File;
    onProgress?: (percent: number) => void;
  },
): Promise<ChapterIngestionResult> {
  const formData = new FormData();
  formData.append("chapter_number", String(params.chapterNumber));
  if (params.title) {
    formData.append("title", params.title);
  }
  formData.append("file", params.file);

  return uploadWithProgress<ChapterIngestionResult>(
    `/api/projects/${projectId}/chapters/upload`,
    formData,
    params.onProgress,
  );
}
