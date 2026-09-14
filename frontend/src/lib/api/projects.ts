import { apiRequest } from "./client";
import type { Project } from "../types";

export async function listProjects(): Promise<Project[]> {
  return apiRequest<Project[]>("/api/projects");
}

export async function getProject(projectId: number): Promise<Project> {
  return apiRequest<Project>(`/api/projects/${projectId}`);
}

export async function createProject(name: string): Promise<Project> {
  return apiRequest<Project>("/api/projects", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}
