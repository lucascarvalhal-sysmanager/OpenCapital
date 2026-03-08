import { Input } from "@/components/ui/input";

import type { AgentFiltersValue } from "./types";

type AgentFiltersProps = {
  value: AgentFiltersValue;
  onChange: (next: AgentFiltersValue) => void;
};

export function AgentFilters({ value, onChange }: AgentFiltersProps) {
  return (
    <div className="grid gap-3 rounded-lg border border-border p-3 sm:grid-cols-2">
      <label className="space-y-1 text-data" htmlFor="agents-market-filter">
        <span className="text-muted-foreground">Filtrar por mercado</span>
        <select
          id="agents-market-filter"
          className="h-10 w-full rounded-md border border-input bg-transparent px-3 text-data outline-none"
          value={value.market}
          onChange={(event) => onChange({ ...value, market: event.target.value as AgentFiltersValue["market"] })}
        >
          <option value="all">Todos</option>
          <option value="B3">B3</option>
          <option value="indice">indice</option>
          <option value="cripto">cripto</option>
        </select>
      </label>

      <label className="space-y-1 text-data" htmlFor="agents-type-filter">
        <span className="text-muted-foreground">Filtrar por tipo</span>
        <Input
          id="agents-type-filter"
          value={value.type}
          onChange={(event) => onChange({ ...value, type: event.target.value })}
          placeholder="ex: news, chart"
        />
      </label>
    </div>
  );
}
