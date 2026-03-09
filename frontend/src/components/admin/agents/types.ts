export type AdminAgent = {
  id: string;
  name: string;
  slug: string;
  tagline: string;
  description: string;
  features: string[];
  ctaText: string;
  icon: string;
  color: string;
  status: "active" | "inactive";
  runtimeEndpoint: string;
  available: boolean;
  createdAt?: string;
  updatedAt?: string;
  createdBy?: string;
  updatedBy?: string;
};
