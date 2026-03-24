"use client";

import { useCallback, useState } from "react";

type ViaCepData = {
  logradouro: string;
  bairro: string;
  localidade: string;
  uf: string;
};

type UseViaCepReturn = {
  loading: boolean;
  error: string | null;
  fetchAddress: (cep: string) => Promise<ViaCepData | null>;
};

export function useViaCep(): UseViaCepReturn {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAddress = useCallback(async (cep: string): Promise<ViaCepData | null> => {
    const digits = cep.replace(/\D/g, "");
    if (digits.length !== 8) {
      setError("CEP deve ter 8 digitos");
      return null;
    }

    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`https://viacep.com.br/ws/${digits}/json/`);
      if (!response.ok) {
        setError("Falha ao consultar CEP");
        return null;
      }

      const data = await response.json();
      if (data.erro) {
        setError("CEP nao encontrado");
        return null;
      }

      return {
        logradouro: data.logradouro || "",
        bairro: data.bairro || "",
        localidade: data.localidade || "",
        uf: data.uf || "",
      };
    } catch {
      setError("Erro ao consultar CEP");
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return { loading, error, fetchAddress };
}
