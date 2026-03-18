"use client";

import { useState } from "react";
import { ChevronDown } from "lucide-react";

import { FaqMarkdown } from "./FaqMarkdown";

interface FaqItem {
  question: string;
  answer: string;
}

/** Parse markdown content into Q&A pairs — h2 headings become questions */
export function parseFaqItems(content: string): FaqItem[] {
  const items: FaqItem[] = [];
  const sections = content.split(/^## /m).filter(Boolean);

  for (const section of sections) {
    const newlineIdx = section.indexOf("\n");
    if (newlineIdx === -1) continue;

    const question = section.slice(0, newlineIdx).trim();
    const answer = section.slice(newlineIdx + 1).trim();
    if (question && answer) {
      items.push({ question, answer });
    }
  }

  return items;
}

function AccordionItem({
  item,
  index,
  open,
  onToggle,
}: {
  item: FaqItem;
  index: number;
  open: boolean;
  onToggle: () => void;
}) {
  return (
    <div
      className="border-b border-border/30 last:border-b-0"
      style={{ animationDelay: `${index * 40}ms` }}
    >
      <button
        type="button"
        onClick={onToggle}
        className="flex w-full items-start justify-between gap-4 py-5 text-left transition-colors hover:text-primary"
      >
        <span className="text-[15px] font-medium leading-snug text-foreground sm:text-[16px]">
          {item.question}
        </span>
        <ChevronDown
          className={`mt-0.5 size-5 shrink-0 text-muted-foreground/30 transition-transform duration-300 ${
            open ? "rotate-180 text-primary" : ""
          }`}
        />
      </button>

      <div
        className="grid transition-[grid-template-rows] duration-300 ease-out"
        style={{ gridTemplateRows: open ? "1fr" : "0fr" }}
      >
        <div className="overflow-hidden">
          <div className="pb-6">
            <FaqMarkdown>{item.answer}</FaqMarkdown>
          </div>
        </div>
      </div>
    </div>
  );
}

export function FaqAccordion({ content }: { content: string }) {
  const items = parseFaqItems(content);
  const [openIndex, setOpenIndex] = useState<number | null>(null);

  return (
    <div className="rounded-xl border border-border bg-card/30 px-5 sm:px-6">
      {items.map((item, i) => (
        <AccordionItem
          key={i}
          item={item}
          index={i}
          open={openIndex === i}
          onToggle={() => setOpenIndex(openIndex === i ? null : i)}
        />
      ))}
    </div>
  );
}
