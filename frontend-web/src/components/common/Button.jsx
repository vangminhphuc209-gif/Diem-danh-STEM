import React from 'react';

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  loading = false,
  ...props
}) {
  const baseStyles =
    'inline-flex items-center justify-center font-semibold rounded-xl transition-all duration-150 active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-blue-700 dark:focus-visible:ring-sky-400 dark:focus-visible:ring-offset-[#080D1A]';

  const variants = {
    primary:
      'bg-[#1E40AF] hover:bg-blue-900 text-white shadow-md shadow-blue-900/15 dark:bg-sky-500 dark:hover:bg-sky-400 dark:text-slate-950 dark:shadow-sky-500/20',
    cta:
      'bg-[#EA580C] hover:bg-[#C2410C] text-white shadow-md shadow-orange-700/20 dark:bg-amber-500 dark:hover:bg-amber-400 dark:text-slate-950 dark:shadow-amber-500/25 font-bold',
    outline:
      'bg-white hover:bg-slate-50 dark:bg-slate-900/80 dark:hover:bg-slate-800/90 border border-slate-300/90 dark:border-white/15 hover:border-blue-700/40 dark:hover:border-sky-400/40 text-slate-800 dark:text-slate-100 hover:text-slate-950 dark:hover:text-white shadow-sm',
    success:
      'bg-emerald-600 hover:bg-emerald-700 text-white shadow-md shadow-emerald-600/20',
    danger:
      'bg-rose-600 hover:bg-rose-700 text-white shadow-md shadow-rose-600/20',
    ghost:
      'hover:bg-slate-200/70 dark:hover:bg-white/[0.07] text-slate-700 dark:text-slate-300 hover:text-slate-950 dark:hover:text-white',
  };

  const sizes = {
    sm: 'px-3.5 py-2 text-xs gap-1.5',
    md: 'px-4 py-2.5 text-sm gap-2',
    lg: 'px-6 py-3.5 text-base gap-2.5',
  };

  return (
    <button
      className={`${baseStyles} ${variants[variant] || variants.primary} ${sizes[size] || sizes.md} ${className}`}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading ? (
        <span className="inline-block w-4 h-4 border-2 border-current border-r-transparent rounded-full animate-spin" />
      ) : null}
      {children}
    </button>
  );
}
