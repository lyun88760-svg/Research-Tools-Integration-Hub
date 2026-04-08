'use client';

import Image from 'next/image';
import Link from 'next/link';
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Edit2, Heart, Loader2, MessageSquare, Send, Trash2, X } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { MarkdownContent } from '@/components/ui/MarkdownContent';
import { StarRating } from '@/components/ui/StarRating';
import { commentsApi } from '@/lib/api';
import { getApiErrorMessage } from '@/lib/api-error';
import { cn, formatDate } from '@/lib/utils';
import type { Comment, User } from '@/types';

interface CommentsSectionProps {
  toolId: number;
  currentUser: User | null;
}

const TEXT = {
  anonymous: 'Anonymous',
  cancel: '\u53d6\u6d88',
  commentContent: '\u8bc4\u8bba\u5185\u5bb9',
  comments: '\u7528\u6237\u8bc4\u8bba',
  createFailed: '\u53d1\u8868\u8bc4\u8bba\u5931\u8d25',
  deleteConfirm: '\u786e\u5b9a\u8981\u5220\u9664\u8fd9\u6761\u8bc4\u8bba\u5417\uff1f',
  deleteFailed: '\u5220\u9664\u8bc4\u8bba\u5931\u8d25',
  edit: '\u7f16\u8f91',
  edited: '\uff08\u5df2\u7f16\u8f91\uff09',
  editTitle: '\u7f16\u8f91\u8bc4\u8bba',
  empty: '\u6682\u65e0\u8bc4\u8bba\uff0c\u5feb\u6765\u53d1\u8868\u7b2c\u4e00\u6761\u8bc4\u4ef7\u5427\u3002',
  hideReplies: '\u9690\u85cf',
  like: '\u8d5e',
  loginHint: '\u767b\u5f55\u540e\u53ef\u4ee5\u53d1\u8868\u8bc4\u8bba',
  loginFirst: '\u8bf7\u5148\u767b\u5f55',
  loginLink: '\u524d\u5f80\u767b\u5f55',
  publish: '\u53d1\u8868\u8bc4\u8bba',
  publishHint: '\u5206\u4eab\u4f60\u7684\u4f7f\u7528\u4f53\u9a8c...',
  rating: '\u8bc4\u5206',
  remove: '\u5220\u9664',
  submitting: '\u63d0\u4ea4\u4e2d...',
  updateFailed: '\u66f4\u65b0\u8bc4\u8bba\u5931\u8d25',
  viewReplies: '\u67e5\u770b',
};

function CommentItem({
  comment,
  currentUser,
  likedComments,
  onDelete,
  onEdit,
  onLike,
}: {
  comment: Comment;
  currentUser: User | null;
  likedComments: Set<number>;
  onDelete: (commentId: number) => void;
  onEdit: (comment: Comment) => void;
  onLike: (commentId: number) => void;
}) {
  const [showReplies, setShowReplies] = useState(true);
  const isOwner = currentUser?.id === comment.user_id;

  return (
    <div className="border-b border-slate-100 pb-6 last:border-0 last:pb-0">
      <div className="flex items-start gap-3">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-500 to-purple-600">
          {comment.user?.avatar_url ? (
            <Image
              src={comment.user.avatar_url}
              alt=""
              width={40}
              height={40}
              className="h-full w-full rounded-full object-cover"
            />
          ) : (
            <span className="text-sm font-semibold text-white">
              {comment.user?.username?.charAt(0).toUpperCase() || 'U'}
            </span>
          )}
        </div>

        <div className="min-w-0 flex-1">
          <div className="mb-2 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-900">{comment.user?.username || TEXT.anonymous}</span>
              {comment.is_edited && <span className="text-xs text-slate-400">{TEXT.edited}</span>}
            </div>
            <div className="flex items-center gap-2">
              {comment.rating && comment.rating > 0 && <StarRating rating={comment.rating} size="sm" />}
              {isOwner && (
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => onEdit(comment)}
                    className="p-1 text-slate-400 transition-colors hover:text-blue-600"
                    title={TEXT.edit}
                  >
                    <Edit2 className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => onDelete(comment.id)}
                    className="p-1 text-slate-400 transition-colors hover:text-red-600"
                    title={TEXT.remove}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              )}
            </div>
          </div>

          <MarkdownContent content={comment.content} />

          <div className="mt-3 flex items-center gap-4">
            <span className="text-sm text-slate-400">{formatDate(comment.created_at)}</span>
            <button
              onClick={() => onLike(comment.id)}
              className={cn(
                'flex items-center gap-1 text-sm transition-colors',
                likedComments.has(comment.id) ? 'text-red-500' : 'text-slate-400 hover:text-red-500'
              )}
            >
              <Heart className={cn('h-4 w-4', likedComments.has(comment.id) && 'fill-current')} />
              <span>{TEXT.like}</span>
            </button>
            {comment.replies && comment.replies.length > 0 && (
              <button
                onClick={() => setShowReplies((prev) => !prev)}
                className="flex items-center gap-1 text-sm text-slate-400 hover:text-slate-600"
              >
                <MessageSquare className="h-4 w-4" />
                <span>
                  {showReplies ? TEXT.hideReplies : TEXT.viewReplies} {comment.replies.length} {' '}
                  {'\u6761\u56de\u590d'}
                </span>
              </button>
            )}
          </div>

          {comment.replies && comment.replies.length > 0 && showReplies && (
            <div className="mt-4 ml-4 space-y-4 border-l-2 border-slate-100 pl-4">
              {comment.replies.map((reply) => (
                <div key={reply.id} className="flex items-start gap-2">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200">
                    {reply.user?.avatar_url ? (
                      <Image
                        src={reply.user.avatar_url}
                        alt=""
                        width={32}
                        height={32}
                        className="h-full w-full rounded-full object-cover"
                      />
                    ) : (
                      <span className="text-xs font-semibold text-slate-600">
                        {reply.user?.username?.charAt(0).toUpperCase() || 'U'}
                      </span>
                    )}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="mb-1 flex items-center gap-2">
                      <span className="text-sm font-medium text-slate-800">
                        {reply.user?.username || TEXT.anonymous}
                      </span>
                      {reply.is_edited && <span className="text-xs text-slate-400">{TEXT.edited}</span>}
                    </div>
                    <p className="text-sm text-slate-600">{reply.content}</p>
                    <span className="mt-1 block text-xs text-slate-400">{formatDate(reply.created_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function CommentForm({
  initialValues,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  initialValues?: { content: string; rating: number };
  isSubmitting: boolean;
  onCancel?: () => void;
  onSubmit: (content: string, rating: number) => void;
}) {
  const [content, setContent] = useState(initialValues?.content || '');
  const [rating, setRating] = useState(initialValues?.rating || 0);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (content.trim()) {
      onSubmit(content.trim(), rating);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">{TEXT.rating}</label>
        <StarRating rating={rating} size="lg" interactive onChange={setRating} />
      </div>
      <div>
        <label className="mb-2 block text-sm font-medium text-slate-700">{TEXT.commentContent}</label>
        <textarea
          value={content}
          onChange={(event) => setContent(event.target.value)}
          placeholder={TEXT.publishHint}
          className="w-full resize-none rounded-xl border border-slate-200 px-4 py-3 outline-none transition-all focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
          rows={4}
        />
      </div>
      <div className="flex justify-end gap-3">
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
            {TEXT.cancel}
          </Button>
        )}
        <Button type="submit" disabled={isSubmitting || !content.trim()}>
          {isSubmitting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              {TEXT.submitting}
            </>
          ) : (
            <>
              <Send className="mr-2 h-4 w-4" />
              {TEXT.publish}
            </>
          )}
        </Button>
      </div>
    </form>
  );
}

export function CommentsSection({ toolId, currentUser }: CommentsSectionProps) {
  const [comments, setComments] = useState<Comment[]>([]);
  const [totalComments, setTotalComments] = useState(0);
  const [isCommentsLoading, setIsCommentsLoading] = useState(false);
  const [likedComments, setLikedComments] = useState<Set<number>>(new Set());
  const [showCommentForm, setShowCommentForm] = useState(false);
  const [editingComment, setEditingComment] = useState<Comment | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const fetchComments = useCallback(async () => {
    setIsCommentsLoading(true);
    try {
      const response = await commentsApi.list(toolId);
      setComments(response.data?.comments || []);
      setTotalComments(response.data?.total || 0);
    } catch (error) {
      console.error('Failed to fetch comments:', error);
    } finally {
      setIsCommentsLoading(false);
    }
  }, [toolId]);

  useEffect(() => {
    if (toolId) {
      void fetchComments();
    }
  }, [fetchComments, toolId]);

  const handleNewComment = async (content: string, rating: number) => {
    if (!currentUser) {
      alert(TEXT.loginFirst);
      return;
    }

    setIsSubmitting(true);
    try {
      await commentsApi.create(toolId, { content, rating, parent_id: undefined });
      setShowCommentForm(false);
      await fetchComments();
    } catch (error) {
      console.error('Failed to create comment:', error);
      alert(getApiErrorMessage(error, TEXT.createFailed));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleEditComment = async (content: string, rating: number) => {
    if (!editingComment) {
      return;
    }

    setIsSubmitting(true);
    try {
      await commentsApi.update(editingComment.id, { content, rating });
      setEditingComment(null);
      await fetchComments();
    } catch (error) {
      console.error('Failed to update comment:', error);
      alert(getApiErrorMessage(error, TEXT.updateFailed));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteComment = async (commentId: number) => {
    if (!confirm(TEXT.deleteConfirm)) {
      return;
    }

    try {
      await commentsApi.delete(commentId);
      await fetchComments();
    } catch (error) {
      console.error('Failed to delete comment:', error);
      alert(getApiErrorMessage(error, TEXT.deleteFailed));
    }
  };

  const handleLikeComment = (commentId: number) => {
    setLikedComments((prev) => {
      const next = new Set(prev);
      if (next.has(commentId)) {
        next.delete(commentId);
      } else {
        next.add(commentId);
      }
      return next;
    });
  };

  return (
    <section className="mt-8 rounded-2xl border border-slate-100 bg-white p-6 shadow-sm sm:p-8">
      <div className="mb-6 flex items-center justify-between">
        <h2 className="text-xl font-bold text-slate-900">
          {TEXT.comments} ({totalComments})
        </h2>
        {!showCommentForm && !editingComment && (
          <Button onClick={() => setShowCommentForm(true)}>
            <MessageSquare className="mr-2 h-4 w-4" />
            {TEXT.publish}
          </Button>
        )}
      </div>

      {showCommentForm && (
        <div className="mb-8 rounded-xl bg-slate-50 p-6">
          <CommentForm
            onSubmit={handleNewComment}
            onCancel={() => setShowCommentForm(false)}
            isSubmitting={isSubmitting}
          />
        </div>
      )}

      {editingComment && (
        <div className="mb-8 rounded-xl bg-slate-50 p-6">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-semibold text-slate-900">{TEXT.editTitle}</h3>
            <button onClick={() => setEditingComment(null)} className="text-slate-400 hover:text-slate-600">
              <X className="h-5 w-5" />
            </button>
          </div>
          <CommentForm
            key={editingComment.id}
            onSubmit={handleEditComment}
            onCancel={() => setEditingComment(null)}
            initialValues={{ content: editingComment.content, rating: editingComment.rating || 0 }}
            isSubmitting={isSubmitting}
          />
        </div>
      )}

      {isCommentsLoading ? (
        <div className="flex items-center justify-center py-8">
          <Loader2 className="h-6 w-6 animate-spin text-slate-400" />
        </div>
      ) : comments.length > 0 ? (
        <div className="space-y-6">
          {comments.map((comment) => (
            <CommentItem
              key={comment.id}
              comment={comment}
              currentUser={currentUser}
              onEdit={setEditingComment}
              onDelete={handleDeleteComment}
              onLike={handleLikeComment}
              likedComments={likedComments}
            />
          ))}
        </div>
      ) : (
        <p className="py-8 text-center text-slate-400">{TEXT.empty}</p>
      )}

      {!currentUser && !showCommentForm && (
        <div className="mt-6 rounded-xl bg-slate-50 p-4 text-center">
          <p className="mb-2 text-slate-500">{TEXT.loginHint}</p>
          <Link href="/login" className="text-sm text-blue-600 hover:underline">
            {TEXT.loginLink} {'\u2192'}
          </Link>
        </div>
      )}
    </section>
  );
}
