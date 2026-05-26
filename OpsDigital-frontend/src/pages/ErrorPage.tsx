import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

type ErrorVariant = '404' | '405' | '500';

interface ErrorContent {
  badge: string;
  title: string;
  description: string;
  accent: string;
}

const ERROR_CONTENT: Record<ErrorVariant, ErrorContent> = {
  '404': {
    badge: '404',
    title: 'Page introuvable',
    description:
      "L'URL demandée n'existe pas ou a été déplacée. Vérifiez l'adresse ou retournez à l'accueil.",
    accent: 'text-primary',
  },
  '405': {
    badge: '405',
    title: 'Méthode non autorisée',
    description:
      "Cette action n'est pas autorisée sur cette ressource. Si le problème persiste, contactez votre administrateur.",
    accent: 'text-warning',
  },
  '500': {
    badge: '500',
    title: 'Erreur serveur',
    description:
      "Une erreur interne s'est produite côté serveur. L'équipe technique a été notifiée. Réessayez dans un instant.",
    accent: 'text-danger',
  },
};

const REDIRECT_SECONDS = 10;

interface ErrorPageProps {
  variant: ErrorVariant;
}

const ErrorPage = ({ variant }: ErrorPageProps) => {
  const navigate = useNavigate();
  const location = useLocation();
  const [secondsLeft, setSecondsLeft] = useState(REDIRECT_SECONDS);

  const content = ERROR_CONTENT[variant];

  useEffect(() => {
    setSecondsLeft(REDIRECT_SECONDS);
  }, [variant, location.pathname]);

  useEffect(() => {
    if (secondsLeft <= 0) {
      navigate('/', { replace: true });
      return;
    }
    const id = window.setTimeout(() => setSecondsLeft((s) => s - 1), 1000);
    return () => window.clearTimeout(id);
  }, [secondsLeft, navigate]);

  return (
    <div className="flex min-h-[calc(100vh-12rem)] items-center justify-center px-4 py-10">
      <div className="w-full max-w-2xl rounded-2xl border border-stroke bg-white p-10 shadow-default dark:border-strokedark dark:bg-boxdark sm:p-14">
        <div className="flex flex-col items-center text-center">
          <span
            className={`font-satoshi text-[120px] font-black leading-none tracking-tight sm:text-[160px] ${content.accent}`}
          >
            {content.badge}
          </span>

          <h1 className="mt-2 font-satoshi text-title-md font-bold text-black dark:text-white sm:text-title-lg">
            {content.title}
          </h1>

          <p className="mt-4 max-w-md text-base text-body dark:text-bodydark">
            {content.description}
          </p>

          {variant === '404' && (
            <p className="mt-3 break-all rounded-md bg-gray-2 px-3 py-1.5 text-xs text-bodydark2 dark:bg-meta-4 dark:text-bodydark1">
              {location.pathname}
            </p>
          )}

          <div className="mt-8 flex flex-col items-center gap-4 sm:flex-row">
            <button
              type="button"
              onClick={() => navigate('/', { replace: true })}
              className="inline-flex items-center justify-center gap-2 rounded-md bg-primary px-6 py-3 text-sm font-medium text-white transition hover:bg-opacity-90"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
                <polyline points="9 22 9 12 15 12 15 22" />
              </svg>
              Retour à l'accueil
            </button>

            <button
              type="button"
              onClick={() => navigate(-1)}
              className="inline-flex items-center justify-center gap-2 rounded-md border border-stroke bg-white px-6 py-3 text-sm font-medium text-black transition hover:bg-gray-2 dark:border-strokedark dark:bg-boxdark-2 dark:text-white dark:hover:bg-meta-4"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <line x1="19" y1="12" x2="5" y2="12" />
                <polyline points="12 19 5 12 12 5" />
              </svg>
              Page précédente
            </button>
          </div>

          <p className="mt-8 text-xs text-bodydark2">
            Redirection automatique dans{' '}
            <span className="font-semibold text-black dark:text-white">{secondsLeft}s</span>
          </p>
        </div>
      </div>
    </div>
  );
};

export default ErrorPage;
