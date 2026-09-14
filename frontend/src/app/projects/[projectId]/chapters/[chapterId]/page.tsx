"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ChapterDetailView } from "@/components/ChapterDetailView";
import { getProject } from "@/lib/api/projects";

export default function ChapterPage() {
  const params = useParams<{ projectId: string; chapterId: string }>();
  const projectId = Number(params.projectId);
  const chapterId = Number(params.chapterId);
  const [projectName, setProjectName] = useState("Project");

  useEffect(() => {
    void getProject(projectId).then((project) => setProjectName(project.name));
  }, [projectId]);

  return (
    <ChapterDetailView
      projectId={projectId}
      chapterId={chapterId}
      projectName={projectName}
    />
  );
}
