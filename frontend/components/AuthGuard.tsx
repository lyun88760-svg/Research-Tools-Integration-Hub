'use client';

import { useEffect } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useAuthStore } from '@/lib/store';

interface AuthGuardProps {
  children: React.ReactNode;
  requireAuth?: boolean;
}

// Public routes that don't require login
const publicRoutes = ['/', '/tools', '/categories', '/login', '/register'];

export function AuthGuard({ children, requireAuth = true }: AuthGuardProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, token } = useAuthStore();
  const isLoggedIn = Boolean(user && token);
  const currentPath = pathname || '/';
  const shouldRedirect = requireAuth && !isLoggedIn && !publicRoutes.includes(currentPath);

  useEffect(() => {
    if (shouldRedirect) {
      sessionStorage.setItem('redirectAfterLogin', currentPath);
      router.push('/login');
    }
  }, [currentPath, router, shouldRedirect]);

  if (shouldRedirect) {
    return null;
  }

  return <>{children}</>;
}
