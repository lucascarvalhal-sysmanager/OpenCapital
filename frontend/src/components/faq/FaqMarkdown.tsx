"use client";

import { memo } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

import { cn } from "@/lib/utils";

type FaqMarkdownProps = {
  children: string;
  className?: string;
};

const components: Components = {
  h2({ children }) {
    return (
      <h2 className="mb-3 mt-10 border-b border-border/30 pb-2 text-[18px] font-semibold text-foreground first:mt-0 sm:text-[20px]">
        {children}
      </h2>
    );
  },
  h3({ children }) {
    return (
      <h3 className="mb-2 mt-6 text-[16px] font-semibold text-foreground first:mt-0">
        {children}
      </h3>
    );
  },
  p({ children }) {
    return (
      <p className="mb-4 text-[15px] leading-[1.8] text-foreground/75 last:mb-0">
        {children}
      </p>
    );
  },
  strong({ children }) {
    return <strong className="font-semibold text-foreground">{children}</strong>;
  },
  em({ children }) {
    return <em className="italic text-muted-foreground">{children}</em>;
  },
  a({ href, children }) {
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="font-medium text-primary underline underline-offset-2 hover:text-primary/80"
      >
        {children}
      </a>
    );
  },
  ul({ children }) {
    return (
      <ul className="mb-4 ml-5 list-disc space-y-1.5 last:mb-0 [&_ul]:mb-0 [&_ul]:mt-1">
        {children}
      </ul>
    );
  },
  ol({ children }) {
    return (
      <ol className="mb-4 ml-5 list-decimal space-y-1.5 last:mb-0 [&_ol]:mb-0 [&_ol]:mt-1">
        {children}
      </ol>
    );
  },
  li({ children }) {
    return (
      <li className="text-[15px] leading-[1.7] text-foreground/75">{children}</li>
    );
  },
  blockquote({ children }) {
    return (
      <blockquote className="mb-4 border-l-2 border-primary/40 pl-4 italic text-muted-foreground last:mb-0">
        {children}
      </blockquote>
    );
  },
  code({ children }) {
    return (
      <code className="rounded-md bg-foreground/10 px-1.5 py-0.5 font-mono text-[13px] text-primary">
        {children}
      </code>
    );
  },
  hr() {
    return <hr className="my-6 border-border/30" />;
  },
};

export const FaqMarkdown = memo(function FaqMarkdown({
  children,
  className,
}: FaqMarkdownProps) {
  return (
    <div className={cn("text-[15px] leading-relaxed", className)}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  );
});
