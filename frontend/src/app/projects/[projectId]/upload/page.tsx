"use client";

import { useParams } from "next/navigation";
import { ChapterUpload } from "@/components/ChapterUpload";
import { useEffect, useState } from "react";
import { getProject } from "@/lib/api/projects";

export default function UploadPage() {
  const params = useParams<{ projectId: string }>();
  const projectId = Number(params.projectId);
  const [projectName, setProjectName] = useState("Project");

  useEffect(() => {
    void getProject(projectId).then((project) => setProjectName(project.name));
  }, [projectId]);

  return <ChapterUpload projectId={projectId} projectName={projectName} />;
}
