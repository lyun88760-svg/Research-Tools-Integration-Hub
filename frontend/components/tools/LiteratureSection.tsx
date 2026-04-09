'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import {
  BookOpen,
  ExternalLink,
  FileText,
  Loader2,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { literatureApi } from '@/lib/api';
import { getApiErrorMessage } from '@/lib/api-error';
import { cn } from '@/lib/utils';
import type { ArxivPaper, LiteratureAISummary, LiteratureReference, User } from '@/types';

interface LiteratureSectionProps {
  toolId: number;
  currentUser: User | null;
}

interface LiteratureFormState {
  title: string;
  authors: string;
  year: string;
  venue: string;
  doi: string;
  url: string;
  abstract: string;
  tagsInput: string;
}

interface ArxivSearchState {
  query: string;
  results: ArxivPaper[];
  totalResults: number;
  isSearching: boolean;
  isImporting: string | null;
}

type SummaryMap = Record<string, LiteratureAISummary>;

const TEXT = {
  abstractLabel: '\u6458\u8981',
  addReference: '\u6dfb\u52a0\u6587\u732e',
  aiSummary: 'AI \u6982\u62ec',
  authorFallback: '\u672a\u586b\u5199\u4f5c\u8005',
  autoImported: '\u5df2\u81ea\u52a8\u5bfc\u5165\u5230\u5f53\u524d\u5de5\u5177\u7684\u6587\u732e\u5e93',
  batchComplete: (processed: number, total: number, cached: number) =>
    `\u6279\u91cf\u5b8c\u6210\uff1a${processed}/${total} \u7bc7\uff0c\u7f13\u5b58\u547d\u4e2d ${cached} \u7bc7`,
  batchEmpty: '\u5f53\u524d\u6ca1\u6709\u53ef\u603b\u7ed3\u7684\u6587\u732e',
  batchGenerate: '\u6279\u91cf AI \u6982\u62ec',
  batchGenerating: '\u6279\u91cf\u751f\u6210\u4e2d...',
  cancel: '\u53d6\u6d88',
  chinese: '\u4e2d\u6587',
  createFailed: '\u6dfb\u52a0\u6587\u732e\u5931\u8d25',
  deleteConfirm: '\u786e\u5b9a\u8981\u5220\u9664\u8fd9\u6761\u6587\u732e\u5417\uff1f',
  deleteFailed: '\u5220\u9664\u6587\u732e\u5931\u8d25',
  doiLabel: 'DOI',
  emptyHint: '\u8fd8\u6ca1\u6709\u76f8\u5173\u6587\u732e\uff0c\u53ef\u4ee5\u5148\u901a\u8fc7 DOI\u3001arXiv ID \u6216\u5173\u952e\u8bcd\u641c\u7d22\uff0c\u4e5f\u53ef\u4ee5\u624b\u52a8\u8865\u5f55\u3002',
  emptyLibrary: '\u6682\u65e0\u6587\u732e',
  english: 'English',
  generateFirst: '\u8fd8\u6ca1\u6709 AI \u6982\u62ec\uff0c\u53ef\u4ee5\u5148\u751f\u6210\u4e00\u4efd\u7ed3\u6784\u5316\u603b\u7ed3\u3002',
  heading: '\u76f8\u5173\u6587\u732e',
  importFailed: '\u5bfc\u5165 arXiv \u6587\u732e\u5931\u8d25',
  importLibrary: '\u5bfc\u5165\u5230\u6587\u732e\u5e93',
  importing: '\u5bfc\u5165\u4e2d...',
  importSuccess: '\u5df2\u5bfc\u5165\u5230\u6587\u732e\u5e93',
  intro:
    '\u652f\u6301 DOI\u3001arXiv ID \u4e0e\u5173\u952e\u8bcd\u68c0\u7d22\uff0c\u53ef\u4e00\u952e\u5bfc\u5165\u5e76\u751f\u6210 AI \u6982\u62ec\uff0c\u9002\u5408\u5feb\u901f\u6574\u7406\u5de5\u5177\u7684\u7406\u8bba\u57fa\u7840\u3001\u5f15\u7528\u6765\u6e90\u548c\u5206\u6790\u7ebf\u7d22\u3002',
  keyPointsEn: 'Key Points',
  keyPointsZh: '\u8981\u70b9',
  language: '\u6982\u62ec\u8bed\u8a00',
  limitationsEn: 'Limitations',
  limitationsZh: '\u5c40\u9650\u6027',
  linkLabel: '\u67e5\u770b\u539f\u6587',
  listHeading: '\u6587\u732e\u5e93',
  listIntro:
    '\u7528\u4e8e\u5b58\u653e\u5de5\u5177\u76f8\u5173\u8bba\u6587\u3001\u57fa\u51c6\u6d4b\u8bc4\u3001\u65b9\u6cd5\u62a5\u544a\u4e0e\u5f15\u7528\u7ebf\u7d22\u3002',
  listMeta: (count: number) => `\u5df2\u6536\u5f55 ${count} \u7bc7`,
  loginFirst: '\u8bf7\u5148\u767b\u5f55',
  loginHint:
    '\u672a\u767b\u5f55\u65f6\u4ecd\u53ef\u641c\u7d22\uff0c\u767b\u5f55\u540e\u624d\u80fd\u4fdd\u5b58\u6587\u732e\u3001\u5bfc\u5165 arXiv \u7ed3\u679c\u548c\u751f\u6210 AI \u6982\u62ec\u3002',
  manualHeading: '\u624b\u52a8\u8865\u5f55',
  manualIntro:
    '\u9002\u5408\u5f55\u5165\u7cfb\u7edf\u8fd8\u6ca1\u6709\u6536\u5f55\u7684\u8bba\u6587\u3001\u767d\u76ae\u4e66\u6216\u5185\u90e8\u62a5\u544a\uff0c\u4fbf\u4e8e\u540e\u7eed\u68c0\u7d22\u548c\u603b\u7ed3\u3002',
  metaFallback: '\u672a\u8865\u5145\u4f5c\u8005\u3001\u5e74\u4efd\u6216\u6765\u6e90',
  placeholderAbstract: '\u6458\u8981\uff08\u53ef\u9009\uff09',
  placeholderAuthors: '\u4f5c\u8005\uff08\u4f8b\u5982\uff1aAlice, Bob\uff09',
  placeholderDoi: 'DOI',
  placeholderQuery: '\u8f93\u5165 DOI\u3001arXiv ID \u6216\u5173\u952e\u8bcd',
  placeholderTags: '\u6807\u7b7e\uff08\u9017\u53f7\u5206\u9694\uff09\uff0c\u4f8b\u5982\uff1aLLM,RAG,benchmark',
  placeholderTitle: '\u8bba\u6587\u6807\u9898',
  placeholderUrl: '\u6587\u732e\u94fe\u63a5\uff08URL\uff09',
  placeholderVenue: '\u671f\u520a\u3001\u4f1a\u8bae\u6216\u51fa\u7248\u6765\u6e90',
  placeholderYear: '\u5e74\u4efd\uff08\u4f8b\u5982\uff1a2025\uff09',
  quickSearch: '\u667a\u80fd\u5bfc\u5165 / \u641c\u7d22',
  quickSearchIntro:
    '\u8f93\u5165 DOI \u6216 arXiv ID \u65f6\u4f1a\u5c1d\u8bd5\u76f4\u63a5\u89e3\u6790\uff1b\u8f93\u5165\u5173\u952e\u8bcd\u65f6\u4f1a\u8fd4\u56de arXiv \u5019\u9009\u7ed3\u679c\u3002',
  ready: '\u5df2\u751f\u6210',
  referenceCount: (count: number) => `${count} \u7bc7`,
  remove: '\u5220\u9664\u6587\u732e',
  saveReference: '\u4fdd\u5b58\u6587\u732e',
  searchFailed: '\u68c0\u7d22 arXiv \u5931\u8d25',
  searching: '\u89e3\u6790\u4e2d...',
  searchResultMeta: (current: number, total: number) =>
    `\u5171 ${total || current} \u6761\u7ed3\u679c\uff0c\u5f53\u524d\u663e\u793a ${current} \u6761`,
  searchTitle: '\u68c0\u7d22\u4e0e\u5f15\u5165',
  sourceBy: (username: string) => `\u7531 ${username} \u6dfb\u52a0`,
  sourceUnknown: '\u6765\u6e90\u4fe1\u606f\u672a\u8865\u5145',
  submitRequired: '\u6587\u732e\u6807\u9898\u4e0d\u80fd\u4e3a\u7a7a',
  summaryFailed: 'AI \u6982\u62ec\u5931\u8d25',
  summaryGenerating: '\u751f\u6210\u6982\u62ec\u4e2d...',
  summaryHint:
    '\u7ed3\u6784\u5316\u6982\u62ec\u4f1a\u4ece\u6458\u8981\u4e2d\u63d0\u70bc\u8981\u70b9\u3001\u9650\u5236\u548c\u53ef\u884c\u7ed3\u8bba\uff0c\u9002\u5408\u5feb\u901f\u5bf9\u6bd4\u591a\u7bc7\u6587\u732e\u3002',
  summaryLabelEn: 'AI Summary',
  summaryLabelZh: 'AI \u6982\u62ec',
  takeawaysEn: 'Takeaways',
  takeawaysZh: '\u542f\u53d1',
  titleLabel: '\u6807\u9898 *',
};

const INPUT_CLASS =
  'w-full rounded-xl border border-slate-200 bg-white px-4 py-3 outline-none transition-all focus:border-blue-500 focus:ring-2 focus:ring-blue-100';
const TEXTAREA_CLASS = `${INPUT_CLASS} resize-none`;

const createEmptyReferenceForm = (): LiteratureFormState => ({
  title: '',
  authors: '',
  year: '',
  venue: '',
  doi: '',
  url: '',
  abstract: '',
  tagsInput: '',
});

const makeSummaryKey = (referenceId: number, locale: 'zh' | 'en') => `${referenceId}:${locale}`;

function tagsInputToJson(input: string): string | undefined {
  const tags = input
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean);

  return tags.length > 0 ? JSON.stringify(tags) : undefined;
}

function parseTags(tags?: string | string[]): string[] {
  if (!tags) {
    return [];
  }

  if (Array.isArray(tags)) {
    return tags.map((item) => String(item).trim()).filter(Boolean);
  }

  try {
    const parsed = JSON.parse(tags);
    if (Array.isArray(parsed)) {
      return parsed.map((item) => String(item));
    }
  } catch {
    return tags
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean);
  }

  return [];
}

function joinMeta(items: Array<string | number | null | undefined>) {
  return items.filter(Boolean).join(' / ');
}

function SummaryBlock({
  summary,
  locale,
}: {
  summary: LiteratureAISummary;
  locale: 'zh' | 'en';
}) {
  const labels =
    locale === 'zh'
      ? {
          keyPoints: TEXT.keyPointsZh,
          limitations: TEXT.limitationsZh,
          summary: TEXT.summaryLabelZh,
          takeaways: TEXT.takeawaysZh,
        }
      : {
          keyPoints: TEXT.keyPointsEn,
          limitations: TEXT.limitationsEn,
          summary: TEXT.summaryLabelEn,
          takeaways: TEXT.takeawaysEn,
        };

  return (
    <div className="mt-4 space-y-4 rounded-2xl border border-blue-100 bg-gradient-to-br from-blue-50 via-white to-slate-50 p-4">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm font-semibold text-slate-900">{labels.summary}</p>
        <Badge variant="success">{TEXT.ready}</Badge>
      </div>

      <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-700">{summary.summary}</p>

      {summary.key_points.length > 0 && (
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{labels.keyPoints}</p>
          <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
            {summary.key_points.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
        </div>
      )}

      {summary.keywords.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {summary.keywords.map((keyword) => (
            <Badge key={keyword} variant="secondary">
              {keyword}
            </Badge>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {summary.takeaways.length > 0 && (
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{labels.takeaways}</p>
            <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
              {summary.takeaways.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        {summary.limitations.length > 0 && (
          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{labels.limitations}</p>
            <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
              {summary.limitations.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}

function SearchResultCard({
  canImport,
  isImporting,
  onImport,
  paper,
}: {
  canImport: boolean;
  isImporting: boolean;
  onImport: (arxivId: string) => void;
  paper: ArxivPaper;
}) {
  const paperMeta = joinMeta([
    paper.arxiv_id,
    paper.primary_category,
    paper.published ? new Date(paper.published).getFullYear() : null,
  ]);

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
        <div className="min-w-0 flex-1">
          <h4 className="text-base font-semibold text-slate-900">{paper.title}</h4>
          <p className="mt-1 text-sm text-slate-500">{paper.authors.join(', ') || TEXT.authorFallback}</p>

          {paperMeta && <p className="mt-2 text-xs text-slate-400">{paperMeta}</p>}

          {paper.summary && <p className="mt-3 text-sm leading-relaxed text-slate-600">{paper.summary}</p>}

          <div className="mt-3 flex flex-wrap gap-2">
            {paper.primary_category && <Badge variant="outline">{paper.primary_category}</Badge>}
            {paper.doi && <Badge variant="secondary">{TEXT.doiLabel}</Badge>}
            {paper.journal_ref && <Badge variant="secondary">{paper.journal_ref}</Badge>}
          </div>
        </div>

        <div className="flex shrink-0 flex-row gap-2 md:flex-col md:items-end">
          {paper.abs_url && (
            <a
              href={paper.abs_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline"
            >
              {TEXT.linkLabel}
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          )}

          <Button
            type="button"
            size="sm"
            variant={canImport ? 'outline' : 'secondary'}
            onClick={() => onImport(paper.arxiv_id)}
            disabled={isImporting}
          >
            {isImporting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                {TEXT.importing}
              </>
            ) : (
              TEXT.importLibrary
            )}
          </Button>
        </div>
      </div>
    </article>
  );
}

function ReferenceCard({
  canDelete,
  isGeneratingSummary,
  locale,
  onDelete,
  onGenerateSummary,
  reference,
  summary,
}: {
  canDelete: boolean;
  isGeneratingSummary: boolean;
  locale: 'zh' | 'en';
  onDelete: (referenceId: number) => void;
  onGenerateSummary: (referenceId: number) => void;
  reference: LiteratureReference;
  summary?: LiteratureAISummary;
}) {
  const tags = parseTags(reference.tags);
  const referenceMeta = joinMeta([reference.year, reference.venue, reference.doi]);
  const sourceLine = reference.created_by_username
    ? TEXT.sourceBy(reference.created_by_username)
    : TEXT.sourceUnknown;

  return (
    <article className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="text-lg font-semibold text-slate-900">{reference.title}</h4>
            {reference.year && <Badge variant="outline">{reference.year}</Badge>}
            {reference.venue && <Badge variant="secondary">{reference.venue}</Badge>}
          </div>

          <p className="mt-2 text-sm text-slate-600">{reference.authors?.trim() || TEXT.authorFallback}</p>

          <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-slate-400">
            {referenceMeta ? <span>{referenceMeta}</span> : <span>{TEXT.metaFallback}</span>}
            <span>{sourceLine}</span>
          </div>
        </div>

        <div className="flex shrink-0 flex-wrap gap-2">
          <Button
            type="button"
            size="sm"
            variant={summary ? 'secondary' : 'default'}
            onClick={() => onGenerateSummary(reference.id)}
            disabled={isGeneratingSummary}
          >
            {isGeneratingSummary ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                {TEXT.summaryGenerating}
              </>
            ) : (
              <>
                <Sparkles className="mr-2 h-4 w-4" />
                {summary ? TEXT.aiSummary : TEXT.summaryLabelZh}
              </>
            )}
          </Button>

          {reference.url && (
            <a href={reference.url} target="_blank" rel="noopener noreferrer">
              <Button type="button" size="sm" variant="outline">
                <ExternalLink className="mr-2 h-4 w-4" />
                {TEXT.linkLabel}
              </Button>
            </a>
          )}

          {canDelete && (
            <Button type="button" size="sm" variant="outline" onClick={() => onDelete(reference.id)}>
              <Trash2 className="mr-2 h-4 w-4" />
              {TEXT.remove}
            </Button>
          )}
        </div>
      </div>

      {reference.abstract && (
        <div className="mt-4 rounded-2xl border border-slate-100 bg-slate-50 p-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{TEXT.abstractLabel}</p>
          <div className="max-h-36 overflow-y-auto pr-1 text-sm leading-relaxed text-slate-700">
            {reference.abstract}
          </div>
        </div>
      )}

      {summary ? (
        <SummaryBlock summary={summary} locale={locale} />
      ) : (
        <div className="mt-4 rounded-2xl border border-dashed border-slate-200 bg-slate-50 p-4">
          <div className="flex items-start gap-3">
            <div className="mt-0.5 flex h-9 w-9 items-center justify-center rounded-xl bg-blue-100 text-blue-700">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-900">{TEXT.aiSummary}</p>
              <p className="mt-1 text-sm leading-relaxed text-slate-500">{TEXT.generateFirst}</p>
            </div>
          </div>
        </div>
      )}

      {tags.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {tags.map((tag) => (
            <Badge key={tag} variant="secondary">
              {tag}
            </Badge>
          ))}
        </div>
      )}
    </article>
  );
}

function useToolLiterature(toolId: number, currentUser: User | null) {
  const [references, setReferences] = useState<LiteratureReference[]>([]);
  const [summaries, setSummaries] = useState<SummaryMap>({});
  const [isReferencesLoading, setIsReferencesLoading] = useState(false);
  const [showReferenceForm, setShowReferenceForm] = useState(false);
  const [isReferenceSubmitting, setIsReferenceSubmitting] = useState(false);
  const [referenceForm, setReferenceForm] = useState<LiteratureFormState>(createEmptyReferenceForm);
  const [arxivSearch, setArxivSearch] = useState<ArxivSearchState>({
    query: '',
    results: [],
    totalResults: 0,
    isSearching: false,
    isImporting: null,
  });
  const [summaryLoadingId, setSummaryLoadingId] = useState<number | null>(null);
  const [summaryLocale, setSummaryLocale] = useState<'zh' | 'en'>('zh');
  const [batchSummaryLoading, setBatchSummaryLoading] = useState(false);

  const reloadReferences = useCallback(async () => {
    setIsReferencesLoading(true);
    try {
      const response = await literatureApi.list(toolId);
      setReferences(response.data?.references || []);
    } catch (error) {
      console.error('Failed to fetch literature references:', error);
      setReferences([]);
    } finally {
      setIsReferencesLoading(false);
    }
  }, [toolId]);

  useEffect(() => {
    if (toolId) {
      void reloadReferences();
    }
  }, [reloadReferences, toolId]);

  const resetReferenceForm = useCallback(() => {
    setReferenceForm(createEmptyReferenceForm());
  }, []);

  const closeReferenceForm = useCallback(() => {
    setShowReferenceForm(false);
    resetReferenceForm();
  }, [resetReferenceForm]);

  const handleCreateReference = useCallback(
    async (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();

      if (!currentUser) {
        alert(TEXT.loginFirst);
        return;
      }

      if (!referenceForm.title.trim()) {
        alert(TEXT.submitRequired);
        return;
      }

      setIsReferenceSubmitting(true);
      try {
        await literatureApi.create(toolId, {
          title: referenceForm.title.trim(),
          authors: referenceForm.authors.trim() || undefined,
          year: referenceForm.year ? Number(referenceForm.year) : undefined,
          venue: referenceForm.venue.trim() || undefined,
          doi: referenceForm.doi.trim() || undefined,
          url: referenceForm.url.trim() || undefined,
          abstract: referenceForm.abstract.trim() || undefined,
          tags: tagsInputToJson(referenceForm.tagsInput),
        });

        closeReferenceForm();
        await reloadReferences();
      } catch (error) {
        console.error('Failed to create literature reference:', error);
        alert(getApiErrorMessage(error, TEXT.createFailed));
      } finally {
        setIsReferenceSubmitting(false);
      }
    },
    [closeReferenceForm, currentUser, referenceForm, reloadReferences, toolId]
  );

  const handleDeleteReference = useCallback(
    async (referenceId: number) => {
      if (!currentUser) {
        alert(TEXT.loginFirst);
        return;
      }

      if (!confirm(TEXT.deleteConfirm)) {
        return;
      }

      try {
        await literatureApi.delete(referenceId);
        setSummaries((prev) => {
          const next = { ...prev };
          delete next[makeSummaryKey(referenceId, 'zh')];
          delete next[makeSummaryKey(referenceId, 'en')];
          return next;
        });
        await reloadReferences();
      } catch (error) {
        console.error('Failed to delete literature reference:', error);
        alert(getApiErrorMessage(error, TEXT.deleteFailed));
      }
    },
    [currentUser, reloadReferences]
  );

  const handleGenerateSummary = useCallback(
    async (referenceId: number, locale: 'zh' | 'en' = summaryLocale) => {
      if (!currentUser) {
        alert(TEXT.loginFirst);
        return;
      }

      setSummaryLoadingId(referenceId);
      try {
        const response = await literatureApi.generateSummary(referenceId, { locale, force: false });
        setSummaries((prev) => ({
          ...prev,
          [makeSummaryKey(referenceId, locale)]: response.data,
        }));
      } catch (error) {
        console.error('Failed to generate AI summary:', error);
        alert(getApiErrorMessage(error, TEXT.summaryFailed));
      } finally {
        setSummaryLoadingId(null);
      }
    },
    [currentUser, summaryLocale]
  );

  const handleBatchGenerateSummary = useCallback(async () => {
    if (!currentUser) {
      alert(TEXT.loginFirst);
      return;
    }

    if (references.length === 0) {
      alert(TEXT.batchEmpty);
      return;
    }

    setBatchSummaryLoading(true);
    try {
      const response = await literatureApi.generateSummaryBatch(toolId, {
        locale: summaryLocale,
        force: false,
      });

      setSummaries((prev) => {
        const next = { ...prev };
        response.data.items.forEach((item) => {
          next[makeSummaryKey(item.reference_id, response.data.locale)] = item.summary;
        });
        return next;
      });

      alert(TEXT.batchComplete(response.data.processed, response.data.total, response.data.cached));
    } catch (error) {
      console.error('Failed to generate batch AI summaries:', error);
      alert(getApiErrorMessage(error, TEXT.summaryFailed));
    } finally {
      setBatchSummaryLoading(false);
    }
  }, [currentUser, references.length, summaryLocale, toolId]);

  const handleSearchArxiv = useCallback(
    async (event?: FormEvent<HTMLFormElement>) => {
      event?.preventDefault();

      const query = arxivSearch.query.trim();
      if (!query) {
        alert(TEXT.placeholderQuery);
        return;
      }

      setArxivSearch((prev) => ({ ...prev, isSearching: true }));
      try {
        const response = await literatureApi.resolveInput(toolId, query);
        if (response.data.mode === 'imported' && response.data.reference) {
          await reloadReferences();
          setArxivSearch((prev) => ({
            ...prev,
            results: [],
            totalResults: 0,
          }));
          alert(TEXT.autoImported);
          return;
        }

        setArxivSearch((prev) => ({
          ...prev,
          results: response.data.results || [],
          totalResults: response.data.total_results || 0,
        }));
      } catch (error) {
        console.error('Failed to search arXiv:', error);
        alert(getApiErrorMessage(error, TEXT.searchFailed));
      } finally {
        setArxivSearch((prev) => ({ ...prev, isSearching: false }));
      }
    },
    [arxivSearch.query, reloadReferences, toolId]
  );

  const handleImportArxiv = useCallback(
    async (arxivId: string) => {
      if (!currentUser) {
        alert(TEXT.loginFirst);
        return;
      }

      setArxivSearch((prev) => ({ ...prev, isImporting: arxivId }));
      try {
        await literatureApi.importArxiv(toolId, arxivId);
        await reloadReferences();
        alert(TEXT.importSuccess);
      } catch (error) {
        console.error('Failed to import arXiv paper:', error);
        alert(getApiErrorMessage(error, TEXT.importFailed));
      } finally {
        setArxivSearch((prev) => ({ ...prev, isImporting: null }));
      }
    },
    [currentUser, reloadReferences, toolId]
  );

  return {
    arxivSearch,
    batchSummaryLoading,
    closeReferenceForm,
    handleBatchGenerateSummary,
    handleCreateReference,
    handleDeleteReference,
    handleGenerateSummary,
    handleImportArxiv,
    handleSearchArxiv,
    isReferenceSubmitting,
    isReferencesLoading,
    referenceForm,
    references,
    setArxivSearch,
    setReferenceForm,
    setShowReferenceForm,
    setSummaryLocale,
    showReferenceForm,
    summaries,
    summaryLoadingId,
    summaryLocale,
  };
}

export function LiteratureSection({ toolId, currentUser }: LiteratureSectionProps) {
  const {
    arxivSearch,
    batchSummaryLoading,
    closeReferenceForm,
    handleBatchGenerateSummary,
    handleCreateReference,
    handleDeleteReference,
    handleGenerateSummary,
    handleImportArxiv,
    handleSearchArxiv,
    isReferenceSubmitting,
    isReferencesLoading,
    referenceForm,
    references,
    setArxivSearch,
    setReferenceForm,
    setShowReferenceForm,
    setSummaryLocale,
    showReferenceForm,
    summaries,
    summaryLoadingId,
    summaryLocale,
  } = useToolLiterature(toolId, currentUser);

  const summaryLabel = summaryLocale === 'zh' ? TEXT.summaryLabelZh : TEXT.summaryLabelEn;

  return (
    <section className="mt-8 overflow-hidden rounded-[28px] border border-slate-100 bg-white shadow-sm">
      <div className="border-b border-slate-100 bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.12),_transparent_35%),linear-gradient(180deg,_#ffffff,_#f8fafc)] px-6 py-6 sm:px-8">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="flex items-start gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
              <BookOpen className="h-5 w-5" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-xl font-bold text-slate-900">{TEXT.heading}</h2>
                <Badge variant="outline">{TEXT.referenceCount(references.length)}</Badge>
              </div>
              <p className="mt-1 max-w-3xl text-sm leading-relaxed text-slate-500">{TEXT.intro}</p>
            </div>
          </div>

          <div className="flex flex-col items-start gap-3 lg:items-end">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm text-slate-500">{TEXT.language}</span>
              <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
                <button
                  type="button"
                  className={cn(
                    'rounded-lg px-3 py-1.5 text-sm transition-colors',
                    summaryLocale === 'zh' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-50'
                  )}
                  onClick={() => setSummaryLocale('zh')}
                >
                  {TEXT.chinese}
                </button>
                <button
                  type="button"
                  className={cn(
                    'rounded-lg px-3 py-1.5 text-sm transition-colors',
                    summaryLocale === 'en' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-50'
                  )}
                  onClick={() => setSummaryLocale('en')}
                >
                  {TEXT.english}
                </button>
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button variant="secondary" onClick={handleBatchGenerateSummary} disabled={batchSummaryLoading}>
                {batchSummaryLoading ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    {TEXT.batchGenerating}
                  </>
                ) : (
                  <>
                    <Sparkles className="mr-2 h-4 w-4" />
                    {TEXT.batchGenerate}
                  </>
                )}
              </Button>
              {!showReferenceForm && (
                <Button variant="outline" onClick={() => setShowReferenceForm(true)}>
                  <Plus className="mr-2 h-4 w-4" />
                  {TEXT.addReference}
                </Button>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="space-y-6 px-6 py-6 sm:px-8">
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)]">
          <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-5">
            <div className="mb-2 flex items-center gap-2">
              <Search className="h-4 w-4 text-slate-500" />
              <h3 className="font-semibold text-slate-900">{TEXT.searchTitle}</h3>
            </div>
            <p className="text-sm leading-relaxed text-slate-500">{TEXT.quickSearchIntro}</p>
            <p className="mt-2 text-sm leading-relaxed text-slate-500">{TEXT.loginHint}</p>

            <form onSubmit={handleSearchArxiv} className="mt-4 space-y-3">
              <input
                value={arxivSearch.query}
                onChange={(event) => setArxivSearch((prev) => ({ ...prev, query: event.target.value }))}
                className={INPUT_CLASS}
                placeholder={TEXT.placeholderQuery}
              />
              <Button type="submit" disabled={arxivSearch.isSearching} className="w-full sm:w-auto">
                {arxivSearch.isSearching ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    {TEXT.searching}
                  </>
                ) : (
                  <>
                    <Search className="mr-2 h-4 w-4" />
                    {TEXT.quickSearch}
                  </>
                )}
              </Button>
            </form>

            {arxivSearch.results.length > 0 && (
              <div className="mt-5 space-y-3">
                <p className="text-sm text-slate-500">
                  {TEXT.searchResultMeta(arxivSearch.results.length, arxivSearch.totalResults)}
                </p>

                {arxivSearch.results.map((paper) => (
                  <SearchResultCard
                    key={paper.arxiv_id}
                    paper={paper}
                    canImport={Boolean(currentUser)}
                    isImporting={arxivSearch.isImporting === paper.arxiv_id}
                    onImport={handleImportArxiv}
                  />
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-5">
            <div className="mb-2 flex items-center gap-2">
              <FileText className="h-4 w-4 text-slate-500" />
              <h3 className="font-semibold text-slate-900">{TEXT.manualHeading}</h3>
            </div>
            <p className="text-sm leading-relaxed text-slate-500">{TEXT.manualIntro}</p>
            <p className="mt-2 text-sm leading-relaxed text-slate-500">{TEXT.summaryHint}</p>

            {showReferenceForm ? (
              <form onSubmit={handleCreateReference} className="mt-4 space-y-3">
                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">{TEXT.titleLabel}</label>
                  <input
                    value={referenceForm.title}
                    onChange={(event) => setReferenceForm((prev) => ({ ...prev, title: event.target.value }))}
                    className={INPUT_CLASS}
                    placeholder={TEXT.placeholderTitle}
                    required
                  />
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <input
                    value={referenceForm.authors}
                    onChange={(event) => setReferenceForm((prev) => ({ ...prev, authors: event.target.value }))}
                    className={INPUT_CLASS}
                    placeholder={TEXT.placeholderAuthors}
                  />
                  <input
                    value={referenceForm.year}
                    onChange={(event) => setReferenceForm((prev) => ({ ...prev, year: event.target.value }))}
                    className={INPUT_CLASS}
                    placeholder={TEXT.placeholderYear}
                    type="number"
                    min={1800}
                    max={2200}
                  />
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <input
                    value={referenceForm.venue}
                    onChange={(event) => setReferenceForm((prev) => ({ ...prev, venue: event.target.value }))}
                    className={INPUT_CLASS}
                    placeholder={TEXT.placeholderVenue}
                  />
                  <input
                    value={referenceForm.doi}
                    onChange={(event) => setReferenceForm((prev) => ({ ...prev, doi: event.target.value }))}
                    className={INPUT_CLASS}
                    placeholder={TEXT.placeholderDoi}
                  />
                </div>

                <input
                  value={referenceForm.url}
                  onChange={(event) => setReferenceForm((prev) => ({ ...prev, url: event.target.value }))}
                  className={INPUT_CLASS}
                  placeholder={TEXT.placeholderUrl}
                />

                <input
                  value={referenceForm.tagsInput}
                  onChange={(event) => setReferenceForm((prev) => ({ ...prev, tagsInput: event.target.value }))}
                  className={INPUT_CLASS}
                  placeholder={TEXT.placeholderTags}
                />

                <textarea
                  value={referenceForm.abstract}
                  onChange={(event) => setReferenceForm((prev) => ({ ...prev, abstract: event.target.value }))}
                  className={TEXTAREA_CLASS}
                  rows={4}
                  placeholder={TEXT.placeholderAbstract}
                />

                <div className="flex justify-end gap-2 pt-1">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={closeReferenceForm}
                    disabled={isReferenceSubmitting}
                  >
                    {TEXT.cancel}
                  </Button>
                  <Button type="submit" disabled={isReferenceSubmitting}>
                    {isReferenceSubmitting ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        {TEXT.searching}
                      </>
                    ) : (
                      TEXT.saveReference
                    )}
                  </Button>
                </div>
              </form>
            ) : (
              <div className="mt-4 rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-sm leading-relaxed text-slate-600">{TEXT.loginHint}</p>
                <Button variant="outline" className="mt-4" onClick={() => setShowReferenceForm(true)}>
                  <Plus className="mr-2 h-4 w-4" />
                  {TEXT.addReference}
                </Button>
              </div>
            )}
          </div>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-semibold text-slate-900">{TEXT.listHeading}</h3>
              <Badge variant="secondary">{TEXT.listMeta(references.length)}</Badge>
            </div>
            <p className="mt-1 text-sm text-slate-500">{TEXT.listIntro}</p>
          </div>
          <Badge variant="outline">{summaryLabel}</Badge>
        </div>

        {isReferencesLoading ? (
          <div className="flex items-center justify-center rounded-3xl border border-slate-100 bg-slate-50 py-12">
            <Loader2 className="h-6 w-6 animate-spin text-slate-400" />
          </div>
        ) : references.length > 0 ? (
          <div className="space-y-4">
            {references.map((reference) => {
              const summary = summaries[makeSummaryKey(reference.id, summaryLocale)];
              const canDelete = Boolean(currentUser) && (currentUser?.role === 'admin' || currentUser?.id === reference.created_by);

              return (
                <ReferenceCard
                  key={reference.id}
                  reference={reference}
                  summary={summary}
                  locale={summaryLocale}
                  canDelete={canDelete}
                  isGeneratingSummary={summaryLoadingId === reference.id}
                  onGenerateSummary={handleGenerateSummary}
                  onDelete={handleDeleteReference}
                />
              );
            })}
          </div>
        ) : (
          <div className="rounded-3xl border border-dashed border-slate-200 bg-[linear-gradient(180deg,_#ffffff,_#f8fafc)] p-8 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
              <BookOpen className="h-5 w-5" />
            </div>
            <h4 className="mt-4 text-lg font-semibold text-slate-900">{TEXT.emptyLibrary}</h4>
            <p className="mx-auto mt-2 max-w-2xl text-sm leading-relaxed text-slate-500">{TEXT.emptyHint}</p>
            <div className="mt-5 flex flex-wrap justify-center gap-3">
              <Button onClick={() => setShowReferenceForm(true)}>
                <Plus className="mr-2 h-4 w-4" />
                {TEXT.addReference}
              </Button>
              <Button variant="outline" onClick={() => void handleSearchArxiv()}>
                <Search className="mr-2 h-4 w-4" />
                {TEXT.quickSearch}
              </Button>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
