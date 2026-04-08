'use client';

type ApiErrorShape = {
  response?: {
    data?: {
      detail?: unknown;
      message?: unknown;
    };
  };
  message?: unknown;
};

function stringifyDetail(detail: unknown): string | null {
  if (typeof detail === 'string' && detail.trim()) {
    return detail;
  }

  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        if (typeof item === 'string') {
          return item;
        }
        if (item && typeof item === 'object' && 'msg' in item && typeof item.msg === 'string') {
          return item.msg;
        }
        return null;
      })
      .filter((item): item is string => Boolean(item))
      .join('；');
  }

  return null;
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!error || typeof error !== 'object') {
    return fallback;
  }

  const apiError = error as ApiErrorShape;
  const detail = stringifyDetail(apiError.response?.data?.detail);
  if (detail) {
    return detail;
  }

  const message = apiError.response?.data?.message;
  if (typeof message === 'string' && message.trim()) {
    return message;
  }

  if (typeof apiError.message === 'string' && apiError.message.trim()) {
    return apiError.message;
  }

  return fallback;
}
