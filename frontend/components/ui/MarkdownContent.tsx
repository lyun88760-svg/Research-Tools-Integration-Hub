'use client';

import { useState, type ReactElement } from 'react';
import { Check, Copy } from 'lucide-react';
import { cn } from '@/lib/utils';

const TEXT = {
  copied: '\u5df2\u590d\u5236',
  copy: '\u590d\u5236',
};

export function MarkdownContent({ content }: { content: string }) {
  const [copied, setCopied] = useState<string | null>(null);

  const copyCode = async (code: string, id: string) => {
    await navigator.clipboard.writeText(code);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const renderInline = (text: string) => {
    const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g);
    return parts.map((part, index) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return (
          <strong key={index} className="font-semibold">
            {part.slice(2, -2)}
          </strong>
        );
      }

      if (part.startsWith('`') && part.endsWith('`')) {
        return (
          <code key={index} className="rounded bg-slate-100 px-1.5 py-0.5 text-sm text-slate-800">
            {part.slice(1, -1)}
          </code>
        );
      }

      if (part.startsWith('[') && part.includes('](')) {
        const match = part.match(/\[([^\]]+)\]\(([^)]+)\)/);
        if (match) {
          return (
            <a key={index} href={match[2]} className="text-blue-600 hover:underline">
              {match[1]}
            </a>
          );
        }
      }

      return part;
    });
  };

  const renderContent = (text: string) => {
    const lines = text.split('\n');
    const elements: ReactElement[] = [];
    let inCodeBlock = false;
    let codeContent = '';
    let codeId = 0;

    lines.forEach((line, index) => {
      if (line.startsWith('```')) {
        if (inCodeBlock) {
          elements.push(
            <div key={`code-${index}`} className="group relative my-4">
              <button
                onClick={() => copyCode(codeContent, `code-${codeId}`)}
                className={cn(
                  'absolute right-2 top-2 flex items-center gap-1 rounded-md bg-slate-700 px-2 py-1 text-xs text-slate-300 opacity-0 transition-opacity',
                  'group-hover:opacity-100'
                )}
              >
                {copied === `code-${codeId}` ? (
                  <>
                    <Check className="h-3 w-3" />
                    {TEXT.copied}
                  </>
                ) : (
                  <>
                    <Copy className="h-3 w-3" />
                    {TEXT.copy}
                  </>
                )}
              </button>
              <pre className="overflow-x-auto rounded-xl bg-slate-900 p-4 text-slate-100">
                <code>{codeContent}</code>
              </pre>
            </div>
          );
          codeContent = '';
          inCodeBlock = false;
        } else {
          inCodeBlock = true;
          codeId += 1;
        }
      } else if (inCodeBlock) {
        codeContent += (codeContent ? '\n' : '') + line;
      } else if (line.startsWith('# ')) {
        elements.push(
          <h1 key={index} className="mb-4 mt-8 text-2xl font-bold">
            {line.slice(2)}
          </h1>
        );
      } else if (line.startsWith('## ')) {
        elements.push(
          <h2 key={index} className="mb-3 mt-6 text-xl font-bold">
            {line.slice(3)}
          </h2>
        );
      } else if (line.startsWith('### ')) {
        elements.push(
          <h3 key={index} className="mb-2 mt-4 text-lg font-semibold">
            {line.slice(4)}
          </h3>
        );
      } else if (line.startsWith('- ')) {
        elements.push(
          <li key={index} className="ml-4 list-disc text-slate-600">
            {renderInline(line.slice(2))}
          </li>
        );
      } else if (line.match(/^\d+\. /)) {
        const num = line.match(/^(\d+)\. /)?.[1];
        elements.push(
          <li key={index} className="ml-4 list-decimal text-slate-600">
            {renderInline(line.slice((num?.length || 0) + 2))}
          </li>
        );
      } else if (line.trim()) {
        elements.push(
          <p key={index} className="my-2 leading-relaxed text-slate-600">
            {renderInline(line)}
          </p>
        );
      }
    });

    return elements;
  };

  return <div className="prose prose-slate max-w-none">{renderContent(content)}</div>;
}
