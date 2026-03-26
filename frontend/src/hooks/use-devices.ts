"use client";

import { useCallback, useEffect, useState } from "react";

import { apiRequest } from "@/lib/api-client";

type DeviceOut = {
  device_id: string;
  device_name: string;
  last_seen_at: string;
  created_at: string;
  is_current: boolean;
};

type DevicesResponse = {
  devices: DeviceOut[];
  total: number;
  max_allowed: number;
};

export function useDevices() {
  const [devices, setDevices] = useState<DeviceOut[]>([]);
  const [total, setTotal] = useState(0);
  const [maxAllowed, setMaxAllowed] = useState(2);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await apiRequest<DevicesResponse>("/api/v1/users/me/devices");
      setDevices(data.devices);
      setTotal(data.total);
      setMaxAllowed(data.max_allowed);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erro ao carregar dispositivos");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { devices, total, maxAllowed, isLoading, error, reload };
}
