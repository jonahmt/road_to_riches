export const DESIGN_REVIEW_API_BASE = "/api/design-review/v1" as const;

export const reviewUiStyles = ["merchant", "midnight"] as const;
export const reviewArtworks = ["storefront", "mark"] as const;
export const reviewScenes = ["shop"] as const;
export const reviewStages = ["turn-menu", "purchase", "settled", "rent"] as const;
export const reviewFeedbackStatuses = ["open", "in_progress", "closed"] as const;

export type ReviewUiStyle = (typeof reviewUiStyles)[number];
export type ReviewArtwork = (typeof reviewArtworks)[number];
export type ReviewScene = (typeof reviewScenes)[number];
export type ReviewStage = (typeof reviewStages)[number];
export type ReviewFeedbackStatus = (typeof reviewFeedbackStatuses)[number];

export interface ReviewSelection {
  version: 1;
  revision: number;
  selectedVariant: ReviewUiStyle;
  picks: { uiStyle: ReviewUiStyle; artwork: ReviewArtwork };
  updatedAt: string;
}

export interface ReviewSelectionUpdate {
  expectedRevision: number;
  picks: { uiStyle: ReviewUiStyle; artwork: ReviewArtwork };
}

export interface ReviewPin { x: number; y: number }

export interface ReviewFeedbackInput {
  scene: ReviewScene;
  stage: ReviewStage | null;
  variant: ReviewUiStyle;
  artwork: ReviewArtwork;
  pin: ReviewPin | null;
  text: string;
}

export interface ReviewFeedback extends ReviewFeedbackInput {
  id: string;
  createdAt: string;
  issueId: string;
  status: ReviewFeedbackStatus;
}
