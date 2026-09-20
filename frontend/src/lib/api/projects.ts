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

export async function updateProject(
  projectId: number,
  payload: { name?: string; description?: string | null },
): Promise<Project> {
  return apiRequest<Project>(`/api/projects/${projectId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteProject(projectId: number): Promise<void> {
  return apiRequest<void>(`/api/projects/${projectId}`, {
    method: "DELETE",
  });
}
