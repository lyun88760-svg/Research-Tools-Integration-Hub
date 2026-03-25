'use client';

import { useEffect, useCallback } from 'react';
import { useUIStore } from '@/lib/store';
import { translationsApi } from '@/lib/api';

// Default translations
const defaultTranslations: Record<string, Record<string, string>> = {
  common: {
    search: '搜索',
    loading: '加载中...',
    no_results: '暂无结果',
    error: '出错了',
    retry: '重试',
    cancel: '取消',
    confirm: '确认',
    save: '保存',
    delete: '删除',
    edit: '编辑',
    add: '添加',
    submit: '提交',
    home: '首页',
    all: '全部',
    view_more: '查看更多',
  },
  nav: {
    home: '首页',
    tools: '工具',
    categories: '分类',
    favorites: '收藏',
    profile: '个人中心',
    admin: '管理后台',
    login: '登录',
    logout: '退出',
    register: '注册',
  },
  tools: {
    title: '科研工具',
    subtitle: '发现优质科研工具',
    featured: '精选工具',
    hot: '热门工具',
    latest: '最新上架',
    categories: '分类',
    tags: '标签',
    stars: '星标',
    forks: '分支',
    version: '版本',
    views: '浏览',
    rating: '评分',
    install: '安装',
    download: '下载',
    tutorial: '使用教程',
    comments: '评论',
    write_comment: '发表评论',
    share: '分享',
    favorite: '收藏',
    unfavorite: '取消收藏',
    no_tools: '暂无工具',
    sort_by: '排序',
    sort_stars: '按星标',
    sort_rating: '按评分',
    sort_views: '按浏览量',
    sort_latest: '按更新时间',
  },
  categories: {
    os: '操作系统',
    distributed: '分布式系统',
    algorithms: '算法',
    ai: '人工智能',
    security: '安全',
    network: '网络',
    database: '数据库',
    compiler: '编译器',
    tools: '开发工具',
    other: '其他',
  },
  chat: {
    title: '智能推荐',
    placeholder: '描述你的需求，如"找一个高性能图计算库"...',
    send: '发送',
    clear: '清空对话',
    thinking: 'AI 正在思考...',
    suggestions: '推荐问题',
  },
  auth: {
    login: '登录',
    register: '注册',
    email: '邮箱',
    password: '密码',
    username: '用户名',
    forgot_password: '忘记密码？',
    no_account: '还没有账号？',
    has_account: '已有账号？',
    login_success: '登录成功',
    register_success: '注册成功',
    logout_success: '退出成功',
  },
  admin: {
    dashboard: '仪表盘',
    tools: '工具管理',
    users: '用户管理',
    comments: '评论审核',
    settings: '系统设置',
    approve: '批准',
    reject: '拒绝',
    pending: '待审核',
    approved: '已批准',
    rejected: '已拒绝',
  },
};

export function useTranslation() {
  const { locale, translations, setTranslations, t } = useUIStore();

  // Load translations from API
  const loadTranslations = useCallback(async () => {
    try {
      const response = await translationsApi.all();
      const data = response.data;

      // Backend returns: { "zh": { "common": {"key": "value"}, ... }, "en": {...} }
      // Or array: [{ "section": "common", "key": "key", "value": "value" }, ...]
      const trans: Record<string, Record<string, string>> = {};

      if (Array.isArray(data)) {
        // Array format
        data.forEach((item: { section: string; key: string; value: string }) => {
          if (!trans[item.section]) {
            trans[item.section] = {};
          }
          trans[item.section][item.key] = item.value;
        });
      } else if (data && typeof data === 'object') {
        // Object format grouped by locale, use zh or first available
        const dataObj = data as Record<string, Record<string, Record<string, string>>>;
        const localeData = dataObj.zh || dataObj.en || dataObj[Object.keys(dataObj)[0]];
        if (localeData && typeof localeData === 'object') {
          Object.entries(localeData).forEach(([section, keys]) => {
            if (keys && typeof keys === 'object') {
              trans[section] = keys as Record<string, string>;
            }
          });
        }
      }

      // Merge with defaults
      const merged = { ...defaultTranslations, ...trans };
      setTranslations(merged);
    } catch (error) {
      console.error('Failed to load translations:', error);
      // Use defaults on error
      setTranslations(defaultTranslations);
    }
  }, [setTranslations]);

  // Load on mount
  useEffect(() => {
    loadTranslations();
  }, [loadTranslations]);

  // Translation function
  const translate = useCallback(
    (key: string, section: string = 'common'): string => {
      const trans = Object.keys(translations).length > 0 ? translations : defaultTranslations;
      return trans[section]?.[key] || defaultTranslations[section]?.[key] || key;
    },
    [translations]
  );

  return {
    t: translate,
    locale,
    setLocale: useUIStore.getState().setLocale,
  };
}

export default useTranslation;
