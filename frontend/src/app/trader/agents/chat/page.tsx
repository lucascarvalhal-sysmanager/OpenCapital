import { AgentChat } from "@/components/agent-chat";

type PageProps = {
  searchParams?: Promise<{ agent?: string }>;
};

export default async function TraderAgentsChatPage({ searchParams }: PageProps) {
  const resolved = await searchParams;
  const initialAgentName = resolved?.agent ? decodeURIComponent(resolved.agent) : undefined;
  return (
    <div className="container mx-auto px-6 py-8">
      <AgentChat initialAgentName={initialAgentName} />
    </div>
  );
}
