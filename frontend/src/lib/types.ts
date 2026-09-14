/** Shared API types for the Manga Narrator frontend. */

export interface Project {
  id: number;
  name: string;
  description: string | null;
  chapter_count: number;
  created_at: string;
  updated_at: string;
}

export interface ChapterSummary {
  id: number;
  project_id: number;
  chapter_number: number;
  title: string | null;
  page_count: number;
}

export interface Page {
  id: number;
  page_number: number;
  width: number | null;
  height: number | null;
  image_path: string;
}

export interface ChapterDetail {
  id: number;
  project_id: number;
  chapter_number: number;
  title: string | null;
  summary: string | null;
  pages: Page[];
  warnings?: string[];
}

export interface ChapterIngestionResult {
  id: number;
  project_id: number;
  chapter_number: number;
  title: string | null;
  summary: string | null;
  pages: Page[];
}
