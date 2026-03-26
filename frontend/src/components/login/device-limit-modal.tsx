"use client";

import { Monitor, ShieldAlert } from "lucide-react";
import { Syne } from "next/font/google";
import Link from "next/link";

import { cn } from "@/lib/utils";

const syne = Syne({ subsets: ["latin"], display: "swap", weight: ["600", "700"] });

type DeviceInfo = {
  device_id: string;
  device_name: string;
  last_seen_at: string;
};

type DeviceLimitModalProps = {
  devices: DeviceInfo[];
};

export function DeviceLimitModal({ devices }: DeviceLimitModalProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#0A0A0A] px-6">
      <div className="w-full max-w-md animate-capital-reveal text-center">
        <div className="mx-auto mb-6 flex size-16 items-center justify-center rounded-2xl border border-white/[0.06] bg-white/[0.03]">
          <ShieldAlert className="size-8 text-amber-400/80" />
        </div>

        <h1 className={cn("text-[22px] text-white", syne.className)}>
          Limite de dispositivos atingido
        </h1>
        <p className="mt-2 text-[14px] text-white/40">
          Sua conta ja esta conectada em 2 dispositivos. Remova um para continuar.
        </p>

        <div className="mt-6 space-y-3">
          {devices.map((d) => (
            <div
              key={d.device_id}
              className="flex items-center gap-3 rounded-xl border border-white/[0.06] bg-white/[0.03] px-4 py-3 text-left"
            >
              <Monitor className="size-5 shrink-0 text-white/30" />
              <div>
                <p className="text-[14px] font-medium text-white/80">{d.device_name}</p>
                {d.last_seen_at && (
                  <p className="text-[12px] text-white/30">
                    Ultimo acesso: {new Date(d.last_seen_at).toLocaleDateString("pt-BR")}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>

        <Link
          href="/profile#devices"
          className="mt-6 flex h-11 w-full items-center justify-center rounded-xl bg-signal-green text-[14px] font-semibold text-white transition-colors hover:bg-mint-glow"
        >
          Gerenciar dispositivos
        </Link>

        <p className="mt-4 text-[12px] text-white/25">
          Remova um dispositivo para continuar acessando neste.
        </p>
      </div>
    </div>
  );
}
