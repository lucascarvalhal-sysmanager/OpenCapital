"use client";

import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "@/lib/api-client";
import type { UserProfile, UserProfileRaw } from "@/lib/profile";
import { normalizeProfile } from "@/lib/profile";

export function useProfile() {
  const [data, setData] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const raw = await apiRequest<UserProfileRaw>("/api/v1/users/me/profile");
      setData(normalizeProfile(raw));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar perfil");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return { data, isLoading, error, reload: load };
}
