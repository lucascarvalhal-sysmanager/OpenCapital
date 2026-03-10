export type FlowHistoryFeedback = {
  outcome: "hit" | "miss";
  rating: number;
  comment: string;
  submittedAt?: string | null;
};

export type FlowHistoryItem = {
  id: string;
  agentSlug: string;
  agentName: string;
  input: string;
  resultKind: string;
  resultData: Record<string, unknown> | string | null;
  rendererKey?: string | null;
  durationMs?: number | null;
  imageUrl?: string | null;
  createdAt?: string | null;
  feedback?: FlowHistoryFeedback | null;
};

export type FlowHistoryResponse = {
  items: FlowHistoryItem[];
  page: number;
  page_size: number;
  has_next: boolean;
};
