"use client";

import { useParams } from "next/navigation";
import { ChapterList } from "@/components/ChapterList";

export default function ProjectPage() {
  const params = useParams<{ projectId: string }>();
  return <ChapterList projectId={Number(params.projectId)} />;
}
