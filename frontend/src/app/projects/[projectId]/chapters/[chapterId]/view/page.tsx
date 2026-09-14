"use client";

import { useParams } from "next/navigation";
import { ChapterPageViewer } from "@/components/ChapterPageViewer";

export default function ChapterViewPage() {
  const params = useParams<{ projectId: string; chapterId: string }>();

  return (
    <ChapterPageViewer
      projectId={Number(params.projectId)}
      chapterId={Number(params.chapterId)}
    />
  );
}
