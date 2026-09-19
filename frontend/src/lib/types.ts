export type Platform = "windows";
export type Confidence = "high" | "medium" | "low";
export type VerificationStatus = "unverified" | "verified" | "failed";
export type Difficulty = "beginner" | "intermediate";
export type Complexity = "low" | "medium" | "high";
export type Recommendation = "resolve" | "escalate" | "escalate-urgent";
export type Tone = "patient" | "firm" | "brief";

export interface SourceArticle {
  article_id: string;
  title: string;
  score: number;
  verification_status: VerificationStatus;
}

export interface QueryRequest {
  query: string;
  platform: Platform;
}

export interface QueryResponse {
  answer: string;
  steps: string[];
  escalate_if: string[];
  sources: SourceArticle[];
  confidence: Confidence;
  note: string | null;
}

export interface EscalateRequest {
  description: string;
  steps_tried: string[];
  platform: Platform;
}

export interface EscalateResponse {
  complexity: Complexity;
  recommendation: Recommendation;
  reason: string;
  escalation_note: string;
  capture_before_escalating: string[];
}

export interface TranslateRequest {
  technical_text: string;
  tone: Tone;
}

export interface TranslateResponse {
  plain_text: string;
  tone_used: Tone;
}

export interface ScenarioSummary {
  id: string;
  number: number;
  title: string;
  category: string;
  tags: string[];
  difficulty: Difficulty;
}

export interface ScenarioListResponse {
  scenarios: ScenarioSummary[];
}

export interface ResolutionPath {
  path: string;
  steps: string[];
}

export interface ScenarioEnvironment {
  os: string;
  identity: string;
  apps: string[];
  user_type: string;
}

export interface ScenarioDetail {
  article_id: string;
  number: number;
  platform: Platform;
  category: string;
  difficulty: Difficulty;
  verification_status: VerificationStatus;
  title: string;
  symptoms: string[];
  environment: ScenarioEnvironment;
  root_cause: string;
  resolution: ResolutionPath[];
  workaround: string;
  escalate_if: string[];
  capture_before_escalating: string[];
  plain_language: string;
  tags: string[];
}

export interface ApiError {
  error: string;
  code: string;
}
