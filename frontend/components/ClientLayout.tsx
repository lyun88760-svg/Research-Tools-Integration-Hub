'use client';

import { useEffect, useState, useRef } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useAuthStore } from '@/lib/store';

// Routes that don't require authentication (exact match)
const publicPaths = ['/login', '/register'];

export function ClientLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, token } = useAuthStore();
  const [loading, setLoading] = useState(true);
  const hasHydrated = useRef(false);

  // Wait for Zustand persist to rehydrate
  useEffect(() => {
    // Give persist time to rehydrate on mount
    const timer = setTimeout(() => {
      hasHydrated.current = true;
      setLoading(false);
    }, 100);
    return () => clearTimeout(timer);
  }, []);

  // Handle auth redirects after hydration
  useEffect(() => {
    if (!hasHydrated.current) return;

    const isLoggedIn = !!user && !!token;
    const isPublicPath = publicPaths.includes(pathname);

    // If already logged in and on login/register page, go to home
    if (isLoggedIn && isPublicPath) {
      router.push('/');
      return;
    }

    // If not logged in and not on public page, go to login
    if (!isLoggedIn && !isPublicPath) {
      if (pathname !== '/') {
        sessionStorage.setItem('redirectAfterLogin', pathname);
      }
      router.push('/login');
      return;
    }
  }, [pathname, user, token, router]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-slate-900"></div>
      </div>
    );
  }

  return <>{children}</>;
}
