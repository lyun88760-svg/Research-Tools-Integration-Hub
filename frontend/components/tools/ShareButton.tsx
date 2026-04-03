'use client';

import React, { useState, useRef, useEffect } from 'react';
import {
  Share2,
  Link2,
  Twitter,
  MessageCircle,
  Check,
  X,
  QrCode,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface ShareButtonProps {
  url: string;
  title?: string;
  description?: string;
  className?: string;
}

type ShareMode = 'copy' | 'twitter' | 'wechat' | 'native';

export function ShareButton({ url, title, description, className }: ShareButtonProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [showWechatQR, setShowWechatQR] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    if (!isOpen) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setIsOpen(false);
        setShowWechatQR(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen]);

  const handleShare = async (mode: ShareMode) => {
    switch (mode) {
      case 'copy': {
        await navigator.clipboard.writeText(url);
        setCopied(true);
        setTimeout(() => {
          setCopied(false);
          setIsOpen(false);
        }, 2000);
        break;
      }
      case 'twitter': {
        const text = encodeURIComponent(description ? `${title}: ${description}` : (title || ''));
        const tweetUrl = `https://twitter.com/intent/tweet?text=${text}&url=${encodeURIComponent(url)}`;
        window.open(tweetUrl, '_blank', 'noopener,noreferrer,width=600,height=400');
        setIsOpen(false);
        break;
      }
      case 'wechat': {
        setShowWechatQR(true);
        break;
      }
      case 'native': {
        if (navigator.share) {
          try {
            await navigator.share({ title, text: description, url });
          } catch {
            // User cancelled or failed
          }
        }
        setIsOpen(false);
        break;
      }
    }
  };

  const wechatQRUrl = `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(url)}`;

  const shareText = description
    ? `${title}: ${description}`
    : title || url;

  return (
    <div className="relative" ref={dropdownRef}>
      <button
        onClick={() => {
          setIsOpen(!isOpen);
          setShowWechatQR(false);
        }}
        className={cn(
          'inline-flex items-center gap-2 px-4 py-2 rounded-xl',
          'bg-blue-50 text-blue-600 hover:bg-blue-100',
          'border border-blue-200 transition-colors text-sm font-medium',
          className
        )}
        title="分享"
      >
        <Share2 className="w-4 h-4" />
        分享
      </button>

      {isOpen && (
        <div className="absolute right-0 mt-2 w-64 bg-white rounded-xl border border-slate-200 shadow-lg z-50 overflow-hidden">
          {showWechatQR ? (
            // WeChat QR code panel
            <div className="p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-semibold text-slate-700">微信分享</span>
                <button
                  onClick={() => setShowWechatQR(false)}
                  className="text-slate-400 hover:text-slate-600"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
              <div className="flex flex-col items-center">
                {/* QR Code via public API */}
                <img
                  src={wechatQRUrl}
                  alt="微信分享二维码"
                  width={180}
                  height={180}
                  className="rounded-lg bg-white border border-slate-100"
                />
                <p className="text-xs text-slate-500 mt-3 text-center">
                  截图或保存二维码<br />用微信扫一扫分享
                </p>
              </div>
            </div>
          ) : (
            // Share options
            <>
              <div className="px-3 py-2 border-b border-slate-100">
                <p className="text-xs text-slate-500 truncate max-w-full">{url}</p>
              </div>

              {/* Copy link */}
              <button
                onClick={() => handleShare('copy')}
                className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-50 transition-colors text-left"
              >
                <div className="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center">
                  {copied ? (
                    <Check className="w-4 h-4 text-green-600" />
                  ) : (
                    <Link2 className="w-4 h-4 text-slate-600" />
                  )}
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-700">
                    {copied ? '已复制' : '复制链接'}
                  </p>
                  <p className="text-xs text-slate-400">
                    {copied ? '链接已复制到剪贴板' : '复制到剪贴板'}
                  </p>
                </div>
              </button>

              {/* Twitter */}
              <button
                onClick={() => handleShare('twitter')}
                className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-50 transition-colors text-left"
              >
                <div className="w-8 h-8 rounded-lg bg-sky-50 flex items-center justify-center">
                  <Twitter className="w-4 h-4 text-sky-500" />
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-700">分享到 Twitter</p>
                  <p className="text-xs text-slate-400">分享到 Twitter / X</p>
                </div>
              </button>

              {/* WeChat QR */}
              <button
                onClick={() => handleShare('wechat')}
                className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-50 transition-colors text-left"
              >
                <div className="w-8 h-8 rounded-lg bg-green-50 flex items-center justify-center">
                  <MessageCircle className="w-4 h-4 text-green-600" />
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-700">分享到微信</p>
                  <p className="text-xs text-slate-400">显示二维码，微信扫一扫</p>
                </div>
              </button>

              {/* Native share (mobile) */}
              {'share' in navigator && (
                <button
                  onClick={() => handleShare('native')}
                  className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-50 transition-colors text-left border-t border-slate-100"
                >
                  <div className="w-8 h-8 rounded-lg bg-purple-50 flex items-center justify-center">
                    <Share2 className="w-4 h-4 text-purple-600" />
                  </div>
                  <div>
                    <p className="text-sm font-medium text-slate-700">更多分享方式</p>
                    <p className="text-xs text-slate-400">使用系统分享菜单</p>
                  </div>
                </button>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
